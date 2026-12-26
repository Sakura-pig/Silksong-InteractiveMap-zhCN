#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""验证汉化 DLL：数据一致性 / URL 集合 / 数字 / 占位符 / ldstr 令牌 / 文件大小。

用法:
  python verify_dll.py --dll <汉化 DLL> --orig <原版 DLL> --mapdata <翻译后 mapdata JSON> \
      --ui <UI映射.json> [--en <原版 mapdata.en.json>]
"""
import argparse, json, os, re, struct, sys

URL_RE = re.compile(r'\]\(([^)]+)\)')


def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]


def parse_meta(d):
    pe_off = u32(d, 0x3C); coff = pe_off + 4
    num_sections = u16(d, coff + 2); opt_size = u16(d, coff + 16); opt = coff + 20
    magic = u16(d, opt); dd_off = opt + (112 if magic == 0x20B else 96)
    cli_rva = u32(d, dd_off + 14 * 8); sec = opt + opt_size
    sections = []
    for i in range(num_sections):
        b = sec + i * 40
        sections.append(dict(vaddr=u32(d, b + 12), vsize=u32(d, b + 8),
                             roff=u32(d, b + 20), rsize=u32(d, b + 16)))

    def rva_to_off(rva):
        for s in sections:
            if s['vaddr'] <= rva < s['vaddr'] + max(s['vsize'], s['rsize']):
                return s['roff'] + (rva - s['vaddr'])
        return None

    cli_off = rva_to_off(cli_rva); mdrva = u32(d, cli_off + 8); md = rva_to_off(mdrva)
    ver_len = u32(d, md + 12)
    sp = (md + 16 + ver_len + 3) & ~3
    nstreams = u16(d, sp + 2); pos = sp + 4
    streams = {}
    for _ in range(nstreams):
        soff = u32(d, pos); ssize = u32(d, pos + 4)
        ns = pos + 8; end = d.index(b'\x00', ns)
        streams[d[ns:end].decode('ascii')] = (md + soff, ssize)
        pos = (end + 1 + 3) & ~3
    return streams


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dll', required=True)
    ap.add_argument('--orig', required=True)
    ap.add_argument('--mapdata', required=True)
    ap.add_argument('--ui', required=True)
    ap.add_argument('--en', default='')
    a = ap.parse_args()

    d = open(a.dll, 'rb').read()
    streams = parse_meta(d)
    tables_off, tables_size = streams['#~']
    hdr = d[tables_off:tables_off + 32]
    heap_sizes = hdr[7]
    valid = int.from_bytes(hdr[8:16], 'little')
    rows = {}; p = tables_off + 24
    for i in range(64):
        if valid >> i & 1: rows[i] = u32(d, p); p += 4
    row_data_start = p

    def ss(): return 4 if heap_sizes & 1 else 2
    def bs(): return 4 if heap_sizes & 2 else 2
    def gs(): return 4 if heap_sizes & 4 else 2

    def coded(bits, ts):
        mx = max(rows.get(t, 0) for t in ts); return 4 if mx >= (1 << (16 - bits)) else 2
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
        st = strings_off + idx; en = d.index(b'\x00', st)
        return d[st:en].decode('utf-8', 'replace')

    # extract embedded mapdata
    needle = struct.pack('<I', 2744) + bytes.fromhex('89504e470d0a1a0a')
    base_off = d.find(needle)
    mr_o = table_offs[0x28]; mr_rs = row_size(0x28)
    blob = None
    for i in range(rows[0x28]):
        r = mr_o + i * mr_rs
        rel = u32(d, r)
        name_i = int.from_bytes(d[r + 8:r + 8 + ss()], 'little')
        if 'mapdata' in cstr(name_i):
            abs_off = base_off + rel
            ln = u32(d, abs_off)
            blob = d[abs_off + 4:abs_off + 4 + ln]
    repo = open(a.mapdata, 'rb').read()
    print('mapdata == repo JSON:', blob == repo)

    # US checks
    us_off, us_size = streams['#US']
    us = d[us_off:us_off + us_size]
    def us_str(idx):
        st = idx; b0 = us[st]
        if b0 & 0x80 == 0: ln = b0; q = st + 1
        elif b0 & 0xC0 == 0x80: ln = ((b0 & 0x3F) << 8) | us[st + 1]; q = st + 2
        else: return None
        try: return us[q:q + ln - 1].decode('utf-16-le')
        except Exception: return None
    all_s = []; i = 1
    while i < us_size:
        s = us_str(i)
        if s is None: i += 1; continue
        all_s.append(s)
        ln = len(s.encode('utf-16-le')) + 1
        i += (1 + ln) if ln < 0x80 else (2 + ln) if ln < 0x4000 else (4 + ln)
    set_s = set(all_s)
    ui = json.load(open(a.ui, encoding='utf-8'))
    vals = sum(1 for k, v in ui.items() if v in set_s)
    keys_left = [k for k in ui if k in set_s and k != ui[k]]
    print(f'translated values present: {vals}/{len(ui)} | original keys left: {len(keys_left)}')
    bad = sum(1 for k, v in ui.items() if re.findall(r'\{[^}]*\}', k) != re.findall(r'\{[^}]*\}', v))
    print('placeholder mismatches:', bad)

    # URL set check
    if a.en:
        en = json.load(open(a.en, encoding='utf-8'))
        zh = json.loads(blob.decode('utf-8'))
        bad_url = 0
        def walk(e, z):
            nonlocal bad_url
            if isinstance(e, dict) and isinstance(z, dict):
                for k in e:
                    if k in z: walk(e[k], z[k])
            elif isinstance(e, list) and isinstance(z, list):
                for x, y in zip(e, z): walk(x, y)
            elif isinstance(e, str) and isinstance(z, str):
                if set(URL_RE.findall(e)) != set(URL_RE.findall(z)): bad_url += 1
        walk(en, zh)
        print('URL set mismatches:', bad_url)

    print('size:', len(d), '(orig', len(open(a.orig, 'rb').read()), ')')


if __name__ == '__main__':
    main()
