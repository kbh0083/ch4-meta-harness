#!/usr/bin/env python3
"""콘티 JSON(03_storyboard_panels.json) 검증과 워크플로 args 추출.

사용법:
  validate_storyboard.py SB.json               # 검증 결과 JSON 출력, 오류가 있으면 종료 코드 1
  validate_storyboard.py SB.json --emit-panels # 워크플로 args.panels 배열만 출력
"""
import json
import re
import sys

EXPRESSIONS = {"neutral", "happy", "sad", "angry", "surprised", "embarrassed"}
SHOTS = {"establishing", "long", "full", "medium", "closeup", "extreme-closeup", "insert"}
ANGLES = {"eye", "high", "low", "bird", "worm", "dutch"}
DIALOGUE_TYPES = {"speech", "thought", "shout", "whisper", "narration", "caption"}
FACING = {"left", "right", "front", "back"}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    path = sys.argv[1]
    try:
        with open(path, encoding="utf-8") as f:
            sb = json.load(f)
    except Exception as e:
        print(json.dumps({"ok": False, "errors": [f"JSON을 읽을 수 없음: {e}"]}, ensure_ascii=False))
        sys.exit(1)

    errors, warnings = [], []
    for key in ("title", "slug", "episode", "width", "characters", "panels"):
        if key not in sb:
            errors.append(f"최상위 필드 없음: {key}")
    if sb.get("width") != 800:
        errors.append("width는 800이어야 함")
    if not re.fullmatch(r"[a-z0-9-]+", str(sb.get("slug", ""))):
        errors.append("slug는 영문 소문자·숫자·하이픈만 사용")
    char_ids = {c.get("id") for c in sb.get("characters", [])}
    panels = sb.get("panels", [])
    if not 4 <= len(panels) <= 20:
        errors.append(f"컷 수 {len(panels)}개 — 4~20개 범위여야 함")
    elif not 8 <= len(panels) <= 15:
        warnings.append(f"컷 수 {len(panels)}개 — 단편 1화 기본 범위(8~15) 밖")

    seen = set()
    for i, p in enumerate(panels, 1):
        pid = p.get("id", f"#{i}")
        if pid != f"p{i:02d}":
            errors.append(f"{pid}: id는 순서대로 p01, p02… 형식이어야 함 (기대값 p{i:02d})")
        if pid in seen:
            errors.append(f"{pid}: 중복 id")
        seen.add(pid)
        h = p.get("height")
        if not isinstance(h, int) or not 400 <= h <= 2000:
            errors.append(f"{pid}: height는 400~2000 정수 (현재 {h})")
        if not isinstance(p.get("gap_after", 0), int) or not 0 <= p.get("gap_after", 0) <= 600:
            errors.append(f"{pid}: gap_after는 0~600 정수")
        if p.get("shot") not in SHOTS:
            errors.append(f"{pid}: shot '{p.get('shot')}'은 {sorted(SHOTS)} 중 하나여야 함")
        if p.get("angle", "eye") not in ANGLES:
            errors.append(f"{pid}: angle '{p.get('angle')}' 허용 안 됨")
        for key in ("setting", "action", "composition"):
            if not p.get(key):
                errors.append(f"{pid}: {key} 비어 있음")
        for c in p.get("characters", []):
            if c.get("id") not in char_ids:
                errors.append(f"{pid}: 등록되지 않은 인물 id '{c.get('id')}'")
            if c.get("expression") not in EXPRESSIONS:
                errors.append(f"{pid}: 표정 '{c.get('expression')}'은 {sorted(EXPRESSIONS)} 중 하나")
            if c.get("facing", "front") not in FACING:
                errors.append(f"{pid}: facing '{c.get('facing')}' 허용 안 됨")
            v = c.get("variant")
            if v is not None and not re.fullmatch(r"[a-z0-9-]+", str(v)):
                errors.append(f"{pid}: variant '{v}'는 영문 소문자·숫자·하이픈만 사용")
        for d in p.get("dialogue", []):
            if d.get("type") not in DIALOGUE_TYPES:
                errors.append(f"{pid}: 대사 유형 '{d.get('type')}' 허용 안 됨")
            if d.get("type") in ("speech", "thought", "shout", "whisper") and d.get("speaker") not in char_ids:
                errors.append(f"{pid}: 화자 '{d.get('speaker')}'가 인물 목록에 없음")
            if len(re.sub(r"\s", "", d.get("text", ""))) > 40:
                warnings.append(f"{pid}: 말풍선 하나에 40자 초과 — 나누기를 검토: '{d.get('text')[:20]}…'")
        if len(p.get("dialogue", [])) > 3:
            warnings.append(f"{pid}: 말풍선 {len(p['dialogue'])}개 — 한 컷 3개 이하 권장")

    # 외형 상태 연속성: 한 번 붙은 variant가 같은 장면 안에서 빠지면 경고한다.
    # 작화가는 컷 하나만 보고 그리므로, 빠진 컷만 원래 모습으로 돌아간다(첫 실행 p10→p11 사례).
    last_variant = {}  # (scene, char_id) -> (variant, panel_id)
    for p in panels:
        for c in p.get("characters", []):
            key = (p.get("scene"), c.get("id"))
            v = c.get("variant")
            prev = last_variant.get(key)
            if prev and prev[0] and v != prev[0]:
                warnings.append(f"{p.get('id')}: {c.get('id')}의 variant가 '{prev[0]}'({prev[1]})에서 "
                                f"'{v or '없음'}'로 바뀜 — 같은 장면 안의 의도된 변화인지 확인")
            last_variant[key] = (v, p.get("id"))

    if sb.get("panels"):
        total = sum(p.get("height", 0) + p.get("gap_after", 0) for p in panels)
        if total > 20000:
            warnings.append(f"총 세로 길이 {total}px — 단편 1화로는 김")

    if "--emit-panels" in sys.argv:
        out = [{"id": p["id"], "height": p.get("height"),
                "texts": len(p.get("dialogue", [])) + len(p.get("sfx", []))} for p in panels]
        print(json.dumps(out, ensure_ascii=False))
        sys.exit(0 if not errors else 1)

    print(json.dumps({"ok": not errors, "errors": errors, "warnings": warnings,
                      "panel_count": len(panels)}, ensure_ascii=False, indent=2))
    sys.exit(0 if not errors else 1)


if __name__ == "__main__":
    main()
