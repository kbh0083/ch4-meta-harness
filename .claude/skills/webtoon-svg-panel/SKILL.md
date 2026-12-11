---
name: webtoon-svg-panel
description: "웹툰 콘티의 컷 하나를 SVG 코드로 작화하고 말풍선·효과음까지 식자한 뒤, 캐릭터 라이브러리 인라인·검증·PNG 렌더링으로 마무리하는 방법. 웹툰 컷 작화, 컷 수정, 말풍선 배치, SVG 컷 검증·렌더링이 필요할 때 사용한다. 회차 전체 제작 흐름은 webtoon-orchestrator, 캐릭터 라이브러리 제작은 webtoon-art-bible이 맡는다."
---

# 웹툰 컷 SVG 작화

컷 하나를 `800 × height` 크기의 독립 SVG로 그린다. 캐릭터는 아트 라이브러리의 심볼을 `<use>`로 불러와 회차 내내 같은 얼굴과 색을 유지하고, 배경·몸 동작·소품·효과는 컷마다 직접 그린다.

## 작업 순서

1. **읽기**: 콘티 JSON에서 해당 컷 항목, 아트 바이블(`02_artdir_bible.md`), 라이브러리(`02_artdir_library.svg`)의 심볼 목록을 읽는다. 앞뒤 컷의 콘티도 훑어 인물 위치와 시선 방향을 맞춘다.
2. **배치 스케치(머릿속)**: 그리기 전에 레이어별 좌표를 정한다. 말풍선이 들어갈 자리를 먼저 비워 두어야 인물 얼굴을 가리지 않는다.
3. **원본 작성**: `_workspace/04_artist_panels/src/{id}.svg`에 쓴다.
4. **컴파일·검증·렌더링**: 아래 명령 한 번으로 처리한다.
   ```bash
   python3 .claude/skills/webtoon-svg-panel/scripts/panel_tool.py all \
     --src _workspace/04_artist_panels/src/{id}.svg \
     --library _workspace/02_artdir_library.svg \
     --out _workspace/04_artist_panels/{id}.svg \
     --png _workspace/04_artist_panels/png/{id}.png \
     --storyboard _workspace/03_storyboard_panels.json --panel {id}
   ```
   `ok:false`면 `errors`를 고치고 다시 실행한다. `warnings`도 가능하면 해결한다.
5. **자기 점검**: Read 도구로 PNG를 직접 보고 아래 「자기 점검표」를 확인한다. 코드만 보고 완성됐다고 판단하지 않는다. 좌표 실수는 그림을 봐야만 드러난다.
6. 문제를 고칠 때는 Edit로 원본의 해당 부분만 고친 뒤 4단계를 다시 실행한다. 자기 수정은 최대 3회로 제한한다.

## 캔버스와 파일 규칙

- 루트: `<svg xmlns="http://www.w3.org/2000/svg" width="800" height="{콘티 height}" viewBox="0 0 800 {height}" font-family="Apple SD Gothic Neo, Noto Sans KR, Malgun Gothic, sans-serif">`
- 금지: `<image>`, `<script>`, `<foreignObject>`, 외부 URL, 래스터 데이터. 검증 스크립트가 오류로 처리한다.
- 컷 전용 id에는 컷 접두어를 붙인다(예: `p03-sky`). 라이브러리 id(`chr-`, `bg-`, `prop-`, `fx-`)와 겹치지 않게 하기 위해서다.
- 라이브러리 심볼은 `<defs>`에 복사하지 말고 `<use href="#...">`로 참조만 한다. compile 단계가 필요한 정의만 자동으로 넣는다.

## 레이어 순서

문서 순서가 곧 그리는 순서다. 아래 그룹 id를 그대로 쓰면 검수자와 수정 담당이 위치를 바로 찾는다.

```xml
<g id="bg">…</g>          <!-- 배경: 하늘, 벽, 바닥, 원경 -->
<g id="mid">…</g>         <!-- 소품, 가구, 중경 -->
<g id="chars">…</g>       <!-- 인물 -->
<g id="fx">…</g>          <!-- 집중선, 땀방울, 반짝임 -->
<g id="lettering">…</g>   <!-- 말풍선, 내레이션 박스, 효과음 -->
```

## 캐릭터 배치

라이브러리 심볼은 아트 바이블의 좌표 규약을 따른다.

- 머리와 표정: viewBox `0 0 200 200`. 같은 `x, y, width, height`로 겹쳐 놓으면 표정이 정확히 얹힌다.
- 몸 `chr-{id}-body-stand`: viewBox `0 0 200 400`. 머리 상자의 `y + 0.85 × 머리 높이`에 몸 상자의 위쪽을 맞춘다.

**콘티 `facing` → 사용할 심볼.** 방향과 표정을 둘 다 지킨다. 둘 중 하나를 버려야 하는 상황은 라이브러리 결함이므로 `notes`에 보고한다.

| facing | 머리 | 표정 | 배치 |
| --- | --- | --- | --- |
| `front` | `head-front` | `face-{expr}` | 그대로 |
| `left` | `head-3q` | `face3q-{expr}` | 그대로 |
| `right` | `head-3q` | `face3q-{expr}` | 인물 그룹 전체를 `scale(-1,1)`로 반전 (`head-3q-r`가 있으면 반전 없이 그것을 쓴다) |
| `back` | `head-back`(있으면) | 없음 | 없으면 `head-front`에 뒷머리를 덧그리고 `notes`에 적는다 |

완전한 옆모습이 필요한 원경·실루엣 컷에만 `head-side`(선택 심볼)를 쓴다.

**콘티 `variant`가 있으면** 머리를 `head-{front|3q}-{variant}`로 바꾼다(몸 변형 `body-stand-{variant}`가 있으면 몸도). 변형 심볼이 라이브러리에 없으면 원본 머리를 쓰고 `notes`에 "variant 심볼 없음"을 적는다. variant가 없는 컷에서 변형 심볼을 임의로 쓰지 않는다. 상태 연속성은 콘티가 정하기 때문이다.

```xml
<!-- 미나: 머리 높이 240, 화면 왼쪽, 정면(facing: front) -->
<g id="mina" transform="translate(120,260)">
  <use href="#chr-mina-body-stand" x="0" y="204" width="240" height="480"/>
  <use href="#chr-mina-head-front" width="240" height="240"/>
  <use href="#chr-mina-face-happy" width="240" height="240"/>
</g>
<!-- 준호: 화면 오른쪽, 왼쪽(미나 쪽)을 봄(facing: left) — 3/4 측면 그대로 -->
<g id="junho" transform="translate(440,260)">
  <use href="#chr-junho-body-stand" x="0" y="204" width="240" height="480"/>
  <use href="#chr-junho-head-3q" width="240" height="240"/>
  <use href="#chr-junho-face3q-surprised" width="240" height="240"/>
</g>
<!-- facing: right — 같은 3/4 세트를 그룹째 반전. translate x는 반전 후 그룹의 오른쪽 끝 -->
<g transform="translate(360,260) scale(-1,1)">…</g>
```

- `body-stand`가 아닌 자세(앉기, 달리기, 손짓)는 바이블의 의상 색·비율을 따라 직접 그린다. 머리와 표정은 항상 라이브러리 심볼을 쓴다. 얼굴이 컷마다 달라지는 것이 SVG 웹툰에서 가장 눈에 띄는 결함이기 때문이다.
- 클로즈업은 머리 심볼을 크게(예: width 600) 놓고 캔버스 밖으로 일부 잘려도 된다. 캐릭터가 누구인지 알아볼 수 있으면 된다.

## 샷별 인물 크기(머리 높이 기준, 캔버스 폭 800)

인물 크기는 콘티의 `shot`·`size`와 아래 표로 정하고, 인물 사이 크기는 바이블의 키 비율로 맞춘다. 콘티 `composition`에 머리 크기 숫자가 있어도 이 표·바이블과 충돌하면 표·바이블을 따르고 `notes`에 적는다. 크기 기준은 바이블이 정본이기 때문이다.

| shot | 머리 높이 | 비고 |
| --- | --- | --- |
| establishing / long | 40~90 | 배경이 주인공. 장소를 한눈에 보여 준다 |
| full | 100~160 | 전신이 모두 보인다 |
| medium | 180~280 | 허리 위. 대화 컷의 기본 |
| closeup | 350~550 | 얼굴 중심, 몸은 어깨까지 |
| extreme-closeup | 600 이상 | 눈·입 등 일부. 캔버스 밖으로 잘라도 된다 |
| insert | 인물 없음 | 소품·손·화면 등 사물 강조 |

## 식자(말풍선·효과음)

- **읽는 순서**: 위에서 아래, 같은 높이면 왼쪽에서 오른쪽. 콘티 `dialogue` 순서대로 배치한다.
- **글자**: 대사 26~30px, 내레이션 22~26px, 외침 34px 이상 굵게. 18px 미만은 모바일에서 읽기 어렵다.
- **줄바꿈**: SVG는 자동 줄바꿈이 없다. 한 줄 12자 안팎에서 `<tspan x="{중심}" dy="1.3em">`으로 직접 나눈다. 의미 단위(어절)로 끊는다.
- **풍선 크기 계산**: 한글 한 글자 폭 ≈ 글자 크기. 가로 반지름 ≥ (가장 긴 줄 글자 수 × 글자 크기) / 2 + 30, 세로 반지름 ≥ (줄 수 × 1.3 × 글자 크기) / 2 + 24. 계산 없이 그리면 글자가 풍선 밖으로 나간다.
- **풍선 모양**: 바이블의 말풍선 규격을 따른다. 기본은 아래와 같다.
  - speech: 흰 타원 + 검은 테두리 3px + 화자 입 쪽을 향하는 꼬리
  - thought: 구름 모양 또는 점선 테두리 + 작은 원 꼬리
  - shout: 뾰족한 폭발형 테두리, 굵은 글씨
  - whisper: 점선 테두리, 작은 글씨
  - narration / caption: 모서리를 둥글린 사각형, 바이블의 내레이션 색
- **꼬리**: 꼬리 끝은 화자의 입에서 40~80px 떨어진 곳을 가리킨다. 화자가 화면 밖에 있으면 꼬리를 캔버스 가장자리로 뺀다.
- **효과음(sfx)**: 컷 그림의 일부처럼 크게 쓰고 `transform="rotate(-8 …)"` 등으로 기울인다. 굵은 외곽선은 `stroke`와 `paint-order="stroke"`로 처리한다.
- 콘티의 대사·효과음 문자열은 띄어쓰기를 빼고 한 글자도 바꾸지 않는다. 검증 스크립트가 문자열을 대조한다. 문장을 고쳐야 한다고 판단하면 바꾸지 말고 `notes`에 제안으로 남긴다.

## 연출 원칙

- **화면 중심을 비운다**: 주요 피사체는 3분할선 근처에 둔다. 세로로 긴 컷은 위쪽에 말풍선, 아래쪽에 인물을 두면 스크롤 흐름이 자연스럽다.
- **180도 규칙**: 같은 장면에서 대화하는 두 인물의 좌우 위치를 바꾸지 않는다. 앞 컷의 배치를 확인한다.
- **배경 생략**: 감정 컷(closeup 이상)은 배경을 단색·그라데이션·집중선으로 단순화한다. 장소 설명은 establishing 컷에서 이미 했다.
- **깊이**: 원경일수록 채도와 대비를 낮춘다. 바닥선을 하나 그어 인물이 떠 보이지 않게 한다.
- **분량**: 원본 SVG는 대략 30KB 이하로 유지한다. 반복 요소(나무, 창문, 군중)는 컷 안에서 `<symbol>`로 정의해 재사용한다.

## 자기 점검표(PNG를 보고 확인)

- [ ] 콘티의 인물·표정·방향·자세·행동이 모두 보인다.
- [ ] 얼굴이 라이브러리 심볼이며 표정이 콘티와 같다.
- [ ] 글자가 모두 풍선 안에 있고 잘리거나 겹치지 않는다.
- [ ] 말풍선이 얼굴을 가리지 않고, 꼬리가 올바른 화자를 가리킨다.
- [ ] 의도하지 않은 빈 영역, 캔버스 밖으로 나간 요소, 어긋난 팔다리가 없다.
- [ ] 바닥선·원근이 어색하지 않다.

## 수정 요청을 받았을 때

수정 지시(`fix_instructions` 또는 사용자 메모)가 있으면 기존 원본을 읽고 지적된 부분만 Edit로 고친다. 처음부터 다시 그리면 이미 통과한 요소까지 달라진다. REDO 판정이거나 구도 자체가 틀렸을 때만 새로 그린다.

## 도구 레퍼런스

`scripts/panel_tool.py`의 하위 명령:

| 명령 | 용도 |
| --- | --- |
| `all` | compile → validate → render를 한 번에 실행(기본) |
| `compile` | 원본이 참조하는 라이브러리 정의를 `<defs>`에 인라인(간접 참조 포함) |
| `validate` | 크기·viewBox·참조·금지 요소·한글 글꼴·글자 크기·콘티 텍스트 대조 |
| `render` | Chrome 헤드리스(없으면 macOS `qlmanage`)로 PNG 생성 |
| `check-library` | 라이브러리의 필수 심볼과 이름 규칙 점검, 미리보기 PNG 생성 |
