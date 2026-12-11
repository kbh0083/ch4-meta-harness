#!/usr/bin/env python3
"""완성된 컷 SVG를 세로 스크롤 웹툰 뷰어(단일 HTML)로 조립한다.

사용법:
  build_viewer.py --storyboard _workspace/03_storyboard_panels.json \
                  --panels-dir _workspace/04_artist_panels \
                  --out-dir output/{slug}/ep01

결과: {out-dir}/index.html (컷을 data URI로 넣은 단일 파일), {out-dir}/panels/pNN.svg
누락된 컷은 자리 표시 상자로 넣고 missing 목록에 기록한다.
"""
import argparse
import base64
import html
import json
import os
import shutil
import sys

PAGE = """<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<style>
  :root {{ --page: {page_bg}; --ink: #1d1d1f; --muted: #6e6e73; }}
  * {{ box-sizing: border-box; }}
  body {{ margin: 0; background: #e9e9ec; color: var(--ink);
         font-family: "Apple SD Gothic Neo", "Noto Sans KR", "Malgun Gothic", sans-serif; }}
  main {{ max-width: 800px; margin: 0 auto; background: var(--page); }}
  header {{ padding: 48px 24px 32px; text-align: center; }}
  header p {{ margin: 0 0 8px; color: var(--muted); font-size: 14px; letter-spacing: .08em; }}
  header h1 {{ margin: 0; font-size: 28px; }}
  header h2 {{ margin: 8px 0 0; font-size: 18px; font-weight: 500; color: var(--muted); }}
  .panel {{ display: block; width: 100%; height: auto; }}
  .missing {{ display: flex; align-items: center; justify-content: center; width: 100%;
             border: 3px dashed #c00; color: #c00; font-weight: 700; }}
  footer {{ padding: 64px 24px 80px; text-align: center; color: var(--muted); font-size: 14px; }}
</style>
</head>
<body>
<main>
<header><p>{series_label}</p><h1>{title}</h1><h2>{episode_title}</h2></header>
{panels}
<footer>{footer}</footer>
</main>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--storyboard", required=True)
    ap.add_argument("--panels-dir", required=True)
    ap.add_argument("--out-dir", required=True)
    a = ap.parse_args()

    with open(a.storyboard, encoding="utf-8") as f:
        sb = json.load(f)
    os.makedirs(os.path.join(a.out_dir, "panels"), exist_ok=True)

    blocks, missing = [], []
    for p in sb["panels"]:
        pid, gap = p["id"], int(p.get("gap_after", 40))
        src = os.path.join(a.panels_dir, f"{pid}.svg")
        alt = html.escape(" / ".join(d.get("text", "") for d in p.get("dialogue", [])) or p.get("action", pid))
        if os.path.exists(src):
            shutil.copy(src, os.path.join(a.out_dir, "panels", f"{pid}.svg"))
            with open(src, "rb") as f:
                data = base64.b64encode(f.read()).decode()
            blocks.append(f'<img class="panel" id="{pid}" alt="{alt}" style="margin-bottom:{gap}px" '
                          f'src="data:image/svg+xml;base64,{data}">')
        else:
            missing.append(pid)
            ratio = p.get("height", 800) / 800 * 100
            blocks.append(f'<div class="missing" id="{pid}" style="aspect-ratio:800/{p.get("height", 800)};'
                          f'margin-bottom:{gap}px">{pid} 누락 ({ratio:.0f}%)</div>')

    ep = sb.get("episode", 1)
    page = PAGE.format(
        title=html.escape(sb.get("title", "웹툰")),
        episode_title=html.escape(f"{ep}화" + (f" · {sb['episode_title']}" if sb.get("episode_title") else "")),
        series_label=html.escape(sb.get("genre", "WEBTOON")),
        page_bg=sb.get("page_bg", "#ffffff"),
        panels="\n".join(blocks),
        footer=html.escape(sb.get("footer", "다음 화에 계속")),
    )
    out = os.path.join(a.out_dir, "index.html")
    with open(out, "w", encoding="utf-8") as f:
        f.write(page)
    result = {"ok": not missing, "index": out, "panels": len(sb["panels"]), "missing": missing}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    sys.exit(0 if not missing else 1)


if __name__ == "__main__":
    main()
