// The draft film: the same steps and the same 3D picture, with one line of text below. guide_film.py asks for one moment after the other and saves the pictures.
import { overview } from './motion.js'

const FLY = 1.1, LEAD = 0.3                                                   // the camera arrives first; then a part that waits at the start of its way is seen

/** All shots: {step, k, at, fly, wait, run, from, to, long}. k = -1 is the title of a step. Times in seconds. */
export function script(STEPS, fastener) {
  const shots = [], count = text => text.split(/\s+/).length
  let at = 0
  const add = q => { q.at = at; q.long = q.fly + q.wait + q.run; at += q.long; shots.push(q) }
  STEPS.forEach((s, step) => {
    add({ step, k: -1, fly: 0, wait: 1.5 + 0.18 * (count(s.title) + (s.warn[0] ? count(s.warn[0]) : 0)), run: 0, from: 0, to: 0 })
    s.do.forEach((d, k) => {
      const read = 0.7 + 0.24 * count(d.text), slow = d.moves.some(m => !fastener(m.parts[0])) ? 0.75 : 1       // large parts move slower than in the app
      const run = d.moves.length || d.tool ? (d.end - d.at - LEAD) / slow : 0
      add({ step, k, fly: FLY, wait: Math.max(read - FLY - run * 0.55, run ? 0.4 : 2), run, from: d.at, to: d.end })
    })
  })
  return { shots, long: at }
}

export const clock = t => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`

/** What an instruction needs in the hand: the numbers, and how many screws and nuts. Without an instruction: for the whole step. */
export function hands({ D, h, span, title, screw, nut }, s, d, where) {
  const wires = d ? wiresOf(s, d) : []
  if (wires.length) return [h('div', {}, h('b', {}, wires.length > 1 ? `${wires[0].id} to ${wires[wires.length - 1].id}` : wires[0].id), ' · ', where)]
  const list = d ? [...new Set(d.moves.flatMap(m => m.out ? [] : m.parts))] : s.need
  const out = [], big = list.filter(n => !screw(n) && !nut(n) && n !== 'USB cable'), soft = list.filter(n => D.nylon.includes(n)), metal = list.filter(n => screw(n) && !D.nylon.includes(n)), nuts = list.filter(n => nut(n))
  if (big.length) out.push(h('div', {}, h('b', {}, span(big)), big.length === 1 ? ` · ${title(big[0])}` : ''))
  if (metal.length) out.push(h('div', {}, h('b', {}, span(metal)), ` · ${metal.length} metal screw${metal.length > 1 ? 's' : ''}`))
  if (soft.length) out.push(h('div', {}, h('b', {}, span(soft)), ` · ${soft.length} nylon screw${soft.length > 1 ? 's' : ''}`))
  if (nuts.length) out.push(h('div', {}, h('b', {}, span(nuts)), ` · ${nuts.length} nut${nuts.length > 1 ? 's' : ''}`))
  return out.slice(0, 3)
}
/** The wires of an instruction: both of their ends are blue in its picture. */
export const wiresOf = (s, d) => d.kind === 'wire' ? s.wires.filter(w => d.blue.includes(w.za) && d.blue.includes(w.zb)) : []

/** Turns the page into a picture of the film. window.film.frame(t) draws one moment and says what it shows: the same answer means the same picture. */
export function film({ D, S, stage, h, paint, span, id, title, screw, nut }) {
  const { shots, long } = script(D.steps, n => screw(n) || nut(n)), $ = k => document.getElementById(k)
  const box = h('div', { id: 'caption' })
  document.body.classList.add('film')
  $('picture').after(box)
  stage.onframe = null
  let old = null
  const caption = q => {
    const s = D.steps[q.step], d = s.do[q.k]
    box.className = d ? '' : 'first'
    box.replaceChildren(h('div', { class: 'no' }, String(s.n)),
      h('div', { class: 'what' }, d ? d.text : s.title),
      h('div', { class: 'title' }, d ? `${s.title} · ${q.k + 1} of ${s.do.length}` : s.warn[0] ? `Careful: ${s.warn[0]}` : D.phases[s.phase]),
      h('div', { class: 'need' }, hands({ D, h, span, title, screw, nut }, s, d, 'see the list in the guide')),
      h('div', { class: 'bar', style: `width:${(q.at + q.long) / long * 100}%` }))
  }
  const frame = t => {
    const i = Math.max(shots.findLastIndex(q => t >= q.at - 1e-9), 0), q = shots[i], u = t - q.at
    const going = Math.min(u / FLY, 1), part = q.k < 0 ? 0 : u < q.fly + q.wait ? q.from + LEAD * going : Math.min(q.from + LEAD + (u - q.fly - q.wait) / (q.run || 1) * (q.to - q.from - LEAD), q.to)
    const s = D.steps[q.step], far = q.k <= 0 && overview(s), way = far ? { cams: [{ ...far, t: 0 }, { ...s.cams[0], t: FLY }] } : s
    const cam = q.k < 0 ? 0 : far ? FLY * going : Math.max(q.from + FLY * going, part), sign = `${i}|${cam.toFixed(3)}|${part.toFixed(3)}`
    if (sign === old) return sign
    old = sign
    if (S.film !== i) { S.film = i; S.step = q.step; caption(q) }
    Object.assign(S, { tab: 'build', t: part, playing: false, pick: null, explode: 0, wire: null })
    stage.resize()
    stage.flight = null
    stage.auto = false
    paint()
    stage.follow(way, cam)
    stage.draw()
    stage.dirty = false
    return sign
  }
  frame(0)
  window.film = { long, shots, frame, chapters: D.steps.map((s, i) => [shots.find(q => q.step === i).at, `${s.n}. ${s.title}`]) }
}
