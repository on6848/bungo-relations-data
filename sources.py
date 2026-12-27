#!/usr/bin/env python3
"""README.md の人数・件数・出典サイトの表を、JSON から数え直して書き換える。データを追加したら実行する。
実行: python3 sources.py          （README.md を更新）
      python3 sources.py list     （全サイトの種類と件数を出力。「その他」に入ったサイトの分類を直すときに使う）
数え方：1件の記録（居住1件、会員1人、師弟1組、作品1編など）が同じサイトを何度挙げても1と数える。"""
import collections, glob, json, os, re, sys
from urllib.parse import unquote, urlsplit

H = os.path.dirname(os.path.abspath(__file__))
J = lambda f: json.load(open(f'{H}/{f}', encoding='utf-8'))
URL = re.compile(r'https?://[^\s"\'、。）」／]+')
KINDS = [   # 上から順に照合する
    ('Wikipedia', r'wikipedia\.org$'),
    ('著作の本文', r'aozora\.gr\.jp$|wikisource\.org$'),
    ('国立国会図書館', r'(^|\.)ndl\.go\.jp$'),
    ('文学館・記念館・顕彰団体', r'mushakoji\.org|saneatsu\.org|kawabata-kinenkai|ango-museum|sohoukai\.com|soho-tokutomi|tokunagasunaonokai|endo-shusaku\.com|maebashibungakukan|inoue\.abs-tomonokai|inouezaidan|mishimayukio\.jp|kanazawa-museum|kochi-bungaku|kanabun|kitabunka|hakushu\.or\.jp|shikian|ome-yoshikawaeiji|mfca\.jp|rifnet|ogai\.hu-berlin|setabun|atarashiki-mura|donaldkeenecenter|chuyakan|magome-bunshimura|ota-bunka|ameblo\.jp/sato-haruo'),
    ('事典', r'kotobank\.jp$'),
    ('大学・研究論文', r'\.ac\.jp$|\.jst\.go\.jp$|^doi\.org|^hdl\.handle|researchmap|ecats-library|naragakuen|jila-zouen|\.edu$|fu-berlin|wiko-berlin'),
    ('自治体・国の機関', r'\.lg\.jp$|\.go\.jp$|(^|\.)(city|pref|town|metro)\.|library\.shinjuku|suginamigaku|i-manabi'),
    ('新聞・出版社', r'kodansha|shinchosha|bunshun|iwanami|futabanet|gendai\.media|dailyshincho|serai\.jp|nippon\.com|kanaloco|kobe-np|hokkaido-np|chunichi|ryukyushimpo|jbpress|komei-shimbun|chuko\.co|bookbang|books-yagi|shonan\.keizai|mitabungaku|shosetsu-maru'),
    ('その他', r''),
]
NAME = {'mushakoji.org': '調布市武者小路実篤記念館', 'saneatsu.org': '同館 収蔵品データベース', 'ango-museum.jp': '坂口安吾デジタルミュージアム', 'sohoukai.com': '蘇峰会', 'kawabata-kinenkai.org': '川端康成記念会', 'endo-shusaku.com': '遠藤周作学会', 'tokunagasunaonokai.org': '徳永直の会',
        'proletarian-culture.org': '日本プロレタリア文化アーカイブ', 'dl.ndl.go.jp': '国立国会図書館デジタルコレクション', 'ndlsearch.ndl.go.jp': '国立国会図書館サーチ', 'ndl.go.jp': '近代日本人の肖像ほか', 'crd.ndl.go.jp': 'レファレンス協同データベース', 'aozora.gr.jp': '青空文庫', 'ja.wikisource.org': 'ウィキソース', 'kotobank.jp': 'コトバンク', 'ja.wikipedia.org': 'ウィキペディア日本語版',
        'hyogo-u.repo.nii.ac.jp': '兵庫教育大学', 'hiroshima.repo.nii.ac.jp': '広島大学', 'waseda.repo.nii.ac.jp': '早稲田大学', 'gifu-u.repo.nii.ac.jp': '岐阜大学', 'opac.ll.chiba-u.jp': '千葉大学', 'cir.nii.ac.jp': 'CiNii Research', 'setsunan.repo.nii.ac.jp': '摂南大学',
        'city.bunkyo.lg.jp': '文京区', 'city.shinjuku.lg.jp': '新宿区', 'library.shinjuku.tokyo.jp': '新宿区立図書館', 'city.nagasaki.lg.jp': '長崎市', 'city.hanamaki.iwate.jp': '花巻市', 'artm.pref.hyogo.jp': '兵庫県立美術館', 'library-archives.pref.fukui.lg.jp': '福井県立図書館・文書館', 'suginamigaku.org': 'すぎなみ学倶楽部（杉並区）',
        'kodansha.co.jp': '講談社', 'shinchosha.co.jp': '新潮社', 'colorful.futabanet.jp': '双葉社 COLORFUL', 'bunshun.jp': '文春オンライン', 'books.bunshun.jp': '本の話（文藝春秋）', 'iwanami.co.jp': '岩波書店',
        'seishikan-dousoukai.com': '福山誠之館同窓会', 'asahi-net.or.jp': '個人サイト（朝日ネット）', 'marxists.org': 'Marxists Internet Archive', 'tokyo-kurenaidan.com': '東京紅團（個人サイト）', 'tabi-mag.jp': 'ニッポン旅マガジン', 'japanpen.or.jp': '日本ペンクラブ', 'westjr.co.jp': 'JR西日本'}

ORIGIN = collections.defaultdict(collections.Counter)   # サイト → 実際の URL の先頭部分（www の有無、http／https）
def site(u):
    u = re.sub(r'^https?://web\.archive\.org/web/\w+/', '', u); u = u if u.startswith('http') else 'http://' + u   # 保存ページは元のサイトで数える
    s = urlsplit(u); d = re.sub(r'^www\.', '', s.netloc.split(':')[0].lower())
    d = 'ameblo.jp/sato-haruo' if d == 'ameblo.jp' and s.path.startswith('/sato-haruo') else d
    ORIGIN[d][f'{s.scheme}://{s.netloc}/'] += 1; return d
def kind(d): return 'その他' if not d else '大学・研究論文' if d == 'opac.ll.chiba-u.jp' else next(k for k, r in KINDS if re.search(r, d))
def sites(r):   # note と座標の出どころは、記録の出典ではないため数えない
    return {site(unquote(u)) for k, v in r.items() if k not in ('note', 'notes', 'town_source', 'members') for u in URL.findall(json.dumps(v, ensure_ascii=False))}

def records():
    """(ファイルの種類, 記録, 出典のサイト) を1件ずつ返す。会員に URL がなければ、属する団体の URL を使う。"""
    for p in J('bungo-residences-v2.json')['people']:
        for s in p['stays']: yield '居住', s, sites(s)
    for q, key in zip('ABCDEH', ('groups', 'edges', 'events', 'orgs', 'labels', 'orgs')):
        for g in J(f'relations/{q}.json')[key]:
            for m in g.get('members', [g]): yield q, m, sites(m) or sites(g)
    for w in works(): yield 'F', w, sites(w)
def works(): return [w for f in sorted(glob.glob(f'{H}/relations/F-*.json')) for w in json.load(open(f, encoding='utf-8'))['works']]

def blocks():
    P = J('bungo-residences-v2.json')['people']; R = list(records()); n = collections.Counter(q for q, _, _ in R); G = {q: len(J(f'relations/{q}.json')[k]) for q, k in (('A', 'groups'), ('D', 'orgs'), ('H', 'orgs'))}
    S = [s for p in P for s in p['stays'] if s['start'] is not None]; c = lambda x: f'{x:,}'
    span = f'{int(min(s["start"] for s in S))}〜{int(max(s["end"] or s["start"] for s in S))}年'
    order = [p['name'] for p in sorted(P, key=lambda p: min(s['start'] for s in p['stays'] if s['start'] is not None))]
    noF = [m for m in order if m not in {w['author'] for w in works()}]
    people = f'生年の順に、{len(order)}人である。\n\n{"、".join(order)}' + (f'\n\n作品（`F-*.json`）を収録していない人物：{"、".join(noF)}' if noF else '')
    files = '\n'.join(['| ファイル | 内容 | 件数 |', '|---|---|---:|',
        f'| `bungo-residences-v2.json` | 居住地・滞在（{span}）。人物ごとの元ファイルは `v2/` | {c(n["居住"])}件 |',
        *(f'| `v2-additions/residence-fill-{d}.json` | 住所が分からなかった期間を調べて埋めた記録（1 行目のファイルに統合済み） | {len(J(f"v2-additions/residence-fill-{d}.json")["stays"])}件 |' for d in ('2026-12-22', '2026-12-25')),
        f'| `relations/A.json` | 結社・同人誌・会への所属 | {G["A"]}の集まり・{c(n["A"])}件 |', f'| `relations/B.json` | 師弟関係 | {c(n["B"])}件 |',
        f'| `relations/C.json` | 記録に残る交流（対面・書簡・誌上） | {c(n["C"])}件 |', f'| `relations/D.json` | 学校・勤務先への在籍 | {G["D"]}の組織・{c(n["D"])}件 |',
        f'| `relations/E.json` | 文学思潮・派（転向は期間を分ける） | {c(n["E"])}件 |', f'| `relations/H.json` | 文学者の団体・顕彰の組織・文学賞の選考委員会 | {G["H"]}の団体・{c(n["H"])}件 |',
        f'| `relations/F-*.json` | 作品の初出の雑誌・新聞と、事典が書く作品の思潮 | {c(n["F"])}作品 |'])
    per = collections.Counter(d for _, _, s in R for d in s); by = collections.Counter(k for _, _, s in R for k in {kind(d) for d in s}); rows = []
    for k in sorted(by, key=lambda k: (k == 'その他', -by[k])):
        D = [(d, x) for d, x in per.most_common() if kind(d) == k]
        rows.append(f'| {k} | ' + '、'.join(f'[{NAME.get(d, d)}]({ORIGIN[d].most_common(1)[0][0]})（{c(x)}）' for d, x in D[:5]) + f' | {len(D)} | {c(by[k])} |')
    wiki = collections.Counter('居住地' if q in ('居住', '補足') else '作品' if q == 'F' else '関係' for q, _, s in R if s and all(kind(d) == 'Wikipedia' for d in s)); none = sum(not s for _, _, s in R)
    src = '\n'.join(['| 出典の種類 | 主なサイト（記録の件数、上位5） | サイト数 | 記録の件数 |', '|---|---|---:|---:|', *rows, '',
        f'全{c(len(R))}件の記録のうち、URL がウィキペディアのみの記録は{sum(wiki.values())}件（{"、".join(f"{k}{x}件" for k, x in wiki.most_common())}）である。URL がなく書誌名のみを書いた記録は{none}件である。'])
    return {'人物': people, 'ファイル': files, '出典サイト': src}, per

def test():
    assert site('https://web.archive.org/web/2020/https://www.city.bunkyo.lg.jp/a') == 'city.bunkyo.lg.jp' and site('https://ameblo.jp/sato-haruo/e.html') == 'ameblo.jp/sato-haruo'
    assert [kind(d) for d in ('dl.ndl.go.jp', 'ja.wikipedia.org', 'a.repo.nii.ac.jp', 'city.bunkyo.lg.jp', 'geijutuin.go.jp', 'example.com')] == ['国立国会図書館', 'Wikipedia', '大学・研究論文', '自治体・国の機関', '自治体・国の機関', 'その他']
    assert sites({'url': 'https://kotobank.jp/a／https://kotobank.jp/b', 'note': 'https://x.jp/'}) == {'kotobank.jp'}

if __name__ == '__main__':
    test(); B, per = blocks()
    if 'list' in sys.argv: print(*(f'{kind(d)}\t{x}\t{d}' for d, x in sorted(per.items(), key=lambda t: (kind(t[0]), -t[1]))), sep='\n'); sys.exit()
    t = open(f'{H}/README.md', encoding='utf-8').read()
    for k, b in B.items():
        t, m = re.subn(rf'(<!-- {k}：sources\.py が書く -->\n).*?(\n<!-- /{k} -->)', lambda x: x[1] + b + x[2], t, flags=re.S); assert m == 1, f'README.md に目印「{k}」がない'
    open(f'{H}/README.md', 'w', encoding='utf-8').write(t)
