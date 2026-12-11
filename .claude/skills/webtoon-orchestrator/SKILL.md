---
name: webtoon-orchestrator
description: "웹툰 제작 하네스를 조율한다. 아이디어·줄거리·캐릭터 설정을 받아 기획·대본 → 아트 바이블·캐릭터 라이브러리 → 콘티 → SVG 컷 작화·검수 → 세로 스크롤 HTML 뷰어까지 단편 1화를 만든다. '웹툰 만들어줘', '웹툰 그려줘', '만화 1화', '인스타툰', '컷툰 제작' 같은 요청에 사용한다. 이전 웹툰의 수정·보완·재실행, '3번 컷만 다시', '주인공 머리색 바꿔줘', '대사 고쳐줘', '콘티부터 다시', '다음 화', 결과 개선 같은 후속 요청에도 반드시 사용한다. 그림 한 장(일러스트)이나 이미지 생성 프롬프트만 원하는 요청에는 사용하지 않는다."
---

# 웹툰 제작 오케스트레이터

사용자의 아이디어를 단편 웹툰 1화(8~15컷)로 만든다. 그림은 SVG 코드로 그리고, 결과는 세로 스크롤 HTML 뷰어로 조립한다. 이 스킬을 불러온 것은 아래 워크플로(Workflow 도구) 실행에 동의한 것으로 본다.

## 실행 모드: 혼합

| 단계 | 실행 모드 | 선택 이유 |
| --- | --- | --- |
| 1. 기획·대본 | 서브에이전트 위임(단발) | 작가 한 명이 결과만 넘기면 된다 |
| 2. 아트 바이블 + 콘티 | 서브에이전트 위임(병렬 2건) | 둘 다 대본만 입력으로 받고 서로 기다릴 필요가 없다 |
| 3. 사용자 승인 | 메인 에이전트 | 작화 비용이 크므로 방향을 먼저 확인한다 |
| 4. 작화·컷 검수·통합 검수 | 워크플로 조율 | 컷 목록이 확정돼 있고, 검수-수정 반복 조건을 코드로 정할 수 있다 |
| 5. 조립·보고 | 메인 에이전트 + 스크립트 | 결정적 변환 작업이다 |

## 에이전트 구성

| 에이전트(`subagent_type` / `agentType`) | 모델 | 스킬 | 산출물 |
| --- | --- | --- | --- |
| `webtoon-writer` | opus | webtoon-story | `01_writer_script.md` |
| `webtoon-art-director` | opus | webtoon-art-bible | `02_artdir_bible.md`, `02_artdir_library.svg/.png` |
| `webtoon-storyboarder` | opus | webtoon-storyboard | `03_storyboard_panels.json/.md` |
| `webtoon-panel-artist` | opus | webtoon-svg-panel | `04_artist_panels/{src/,png/,}pNN.svg` |
| `webtoon-reviewer` | sonnet(통합 검수만 opus) | webtoon-review | 구조화 반환값 → `05_*`, `06_*` |

## 작업 디렉터리

```
_workspace/
├── 00_input/request.md              # 사용자 요청 원문 + 조건
├── 01_writer_script.md
├── 02_artdir_bible.md
├── 02_artdir_library.svg / .png
├── 03_storyboard_panels.json / .md
├── 04_artist_panels/src/pNN.svg     # 작화가 원본(라이브러리 참조)
├── 04_artist_panels/pNN.svg         # 컴파일본(독립 실행 가능)
├── 04_artist_panels/png/pNN.png
├── 05_reviewer_panels.json          # 워크플로 반환값(컷별 판정)
├── 06_reviewer_episode.md           # 통합 검수 보고
└── run_meta.json                    # 워크플로 runId, 실행 이력
output/{slug}/ep{NN}/index.html      # 최종 산출물(단일 HTML), panels/pNN.svg
```

## 작업 절차

### 0단계: 기존 작업 확인

`_workspace/`와 `output/`을 확인하고 요청 유형을 고른다.

| 상황 | 처리 |
| --- | --- |
| `_workspace/` 없음 | 1단계부터 새로 실행 |
| 있음 + 새 작품 요청 | `_workspace/`를 `_workspace_{YYYYMMDD_HHMM}/`으로 옮긴 뒤 새로 실행 |
| 있음 + "다음 화" | 기존 `_workspace/`를 `_workspace_{slug}_ep{NN}/`로 보관. 새 `_workspace/`에 이전 화의 `01_writer_script.md`(설정 참고용)와 `02_artdir_*`(라이브러리 재사용)를 복사하고, 작가에게 다음 화 대본을 요청한다. 2단계는 콘티만 실행 |
| 있음 + 대본·설정 수정 | 「부분 재실행 표」를 따른다 |

**부분 재실행 표**

| 요청 예시 | 다시 실행할 단계 |
| --- | --- |
| "3번, 7번 컷만 다시" / "5번 컷 말풍선 위치" | 4단계를 해당 컷만, `fix_note`에 사용자 요청을 넣어 실행(`episodeReview: false`) |
| "주인공 머리색 바꿔줘" (캐릭터 외형) | `webtoon-art-director`에 수정 요청 → 모든 컷 재컴파일(아래 명령) → 5단계. 얼굴 외 의상처럼 컷에 직접 그린 부분이 바뀌면 해당 인물이 나오는 컷을 4단계로 수정 |
| "대사 고쳐줘" | 콘티 JSON의 해당 `text`를 메인이 직접 고침 → 해당 컷을 4단계 수정(`fix_note`: "대사를 '…'로 교체") |
| "컷 추가·순서 변경", "연출 바꿔줘" | `webtoon-storyboarder`에 수정 요청 → 3단계 승인 → 바뀐 컷만 4단계 |
| "이야기를 바꿔줘" | 1단계부터 다시 |

캐릭터 라이브러리만 바뀌었을 때 모든 컷 재컴파일:
```bash
for f in _workspace/04_artist_panels/src/p*.svg; do id=$(basename "$f" .svg); \
  python3 .claude/skills/webtoon-svg-panel/scripts/panel_tool.py all --src "$f" \
  --library _workspace/02_artdir_library.svg --out _workspace/04_artist_panels/$id.svg \
  --png _workspace/04_artist_panels/png/$id.png --storyboard _workspace/03_storyboard_panels.json --panel $id; done
```

워크플로를 수정·재개할 때 `run_meta.json`에 직전 `runId`와 스크립트 경로가 있으면 `resumeFromRunId`로 이어서 실행할 수 있다. 바뀌지 않은 `agent()` 호출은 캐시 결과를 쓴다.

### 1단계: 기획·대본

**실행 모드:** 서브에이전트 위임

1. 사용자 요청 원문과 파악한 조건(장르, 인물, 톤, 결말, 분량, 금지 사항)을 `_workspace/00_input/request.md`에 적는다.
2. `Agent(subagent_type: "webtoon-writer", description: "웹툰 대본 작성", prompt: "_workspace/00_input/request.md를 읽고 단편 1화 대본을 _workspace/01_writer_script.md에 작성하라.")`를 호출하고 완료를 기다린다.
3. 반환 요약에서 slug와 주요 인물 id를 확인한다.

### 2단계: 아트 바이블 + 콘티

**실행 모드:** 서브에이전트 위임(한 메시지에서 병렬 호출)

두 에이전트는 서로를 보지 못하므로, 둘이 공유해야 할 약속은 메인이 대본에서 뽑아 **두 프롬프트에 똑같이** 넣는다.

1. **인물 등급표**를 대본 등장인물 표에서 만든다.
   - 전체 세트: 대사가 있거나 클로즈업·감정 연기가 필요한 인물. 필수 심볼 전부, 표정 6종 사용.
   - 축소 세트: 대사 없이 반복 등장하는 인물(동물, 단역). `head-front`, `head-3q`, `face-`/`face3q-`의 `neutral`·`happy`, `body-stand`만 만들고, 콘티는 이 인물에 `neutral`·`happy`만 쓴다.
   - 동물처럼 몸 구조가 다른 인물은 `body-stand`가 무엇을 뜻하는지(예: 앉은 고양이) 적는다.
2. **외형 변화 표**: 대본 「외형 변화」 절을 그대로 붙인다. 아트디렉터는 변형 심볼을, 콘티 작가는 `variant`를 만든다.

- `Agent(subagent_type: "webtoon-art-director", description: "아트 바이블·캐릭터 라이브러리", prompt: "_workspace/01_writer_script.md를 읽고 아트 바이블과 캐릭터 라이브러리를 만들어라.\n{인물 등급표}\n{외형 변화 표}\ncheck-library는 --characters {전체 세트 인물}로 실행하고, 축소 세트 인물은 시트 PNG로 확인하라.")`
- `Agent(subagent_type: "webtoon-storyboarder", description: "웹툰 콘티 작성", prompt: "_workspace/01_writer_script.md를 읽고 콘티를 작성하라.\n{인물 등급표}\n{외형 변화 표}")`

두 완료 알림을 모두 받은 뒤 메인이 직접 확인한다.
```bash
python3 .claude/skills/webtoon-storyboard/scripts/validate_storyboard.py _workspace/03_storyboard_panels.json
python3 .claude/skills/webtoon-svg-panel/scripts/panel_tool.py check-library --library _workspace/02_artdir_library.svg --characters {전체 세트 인물}
```
실패하면 해당 에이전트에 오류 내용을 넣어 한 번 다시 호출한다. 콘티 검증의 variant 경고는 대본 「외형 변화」 표와 대조해, 의도되지 않은 끊김이면 콘티 작가에게 고치게 한다.

**이전 화 라이브러리를 재사용할 때**("다음 화"): `check-library`가 실패하면(하네스가 갱신돼 필수 심볼이 늘어난 경우 등) 라이브러리를 새로 만들지 말고 아트디렉터에게 **빠진 심볼만** 추가하게 한다. 기존 심볼 id와 모양을 유지해야 이전 화와 같은 얼굴이 된다.

### 3단계: 사용자 승인(체크포인트)

작화는 컷마다 opus 에이전트가 여러 번 실행되므로 가장 비싼 단계다. 시작 전에 방향을 확인한다.

1. 사용자에게 보여 준다: 제목·로그라인, 등장인물, 「가정」 요약, 콘티 요약표(`03_storyboard_panels.md`), 캐릭터 시트 PNG 경로(`_workspace/02_artdir_library.png` — Read로 직접 보고 한 줄 평가를 덧붙인다).
2. 승인을 받으면 4단계로 간다. 수정 요청이 있으면 「부분 재실행 표」에 따라 해당 단계만 다시 한 뒤 다시 승인받는다.
3. 사용자가 처음 요청에서 "확인 없이 끝까지", "알아서 완성"이라고 했으면 이 단계를 건너뛰고 승인 내용을 최종 보고에 포함한다.

### 4단계: 작화·검수

**실행 모드:** 워크플로 조율 — `scripts/draw-panels.js`

1. 컷 목록을 만든다.
   ```bash
   python3 .claude/skills/webtoon-storyboard/scripts/validate_storyboard.py _workspace/03_storyboard_panels.json --emit-panels
   ```
2. Workflow를 호출한다.
   ```
   Workflow({
     scriptPath: ".claude/skills/webtoon-orchestrator/scripts/draw-panels.js",
     args: { ws: "_workspace", panels: [ …위 출력… ], maxFixRounds: 2, episodeReview: true }
   })
   ```
   - `scriptPath`가 거부되면 파일 내용을 읽어 `script`로 전달한다.
   - 부분 수정 실행: `panels`에 대상 컷만 넣고 각 항목에 `fix_note`(사용자 요청 원문)를 붙인다. `episodeReview: false`로 둔다. 컷 수가 회차의 절반을 넘으면 `true`로 두고 `allPanelIds`에 전체 컷 id를 넣는다.
   - 사용자가 "꼼꼼히", "최고 품질"을 요청하면 `maxFixRounds: 3`.
3. 반환된 `runId`와 스크립트 경로를 `_workspace/run_meta.json`에 기록하고 완료 알림을 기다린다. 알림 전에 결과를 단정하지 않는다.

**스크립트 구조:**
- `작화`: `pipeline(panels, 작화(또는 요청수정), 검수→수정 반복)` — 컷마다 독립 진행, 작화 에이전트 오류 시 1회 재시도
- `컷 검수`: `webtoon-reviewer`가 PASS/FIX/REDO 판정, PASS가 아니면 `webtoon-panel-artist`가 수정, 최대 `maxFixRounds`회
- `통합 검수`(동기화 장벽): 전체 컷 PNG를 순서대로 보는 opus 검수 1회
- `보완`: 통합 검수의 `major` 지적 컷만 1회 수정 + 재검수
- 반환값: `{ panels[{id,status,score,rounds,unresolved,issues,artist_notes}], dropped, unresolved, episode, fixes }`

### 5단계: 조립·보고

1. 워크플로 반환값을 `_workspace/05_reviewer_panels.json`에, `episode`를 사람이 읽기 좋게 `_workspace/06_reviewer_episode.md`에 저장한다. 부분 수정 실행이면 기존 파일의 해당 컷 항목만 갱신한다.
2. 뷰어를 만든다.
   ```bash
   python3 .claude/skills/webtoon-orchestrator/scripts/build_viewer.py \
     --storyboard _workspace/03_storyboard_panels.json \
     --panels-dir _workspace/04_artist_panels --out-dir output/{slug}/ep{NN:02d}
   ```
3. 뷰어 첫 화면을 렌더링해 직접 확인한다(선택이지만 권장).
   ```bash
   python3 .claude/skills/webtoon-svg-panel/scripts/panel_tool.py render --svg output/{slug}/ep01/panels/p01.svg --png _workspace/preview_p01.png
   ```
4. 사용자에게 보고한다.
   - 결과 파일 경로(`output/{slug}/ep01/index.html`), 컷 수, 총 세로 길이
   - 컷별 상태 요약(PASS / 미해결과 이유), 통합 검수 총평과 점수
   - 미해결·누락 컷이 있으면 반드시 명시(숨기지 않는다)
   - 콘티 개선 제안(검수자·작화가 `notes`에서 모은 것) 중 주요 2~3개
   - 다음에 할 수 있는 요청 예: "5번 컷 다시", "다음 화", "웹에 공유할 페이지로 게시"

## 오류 처리

| 상황 | 대응 |
| --- | --- |
| 1·2단계 에이전트 실패 | 한 번 다시 호출한다. 다시 실패하면 사용자에게 알리고 멈춘다(이후 단계가 모두 이 산출물에 의존한다) |
| 콘티·라이브러리 검증 실패 | 오류 목록을 담아 해당 에이전트를 한 번 다시 호출한다. 그래도 실패하면 메인이 오류를 직접 고칠 수 있는지 보고, 형식 오류(필드명·범위)만 직접 고친다 |
| 워크플로에서 컷 일부 누락(`dropped`)·미해결(`unresolved`) | 뷰어는 누락 컷을 자리 표시 상자로 넣는다. 보고서에 컷 id와 이유를 적고, "해당 컷만 다시"를 제안한다 |
| 미해결 컷이 전체의 50% 이상 | 작화 품질 문제가 아니라 콘티·라이브러리 문제일 가능성이 크다. 검수 issue를 범주별로 집계해 사용자에게 보여 주고 콘티 단순화나 라이브러리 수정을 제안한다 |
| 워크플로 전체 실패 | `journal.jsonl`에서 실제 반환값을 확인하고, 원인을 고친 뒤 `resumeFromRunId`로 재개한다 |
| 사용량 한도·인증 만료·권한 거부 | 재시도·재개하지 않는다. `_workspace/04_artist_panels/png/`에서 실제로 완성된 컷을 직접 확인해 `_workspace/missing.md`에 남은 컷을 기록하고, 한도가 풀리는 시각과 함께 보고한다. 원인이 풀리면 `resumeFromRunId`로 이어 간다. 에이전트의 판정을 추측해 채우지 않는다 |
| PNG 렌더링 불가(Chrome 없음) | `CHROME_PATH` 지정을 안내한다. macOS에서는 `qlmanage`로 자동 대체된다 |
| 검수 의견과 작화가 메모가 충돌 | 둘 다 지우지 않고 출처와 함께 `06_reviewer_episode.md`에 나란히 적는다 |

## 테스트 시나리오

### 정상 흐름
1. 요청: "고양이 카페에서 일하는 신입 알바생의 첫날을 일상 개그 웹툰으로 만들어줘."
2. 1단계: 작가가 slug `cat-cafe-first-day`, 인물 `mina`, `boss`, 장면 3개 대본 작성.
3. 2단계: 아트디렉터(치비 화풍, 전체 세트 2명 × 15개 + 소품)와 콘티 작가(12컷) 병렬 완료, 두 검증 모두 `ok:true`.
4. 3단계: 요약표와 캐릭터 시트로 승인.
5. 4단계: 12컷 작화, 3컷이 FIX 1회 후 PASS, 통합 검수 major 1건 보완.
6. 결과: `output/cat-cafe-first-day/ep01/index.html`, `missing: []`.

### 오류 흐름 — 컷 미해결
1. 4단계에서 p07이 REDO 판정을 2회 받고 미해결로 끝난다.
2. 반환값 `unresolved: ["p07"]` → 뷰어는 p07 컴파일본이 있으면 그대로 넣는다(없으면 자리 표시).
3. 보고서: "p07 미해결 — 검수 지적: 두 인물이 겹쳐 누가 말하는지 불분명. 콘티를 두 컷으로 나누는 방안 제안."
4. 사용자가 "7번 컷만 다시, 두 사람을 좌우로 떨어뜨려"라고 하면 `panels: [{id:"p07", …, fix_note:"…"}]`, `episodeReview: false`로 4단계만 실행한다.

### 오류 흐름 — 캐릭터 외형 변경
1. 사용자: "미나 머리를 빨간 단발로 바꿔줘."
2. 아트디렉터 수정 → `check-library` 통과 → 재컴파일 루프 실행 → 모든 컷 PNG 갱신.
3. 미나가 나오는 컷 PNG 2~3개를 열어 반영을 확인한 뒤 뷰어를 다시 만든다.
