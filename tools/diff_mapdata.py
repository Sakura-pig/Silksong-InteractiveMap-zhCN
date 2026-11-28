#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对比两版 mapdata（新地图上线时用于找出增量）。

用法:
  python diff_mapdata.py --old <旧 mapdata.en.json> --new <新 mapdata.en.json> --out <报告.json>

输出:
  控制台摘要 + JSON 报告（新增/删除/变更的地点与描述）
"""
import argparse, json, sys


def collect_locations(m):
    out = {}
    for loc in m.get('locations', []):
        key = str(loc.get('id', ''))
        out[key] = {
            'title': loc.get('title', ''),
            'description': loc.get('description', ''),
            'region_id': loc.get('region_id'),
            'category_id': loc.get('category_id'),
        }
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--old', required=True)
    ap.add_argument('--new', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    old = collect_locations(json.load(open(a.old, encoding='utf-8')))
    new = collect_locations(json.load(open(a.new, encoding='utf-8')))
    added = [k for k in new if k not in old]
    removed = [k for k in old if k not in new]
    changed = []
    for k in new:
        if k in old:
            o, n = old[k], new[k]
            for f in ('title', 'description', 'region_id', 'category_id'):
                if o.get(f) != n.get(f):
                    changed.append({'id': k, 'field': f, 'old': str(o.get(f))[:200], 'new': str(n.get(f))[:200]})
    report = {
        'old_count': len(old), 'new_count': len(new),
        'added': [{'id': k, 'title': new[k]['title']} for k in added],
        'removed': [{'id': k, 'title': old[k]['title']} for k in removed],
        'changed': changed,
    }
    json.dump(report, open(a.out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'[OK] old={len(old)} new={len(new)} added={len(added)} removed={len(removed)} changed={len(changed)}')
    for x in report['added'][:50]:
        print(f"  + [{x['id']}] {x['title']}")
    for x in report['removed'][:20]:
        print(f"  - [{x['id']}] {x['title']}")


if __name__ == '__main__':
    main()
