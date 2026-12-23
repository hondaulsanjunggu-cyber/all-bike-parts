#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""파츠리스트 부품명 번역기 — i18n/glossary.json 규칙으로 영문 부품명(d)을 한글(dk)로.
- 1차:용어집 규칙(의미 단위 토큰·구문 매칭) → 구조적 한국어 어순: [수식어] [부품명] [어셈블리 등 접미] [규격]
- 미번역 토큰이 남으면 --stats 로 목록을 뽑아 용어집을 보강한다.
사용:  python3 i18n/translate_parts.py [--stats]
출력:  i18n/parts-ko.json  {"ENGLISH NAME": "한글 이름", ...}
"""
import json, re, os, sys, glob, collections
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
GL = json.loads((HERE / "glossary.json").read_text(encoding="utf-8"))

DIRS = dict(GL["directions"])
SUFS = dict(GL["suffixes"])
TERMS = dict(GL["terms"])
PHRASES = dict(GL["phrases"])
COLORS = dict(GL["colors"])
KEEP = set(GL["keep"])
PAREN_KEEP = set(GL["paren_keep"])

ALL_EXACT = {}
ALL_EXACT.update(COLORS)
ALL_EXACT.update(TERMS)
ALL_EXACT.update(PHRASES)
ALL_EXACT.update(DIRS)

SUFFIX_TOKENS = {"ASSY.", "ASSY", "COMP.", "COMP", "SET", "UNIT", "KIT", "SUB"}
SPEC_UNITS = {"MM","M","CM","V","W","A","T","L","G","KG","KPH","MPH","P","UU","CC","ML","HZ","RPM","PCS","STD","NO.","STD.","O.S.","X","D","B","U","S","O"}
ORDINAL = {"FIRST","SECOND","THIRD","FOURTH","FIFTH","SIXTH"}
ORD_KO = {"FIRST":"1","SECOND":"2","THIRD":"3","FOURTH":"4","FIFTH":"5","SIXTH":"6"}

UNKNOWN = collections.Counter()
UNKNOWN_NAMES = collections.defaultdict(set)

ART_RE = re.compile(r'[•∙]+')

def clean_en(s):
    s = ART_RE.sub(' ', s)
    s = re.sub(r'\.{3,}\s*\d*\s*$', '', s)     # 점선 리더 + 뒤 숫자(스캔 잔재)
    s = re.sub(r'\s+', ' ', s).strip()
    return s

def split_top(s):
    out=[]; cur=''; depth=0
    for ch in s:
        if ch=='(': depth+=1
        elif ch==')': depth=max(0,depth-1)
        if ch==',' and depth==0:
            out.append(cur.strip()); cur=''
        else:
            cur+=ch
    out.append(cur.strip())
    return [p for p in out if p!='']

def extract_parens(seg):
    parens=[]; out=[]; depth=0; cur=''
    for ch in seg:
        if ch=='(':
            if depth==0: cur=''
            else: cur+='('
            depth+=1
        elif ch==')':
            depth-=1
            if depth==0:
                parens.append(cur); cur=''
            elif depth>0: cur+=')'
        else:
            if depth>0: cur+=ch
            else: out.append(ch)
    return ''.join(out).strip(), parens

def is_code(tok):
    if not tok: return True
    if re.search(r'\d', tok): return True
    if tok in ('&','+','-','/','+/-','~','.'): return True
    if tok in KEEP: return True
    if re.fullmatch(r'[A-Z]\.?', tok): return True
    if re.fullmatch(r'[A-Z]\.?[A-Z]\.?', tok) and tok.rstrip('.') in KEEP: return True
    return False

def one_token(tok, gear_ctx=False):
    """토큰 하나 번역. 실패하면 None."""
    if tok not in PHRASES and tok.upper() != tok and tok.upper() in PHRASES: return PHRASES[tok.upper()]
    if tok not in TERMS and tok.upper() != tok and tok.upper() in TERMS: return TERMS[tok.upper()]
    if tok not in COLORS and tok.upper() != tok and tok.upper() in COLORS: return COLORS[tok.upper()]
    if tok in PHRASES: return PHRASES[tok]
    if tok in COLORS:
        return COLORS[tok]
    if tok in TERMS: return TERMS[tok]
    if tok in DIRS: return DIRS[tok]
    if tok in KEEP: return tok
    base = tok.rstrip('.')
    if base != tok:
        if (tok in DIRS): return DIRS[tok]
        if base in SUFS: return SUFS[base + '.' if (base + '.') in SUFS else base]
        if base in TERMS: return TERMS[base]
        if base in PHRASES: return PHRASES[base]
        if base in COLORS: return COLORS[base]
        if base in DIRS: return DIRS[base]
        if base in KEEP: return tok
    if tok in SUFS: return SUFS[tok]
    if '/' in tok:
        parts = tok.split('/')
        res = [one_token(p, gear_ctx) for p in parts]
        if all(r is not None for r in res): return '/'.join(res)
        return None
    if '-' in tok and tok not in PHRASES:
        parts = tok.split('-')
        res=[]; ok=True
        for p in parts:
            r = one_token(p, gear_ctx)
            if r is None:
                if is_code(p): r = p
                else: ok=False; break
            res.append(r)
        if ok: return '-'.join(res)
        return None
    if tok in ORDINAL:
        return None   # 맥락에 따라 translate_tokens 에서 처리
    if is_code(tok): return tok
    return None

def translate_tokens(toks, gear_ctx=False, strict=False):
    """토큰 목록 → (번역 문자열, 미번역 토큰 목록)"""
    out=[]; i=0; unk=[]
    toks = list(toks)
    while i < len(toks):
        t = toks[i]
        if t in ORDINAL:
            n = ORD_KO[t]
            out.append(n + ('단' if gear_ctx else '번'))
            i += 1; continue
        if t == '&':
            out.append('&'); i += 1; continue
        # 구문 매칭 (최대 6토큰)
        matched = False
        for n in range(min(6, len(toks)-i), 0, -1):
            key = ' '.join(toks[i:i+n])
            ku = key.upper()
            if key in PHRASES:
                out.append(PHRASES[key]); i += n; matched = True; break
            if ku in PHRASES:
                out.append(PHRASES[ku]); i += n; matched = True; break
            if n > 1 and ku in COLORS:
                out.append(COLORS[ku]); i += n; matched = True; break
        if matched: continue
        r = one_token(t, gear_ctx)
        if r is None:
            unk.append(t)
            out.append(t)
        else:
            out.append(r)
        i += 1
    # '특수' 수식어가 뒤에 온 경우(예: RADIAL BALL SPECIAL) 앞으로 이동
    if len(out) > 1 and out[-1] == '특수':
        out = ['특수'] + out[:-1]
    # 띄어쓰기 정리: '/' 앞뒤 공백 없음, '&' 앞뒤 공백 유지
    s = ' '.join(out)
    s = re.sub(r'\s*/\s*', '/', s)
    s = re.sub(r'\s+', ' ', s).strip()
    return s, unk

def tr_paren(inner):
    x = inner.strip()
    if not x: return '()'
    if re.search(r'[가-힣]', x): return '(' + x + ')'
    if x in PAREN_KEEP: return '(' + x + ')'
    if re.fullmatch(r'\d{4,}[A-Z0-9]*\s+[A-Z]', x): return '(' + x + ')'   # 베어링 코드 끝 L(예: 6201U L)은 좌측이 아니라 제품 접미
    if not re.search(r'[A-Za-z]', x): return '(' + x + ')'
    toks = x.split()
    res, unk = translate_tokens(toks, strict=True)
    if unk: return '(' + x + ')'
    return '(' + res + ')'

def parse_head(core):
    toks = core.split()
    designators=[]; suffixes=[]
    while toks:
        t = toks[-1]
        if t in SUFFIX_TOKENS:
            suffixes.insert(0, t); toks.pop(); continue
        if re.fullmatch(r'[A-H][0-9]?', t):
            # 머리 명사가 한 글자인 경우는 없음
            designators.insert(0, t); toks.pop(); continue
        break
    return toks, suffixes, designators

def is_spec_segment(core):
    toks = core.split()
    if not toks: return True
    for t in toks:
        if re.search(r'\d', t): continue
        if t in ('+','-','&','/','+/-'): continue
        if t in SPEC_UNITS: continue
        return False
    return True

def translate_name(raw):
    if ' · ' in raw:
        left, right = raw.split(' · ', 1)
        return translate_name(left) + ' · ' + translate_name(right)
    s = clean_en(raw)
    segs = split_top(s)
    head_seg = segs[0]
    head_core, head_parens = extract_parens(head_seg)
    # 머리 명사에 '(' 괄호만 있고 토큰이 없으면(예: '(L. FR./R. RR.)') 특수 처리
    head_toks, suffixes, designators = parse_head(head_core)
    head_has_gear = any(t.rstrip('.') in ('GEAR',) for t in head_toks)
    head_ko, unk = translate_tokens(head_toks, gear_ctx=head_has_gear)
    for u in unk:
        UNKNOWN[u] += 1; UNKNOWN_NAMES[u].add(raw)
    parts = []
    parts.append(head_ko)
    for sf in suffixes:
        parts.append(SUFS.get(sf, sf))
    if designators:
        parts.append(' '.join(designators))
    head_str = ' '.join([p for p in parts if p])

    quals=[]; specs=[]; all_parens=list(head_parens)
    for seg in segs[1:]:
        core, ps = extract_parens(seg)
        all_parens.extend(ps)
        if not core:
            continue
        if is_spec_segment(core):
            specs.append(core)
        else:
            toks = core.split()
            # 수식어 끝에 붙은 규격 토큰(예: RADIAL BALL 6203UU)은 규격으로 떼어 부품명 뒤로 보낸다
            tail_specs = []
            while toks and re.search(r'\d', toks[-1]) and toks[-1] not in PHRASES:
                tail_specs.insert(0, toks.pop())
            if tail_specs and toks:
                specs.extend(tail_specs)
            elif tail_specs:
                toks = tail_specs; tail_specs = []
            gear_ctx = head_has_gear or any(t.rstrip('.') == 'GEAR' for t in toks)
            kq, unk = translate_tokens(toks, gear_ctx=gear_ctx)
            for u in unk:
                UNKNOWN[u] += 1; UNKNOWN_NAMES[u].add(raw)
            quals.append(kq)
    out = ' '.join(quals + ([head_str] if head_str else []) + specs)
    for p in all_parens:
        out += tr_paren(p)
    out = re.sub(r'\s+', ' ', out).strip()
    out = re.sub(r'&\s*&\s*', '& ', out)
    out = re.sub(r'\s*&$', '', out).strip()
    out = out.replace('O 링', 'O링')
    return out

def load_all_names():
    names = set()
    dec = json.JSONDecoder()
    files = sorted(glob.glob(str(ROOT / '*_parts.js'))) + [str(ROOT / 'parts.js')]
    for f in files:
        s = open(f, encoding='utf-8').read()
        pos = 0
        for m in re.finditer(r'window\.(\w+)\s*=\s*', s):
            if m.start() < pos: continue
            try:
                obj, end = dec.raw_decode(s, m.end())
            except Exception:
                continue
            for b in obj.get('blocks', []):
                for p in b.get('parts', []):
                    d = p.get('d')
                    if d is not None: names.add(d)
            pos = end
    return sorted(names)

def main():
    stats = '--stats' in sys.argv
    names = load_all_names()
    mapping = {}
    for n in names:
        mapping[n] = translate_name(n)
    out = HERE / 'parts-ko.json'
    out.write_text(json.dumps(mapping, ensure_ascii=False, indent=1) + '\n', encoding='utf-8')
    print("names", len(names), "written", out)
    # 번역 결과에 영문이 그대로 남은 비율/표본
    leftover = [(k, v) for k, v in mapping.items() if re.search(r'[A-Za-z]{2,}', re.sub(r'\([^)]*\)', '', v))]
    print("names with leftover english (outside parens):", len(leftover))
    for k, v in leftover[:30]:
        print("  ", k, " => ", v)
    if UNKNOWN:
        print("\nUNKNOWN TOKENS", len(UNKNOWN))
        for tok, c in UNKNOWN.most_common():
            ex = list(UNKNOWN_NAMES[tok])[:2]
            print(f"{c:4d} {tok!r}  ex: {ex}")
    else:
        print("no unknown tokens")

if __name__ == '__main__':
    main()
