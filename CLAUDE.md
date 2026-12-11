# CLAUDE.md

## 하네스: 웹툰 제작

**목표:** 사용자의 아이디어를 SVG로 그린 단편 웹툰 1화(세로 스크롤 HTML 뷰어)로 만든다.

**호출 조건:** 웹툰·만화·컷툰 제작이나 이전 웹툰의 수정·재실행·다음 화 요청을 받으면 `webtoon-orchestrator` 스킬을 사용한다. 단순 질문에는 직접 답해도 된다.

**변경 이력:**
| 날짜 | 변경 내용 | 대상 | 사유 |
| --- | --- | --- | --- |
| 2026-12-11 | Harness v2로 처음 구성 | 전체 | - |
| 2026-12-11 | GitHub 저장소(kbh0083/ch4-meta-harness) 연동, `_workspace/`는 `.gitignore`로 제외 | 저장소 | 버전 관리 |
| 2026-12-11 | 3/4 측면 머리·표정 6종을 필수 심볼로 추가, facing→심볼 대응표 | skills/webtoon-art-bible, webtoon-svg-panel, panel_tool.py, agents/webtoon-art-director | 첫 실행 14컷 중 10컷이 정면 표정만 있어 콘티 방향을 버림 |
| 2026-12-11 | 외형 변화 표(대본) → `variant`(콘티) → 변형 심볼(라이브러리) 연결, 연속성 경고 | skills/webtoon-story, webtoon-storyboard, validate_storyboard.py, webtoon-art-bible, webtoon-svg-panel, webtoon-review | 풀린 머리가 p10에만 적용되고 p11~p13에서 원래대로 돌아감 |
| 2026-12-11 | 콘티는 인물 크기를 숫자가 아닌 샷·size로 지정, 크기 정본은 바이블 | skills/webtoon-storyboard, webtoon-svg-panel, agents/webtoon-storyboarder | 콘티 머리 높이 숫자가 샷·키 비율과 충돌(p01·p02·p05) |
| 2026-12-11 | 검수 점수 기준표, 작화가 사유 배제, 핵심 컷 엄격 판정, 반복 패턴 보고 + 워크플로 PASS 판정 보정 | skills/webtoon-review, draw-panels.js | 14컷 전원 4점·13컷 1회 통과, 방향 이탈·p12 형태 결함이 모두 경미 처리 |
| 2026-12-11 | 2단계에 인물 등급표·외형 변화 표를 두 에이전트에 동일 전달, 이전 화 라이브러리는 빠진 심볼만 보충 | skills/webtoon-orchestrator, webtoon-art-bible | 대사 없는 고양이 처리 규칙을 실행 중 즉석으로 정해야 했음 |
