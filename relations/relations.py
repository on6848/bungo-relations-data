#!/usr/bin/env python3
"""data/relations/{A,B,C,D}.json（文豪どうしの関係の調査結果）を検査し、図のデータ data-relations.js に変換する。
形式は鉄道の図（~/railway-storyline/data-relations.js）と同じ：RELATIONS[種類].sessions[] = {name, members:[{id, from, to}]}。
実行: python3 relations.py   （検査の不合格があれば終了コード 1）"""
import json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
PEOPLE = open(f'{HERE}/people.txt').read().split()
V2 = json.load(open(f'{HERE}/../bungo-residences-v2.json'))
LIFE = {p['name']: (min(s['start'] for s in p['stays'] if s['start']), max(s['end'] for s in p['stays'] if s['end'])) for p in V2['people']}
DATE = re.compile(r'^\d{4}(-\d{2}(-\d{2})?)?$')
errors, stats = [], {}

def yr(d, end=False):
    """日付の文字列 → 年（小数）。年のみの終わりは年末、月のみの終わりは月末に置く。"""
    p = [int(x) for x in str(d).split('-')]
    if len(p) == 1: return p[0] + (1 if end else 0)
    if len(p) == 2: return p[0] + (p[1] - (0 if end else 1)) / 12
    return p[0] + (p[1] - 1) / 12 + (p[2] - 1) / 365

def dated(r):   # from・to が無いか、形式が正しい。形式の誤った日付は yr() に渡さない
    return all(r.get(f) is None or DATE.match(str(r[f])) for f in ('from', 'to'))

def check(k, where, r, names):
    for n in names:
        if n not in PEOPLE: errors.append(f'{k} {where}：一覧にない名前「{n}」（in_list: false が必要）')
    for f in ('from', 'to'):
        if r.get(f) is not None and not DATE.match(str(r[f])): errors.append(f'{k} {where}：{f} の形式「{r[f]}」')
    if dated(r) and r.get('from') and r.get('to') and yr(r['to'], True) < yr(r['from']): errors.append(f'{k} {where}：to が from より前')
    if not r.get('unverified') and not (r.get('url') or r.get('source_title')): errors.append(f'{k} {where}：出典なし')

def usable(r):   # 図に使う条件：開始の日付があり、日付の形式が正しく、出典で確かめてある。時期がおおよそのもの（date_approx）は使わない
    return bool(r.get('from')) and dated(r) and not r.get('unverified') and not r.get('date_approx') and bool(r.get('url') or r.get('source_title'))

def load(k):
    f = f'{HERE}/{k}.json'
    return json.load(open(f)) if os.path.exists(f) else None

def mem(name, r, lo=None, hi=None):
    """所属の期間。終わりの記載がなければ、集まりの終わり（hi）、それもなければ本人の記録の終わりまで。"""
    to = r.get('to') or (hi if hi and yr(hi, True) >= yr(r['from']) else None)   # 会の終わりが本人の始まりより前なら使わない
    return {'id': name, 'from': r['from'] if not lo or yr(r['from']) >= yr(lo) else lo, 'to': to, 'to_assumed': not r.get('to')}

REL = {}

# 居住地：居住の記録 v2 から、4 つの粒度（国 ＞ 都道府県・州 ＞ 区・市町村 ＞ 町・地区）でセッションを作る。
# 区・市町村：東京は 1920 年の区・町（areas の unit_1920）、東京の外は土地の名前。町・地区：東京は地区（area）、東京の外は土地の名前
AREAS = V2['areas']
GRAIN = {'R1': ('居住地（国）', lambda s: s.get('country')),
         'R2': ('居住地（都道府県・州）', lambda s: s.get('pref')),
         'R3': ('居住地（区・市町村）', lambda s: (AREAS.get(s['area'], {}).get('unit_1920') or s['area']) if s.get('area') != '東京外' else s.get('place_name')),
         'R4': ('居住地（町・地区）', lambda s: s['area'] if s.get('area') != '東京外' else s.get('place_name'))}
for k, (name, f) in GRAIN.items():
    ses = {}
    for p in V2['people']:
        for s in p['stays']:
            if not s.get('start') or not s.get('end') or not s.get('area'): continue
            place = f(s)
            if place and '不明' not in place and place != '航海': ses.setdefault(place, []).append({'id': p['name'], 'from': round(s['start'], 3), 'to': round(s['end'], 3)})
    REL[k] = {'name': f'{k}. {name}', 'desc': f'同じ{name[4:-1]}に住んだ・滞在した期間（居住の記録）', 'sessions': [{'name': n, 'members': v} for n, v in ses.items()]}

# A. 結社・同人誌・会：1 つの結社・同人誌・会が 1 つの集まり。同時に複数に属する人物がいる
d = load('A'); used = total = 0; out = []
for g in (d or {}).get('groups', []):
    ms = []
    for m in g.get('members', []):
        if not m.get('in_list', True): continue
        total += 1; check('A', f"{g['group']}・{m['name']}", m, [m['name']])
        if usable(m): used += 1; ms.append(mem(m['name'], m, g.get('from'), g.get('to')))
    if ms: out.append({'name': g['group'], 'kind': g.get('kind'), 'members': ms})
REL['A'] = {'name': 'A. 結社・同人誌・会', 'desc': '同じ結社・同人誌・定例の会に属した期間', 'sessions': out}; stats['A'] = (used, total)

# B. 師弟関係：同じ師の門下（師と、その弟子）が 1 つの集まり。師が people.txt の外なら弟子のみ
d = load('B'); used = total = 0; by = {}; tree = {}
for e in (d or {}).get('edges', []):
    total += 1
    check('B', f"{e['master']}→{e['disciple']}", e, [n for n, f in ((e['master'], e.get('master_in_list', True)), (e['disciple'], e.get('disciple_in_list', True))) if f])
    if not usable(e) or not e.get('disciple_in_list', True): continue
    used += 1; hi = e.get('to')
    by.setdefault(e['master'], {'in': e.get('master_in_list', True), 'ms': []})['ms'].append(mem(e['disciple'], e))
    if e.get('master_in_list', True): tree[e['disciple']] = e['master']
out = []
for master, g in by.items():
    ms = g['ms']
    if g['in']:
        ends = [m['to'] for m in ms]
        ms = [{'id': master, 'from': min((m['from'] for m in ms), key=yr), 'to': None if None in ends else max(ends, key=lambda t: yr(t, True))}] + ms
    out.append({'name': f'{master}の門下', 'members': ms})
REL['B'] = {'name': 'B. 師弟関係', 'desc': '同じ師に入門・師事した人物と、その師', 'sessions': out, 'tree': tree}; stats['B'] = (used, total)

# C. 記録に残る交流：1 つの出来事が 1 つの集まり（期間は出来事の日付。年のみならその 1 年）
d = load('C'); used = total = 0; out = []
for e in (d or {}).get('events', []):
    total += 1; check('C', f"{'・'.join(e['people'])} {e.get('from')}", e, e['people'])
    if len(e['people']) < 2: errors.append(f"C {e['people']}：people.txt の人物が 2 人以上必要")
    if not usable(e): continue
    used += 1
    out.append({'name': f"{e.get('kind', '')}：{e.get('place') or e.get('detail', '')[:20]}", 'kind': e.get('kind'), 'in_person': e.get('in_person', True),
                'members': [{'id': n, 'from': e['from'], 'to': e.get('to') or e['from']} for n in e['people']]})
REL['C'] = {'name': 'C. 記録に残る交流', 'desc': '日付が記録に残る対面の出来事（同居・訪問・旅行・会合）と書簡', 'sessions': out}; stats['C'] = (used, total)

# D. 学校・勤務先：1 つの組織が 1 つの集まり（在籍の時期が重ならない人物どうしは、同じ時刻には集まらない）
d = load('D'); used = total = 0; out = []
for o in (d or {}).get('orgs', []):
    ms = []
    for m in o.get('members', []):
        if not m.get('in_list', True): continue
        total += 1; check('D', f"{o['org']}・{m['name']}", m, [m['name']])
        if usable(m): used += 1; ms.append({**mem(m['name'], m), 'role': m.get('role')})
    if ms: out.append({'name': o['org'], 'kind': o.get('org_kind'), 'members': ms})
REL['D'] = {'name': 'D. 学校・勤務先', 'desc': '同じ学校・新聞社・出版社・官庁に在籍した期間', 'sessions': out}; stats['D'] = (used, total)

# H. 文学者の団体・顕彰の組織・選考委員会：1 つの団体が 1 つの集まり（形式は D と同じ）
d = load('H'); used = total = 0; out = []
for o in (d or {}).get('orgs', []):
    ms = []
    for m in o.get('members', []):
        if not m.get('in_list', True): continue
        total += 1; check('H', f"{o['org']}・{m['name']}", m, [m['name']])
        if usable(m): used += 1; ms.append({**mem(m['name'], m, o.get('from'), o.get('to')), 'role': m.get('role')})
    if ms: out.append({'name': o['org'], 'kind': o.get('org_kind'), 'members': ms})
REL['H'] = {'name': 'H. 文学者の団体・顕彰', 'desc': '日本ペンクラブ・文芸家協会・芸術院・文学賞の選考委員会などに属した期間', 'sessions': out}; stats['H'] = (used, total)

# E. 文学思潮：事典が人物を分類する思潮・派が 1 つの集まり。転向した人物は、期間ごとに別の集まりへ移る
d = load('E'); used = total = 0; by = {}
for l in (d or {}).get('labels', []):
    total += 1; check('E', f"{l['name']}・{l['school']}", l, [l['name']])
    if usable(l): used += 1; by.setdefault(l['school'], []).append(mem(l['name'], l))
REL['E'] = {'name': 'E. 文学思潮（人物）', 'desc': '事典が人物を分類する思潮・派と、その期間', 'sessions': [{'name': k, 'members': v} for k, v in by.items()]}; stats['E'] = (used, total)

# F. 同じ雑誌・新聞への発表、G. 作品ごとの思潮：作品の一覧（F-1.json・F-2.json）から作る。
# 1 つの作品の発表（連載なら開始〜終了、それ以外は発表の年）が 1 件の所属
works = [w for k in sorted(os.path.basename(f)[:-5] for f in __import__('glob').glob(f'{HERE}/F-*.json')) for w in (load(k) or {}).get('works', []) if w['author'] in PEOPLE]   # 調査が先に済んだ、まだ一覧にない人の作品は読まない
used = usedg = 0; venue, school = {}, {}
for w in works:
    check('F', f"{w['author']}『{w['title']}』", w, [w['author']])
    if not usable(w): continue
    m = {'id': w['author'], 'from': w['from'], 'to': w.get('to') or w['from'], 'work': w['title']}
    if w.get('venue') and w.get('venue_kind') != '単行本': used += 1; venue.setdefault(w.get('venue_key') or re.sub('[『』]', '', w['venue']), []).append(m)
    if w.get('school'): usedg += 1; school.setdefault(w['school'], []).append(m)
REL['F'] = {'name': 'F. 同じ雑誌・新聞', 'desc': '同じ雑誌・新聞に作品を発表した時期（初出）', 'sessions': [{'name': k, 'members': v} for k, v in venue.items()]}; stats['F'] = (used, len(works))
REL['G'] = {'name': 'G. 文学思潮（作品）', 'desc': '事典が作品ごとに書く思潮。同じ人物でも作品によって違う', 'sessions': [{'name': k, 'members': v} for k, v in school.items()]}; stats['G'] = (usedg, len(works))

# 定義どうしを比べる量（1 年刻み。分母は people.txt の人物の、居住の記録がある人年）
def span(m):
    a = yr(m['from']) if isinstance(m['from'], str) else m['from']
    b = (yr(m['to'], True) if isinstance(m['to'], str) else m['to']) if m['to'] is not None else LIFE[m['id']][1]
    return a, min(b, LIFE[m['id']][1]) if b > a else b
def metrics(sessions):
    alive = cov = multi = 0; biggest = 0
    for y in range(1850, max(int(b) for a, b in LIFE.values()) + 1):
        t = y + 0.5; n = {}
        for s in sessions:
            here = {m['id'] for m in s['members'] if span(m)[0] < y + 1 and max(span(m)[1], span(m)[0] + 1e-9) > y}   # その年に 1 日でも属する
            if len(here) >= 2:
                biggest = max(biggest, len(here))
                for x in here: n[x] = n.get(x, 0) + 1
        for p in PEOPLE:
            if LIFE[p][0] <= t < LIFE[p][1]: alive += 1; cov += p in n; multi += n.get(p, 0) >= 2
    return {'誰かと同じ集まりにいる人年の割合': round(cov / alive, 2), '同時に2つ以上の集まりにいる人年の割合': round(multi / alive, 2), '同時にいる人数の最大': biggest}

if __name__ == '__main__':
    with open(f'{HERE}/data-relations.js', 'w') as f:
        f.write('// relations.py が data/relations/ の調査結果から生成したファイル。手で書き換えない。\n')
        f.write('const RELATIONS = ' + json.dumps(REL, ensure_ascii=False) + ';\n')
    rows = {k: {'集まりの数': len(v['sessions']), '2人以上の集まり': sum(len({m['id'] for m in s['members']}) >= 2 for s in v['sessions']),
                '図に使う件数／調査の件数': '%d／%d' % stats[k] if k in stats else '-', **metrics(v['sessions'])} for k, v in REL.items()}
    json.dump(rows, open(f'{HERE}/metrics.json', 'w'), ensure_ascii=False, indent=1)
    for k, r in rows.items(): print(k, json.dumps(r, ensure_ascii=False))
    for e in errors: print('不合格:', e)
    sys.exit(1 if errors else 0)
