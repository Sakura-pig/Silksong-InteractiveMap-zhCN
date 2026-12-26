#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""解析 Interactive Map mod DLL：提取内嵌 mapdata.json、#US 字符串、资源布局。

用法:
  python extract_mod.py --dll <SilkSongMapInteractive.dll> --out <输出目录>

输出:
  <out>/mapdata.en.json     内嵌 mapdata.json 原文
  <out>/us_strings.json     #US 堆全部字符串 [{off, s}]
  <out>/layout.json         资源起址/资源列表/#US 堆大小等布局信息
"""
import argparse, json, os, struct, sys


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dll', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()

    data = open(a.dll, 'rb').read()
    def u16(o): return struct.unpack_from('<H', data, o)[0]
    def u32(o): return struct.unpack_from('<I', data, o)[0]

    pe_off = u32(0x3C); coff = pe_off + 4
    num_sections = u16(coff + 2); opt_size = u16(coff + 16); opt = coff + 20
    magic = u16(opt); dd_off = opt + (112 if magic == 0x20B else 96)
    cli_rva = u32(dd_off + 14 * 8); sec = opt + opt_size
    sections = []
    for i in range(num_sections):
        b = sec + i * 40
        sections.append(dict(vaddr=u32(b + 12), vsize=u32(b + 8), roff=u32(b + 20), rsize=u32(b + 16)))

    def rva_to_off(rva):
        for s in sections:
            if s['vaddr'] <= rva < s['vaddr'] + max(s['vsize'], s['rsize']):
                return s['roff'] + (rva - s['vaddr'])
        return None

    cli_off = rva_to_off(cli_rva); mdrva = u32(cli_off + 8); md = rva_to_off(mdrva)
    ver_len = u32(md + 12)
    sp = (md + 16 + ver_len + 3) & ~3
    nstreams = u16(sp + 2); pos = sp + 4
    streams = {}
    for _ in range(nstreams):
        soff = u32(pos); ssize = u32(pos + 4)
        ns = pos + 8; end = data.index(b'\x00', ns)
        streams[data[ns:end].decode('ascii')] = (md + soff, ssize)
        pos = (end + 1 + 3) & ~3

    tables_off, tables_size = streams['#~']
    hdr = data[tables_off:tables_off + 32]
    heap_sizes = hdr[7]
    valid = int.from_bytes(hdr[8:16], 'little')
    rows = {}
    p = tables_off + 24
    for i in range(64):
        if valid >> i & 1:
            rows[i] = u32(p); p += 4
    row_data_start = p

    def ss(): return 4 if heap_sizes & 1 else 2
    def bs(): return 4 if heap_sizes & 2 else 2
    def gs(): return 4 if heap_sizes & 4 else 2

    def coded(bits, ts):
        mx = max(rows.get(t, 0) for t in ts)
        return 4 if mx >= (1 << (16 - bits)) else 2

    def tidx(t): return 4 if rows.get(t, 0) >= (1 << 16) else 2

    TypeDefOrRef = coded(2, [2, 1, 0x1B]); ResolutionScope = coded(2, [0, 0x1A, 0x23, 1])
    MemberRefParent = coded(3, [2, 1, 0x1B, 6, 0x0A]); MethodDefOrRef = coded(1, [6, 0x0A])
    Implementation = coded(2, [0x26, 0x23, 0x1A]); TypeOrMethodDef = coded(1, [2, 6])

    def row_size(t):
        if t not in rows: return 0
        if t == 0x00: return 2 + ss() + gs() * 3
        if t == 0x01: return ResolutionScope + ss() * 2
        if t == 0x02: return 4 + ss() * 2 + TypeDefOrRef + tidx(4) + tidx(6)
        if t == 0x04: return 2 + ss() + bs()
        if t == 0x06: return 4 + 4 + ss() + bs() + tidx(8)
        if t == 0x08: return 4 + ss()
        if t == 0x09: return tidx(2) + TypeDefOrRef
        if t == 0x0A: return MemberRefParent + ss() + bs()
        if t == 0x0B: return 2 + coded(2, [4, 8, 0x17]) + bs()
        if t == 0x0C: return coded(5, [6, 4, 1, 1, 1, 2, 6, 8, 0x17, 0x1A, 0x1B, 0x20, 0x23, 0x26, 0x27, 0x28]) + coded(3, [6, 0x0A]) + bs()
        if t == 0x0E: return 2 + coded(2, [2, 6, 0x20, 0x23]) + bs()
        if t == 0x0F: return 2 + 4 + tidx(2)
        if t == 0x11: return bs()
        if t == 0x12: return tidx(2) + tidx(0x14)
        if t == 0x14: return 2 + ss() + TypeDefOrRef
        if t == 0x15: return tidx(2) + tidx(0x17)
        if t == 0x17: return 2 + ss() + bs()
        if t == 0x18: return 2 + tidx(6) + coded(1, [0x14, 0x17])
        if t == 0x19: return tidx(2) + MethodDefOrRef * 2
        if t == 0x1B: return bs()
        if t == 0x1D: return 4 + tidx(4)
        if t == 0x20: return 16 + bs() + ss() * 2
        if t == 0x23: return 12 + bs() + ss() * 2 + bs()
        if t == 0x28: return 8 + ss() + Implementation
        if t == 0x29: return tidx(2) * 2
        if t == 0x2A: return 4 + TypeOrMethodDef + ss()
        if t == 0x2B: return MethodDefOrRef + bs()
        raise ValueError(hex(t))

    table_offs = {}; off = row_data_start
    for t in sorted(rows):
        table_offs[t] = off; off += rows[t] * row_size(t)
    strings_off = streams['#Strings'][0]

    def cstr(idx):
        st = strings_off + idx; en = data.index(b'\x00', st)
        return data[st:en].decode('utf-8', 'replace')

    os.makedirs(a.out, exist_ok=True)

    # #US
    us_off, us_size = streams['#US']
    us = data[us_off:us_off + us_size]
    def parse_us(idx):
        st = idx; b0 = us[st]
        if b0 & 0x80 == 0: ln = b0; q = st + 1
        elif b0 & 0xC0 == 0x80: ln = ((b0 & 0x3F) << 8) | us[st + 1]; q = st + 2
        elif b0 & 0xE0 == 0xC0:
            ln = ((b0 & 0x1F) << 24) | (us[st + 1] << 16) | (us[st + 2] << 8) | us[st + 3]; q = st + 4
        else: return None
        return ln, q, us[q:q + ln - 1]
    us_strings = []; i = 1
    while i < us_size:
        r = parse_us(i)
        if r is None: i += 1; continue
        ln, q, raw = r
        try: s = raw.decode('utf-16-le')
        except Exception: s = ''
        us_strings.append({'off': i, 's': s})
        i = q + ln
    json.dump(us_strings, open(os.path.join(a.out, 'us_strings.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    # resources
    needle = struct.pack('<I', 2744) + bytes.fromhex('89504e470d0a1a0a')
    base_off = data.find(needle)
    mr_o = table_offs[0x28]; mr_rs = row_size(0x28)
    resources = []
    mapdata = None
    for i in range(rows[0x28]):
        r = mr_o + i * mr_rs
        rel = u32(r)
        name_i = int.from_bytes(data[r + 8:r + 8 + ss()], 'little')
        name = cstr(name_i)
        resources.append({'name': name, 'rel': rel})
        if 'mapdata' in name:
            abs_off = base_off + rel
            ln = u32(abs_off)
            mapdata = data[abs_off + 4:abs_off + 4 + ln]
    if mapdata:
        open(os.path.join(a.out, 'mapdata.en.json'), 'wb').write(mapdata)
    layout = {
        'file_size': len(data), 'base': base_off, 'us_off': us_off, 'us_size': us_size,
        'us_strings': len(us_strings), 'resources': resources,
        'mapdata_abs': base_off + [r['rel'] for r in resources if 'mapdata' in r['name']][0] if mapdata else None,
    }
    json.dump(layout, open(os.path.join(a.out, 'layout.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'[OK] mapdata={len(mapdata) if mapdata else 0}B us={len(us_strings)} base={hex(base_off)}')


if __name__ == '__main__':
    main()
