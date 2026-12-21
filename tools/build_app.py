"""data/ 폴더의 자료를 index.html에 넣는다. index.html의 자료 부분만 바꾸고 화면은 그대로 둔다."""
import base64
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
src = (ROOT / "index.html").read_text(encoding="utf-8")


# ---- 화면 패치: 영역을 전체 또는 여러 개 토글로 고르기 (이미 적용돼 있으면 건너뜀) ----
def patch_ui(html):
    if "selectedCats" in html:
        return html
    edits = [
        ("const pool = (exams, cat) => ALL.filter(q => exams.includes(q.examId) && (!cat || q.category === cat));",
         "const pool = (exams, cats) => ALL.filter(q => exams.includes(q.examId) && (!cats || cats.includes(q.category)));"),
        ("const capacity = (exams, cat) => new Set(pool(exams, cat)", "const capacity = (exams, cats) => new Set(pool(exams, cats)"),
        ("function pick(exams, cat, n) {\n  const units = new Map();\n  for (const q of pool(exams, cat)) {",
         "function pick(exams, cats, n) {\n  const units = new Map();\n  for (const q of pool(exams, cats)) {"),
        ('settings: { exams: null, cat: "", count: 60, minutes: 60 } };', 'settings: { exams: null, cats: null, count: 60, minutes: 60 } };'),
        ("/** 이전 버전에서 저장한 설정(exam 하나)을 옮긴다 */\nfunction upgrade(s) {",
         "/** 고른 영역. null(전체)이면 모든 영역 */\nconst selectedCats = s => s.cats === null ? null : Object.keys(CATS).filter(c => s.cats.includes(c));\n\n"
         "/** 이전 버전에서 저장한 설정(exam 하나)을 옮긴다 */\nfunction upgrade(s) {\n  if (s.cats === undefined) s.cats = s.cat ? [s.cat] : null;\n  delete s.cat;"),
        ("  const cap = capacity(chosen, s.cat);\n  const max", "  const sc = selectedCats(s);\n  const cap = capacity(chosen, sc);\n  const max"),
        ('  const catName = s.cat ? CATS[s.cat] : "전체 영역";\n  const notice = !chosen.length ? "회차를 선택하세요" :',
         '  const catName = !sc ? "전체 영역" : sc.map(c => CATS[c]).join("·");\n  const notice = !chosen.length ? "회차를 선택하세요" : !(sc ? sc.length : 1) ? "영역을 선택하세요" :'),
        ('`<div class="grid wide">${radios("cat", [["", "전체"], ...Object.entries(CATS)], s.cat)}</div>`)}',
         '`<label class="check all"><input type="checkbox" id="allCats" data-key="allcats">전체</label><div class="grid wide">${Object.entries(CATS).map(([c, name]) => `<label class="opt"><input type="checkbox" data-key="cat:${c}" data-cat="${esc(c)}" ${!sc || sc.includes(c) ? "checked" : ""}><span>${esc(name)}</span></label>`).join("")}</div>`)}'),
        ("  const ready = chosen.length > 0 && max >= 10;", "  const ready = chosen.length > 0 && (sc ? sc.length > 0 : true) && max >= 10;"),
        ("  const redraw = el => {",
         "  const allCats = document.getElementById(\"allCats\");\n  const nc = sc ? sc.length : Object.keys(CATS).length;\n  allCats.checked = nc === Object.keys(CATS).length;\n  allCats.indeterminate = nc > 0 && nc < Object.keys(CATS).length;\n  const setCats = list => { s.cats = Object.keys(CATS).every(c => list.includes(c)) ? null : Object.keys(CATS).filter(c => list.includes(c)); };\n"
         "  const redraw = el => {"),
        ("  all.onchange = () => {",
         "  allCats.onchange = () => { s.cats = allCats.checked ? null : []; redraw(allCats); };\n"
         "  app.querySelectorAll(\"[data-cat]\").forEach(el => el.onchange = () => {\n    const cur = sc || Object.keys(CATS);\n    setCats(el.checked ? [...cur, el.dataset.cat] : cur.filter(c => c !== el.dataset.cat));\n    redraw(el);\n  });\n"
         "  all.onchange = () => {"),
        ('    s[el.name] = el.name === "cat" ? el.value : +el.value;', '    s[el.name] = +el.value;'),
        ("capacity(chosen, s.cat) / 10) * 10));\n  state = { phase: \"exam\", settings: s, ids: pick(chosen, s.cat, count),",
         "capacity(chosen, selectedCats(s)) / 10) * 10));\n  state = { phase: \"exam\", settings: s, ids: pick(chosen, selectedCats(s), count),"),
    ]
    for old, new in edits:
        if html.count(old) != 1:
            raise SystemExit("화면 패치 실패: " + old[:50])
        html = html.replace(old, new)
    return html


src = patch_ui(src)


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


index = load(DATA / "index.json")
bundle = {
    "index": index,
    "exams": {k: load(DATA / "exams" / f"{k}.json") for k in index["exams"]},
    "figures": {p.relative_to(DATA / "figures").as_posix():
                "data:image/svg+xml;base64," + base64.b64encode(p.read_bytes()).decode()
                for p in sorted((DATA / "figures").rglob("*.svg"))},
}
text = json.dumps(bundle, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
out, count = re.subn(r'(<script id="data" type="application/json">).*?(</script>)',
                     lambda m: m[1] + text + m[2], src, count=1, flags=re.S)
if count != 1:
    raise SystemExit("index.html에서 data 블록을 찾지 못함")
(ROOT / "index.html").write_text(out, encoding="utf-8")
print(f"index.html: 회차 {len(index['exams'])}개, 문제 {sum(len(e['questions']) for e in bundle['exams'].values())}개")
