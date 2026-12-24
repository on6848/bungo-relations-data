#!/usr/bin/env python3
"""audit/add-<人物名>.json（人物を並行して追加したときの仮置きのファイル）を、A.json〜E.json・H.json に統合する。
同じ名前の結社・学校・団体は members に追記し、新しいものは項目ごと足す。同じ人物の同じ所属・同じ関係は重ねない。重ねずに追加しなかった項目は、「重複として追加しなかった」と表示する。
実行: python3 merge_add.py <人物名> [...]   （統合したファイルは audit/merged/ に移す）"""
import json, os, sys, shutil
H = os.path.dirname(os.path.abspath(__file__))
LIST = {'A': ('groups', 'group'), 'D': ('orgs', 'org'), 'H': ('orgs', 'org'), 'B': ('edges', None), 'C': ('events', None), 'E': ('labels', None)}
key = {'B': lambda e: (e['master'], e['disciple']), 'C': lambda e: (tuple(sorted(e['people'])), e.get('from'), e.get('kind')), 'E': lambda e: (e['name'], e['school'], e.get('from'))}
for name in sys.argv[1:]:
    src = f'{H}/audit/add-{name}.json'; add = json.load(open(src)); n = {}
    for k, (field, gname) in LIST.items():
        if k not in add: continue
        f = f'{H}/{k}.json'; cur = json.load(open(f)) if os.path.exists(f) else {field: []}
        for item in add[k].get(field, []):
            item.setdefault('audit', f'人物追加：{name}')
            if gname:
                g = next((x for x in cur[field] if x[gname] == item[gname]), None)
                if g is None: cur[field].append(item); n[k] = n.get(k, 0) + len(item.get('members', [])); continue
                have = {(m['name'], m.get('from')) for m in g['members']}
                for m in item.get('members', []):
                    if (m['name'], m.get('from')) not in have: g['members'].append({**m, 'audit': m.get('audit', f'人物追加：{name}')}); n[k] = n.get(k, 0) + 1
                    else: print(f"{name} {k} 重複として追加しなかった：{item[gname]}・{json.dumps(m, ensure_ascii=False)}")
            elif key[k](item) not in {key[k](x) for x in cur[field]}:
                cur[field].append(item); n[k] = n.get(k, 0) + 1
            else: print(f'{name} {k} 重複として追加しなかった：{json.dumps(item, ensure_ascii=False)}')
        if 'coverage' in add[k]: cur.setdefault('coverage', {}).update(add[k]['coverage'])
        json.dump(cur, open(f, 'w'), ensure_ascii=False, indent=1)
    os.makedirs(f'{H}/audit/merged', exist_ok=True); shutil.move(src, f'{H}/audit/merged/add-{name}.json')
    print(name, '統合した件数', n)
