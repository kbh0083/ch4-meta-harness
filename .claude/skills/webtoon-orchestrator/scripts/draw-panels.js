export const meta = {
  name: 'webtoon-draw-panels',
  description: '웹툰 콘티의 컷마다 SVG 작화 → 컷 검수 → 최대 2회 수정을 진행하고, 회차 통합 검수 후 중대 문제가 있는 컷만 보완한다',
  whenToUse: 'webtoon-orchestrator 스킬의 작화 단계. 콘티(03_storyboard_panels.json)와 캐릭터 라이브러리가 준비된 뒤 실행한다.',
  phases: [
    { title: '작화', detail: '컷마다 SVG를 그리고 컴파일·검증·렌더링한다' },
    { title: '컷 검수', detail: 'PNG를 콘티와 대조해 PASS/FIX/REDO로 판정하고 최대 2회 수정한다' },
    { title: '통합 검수', detail: '모든 컷을 순서대로 보고 연속성·리듬·이야기 전달을 점검한다' },
    { title: '보완', detail: '통합 검수에서 중대 문제로 지적된 컷만 1회 수정한다' },
  ],
}

// args 형식
// {
//   ws: '_workspace',                         // 작업 디렉터리(상대 경로)
//   panels: [{ id: 'p01', height: 1100, texts: 2, fix_note?: '사용자 수정 메모' }],
//   maxFixRounds: 2,                          // 컷 검수 후 수정 최대 횟수
//   episodeReview: true,                      // 통합 검수 실행 여부(부분 수정 실행에서는 false 가능)
//   allPanelIds: ['p01', …]                   // 통합 검수가 볼 전체 컷 순서(생략 시 panels의 id)
// }

const ws = (args && args.ws) || '_workspace'
const panels = (args && args.panels) || []
const maxFix = args && Number.isInteger(args.maxFixRounds) ? args.maxFixRounds : 2
const runEpisodeReview = !(args && args.episodeReview === false)
const allIds = (args && args.allPanelIds) || panels.map(p => p.id)

if (!panels.length) return { error: 'args.panels가 비어 있습니다.', results: [] }

const SB = `${ws}/03_storyboard_panels.json`
const BIBLE = `${ws}/02_artdir_bible.md`
const LIB = `${ws}/02_artdir_library.svg`
const SHEET = `${ws}/02_artdir_library.png`
const src = id => `${ws}/04_artist_panels/src/${id}.svg`
const png = id => `${ws}/04_artist_panels/png/${id}.png`
const toolCmd = id =>
  `python3 .claude/skills/webtoon-svg-panel/scripts/panel_tool.py all --src ${src(id)} --library ${LIB} ` +
  `--out ${ws}/04_artist_panels/${id}.svg --png ${png(id)} --storyboard ${SB} --panel ${id}`

const ART = {
  type: 'object',
  required: ['panel_id', 'status', 'validate_ok', 'notes'],
  properties: {
    panel_id: { type: 'string' },
    status: { type: 'string', enum: ['done', 'failed'] },
    src: { type: 'string' },
    compiled: { type: 'string' },
    png: { type: 'string' },
    validate_ok: { type: 'boolean' },
    warnings: { type: 'array', items: { type: 'string' } },
    notes: { type: 'string' },
  },
}
const VERDICT = {
  type: 'object',
  required: ['panel_id', 'status', 'score', 'issues', 'fix_instructions'],
  properties: {
    panel_id: { type: 'string' },
    status: { type: 'string', enum: ['PASS', 'FIX', 'REDO'] },
    score: { type: 'integer', minimum: 1, maximum: 5 },
    issues: {
      type: 'array',
      items: {
        type: 'object',
        required: ['category', 'severity', 'detail'],
        properties: {
          category: { type: 'string', enum: ['storyboard', 'character', 'lettering', 'drawing', 'staging'] },
          severity: { type: 'string', enum: ['major', 'minor'] },
          detail: { type: 'string' },
        },
      },
    },
    fix_instructions: { type: 'string' },
  },
}
const EPISODE = {
  type: 'object',
  required: ['overall', 'score', 'summary', 'panel_issues'],
  properties: {
    overall: { type: 'string', enum: ['PASS', 'NEEDS_FIX'] },
    score: { type: 'integer', minimum: 1, maximum: 5 },
    summary: { type: 'string' },
    panel_issues: {
      type: 'array',
      items: {
        type: 'object',
        required: ['panel_id', 'severity', 'detail', 'fix_instructions'],
        properties: {
          panel_id: { type: 'string' },
          severity: { type: 'string', enum: ['major', 'minor'] },
          detail: { type: 'string' },
          fix_instructions: { type: 'string' },
        },
      },
    },
    strengths: { type: 'array', items: { type: 'string' } },
  },
}

const common = id =>
  `- 콘티: ${SB} 의 "${id}" 항목(같은 장면의 앞뒤 컷도 참고)\n` +
  `- 아트 바이블: ${BIBLE}\n- 캐릭터 라이브러리: ${LIB} (캐릭터 시트 PNG: ${SHEET})\n` +
  `- 원본 경로: ${src(id)}\n- 완료 전 반드시 실행: ${toolCmd(id)}\n` +
  `- 실행 후 ${png(id)} 를 Read로 직접 보고 확인한다.`

function drawPrompt(p) {
  return `웹툰 컷 ${p.id}(높이 ${p.height}px)를 새로 작화하라. .claude/skills/webtoon-svg-panel/SKILL.md 를 먼저 읽고 따른다.\n${common(p.id)}\n` +
    `맡은 컷 파일 외에는 수정하지 않는다. 결과를 구조화 출력으로 반환한다.`
}
function fixPrompt(p, instructions, round, redo) {
  return `웹툰 컷 ${p.id}를 ${redo ? '처음부터 다시 그려라(REDO)' : '수정하라'} — ${round}. ` +
    `.claude/skills/webtoon-svg-panel/SKILL.md 의 「수정 요청을 받았을 때」를 따른다.\n${common(p.id)}\n` +
    `수정 지시:\n${instructions}\n` +
    (redo ? '' : '지적된 부분만 Edit로 고치고 이미 괜찮은 요소는 바꾸지 않는다.\n') +
    `결과를 구조화 출력으로 반환한다.`
}
function reviewPrompt(p, round, prev) {
  return `웹툰 컷 ${p.id}를 검수하라(검수 ${round + 1}회차). .claude/skills/webtoon-review/SKILL.md 의 「컷 검수」 기준을 따른다.\n` +
    `- 컷 PNG: ${png(p.id)}\n- 콘티: ${SB} 의 "${p.id}" 항목\n- 아트 바이블: ${BIBLE}\n- 캐릭터 시트: ${SHEET}\n` +
    (prev ? `이전 검수 지적(해결 여부를 먼저 확인): ${JSON.stringify(prev.issues)}\n` : '') +
    `결과를 구조화 출력으로 반환한다.`
}

// 에이전트 오류(null)면 한 번만 다시 시도한다. status:'failed'는 작화가가 판단한 실패이므로 재시도하지 않는다.
async function draw(p, prompt, label, phaseName) {
  const opts = { agentType: 'webtoon-panel-artist', label, phase: phaseName, schema: ART }
  const first = await agent(prompt, opts)
  if (first) return first
  log(`${label} 에이전트 오류 → 1회 재시도`)
  return agent(prompt + '\n(재시도: 이전 시도가 중단됐다. 원본 파일이 있으면 이어서 작업한다.)', { ...opts, label: `${label}(재시도)` })
}
// 판정 일관성 보정: PASS인데 중대 결함이 있거나 점수가 4 미만이면 FIX로 본다.
// (webtoon-review 스킬의 "점수 4 이상만 PASS" 규칙을 코드로 강제한다. 첫 실행에서 판정이 관대하게 쏠렸다.)
function normalize(v) {
  if (!v || v.status !== 'PASS') return v
  const majors = (v.issues || []).filter(i => i.severity === 'major')
  if (!majors.length && v.score >= 4) return v
  const why = majors.length ? `중대 결함 ${majors.length}건` : `점수 ${v.score}`
  log(`${v.panel_id}: PASS 판정이지만 ${why} → FIX로 보정`)
  const fallback = (majors.length ? majors : v.issues || []).map(i => `- [${i.category}] ${i.detail}`).join('\n')
  return { ...v, status: 'FIX', fix_instructions: v.fix_instructions || fallback }
}
const review = (p, round, prev, phaseName) =>
  agent(reviewPrompt(p, round, prev), { agentType: 'webtoon-reviewer', label: `검수${round + 1}:${p.id}`, phase: phaseName, schema: VERDICT })
    .then(normalize)

// 검수 → (FIX/REDO면) 수정 → 재검수를 maxRounds까지 반복
async function reviewLoop(art, p, maxRounds, phaseName, roundTag) {
  if (!art || art.status !== 'done') {
    return { id: p.id, art, verdict: null, rounds: 0, unresolved: true, reason: art ? art.notes : '작화 에이전트 실패' }
  }
  let verdict = await review(p, 0, null, phaseName)
  let rounds = 0
  while (verdict && verdict.status !== 'PASS' && rounds < maxRounds) {
    rounds++
    const fixed = await draw(p, fixPrompt(p, verdict.fix_instructions, `${roundTag}수정 ${rounds}회차`, verdict.status === 'REDO'),
      `${roundTag}수정${rounds}:${p.id}`, phaseName)
    if (!fixed || fixed.status !== 'done') {
      return { id: p.id, art: fixed, verdict, rounds, unresolved: true, reason: fixed ? fixed.notes : '수정 에이전트 실패' }
    }
    verdict = await review(p, rounds, verdict, phaseName)
  }
  return { id: p.id, art, verdict, rounds, unresolved: !verdict || verdict.status !== 'PASS' }
}

// ---------------------------------------------------------------- 작화 + 컷 검수
phase('작화')
log(`컷 ${panels.length}개 작화 시작(${panels.filter(p => p.fix_note).length}개는 수정 요청)`)
const results = (await pipeline(
  panels,
  p => p.fix_note
    ? draw(p, fixPrompt(p, p.fix_note, '사용자 요청', false), `요청수정:${p.id}`, '작화')
    : draw(p, drawPrompt(p), `작화:${p.id}`, '작화'),
  (art, p) => reviewLoop(art, p, maxFix, '컷 검수', ''),
))
const okResults = results.filter(Boolean)
const dropped = panels.length - okResults.length
if (dropped) log(`${dropped}개 컷이 파이프라인에서 누락됐습니다(에이전트 오류).`)
const unresolved = okResults.filter(r => r.unresolved).map(r => r.id)
log(`컷 검수 완료: PASS ${okResults.length - unresolved.length} / 미해결 ${unresolved.length}${unresolved.length ? ` (${unresolved.join(', ')})` : ''}`)

// ---------------------------------------------------------------- 통합 검수(동기화 장벽: 전체 컷을 비교해야 함)
let episode = null
let fixes = []
if (runEpisodeReview) {
  phase('통합 검수')
  episode = await agent(
    `웹툰 회차 전체를 통합 검수하라. .claude/skills/webtoon-review/SKILL.md 의 「회차 통합 검수」 기준을 따른다.\n` +
    `컷 PNG를 다음 순서대로 모두 Read로 보고 독자처럼 읽어라: ${allIds.map(png).join(', ')}\n` +
    `- 콘티: ${SB}\n- 아트 바이블: ${BIBLE}\n- 캐릭터 시트: ${SHEET}\n` +
    `컷 검수에서 미해결로 남은 컷: ${unresolved.join(', ') || '없음'}\n` +
    `수정이 필요한 것은 severity "major"로만 올린다. 결과를 구조화 출력으로 반환한다.`,
    { agentType: 'webtoon-reviewer', model: 'opus', effort: 'high', label: '통합 검수', phase: '통합 검수', schema: EPISODE },
  )
  if (!episode) log('통합 검수 에이전트가 결과를 반환하지 못했습니다. 보완 단계를 건너뜁니다.')

  // ---------------------------------------------------------------- 보완(중대 문제 컷만, 1회)
  const majors = episode ? episode.panel_issues.filter(i => i.severity === 'major') : []
  const byId = {}
  majors.forEach(i => { byId[i.panel_id] = (byId[i.panel_id] ? byId[i.panel_id] + '\n' : '') + i.fix_instructions })
  const targets = Object.keys(byId).map(id => ({ id, note: byId[id] }))
  if (targets.length) {
    phase('보완')
    log(`통합 검수 중대 문제 ${majors.length}건 → 컷 ${targets.length}개 보완`)
    fixes = (await pipeline(
      targets,
      t => draw({ id: t.id }, fixPrompt({ id: t.id }, t.note, '통합 검수 반영', false), `보완:${t.id}`, '보완'),
      (art, t) => reviewLoop(art, { id: t.id }, 1, '보완', '보완'),
    )).filter(Boolean)
    const still = fixes.filter(f => f.unresolved).map(f => f.id)
    if (still.length) log(`보완 후에도 미해결: ${still.join(', ')}`)
  }
}

return {
  panels: okResults.map(r => ({
    id: r.id, status: r.verdict ? r.verdict.status : 'NO_VERDICT', score: r.verdict ? r.verdict.score : null,
    rounds: r.rounds, unresolved: r.unresolved, reason: r.reason || '',
    issues: r.verdict ? r.verdict.issues : [], artist_notes: r.art ? r.art.notes : '',
  })),
  dropped,
  unresolved,
  episode,
  fixes: fixes.map(f => ({ id: f.id, status: f.verdict ? f.verdict.status : 'NO_VERDICT', unresolved: f.unresolved })),
}
