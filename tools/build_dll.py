#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""构建汉化 DLL：重建 #US 字符串堆 + 修补全部 ldstr 令牌 + 替换内嵌 mapdata.json。

用法:
  python build_dll.py --src <原版 mod DLL> --ui <UI字符串映射.json> \
      --mapdata <mapdata JSON> --out <输出 DLL>

关键实现细节（该 mod 由特定编译器生成）:
  - 方法头: fat header, CodeSize 在 +4, 代码在 +12
  - #US 堆在 metadata 中原地重建, 新堆必须 <= 原堆大小, 余量补 0
  - 资源区起址 = 第一个资源(ability.png)的"长度前缀"位置, 即 PNG 签名位置 - 4
  - mapdata 位置 = 资源起址 + ManifestResource.Offset (该处为 4 字节长度前缀)
"""
import argparse, json, os, struct, sys


def u16(d, o): return struct.unpack_from('<H', d, o)[0]
def u32(d, o): return struct.unpack_from('<I', d, o)[0]
def set32(d, o, v): struct.pack_into('<I', d, o, v)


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
    streams = {}; size_pos = {}
    for _ in range(nstreams):
        soff = u32(d, pos); ssize = u32(d, pos + 4)
        ns = pos + 8; end = d.index(b'\x00', ns)
        sname = d[ns:end].decode('ascii')
        streams[sname] = (md + soff, ssize); size_pos[sname] = pos + 4
        pos = (end + 1 + 3) & ~3
    return streams, size_pos


def build(src_dll, ui_json, mapdata_json, out_dll):
    data = bytearray(open(src_dll, 'rb').read())
    LEN = len(data)
    ui = json.load(open(ui_json, encoding='utf-8'))
    streams, size_pos = parse_meta(data)

    # ---------- metadata tables ----------
    tables_off, tables_size = streams['#~']
    hdr = data[tables_off:tables_off + 32]
    heap_sizes = hdr[7]
    valid = int.from_bytes(hdr[8:16], 'little')
    rows = {}
    pos = tables_off + 24
    for i in range(64):
        if valid >> i & 1:
            rows[i] = u32(data, pos); pos += 4
    row_data_start = pos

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

    # ---------- rebuild #US ----------
    us_off, us_size = streams['#US']
    us = bytes(data[us_off:us_off + us_size])

    def parse_us(idx):
        st = idx; b0 = us[st]
        if b0 & 0x80 == 0: ln = b0; p = st + 1
        elif b0 & 0xC0 == 0x80: ln = ((b0 & 0x3F) << 8) | us[st + 1]; p = st + 2
        elif b0 & 0xE0 == 0xC0:
            ln = ((b0 & 0x1F) << 24) | (us[st + 1] << 16) | (us[st + 2] << 8) | us[st + 3]; p = st + 4
        else: return None
        return ln, p, us[p:p + ln - 1]

    def encode_us(s):
        b = s.encode('utf-16-le'); ln = len(b) + 1
        if ln < 0x80: return bytes([ln]) + b + b'\x00'
        if ln < 0x4000: return bytes([0x80 | (ln >> 8), ln & 0xFF]) + b + b'\x00'
        return bytes([0xC0 | (ln >> 24), (ln >> 16) & 0xFF, (ln >> 8) & 0xFF, ln & 0xFF]) + b + b'\x00'

    strings = []
    i = 1
    while i < us_size:
        r = parse_us(i)
        if r is None: i += 1; continue
        ln, p, raw = r
        try: s = raw.decode('utf-16-le')
        except Exception: s = ''
        strings.append((i, s))
        i = p + ln

    new_heap = bytearray(b'\x00'); off_map = {}; translated = 0
    for old_off, s in strings:
        t = ui.get(s, s)
        if t != s: translated += 1
        off_map[old_off] = len(new_heap)
        new_heap += encode_us(t)
    if len(new_heap) > us_size:
        sys.exit(f'[ERROR] 新 #US 堆 {len(new_heap)} > 原堆 {us_size}，无法原地重建')

    # ---------- patch ldstr ----------
    OPS = {}
    for c in range(0x100): OPS[c] = (0, 0)
    base_ops = [
        (0x00, 0), (0x02, 0), (0x03, 0), (0x04, 0), (0x05, 0), (0x06, 0), (0x07, 0), (0x08, 0), (0x09, 0),
        (0x0A, 0), (0x0B, 0), (0x0C, 0), (0x0D, 0), (0x0E, 1), (0x0F, 1), (0x10, 1), (0x11, 1), (0x12, 1), (0x13, 1),
        (0x14, 0), (0x15, 0), (0x16, 0), (0x17, 0), (0x18, 0), (0x19, 0), (0x1A, 0), (0x1B, 0), (0x1C, 0), (0x1D, 0),
        (0x1E, 0), (0x1F, 1), (0x20, 2), (0x21, 3), (0x22, 4), (0x23, 5),
        (0x25, 0), (0x26, 0), (0x27, 6), (0x28, 6), (0x29, 6), (0x2A, 0),
        (0x2B, 7), (0x2C, 7), (0x2D, 7), (0x2E, 7), (0x2F, 7), (0x30, 7), (0x31, 7), (0x32, 7), (0x33, 7),
        (0x34, 7), (0x35, 7), (0x36, 7), (0x37, 7),
        (0x38, 8), (0x39, 8), (0x3A, 8), (0x3B, 8), (0x3C, 8), (0x3D, 8), (0x3E, 8), (0x3F, 8), (0x40, 8),
        (0x41, 8), (0x42, 8), (0x43, 8), (0x44, 8), (0x45, 9),
        (0x50, 0), (0x51, 0), (0x58, 0), (0x59, 0), (0x5A, 0), (0x5B, 0), (0x5C, 0), (0x5D, 0), (0x5E, 0),
        (0x5F, 0), (0x60, 0), (0x61, 0), (0x62, 0), (0x63, 0), (0x64, 0), (0x65, 0), (0x66, 0),
        (0x6F, 6), (0x70, 6), (0x71, 6), (0x72, 6), (0x73, 6), (0x74, 6), (0x75, 6), (0x76, 0),
        (0x79, 6), (0x7A, 0), (0x7B, 6), (0x7C, 6), (0x7D, 6), (0x7E, 6), (0x7F, 6),
        (0x80, 6), (0x81, 6), (0x8C, 6), (0x8D, 6), (0x8E, 0), (0x8F, 6),
        (0x9B, 0), (0x9C, 0), (0x9D, 0), (0x9E, 0), (0x9F, 0), (0xA0, 0), (0xA1, 0), (0xA2, 0),
        (0xA3, 6), (0xA4, 6), (0xA5, 6), (0xC2, 6), (0xC3, 0), (0xC6, 6), (0xD0, 6),
        (0xD1, 0), (0xD2, 0), (0xD3, 0), (0xD4, 0), (0xD5, 0), (0xD6, 0), (0xD7, 0), (0xD8, 0),
        (0xD9, 0), (0xDA, 0), (0xDB, 0), (0xDC, 0), (0xDD, 8), (0xDE, 7), (0xDF, 0), (0xE0, 0),
    ]
    for c, k in base_ops: OPS[c] = (0, k)
    FEK = {0x06: 6, 0x07: 6, 0x09: 10, 0x0A: 10, 0x0B: 10, 0x0C: 10, 0x0D: 10, 0x0E: 10, 0x12: 11, 0x15: 6, 0x16: 6, 0x1C: 6}

    def rva_to_off(rva):
        for s in sections_cache:
            if s['vaddr'] <= rva < s['vaddr'] + max(s['vsize'], s['rsize']):
                return s['roff'] + (rva - s['vaddr'])
        return None

    # re-derive sections for method patching
    pe_off = u32(data, 0x3C); coff = pe_off + 4
    num_sections = u16(data, coff + 2); opt_size = u16(data, coff + 16); opt = coff + 20
    magic = u16(data, opt); dd_off = opt + (112 if magic == 0x20B else 96)
    cli_rva = u32(data, dd_off + 14 * 8); sec = opt + opt_size
    sections_cache = []
    for i in range(num_sections):
        b = sec + i * 40
        sections_cache.append(dict(vaddr=u32(data, b + 12), vsize=u32(data, b + 8),
                                   roff=u32(data, b + 20), rsize=u32(data, b + 16)))

    patched = 0
    for midx in range(1, rows[0x06] + 1):
        o = table_offs[0x06] + (midx - 1) * row_size(0x06)
        rva = u32(data, o)
        if rva == 0: continue
        fo = rva_to_off(rva)
        b0 = data[fo]
        if b0 & 0x03 == 0x02:
            code_size = b0 >> 2; code_off = fo + 1
        elif b0 & 0x03 == 0x03:
            code_size = u32(data, fo + 4); code_off = fo + 12
        else:
            continue
        i = code_off; end = min(code_off + code_size, LEN)
        while i < end:
            b = data[i]
            if b == 0xFE:
                b2 = data[i + 1]; k = FEK.get(b2, 0)
                i += 2
                if k == 6: i += 4
                elif k == 10: i += 2
                elif k == 11: i += 1
                continue
            k = OPS[b][1]
            if k == 0: i += 1
            elif k == 1: i += 2
            elif k == 2: i += 5
            elif k == 3: i += 9
            elif k == 4: i += 5
            elif k == 5: i += 9
            elif k == 6:
                tok = u32(data, i + 1)
                if b == 0x72:
                    new_off = off_map.get(tok & 0xFFFFFF)
                    if new_off is not None:
                        set32(data, i + 1, 0x70000000 | new_off); patched += 1
                i += 5
            elif k == 7: i += 2
            elif k == 8: i += 5
            elif k == 9:
                n = u32(data, i + 1)
                if n > 100000: break
                i += 5 + 4 * n

    # install heap
    set32(data, size_pos['#US'], len(new_heap))
    data[us_off + len(new_heap):us_off + us_size] = b'\x00' * (us_size - len(new_heap))
    data[us_off:us_off + len(new_heap)] = new_heap

    # ---------- mapdata ----------
    zh = open(mapdata_json, 'rb').read()
    needle = struct.pack('<I', 2744) + bytes.fromhex('89504e470d0a1a0a')
    base_off = data.find(needle)
    if base_off < 0: sys.exit('[ERROR] 无法定位资源区起址(ability.png)')
    mr_o = table_offs[0x28]; mr_rs = row_size(0x28)
    replaced = False
    for i in range(rows[0x28]):
        r = mr_o + i * mr_rs
        rel = u32(data, r)
        name_i = int.from_bytes(data[r + 8:r + 8 + ss()], 'little')
        if 'mapdata' in cstr(name_i):
            abs_off = base_off + rel
            orig_len = u32(data, abs_off)
            if len(zh) > orig_len:
                sys.exit(f'[ERROR] 汉化 mapdata {len(zh)} > 原长度 {orig_len}')
            set32(data, abs_off, len(zh))
            data[abs_off + 4:abs_off + 4 + len(zh)] = zh
            tail = abs_off + 4 + orig_len
            data[abs_off + 4 + len(zh):tail] = b'\x00' * (tail - (abs_off + 4 + len(zh)))
            replaced = True
            break
    if not replaced: sys.exit('[ERROR] 未找到 mapdata 资源')

    open(out_dll, 'wb').write(data)
    print(f'[OK] {out_dll} size={len(data)} translated={translated}/{len(strings)} ldstr={patched} heap={len(new_heap)}')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--ui', required=True)
    ap.add_argument('--mapdata', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    build(a.src, a.ui, a.mapdata, a.out)


if __name__ == '__main__':
    main()
