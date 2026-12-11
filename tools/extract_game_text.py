#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从《空洞骑士：丝之歌》游戏 resources.assets 提取官方简中/英文本地化文本。

原理:
  - resources.assets 内是 405 个 TextAsset (ZH_* / EN_*)
  - 文本为 Base64(AES-256-ECB + PKCS7)，密钥硬编码在 Assembly-CSharp.dll 的
    StringEncrypt..cctor: keyArray = Encoding.UTF8.GetBytes("<32字符>")
  - 解密后为 XML: <entries><entry name="KEY">text</entry>...</entries>

用法:
  python extract_game_text.py --game "<游戏根目录>" --out "<输出目录>"

输出:
  <out>/zh_ZH_*.xml, en_EN_*.xml     解密后的原始 XML
  <out>/game_terms.json                key -> {文件: (en, zh)}
  <out>/official_names.json            英文名 -> 官方中文名 (仅唯一映射)
  <out>/official_map_zones.json        区域名对照 (Map Zones)
"""
import argparse, base64, json, os, re, sys

try:
    import UnityPy
    import dnfile
    from Crypto.Cipher import AES
except ImportError as e:
    sys.exit(f'缺少依赖: {e}. 请 pip install UnityPy pycryptodome dnfile')


def extract_key(assembly_csharp):
    """从 Assembly-CSharp.dll 的 StringEncrypt..cctor 提取 AES 密钥。"""
    pe = dnfile.dnPE(assembly_csharp)
    net = pe.net
    # 找 StringEncrypt 类型的 .cctor，取其中 ldstr 的字符串
    for t in net.mdtables.TypeDef:
        if str(t.TypeName) != 'StringEncrypt':
            continue
        for m in t.MethodList:
            r = m.row
            if str(r.Name) != '.cctor' or not r.Rva:
                continue
            data = open(assembly_csharp, 'rb').read()
            off = rva_to_off(pe, r.Rva)
            b0 = data[off]
            if b0 & 3 == 2:
                size = b0 >> 2; hdr = 1
            elif b0 & 3 == 3:
                size = int.from_bytes(data[off + 4:off + 8], 'little'); hdr = 12
            else:
                continue
            code = data[off + hdr:off + hdr + size]
            # 解码 IL，收集 ldstr 的 token
            i = 0
            tokens = []
            while i < len(code):
                op = code[i]
                if op == 0x72:  # ldstr
                    tok = int.from_bytes(code[i + 1:i + 5], 'little')
                    tokens.append(tok & 0xFFFFFF)
                    i += 5
                elif op in (0x28, 0x6F):  # call / callvirt
                    i += 5
                elif op == 0x80:  # stsfld
                    i += 5
                else:
                    i += 1
            for tok in tokens:
                s = net.user_strings.get(tok).value
                if s and len(s) >= 16:
                    return s
    return None


def rva_to_off(pe, rva):
    for s in pe.sections:
        va = s.VirtualAddress; vs = s.Misc_VirtualSize
        raw = s.PointerToRawData; rs = s.SizeOfRawData
        if va <= rva < va + max(vs, rs):
            return raw + (rva - va)
    return None


def decrypt(script, key):
    if isinstance(script, str):
        script = script.encode('utf-8', 'surrogateescape')
    try:
        ct = base64.b64decode(script, validate=False)
    except Exception:
        return script
    try:
        pt = AES.new(key, AES.MODE_ECB).decrypt(ct)
        pad = pt[-1]
        if 1 <= pad <= 16:
            pt = pt[:-pad]
        return pt
    except Exception:
        return script


def parse_xml(raw):
    txt = raw.decode('utf-8', 'replace')
    return dict(re.findall(r'<entry name="([^"]+)">(.*?)</entry>', txt, re.S))


def clean(s):
    s = re.sub(r'&lt;br&gt;|<br>', ' ', s)
    s = re.sub(r'&amp;', '&', s)
    s = re.sub(r'&#8217;', "'", s)
    return s.strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--game', required=True, help='Hollow Knight Silksong 根目录')
    ap.add_argument('--out', required=True, help='输出目录')
    a = ap.parse_args()

    game = a.game
    assets = os.path.join(game, 'Hollow Knight Silksong_Data', 'resources.assets')
    acs = os.path.join(game, 'Hollow Knight Silksong_Data', 'Managed', 'Assembly-CSharp.dll')
    if not os.path.exists(assets):
        sys.exit(f'找不到 {assets}')

    key_str = extract_key(acs)
    if not key_str:
        sys.exit('未能从 Assembly-CSharp 提取 AES 密钥')
    key = key_str.encode('utf-8')
    print(f'[OK] AES key 提取成功 (len={len(key)})')

    UnityPy.config.FALLBACK_UNITY_VERSION = '6000.0.0f1'
    env = UnityPy.load(assets)
    os.makedirs(a.out, exist_ok=True)
    zh, en = {}, {}
    for obj in env.objects:
        if obj.type.name != 'TextAsset':
            continue
        d = obj.read()
        name = getattr(d, 'm_Name', '') or ''
        script = d.m_Script
        if name.startswith('ZH_') and not name.startswith('ZH_TW_'):
            zh[name] = decrypt(script, key)
        elif name.startswith('EN_'):
            en[name] = decrypt(script, key)
    print(f'[OK] ZH 文件 {len(zh)} 个, EN 文件 {len(en)} 个')

    for k, v in zh.items():
        open(os.path.join(a.out, f'zh_{k}.xml'), 'wb').write(v)
    for k, v in en.items():
        open(os.path.join(a.out, f'en_{k}.xml'), 'wb').write(v)

    # 中英配对
    table = {}
    for name in zh:
        base = name[3:]
        en_name = 'EN_' + base
        if en_name not in en:
            continue
        e = parse_xml(en[en_name]); z = parse_xml(zh[name])
        for k in set(e) & set(z):
            table.setdefault(k, {})[base] = (e[k], z[k])
    json.dump(table, open(os.path.join(a.out, 'game_terms.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)

    # 官方名称（唯一映射）
    names = {}
    def add(x, y):
        x = clean(x); y = clean(y)
        if x and y:
            names.setdefault(x, set()).add(y)
    zones = parse_xml(zh.get('ZH_Map Zones', b''))
    zzone = parse_xml(en.get('EN_Map Zones', b''))
    for k in zzone:
        if k in zones:
            add(zzone[k], zones[k])
    for base in ['Tools', 'Achievements', 'Quests', 'UI', 'Inspect', 'Shop', 'Fast Travel']:
        e = parse_xml(en.get('EN_' + base, b''))
        z = parse_xml(zh.get('ZH_' + base, b''))
        for k in e:
            if k in z and (k.endswith('_NAME') or k.startswith('NAME_')):
                add(e[k], z[k])
    e = parse_xml(en.get('EN_Titles', b'')); z = parse_xml(zh.get('ZH_Titles', b''))
    for k in e:
        if k in z:
            ev = clean(e[k]); zv = clean(z[k])
            if ev and zv and len(ev) <= 40 and len(zv) <= 24:
                add(ev, zv)
    e = parse_xml(en.get('EN_Journal', b'')); z = parse_xml(zh.get('ZH_Journal', b''))
    for k in e:
        if k in z and not k.startswith('DESC'):
            add(e[k], z[k])
    uniq = {k: list(v)[0] for k, v in names.items() if len(v) == 1}
    json.dump(uniq, open(os.path.join(a.out, 'official_names.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    json.dump({clean(zzone[k]): clean(zones[k]) for k in zzone if k in zones},
              open(os.path.join(a.out, 'official_map_zones.json'), 'w', encoding='utf-8'),
              ensure_ascii=False, indent=1)
    print(f'[OK] 官方名称 {len(uniq)} 条, 区域名 {len(zones)} 条')


if __name__ == '__main__':
    main()
