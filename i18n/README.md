# 부품명 한글화 (i18n)

파츠리스트(`*_parts.js`) 부품명 `d`(영문 원문)는 그대로 두고, 바로 뒤에 `dk`(한글) 필드를 추가한 데이터입니다.
화면 표시는 **한글 먼저, 영문 원문 뒤에** — `실린더 헤드 커버 어셈블리, COVER ASSY., CYLINDER HEAD` (`index.html`의 `dname()`).

## 파일
- `glossary.json` — 부품명 용어집(방향·접미어·부품 용어·구문·색상·유지 코드). 손으로 보강하는 대응표.
- `parts-ko.json` — 고유 영문 부품명 → 한글 단일 사전(자동 생성).
- `build_glossary.py` — `glossary.json` 생성.
- `translate_parts.py` — `glossary.json` 규칙으로 36개 `*_parts.js`(38개 연식·트림)의 고유 부품명을 번역해 `parts-ko.json` 생성.
- `apply_ko.py` — `parts-ko.json`을 각 `*_parts.js`의 `parts[].dk`에 반영(`--check`로 미리보기).

## 규칙
- 어순: [수식어] [부품명] [어셈블리/컴포넌트/세트] [규격]. 예) `BOLT, FLANGE, 6X20` → `플랜지 볼트 6X20`
- `R.`/`L.` → 우측/좌측, `RR.`/`FR.` → 후방/전방, `IN.`/`EX.` → 흡기/배기.
- 숫자·치수·품번·규격(`6X20`, `6203`, `28MM`)과 괄호 안 제조사/색상코드/품번 접미사(`NISSIN`, `WL`, `NSHF`, `6201U L`)는 원문 보존.
- 검열 점(•, ∙)과 점선 리더 잔재는 한글에서만 제거(영문 `d`는 원문 그대로).
- 번역이 빠진 토큰이 있으면 `python3 i18n/translate_parts.py --stats`로 목록을 보고 `glossary.json`을 보강한다.

## 다시 반영할 때
```
python3 i18n/build_glossary.py
python3 i18n/translate_parts.py
python3 i18n/apply_ko.py
```
