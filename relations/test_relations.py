#!/usr/bin/env python3
"""relations.py の日付の検査の確認。実行: python3 test_relations.py（失敗すれば AssertionError）"""
import relations as R

bad = {'from': '1907頃', 'to': '1908', 'url': 'https://example.org'}
n = len(R.errors)
R.check('C', '試験', bad, [])   # 形式の誤った日付で例外を出さず、不合格として記録する
assert any('from の形式「1907頃」' in e for e in R.errors[n:]), R.errors[n:]
assert not R.usable(bad)        # 形式の誤った記録は図のデータに入れない
assert not R.usable({'from': '1907頃', 'url': 'https://example.org'})
assert R.usable({'from': '1907-05', 'to': '1908', 'url': 'https://example.org'})
print('ok')
