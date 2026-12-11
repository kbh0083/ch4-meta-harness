#!/usr/bin/env python3
"""웹툰 컷 SVG 도구: 컴파일(라이브러리 정의 인라인) · 검증 · PNG 렌더링 · 라이브러리 점검.

사용법:
  panel_tool.py compile  --src SRC --library LIB --out OUT
  panel_tool.py validate --svg SVG [--storyboard SB --panel ID]
  panel_tool.py render   --svg SVG --png PNG
  panel_tool.py all      --src SRC --library LIB --out OUT --png PNG [--storyboard SB --panel ID]
  panel_tool.py check-library --library LIB --characters id1,id2 [--png PNG]

모든 하위 명령은 마지막 줄에 JSON 결과를 출력한다. ok=false이면 종료 코드 1.
"""
import argparse
import copy
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET

SVG_NS = "http://www.w3.org/2000/svg"
XLINK_NS = "http://www.w3.org/1999/xlink"
ET.register_namespace("", SVG_NS)
ET.register_namespace("xlink", XLINK_NS)

CANVAS_WIDTH = 800
REQUIRED_EXPRESSIONS = ["neutral", "happy", "sad", "angry", "surprised", "embarrassed"]
# 정면과 3/4 측면 모두 표정 6종을 요구한다. 콘티의 facing(left/right)을 표정과 함께 지키려면 측면 표정이 필요하다.
REQUIRED_PARTS = (["head-front", "head-3q", "body-stand"]
                  + [f"face-{e}" for e in REQUIRED_EXPRESSIONS]
                  + [f"face3q-{e}" for e in REQUIRED_EXPRESSIONS])
KOREAN_FONT_HINTS = ["Apple SD Gothic Neo", "Noto Sans KR", "Nanum", "Malgun", "sans-serif"]

HREF_KEYS = ("href", f"{{{XLINK_NS}}}href")
URL_REF = re.compile(r"url\(\s*['\"]?#([^)'\"\s]+)['\"]?\s*\)")


def tag(el):
    return el.tag.split("}", 1)[-1]


def emit(result, code=None):
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(code if code is not None else (0 if result.get("ok") else 1))


def refs_in(el):
    """요소와 그 하위 요소가 참조하는 id 집합."""
    found = set()
    for node in el.iter():
        for key, val in node.attrib.items():
            if key in HREF_KEYS and val.startswith("#"):
                found.add(val[1:])
            elif "url(" in val:
                found.update(URL_REF.findall(val))
        if tag(node) == "style" and node.text:
            found.update(URL_REF.findall(node.text))
    return found


def ids_in(root):
    return {n.attrib["id"]: n for n in root.iter() if "id" in n.attrib}


def parse(path):
    try:
        return ET.parse(path).getroot(), None
    except (ET.ParseError, FileNotFoundError) as e:
        return None, f"{path}: XML을 읽을 수 없음 ({e})"


# ---------------------------------------------------------------- compile
def compile_panel(src, library, out):
    root, err = parse(src)
    if err:
        return {"ok": False, "errors": [err]}
    lib_root, err = parse(library)
    if err:
        return {"ok": False, "errors": [err]}
    lib_defs = {}
    for defs in lib_root.iter(f"{{{SVG_NS}}}defs"):
        for child in defs:
            if "id" in child.attrib:
                lib_defs[child.attrib["id"]] = child

    own = ids_in(root)
    defs = root.find(f"{{{SVG_NS}}}defs")
    if defs is None:
        defs = ET.Element(f"{{{SVG_NS}}}defs")
        root.insert(0, defs)

    pending, injected, unresolved = list(refs_in(root)), [], []
    while pending:
        rid = pending.pop()
        if rid in own:
            continue
        if rid in lib_defs:
            clone = copy.deepcopy(lib_defs[rid])
            defs.append(clone)
            own.update(ids_in(clone))
            injected.append(rid)
            pending.extend(refs_in(clone))
        elif rid not in unresolved:
            unresolved.append(rid)

    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    ET.ElementTree(root).write(out, encoding="utf-8", xml_declaration=False)
    errors = [f"참조 대상 없음: #{r} (컷 파일과 라이브러리 어디에도 없음)" for r in sorted(unresolved)]
    return {"ok": not errors, "errors": errors, "injected": sorted(injected), "out": out}


# ---------------------------------------------------------------- validate
def load_panel_spec(storyboard, panel_id):
    with open(storyboard, encoding="utf-8") as f:
        sb = json.load(f)
    for p in sb.get("panels", []):
        if p.get("id") == panel_id:
            return p
    return None


def norm(s):
    return re.sub(r"\s+", "", s or "")


def validate_panel(svg, storyboard=None, panel_id=None):
    errors, warnings = [], []
    root, err = parse(svg)
    if err:
        return {"ok": False, "errors": [err], "warnings": []}
    if tag(root) != "svg":
        errors.append("루트 요소가 <svg>가 아님")

    def num(attr):
        try:
            return float(re.sub(r"px$", "", root.attrib.get(attr, "")))
        except ValueError:
            return None

    w, h = num("width"), num("height")
    if w != CANVAS_WIDTH:
        errors.append(f"width는 {CANVAS_WIDTH}이어야 함 (현재 {root.attrib.get('width')})")
    if h is None:
        errors.append("height 속성이 없거나 숫자가 아님")
    vb = root.attrib.get("viewBox", "").replace(",", " ").split()
    if len(vb) != 4 or [float(x) for x in vb] != [0, 0, w or -1, h or -1]:
        errors.append(f"viewBox는 '0 0 {CANVAS_WIDTH} {int(h or 0)}'이어야 함 (현재 '{root.attrib.get('viewBox')}')")

    ids = ids_in(root)
    missing = sorted(r for r in refs_in(root) if r not in ids)
    if missing:
        errors.append("해결되지 않은 참조: " + ", ".join("#" + m for m in missing) + " — compile을 먼저 실행했는지 확인")

    for node in root.iter():
        t = tag(node)
        if t in ("script", "foreignObject"):
            errors.append(f"<{t}> 사용 금지")
        if t == "image":
            errors.append("<image> 사용 금지 — 모든 그림은 벡터로 직접 그린다")
        for key, val in node.attrib.items():
            if key.lower().startswith("on"):
                errors.append(f"이벤트 속성 금지: {key}")
            if key in HREF_KEYS and not val.startswith("#"):
                errors.append(f"외부 참조 금지: {val[:60]}")

    texts = [n for n in root.iter() if tag(n) == "text"]
    content = "".join("".join(n.itertext()) for n in texts)
    parent = {c: p for p in root.iter() for c in p}
    css = "".join(n.text or "" for n in root.iter() if tag(n) == "style")
    for n in texts:
        font, cur = css, n
        while cur is not None:
            font += cur.attrib.get("font-family", "") + cur.attrib.get("style", "")
            cur = parent.get(cur)
        if not any(k in font for k in KOREAN_FONT_HINTS):
            warnings.append(f"한글 글꼴 지정 없음: '{''.join(n.itertext())[:20]}'")
            break
    for n in texts:
        m = re.match(r"([\d.]+)", n.attrib.get("font-size", "99"))
        if m and float(m.group(1)) < 18:
            warnings.append(f"글자 크기 {m.group(1)}px < 18px: '{''.join(n.itertext())[:20]}'")

    spec = None
    if storyboard and panel_id:
        spec = load_panel_spec(storyboard, panel_id)
        if spec is None:
            errors.append(f"콘티에 컷 {panel_id}가 없음")
        else:
            if h is not None and spec.get("height") and int(h) != int(spec["height"]):
                errors.append(f"height가 콘티({spec['height']})와 다름 (현재 {int(h)})")
            hay = norm(content)
            for item in spec.get("dialogue", []) + spec.get("sfx", []):
                if norm(item.get("text")) and norm(item.get("text")) not in hay:
                    errors.append(f"콘티 텍스트가 컷에 없음(오탈자·누락): '{item.get('text')}'")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "stats": {"width": w, "height": h, "text_elements": len(texts), "bytes": os.path.getsize(svg)},
    }


# ---------------------------------------------------------------- render
def find_chrome():
    cands = [
        os.environ.get("CHROME_PATH"),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    return next((c for c in cands if c and os.path.exists(c)), None)


def svg_size(svg):
    root, _ = parse(svg)
    try:
        return int(float(root.attrib["width"])), int(float(root.attrib["height"]))
    except Exception:
        return CANVAS_WIDTH, 1000


def render_png(svg, png):
    svg, png = os.path.abspath(svg), os.path.abspath(png)
    os.makedirs(os.path.dirname(png), exist_ok=True)
    w, h = svg_size(svg)
    chrome = find_chrome()
    if chrome:
        profile = tempfile.mkdtemp(prefix="webtoon-chrome-")  # 병렬 렌더링 시 프로필 잠금 충돌 방지
        try:
            subprocess.run(
                [chrome, "--headless=new", "--disable-gpu", "--hide-scrollbars",
                 "--force-device-scale-factor=1", "--default-background-color=ffffffff",
                 f"--user-data-dir={profile}", f"--window-size={w},{h}",
                 f"--screenshot={png}", "file://" + svg],
                capture_output=True, timeout=90,
            )
        except subprocess.TimeoutExpired:
            pass
        finally:
            shutil.rmtree(profile, ignore_errors=True)
        if os.path.exists(png) and os.path.getsize(png) > 0:
            return {"ok": True, "png": png, "renderer": "chrome", "size": [w, h]}
    if shutil.which("qlmanage"):
        outdir = tempfile.mkdtemp(prefix="webtoon-ql-")
        subprocess.run(["qlmanage", "-t", "-s", str(max(w, h)), "-o", outdir, svg], capture_output=True, timeout=90)
        produced = os.path.join(outdir, os.path.basename(svg) + ".png")
        if os.path.exists(produced):
            shutil.move(produced, png)
            return {"ok": True, "png": png, "renderer": "qlmanage", "size": [w, h]}
    return {"ok": False, "errors": ["PNG 렌더링 실패: Chrome도 qlmanage도 사용할 수 없음. CHROME_PATH를 지정하라."]}


# ---------------------------------------------------------------- check-library
def check_library(library, characters, png=None):
    root, err = parse(library)
    if err:
        return {"ok": False, "errors": [err]}
    ids = ids_in(root)
    symbols = {i for i, n in ids.items() if tag(n) == "symbol"}
    errors, warnings = [], []
    for c in characters:
        for part in REQUIRED_PARTS:
            sid = f"chr-{c}-{part}"
            if sid not in symbols:
                errors.append(f"필수 심볼 없음: {sid}")
    for sid in symbols:
        if not sid.startswith(("chr-", "bg-", "prop-", "fx-")):
            warnings.append(f"이름 규칙(chr-/bg-/prop-/fx-)을 벗어난 심볼: {sid}")
        if not ids[sid].attrib.get("viewBox"):
            errors.append(f"viewBox 없는 심볼: {sid}")
    missing = sorted(r for r in refs_in(root) if r not in ids)
    if missing:
        errors.append("해결되지 않은 참조: " + ", ".join(missing))
    result = {"ok": not errors, "errors": errors, "warnings": warnings, "symbols": sorted(symbols)}
    if png and not errors:
        r = render_png(library, png)
        result["preview"] = r.get("png")
        if not r["ok"]:
            result["warnings"].append("미리보기 렌더링 실패")
    return result


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("compile"); c.add_argument("--src", required=True); c.add_argument("--library", required=True); c.add_argument("--out", required=True)
    v = sub.add_parser("validate"); v.add_argument("--svg", required=True); v.add_argument("--storyboard"); v.add_argument("--panel")
    r = sub.add_parser("render"); r.add_argument("--svg", required=True); r.add_argument("--png", required=True)
    a = sub.add_parser("all")
    for k in ("--src", "--library", "--out", "--png"):
        a.add_argument(k, required=True)
    a.add_argument("--storyboard"); a.add_argument("--panel")
    l = sub.add_parser("check-library"); l.add_argument("--library", required=True); l.add_argument("--characters", required=True); l.add_argument("--png")
    args = ap.parse_args()

    if args.cmd == "compile":
        emit(compile_panel(args.src, args.library, args.out))
    if args.cmd == "validate":
        emit(validate_panel(args.svg, args.storyboard, args.panel))
    if args.cmd == "render":
        emit(render_png(args.svg, args.png))
    if args.cmd == "check-library":
        emit(check_library(args.library, [x.strip() for x in args.characters.split(",") if x.strip()], args.png))
    if args.cmd == "all":
        comp = compile_panel(args.src, args.library, args.out)
        if not comp["ok"] and not os.path.exists(args.out):
            emit({"ok": False, "stage": "compile", **comp})
        val = validate_panel(args.out, args.storyboard, args.panel)
        errors = comp.get("errors", []) + val["errors"]
        rend = render_png(args.out, args.png) if os.path.exists(args.out) else {"ok": False}
        emit({
            "ok": not errors and rend["ok"],
            "errors": errors + ([] if rend["ok"] else rend.get("errors", ["렌더링 실패"])),
            "warnings": val["warnings"],
            "injected": comp.get("injected", []),
            "compiled": args.out,
            "png": rend.get("png"),
            "stats": val.get("stats"),
        })


if __name__ == "__main__":
    main()
