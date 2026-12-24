#!/usr/bin/env python3
"""merge_add.py の確認：重複と判定して追加しなかった C の交流を表示する。実行: python3 test_merge_add.py"""
import json, os, shutil, subprocess, sys, tempfile

d = tempfile.mkdtemp(); os.makedirs(f'{d}/audit')
shutil.copy(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'merge_add.py'), d)
json.dump({'events': []}, open(f'{d}/C.json', 'w'))
ev = lambda detail: {'people': ['甲', '乙'], 'from': '1925', 'kind': '訪問', 'place': '田端', 'detail': detail}
json.dump({'C': {'events': [ev('初対面'), ev('早朝の訪問')]}}, open(f'{d}/audit/add-試験.json', 'w'), ensure_ascii=False)
out = subprocess.run([sys.executable, f'{d}/merge_add.py', '試験'], capture_output=True, text=True, check=True).stdout
assert len(json.load(open(f'{d}/C.json'))['events']) == 1   # 残す規則（先の 1 件）は変えない
assert '重複として追加しなかった' in out and '早朝の訪問' in out, out
shutil.rmtree(d); print('ok')
