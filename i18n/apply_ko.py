#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""i18n/parts-ko.json 의 한글 부품명을 각 *_parts.js 의 parts[].d 바로 뒤 dk 필드로 넣는다.
- 기존 영문 d 는 손대지 않는다(원문 보존).
- JSON 직렬화는 원본과 같은 compact(구분자 , :) + ensure_ascii=False — 나머지 바이트는 그대로 유지.
- 파일마다 window.XXX_PARTS=... 이 여러 개(CRF300L 2024/2025/2026)일 수 있어 모두 처리.
사용: python3 i18n/apply_ko.py [--check]
"""
import json, re, sys, glob
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
KO = json.loads((HERE / 'parts-ko.json').read_text(encoding='utf-8'))
dec = json.JSONDecoder()

def process_text(s, mapping, apply=True):
    out = []; pos = 0
    stats = {'models':0, 'parts':0, 'with_dk':0, 'missing':[]}
    for m in re.finditer(r'window\.(\w+)\s*=\s*', s):
        if m.start() < pos:
            continue
        obj, end = dec.raw_decode(s, m.end())
        out.append(s[pos:m.end()])
        stats['models'] += 1
        for b in obj.get('blocks', []):
            for p in b.get('parts', []):
                d = p.get('d', '')
                stats['parts'] += 1
                if d in mapping:
                    stats['with_dk'] += 1
                    if apply:
                        # d 바로 뒤에 dk 삽입 (기존 dk 있으면 교체)
                        items = []
                        for k, v in p.items():
                            if k == 'dk':
                                continue
                            items.append((k, v))
                            if k == 'd':
                                items.append(('dk', mapping[d]))
                        p.clear(); p.update(dict(items))
                else:
                    stats['missing'].append(d)
        out.append(json.dumps(obj, ensure_ascii=False, separators=(',', ':')))
        pos = end
    out.append(s[pos:])
    return ''.join(out), stats

def main():
    check = '--check' in sys.argv
    total = {'models':0,'parts':0,'with_dk':0,'missing':[]}
    files = sorted(glob.glob(str(ROOT / '*_parts.js'))) + [str(ROOT / 'parts.js')]
    for f in files:
        p = Path(f)
        s = p.read_text(encoding='utf-8')
        new, st = process_text(s, KO, apply=not check)
        for k in ('models','parts','with_dk'): total[k] += st[k]
        total['missing'] += st['missing']
        if not check and new != s:
            p.write_text(new, encoding='utf-8')
    print(json.dumps({k: (v if k!='missing' else len(v)) for k,v in total.items()}, ensure_ascii=False))
    if total['missing']:
        print("MISSING EXAMPLES:", total['missing'][:20])

if __name__ == '__main__':
    main()
