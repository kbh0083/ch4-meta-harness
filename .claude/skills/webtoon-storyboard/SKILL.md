---
name: webtoon-storyboard
description: "웹툰 대본을 세로 스크롤 컷 단위의 콘티(컷 크기, 간격, 샷, 앵글, 인물 배치·표정, 대사, 효과음)로 분할해 JSON으로 작성하는 방법. 콘티, 컷 분할, 컷 연출, 스토리보드, 컷 추가·삭제·순서 변경이 필요할 때 사용한다. 대본 작성은 webtoon-story, 작화는 webtoon-svg-panel이 맡는다."
---

# 웹툰 콘티(컷 분할)

대본을 작화가가 바로 그릴 수 있는 컷 목록으로 바꾼다. 작화가는 컷 하나만 보고 그리므로, 각 컷 항목은 앞뒤 컷을 읽지 않아도 그릴 수 있을 만큼 구체적이어야 한다.

## 세로 스크롤 연출 원칙

- **컷 높이 = 머무는 시간**: 감정의 정점, 장소 소개, 반전 컷은 길게(1000~1600). 빠른 대화·리액션은 짧게(500~700).
- **간격(`gap_after`) = 시간 경과**: 같은 순간의 연속 동작은 20~40, 일반 전환은 60~120, 장면 전환·시간 경과·반전 직전 긴장은 200~400.
- **샷 변화**: 같은 샷을 3컷 이상 연속으로 쓰지 않는다. 장면 첫 컷은 establishing 또는 long으로 장소를 보여 준다.
- **반전·펀치라인은 스크롤 아래에 숨긴다**: 반전 직전 컷 뒤에 긴 간격을 두어 독자가 스크롤해야 보이게 한다.
- **180도 규칙**: 장면 안에서 인물의 좌우 위치(`position`)를 유지한다.
- **말풍선 수**: 한 컷에 3개 이하. 대사가 많으면 컷을 나눈다.
- **그리기 쉬운 컷 설계**: 인물 3명 이하, 손을 크게 보여 주는 컷과 복잡한 원근은 피한다. 액션은 결과 컷 + 효과음으로 표현한다.

## 인물 크기는 숫자가 아니라 샷으로 정한다

콘티 작가는 아트디렉터와 동시에 일하므로 아트 바이블(키 비율, 머리:몸 비율)을 볼 수 없다. 따라서 바이블이 정할 값을 숫자로 적지 않는다. 첫 실행에서 콘티의 "전신인데 머리 높이 650", "만수가 머리 하나 더 큰데 머리 높이 280 > 220" 같은 숫자가 샷·바이블과 충돌했고, 작화가마다 다르게 해석했다.

- 인물 크기는 `shot`과 `size`(`small`/`medium`/`large`, 같은 샷 안에서의 상대 강조)로만 표현한다. 작화가는 `webtoon-svg-panel` 스킬의 「샷별 인물 크기」 표와 바이블 키 비율로 실제 크기를 계산한다.
- 인물 사이 키 차이(누가 더 큰가)는 적지 않는다. 바이블이 정한다.
- `composition`에는 콘티가 정할 수 있는 것만 숫자로 적는다: 화면 영역(왼쪽 1/3, x 약 200), 바닥선·발끝 높이, 말풍선 영역, 소품 위치, 시선 방향.

## 산출물

1. `_workspace/03_storyboard_panels.json` — 작화와 검증이 읽는 정본
2. `_workspace/03_storyboard_panels.md` — 사람이 승인용으로 읽는 요약표(컷 id, 높이, 샷, 내용 한 줄, 대사)

### JSON 구조

```json
{
  "title": "작품 제목",
  "slug": "cat-cafe-secret",
  "genre": "일상 개그",
  "episode": 1,
  "episode_title": "1화 제목",
  "width": 800,
  "page_bg": "#ffffff",
  "characters": [{ "id": "mina", "name": "김미나" }],
  "panels": [
    {
      "id": "p01",
      "scene": "S1",
      "height": 1100,
      "gap_after": 80,
      "shot": "establishing",
      "angle": "high",
      "setting": "비 오는 저녁, 골목 끝 작은 고양이 카페 외관. 노란 조명이 새어 나옴",
      "time_of_day": "evening",
      "characters": [
        { "id": "mina", "expression": "surprised", "pose": "우산을 들고 서 있음",
          "facing": "right", "position": "left-bottom", "size": "small", "variant": "wet" }
      ],
      "action": "미나가 카페 간판을 올려다본다",
      "composition": "카페가 화면 위 2/3, 미나는 왼쪽 아래 작게. 빗줄기 사선",
      "dialogue": [
        { "speaker": "mina", "type": "thought", "text": "이런 데 카페가 있었나?" }
      ],
      "sfx": [{ "text": "쏴아아", "style": "가늘고 길게, 빗줄기 방향" }],
      "mood": "호기심, 약간 으스스",
      "palette_hint": "남색 하늘, 노란 창문 빛",
      "notes": "다음 컷에서 문을 연다"
    }
  ]
}
```

### 필드 규칙(검증 스크립트가 확인)

| 필드 | 규칙 |
| --- | --- |
| `id` | `p01`부터 순서대로 |
| `height` | 400~2000 정수 |
| `gap_after` | 0~600 정수 |
| `shot` | `establishing`, `long`, `full`, `medium`, `closeup`, `extreme-closeup`, `insert` |
| `angle` | `eye`, `high`, `low`, `bird`, `worm`, `dutch` |
| `characters[].id` | 최상위 `characters`에 있는 id |
| `characters[].expression` | `neutral`, `happy`, `sad`, `angry`, `surprised`, `embarrassed` 중 하나. 미묘한 감정은 `pose`·`action`에 서술 |
| `characters[].facing` | `left`, `right`, `front`, `back`. 인물이 **화면 안에서** 보는 방향. 대화 상대를 보는 인물은 `left`/`right`로 적는다 — 라이브러리의 3/4 측면 표정으로 그려진다 |
| `characters[].variant` | 선택. 대본 「외형 변화」 표의 상태 이름. 그 상태가 유지되는 **모든** 컷에 빠짐없이 붙인다 |
| `dialogue[].type` | `speech`, `thought`, `shout`, `whisper`, `narration`, `caption` |
| `dialogue[].speaker` | 대사·속마음·외침·속삭임이면 인물 id. 내레이션·캡션은 생략 가능 |
| `setting`, `action`, `composition` | 비워 두지 않는다 |

대사 문자열은 대본과 같게 옮긴다. 작화 검증이 콘티 문자열과 컷 속 글자를 한 글자씩 대조하기 때문이다. 대본의 대사를 고쳐야 하면 콘티에서 고치고 `notes`에 이유를 적는다.

## 검증

```bash
python3 .claude/skills/webtoon-storyboard/scripts/validate_storyboard.py _workspace/03_storyboard_panels.json
```

`ok:false`면 고친다. `warnings`(컷 수, 긴 대사, 말풍선 과다)는 연출상 의도라면 `notes`에 이유를 남기고 유지해도 된다.

## 자기 점검

- [ ] 대본의 모든 대사가 빠짐없이 어느 컷엔가 들어갔다.
- [ ] 첫 컷이 장소·인물을 보여 주고, 마지막 컷이 대본의 결말을 담는다.
- [ ] 같은 샷이 3컷 이상 연속되지 않는다.
- [ ] 반전 직전에 긴 간격이 있다.
- [ ] 각 컷의 `composition`만 읽어도 인물 위치와 크기를 정할 수 있다.
- [ ] 대본 「외형 변화」 표의 상태가 시작 장면부터 끝까지 해당 인물의 모든 컷에 `variant`로 붙어 있다. 작화가는 컷 하나만 보고 그리므로, 한 컷이라도 빠지면 그 컷만 원래 모습으로 돌아간다.

## 수정 요청을 받았을 때

컷을 추가·삭제하면 이후 id가 모두 밀린다. 이미 작화를 시작했다면 id를 다시 매기기 전에 영향을 받는 컷 목록을 보고한다. 컷 내용만 고칠 때는 해당 항목만 수정하고, 수정한 컷 id를 보고 첫 줄에 적는다.
