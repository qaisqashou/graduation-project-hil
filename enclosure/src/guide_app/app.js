// The assembly guide: pages, buttons, lists and what the 3D picture shows. All facts come from the data that guide_build.py puts into the page.
import { Box3, direction, INK, middleOf, mul, point, shift, smooth, Stage, Vector3 } from './stage.js'
import { matrix, overview, widest } from './motion.js'
import { paper } from './paper.js'
import { clock, film, hands, script, wiresOf } from './film.js'

const D = JSON.parse(document.getElementById('data').textContent)
const $ = id => document.getElementById(id)
export function h(tag, props = {}, ...inside) {
  const e = document.createElement(tag)
  for (const [k, v] of Object.entries(props || {})) {
    if (v === undefined || v === null || v === false) continue
    if (k.startsWith('on')) e[k] = v
    else if (k === 'class') e.className = v
    else if (k === 'style') e.style.cssText = v
    else if (k === 'value' || (k in e && typeof v !== 'string')) e[k] = v
    else e.setAttribute(k, v === true ? '' : v)
  }
  e.append(...inside.flat(3).filter(q => q !== undefined && q !== null && q !== false))
  return e
}

// ------------------------------------------------------------------ what we know about a part
const STEPS = D.steps, NAMES = Object.keys(D.ids), BY_ID = { ...Object.fromEntries(NAMES.filter(n => n !== 'USB cable').map(n => [D.ids[n], n])), ...D.more }
const LOOSE = new Set(D.kinds.filter(k => k.loose).flatMap(k => k.parts))             // things without a fixed place in the box: cable clips, their screws, the 5 V jack
const KEY = Object.fromEntries(STEPS.map((s, i) => [s.key, i]))
const screw = n => / screw/.test(n), nut = n => / nut/.test(n) && n !== 'gland nut', fastener = n => screw(n) || nut(n)
const id = n => D.ids[n] || '', kindOf = n => D.kinds[D.kindOf[n === 'USB cable' ? 'USB plug' : n]], title = n => (kindOf(n) ? kindOf(n).name : n)
const group = n => id(n)[0], GROUPS = { P: 'Printed parts', E: 'Electronics', S: 'Screws', N: 'Nuts', A: 'Accessories' }
/** Where a part is put in: {step, part of the step, last part of the step that still moves it alone}. */
const HOME = {}
STEPS.forEach((s, i) => {
  if (s.key === 'photos' || s.key === 'drill') return
  s.do.forEach((d, k) => d.moves.forEach(m => { if (!m.out && m.parts.length < 40) m.parts.forEach(n => { HOME[n] = HOME[n] || { step: i, at: k, move: m } }) }))
  s.base.forEach(n => { HOME[n] = HOME[n] || { step: i, at: 0 } })
})
for (const k of D.kinds) if (k.loose) k.parts.forEach(n => { HOME[n] = { step: KEY[k.loose[0]], at: k.loose[1] } })
for (const [n, q] of Object.entries(HOME)) { q.last = q.at; while (q.move && (STEPS[q.step].do[q.last + 1] || { moves: [] }).moves.some(m => m.parts.length === q.move.parts.length && m.parts.includes(n))) q.last++ }
/** Plays from the moment when a part comes until it sits. */
function goesIn(n) { const q = HOME[n]; go(q.step, q.at, { play: true }); S.until = STEPS[q.step].do[q.last].end }
const sizes = n => { const q = D.parts[n]; return q.high.map((v, i) => v - q.low[i]).sort((a, b) => b - a) }
const mm = v => String(Math.round(v * 10) / 10)
/** Number of a nut -> the screw that ends in it. */
const TAKES = Object.fromEntries(Object.entries(D.screws).map(([n, q]) => [(q[2].match(/^nut (N\d+)$/) || [])[1], n]).filter(q => q[0]))
/** S13, S14, S15 -> S13 to S15 */
function span(list) {
  const q = list.map(id).filter((v, i, a) => a.indexOf(v) === i).sort(), out = []
  for (const v of q) { const last = out[out.length - 1]; if (last && last[1].slice(0, 1) === v[0] && +v.slice(1) === +last[1].slice(1) + 1) last[1] = v; else out.push([v, v]) }
  return out.map(([a, b]) => a === b ? a : +b.slice(1) - +a.slice(1) === 1 ? `${a}, ${b}` : `${a} to ${b}`).join(', ')
}

/** Every tool of the build, with the steps that need it. */
const TOOLS = Object.entries(STEPS.reduce((q, s) => { for (const t of s.tools) if (t !== 'Your hands') (q[t] = q[t] || []).push(s.n); return q }, {}))

// ------------------------------------------------------------------ what the browser keeps
const SAVE = 'hil-box-assembly-guide', CLEAN = { version: 1, done: {}, checks: {}, labels: {}, wires: {}, notes: {}, answers: {}, at: { step: 0, do: 0 }, set: { numbers: true, play: true, others: 1, speed: 1 } }
let kept = structuredClone(CLEAN), canSave = true, fresh = true                            // fresh: this guide was never used on this computer
function read(text) { const q = JSON.parse(text); if (!q || q.version !== 1) throw new Error('not a file of this guide'); kept = { ...structuredClone(CLEAN), ...q, set: { ...CLEAN.set, ...q.set }, at: { ...CLEAN.at, ...q.at } } }
try { const q = localStorage.getItem(SAVE); if (q) { read(q); fresh = false } } catch (e) { console.warn('old progress can not be read', e) }
let waiting = 0
function save() {
  clearTimeout(waiting)
  waiting = setTimeout(() => {
    try { localStorage.setItem(SAVE, JSON.stringify(kept)); canSave = true } catch { canSave = false }
    const e = $('saved')
    e.textContent = canSave ? `Saved ${new Date().toTimeString().slice(0, 5)}` : 'Not saved: use Export'
    e.classList.toggle('bad', !canSave)
  }, 150)
}
const doneCount = () => STEPS.filter(s => kept.done[s.key]).length

// ------------------------------------------------------------------ state of the picture
const S = { tab: 'build', step: Math.min(Math.max(kept.at.step | 0, 0), STEPS.length - 1), t: 0, playing: false, until: null, hidden: new Set(), isolate: null, alpha: new Map(), explode: 0, pick: null, wire: null,
  kind: 0, one: null, where: 'alone', find: { text: '', group: '', size: '' }, ask: D.asks[0].key, row: [0, 0], parts: false }
const stage = new Stage({ canvas: $('view'), over: $('names'), lines: $('lines'), data: D })
const step = () => STEPS[S.step]
const doing = (s = step(), t = S.t) => { let k = 0; s.do.forEach((d, i) => { if (t >= d.at - 0.02) k = i }); return k }

// ------------------------------------------------------------------ page 1: the picture of a step
const marksOf = q => q.filter(n => stage.marks[n]), zonesOf = q => q.filter(n => D.zones[n]), partsOf = q => q.filter(n => D.parts[n])

function apart(s, n, m) {
  if (!S.explode) return m
  const ref = s.shows.includes('box front left') && s.shows.includes('box rear right') ? [0, 0, 0] : stage.poses.explode(s.shows[0], S.explode)
  const by = stage.poses.explode(n, S.explode).map((v, i) => v - ref[i]), held = stage.poses.held(s, n)
  const back = [...held.slice(0, 3), 0, ...held.slice(4, 7), 0, ...held.slice(8, 11), 0, 0, 0, 0, 1]                       // only the turn of the group
  return mul(shift(point(back, by)), m)
}

/** The picture of a step. Pulled apart, it always shows the finished step, so that no part is missing or still on its way. */
function buildLook() {
  const s = step(), t = S.explode ? s.take : S.t, k = doing(), d = s.do[k], P = stage.poses, items = new Map(), ghosts = [], moving = new Set(), mine = new Set(s.do.flatMap(q => q.moves.flatMap(m => m.out ? [] : m.parts)))
  d.moves.forEach(m => m.parts.forEach(n => moving.add(n)))
  const blue = new Set(d.blue), fast = new Set(d.moves.filter(m => fastener(m.parts[0])).flatMap(m => m.parts)), own = new Set(s.do.flatMap(q => q.moves.filter(m => fastener(m.parts[0])).flatMap(m => m.parts)))
  for (const n of s.shows) {
    const there = P.there(s, n, t)
    if (!there || S.hidden.has(n) || (S.isolate && !S.isolate.has(n))) continue
    const live = moving.has(n), role = own.has(n) ? 'fast' : live ? 'now' : blue.has(n) ? 'to' : 'plain'
    let alpha = role === 'plain' && !mine.has(n) ? kept.set.others : 1
    if (S.alpha.has(n)) alpha = S.alpha.get(n)
    items.set(n, { m: apart(s, n, P.pose(s, n, t)), alpha: n.endsWith('cable') ? Math.max(alpha, 0.5) : alpha, role, scale: there, through: live && fast.has(n) && !S.explode })
  }
  let driver = null, bit = null
  if (!S.explode) for (const m of d.moves) {
    if (m.out) continue
    const short = Math.hypot(...m.places[0].by) < 8                                                    // a push of a few mm under a hook: a blue copy would only hide it
    m.parts.forEach(n => {
      if (short || !items.has(n) && !(s.shows.includes(n) && t < m.end && !S.hidden.has(n) && (!S.isolate || S.isolate.has(n)))) return
      if (P.progress(m, n, t) < 0.985 && !n.endsWith('cable')) ghosts.push({ name: n, m: P.pose(s, n, m.at + m.parts.indexOf(n) * m.gap + m.take) })
    })
    if (d.tool === 'driver' && screw(m.parts[0])) {
      const now = m.parts.find(n => P.progress(m, n, t) < 1.02) || null, way = now && D.drivers[now]
      if (now && way && way.way && t >= m.at - 0.3 && items.has(now)) driver = mul(mul(P.pose(s, now, t, false), shift(way.top)), toward(way.way, P.progress(m, now, t) * 1400))
    }
  }
  if (!S.explode) for (const n of partsOf(d.blue)) if (!s.shows.includes(n)) ghosts.push({ name: n, m: P.held(s, n), late: true })          // only to show the place of a part that comes later
  if (d.tool === 'drill' && t > d.at && t < d.end) bit = drilling(d, t)
  return { items, ghosts, marks: new Set(marksOf(d.blue)), floor: s.floor, below: S.explode > 0, driver, bit, pick: S.pick }
}

/** A matrix that turns +Z to a direction, and spins around it. */
function toward(way, spin = 0) {
  const [x, y, z] = way, a = spin * Math.PI / 180, s = [Math.cos(a), -Math.sin(a), 0, 0, Math.sin(a), Math.cos(a), 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
  const u = Math.abs(z) > 0.9 ? [1, 0, 0] : [0, 0, 1], X = norm(cross(u, [x, y, z])), Y = cross([x, y, z], X)
  return mul([X[0], Y[0], x, 0, X[1], Y[1], y, 0, X[2], Y[2], z, 0, 0, 0, 0, 1], s)
}
const cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]]
const norm = a => { const q = Math.hypot(...a); return a.map(v => v / q) }

function drilling(d, t) {
  const f = (t - d.at) / (d.end - d.at) * D.holes.length, i = Math.min(Math.floor(f), D.holes.length - 1), g = f - i, [x, y, z] = D.holes[i]
  const deep = g < 0.15 || g > 0.85 ? -26 : g < 0.55 ? -26 + (g - 0.15) / 0.4 * 36 : 10 - (g - 0.55) / 0.3 * 36
  return mul(shift([x, y, z - deep]), toward([0, 0, 1], t * 900))
}

/** Zones, lines, holes and posts of an instruction: only made new when something changes. */
let extraSign = ''
function extras() {
  const s = step(), k = doing(), d = s.do[k], later = S.t > d.at + (d.end - d.at) * 0.6
  const sign = S.tab === 'build' ? `b|${S.step}|${k}|${later}|${S.wire}|${S.explode > 0}` : S.tab === 'parts' ? 'p' : `${S.tab}|${S.ask}|${S.row}`
  if (sign === extraSign) return
  extraSign = sign
  stage.clearExtra()
  S.words = []
  if (S.tab === 'build' && !S.explode) buildExtras(s, d, later)
  else if (S.tab === 'measure') viewExtras(D.asks.find(a => a.key === S.ask).view)
  else if (S.tab === 'report') viewExtras(rowView())
}

function zone(name, ink, m, word) {
  const [owner, q, words] = D.zones[name]
  stage.block(q.slice(0, 3), q.slice(3), ink, m)
  if (word) S.words.push({ text: word === true ? words : word, p: point(m, [(q[0] + q[3]) / 2, (q[1] + q[4]) / 2, q[5]]), kind: ink === INK.ask ? 'ask' : 'to' })
  return owner
}

function buildExtras(s, d, later) {
  const P = stage.poses, at = n => (s.shows.includes(n) ? P.pose(s, n, d.end) : null)
  const crowd = d.kind === 'wire' && d.blue.length > 15, one = s.wires.find(w => w.id === S.wire)          // step 1: all plugs at once. Names only for the chosen wire
  for (const z of zonesOf(d.blue)) {
    const m = at(D.zones[z][0])
    if (m) zone(z, z === 'jack place' ? INK.ask : INK.to, m, z === 'jack place' ? '5 V jack: not chosen yet' : !crowd || Boolean(one && [one.za, one.zb].includes(z)))
    else if (crowd) S.words.push({ text: 'your 5 V supply', p: spot(z, z), kind: 'ask' })
  }
  if (d.show.includes('posts') && !later) for (const [wall, owner] of [['front', 'box front left'], ['right', 'box rear right'], ['rear', 'box rear left']]) {
    D.posts[wall].forEach(b => stage.block(b.slice(0, 3), b.slice(3), INK.ask, at(owner), { fill: 0.95, through: 0.5 }))
    const b = D.posts[wall][0]
    S.words.push({ text: `cut ${D.posts[wall].length} posts`, p: point(at(owner), [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2, b[5]]), kind: 'ask' })
  }
  if (d.show.includes('holes')) D.holes.forEach(([x, y, z], i) => { stage.block([x - 4, y - 4, z], [x + 4, y + 4, z + 0.4], INK.to, undefined, { through: 0.25 }); S.words.push({ text: `D${i + 1}`, p: [x, y, z], kind: 'to' }) })
  if (d.kind === 'wire' && s.wires.length) {
    const blue = new Set(d.blue), pairs = new Map()
    for (const w of s.wires) if (blue.has(w.za) && blue.has(w.zb)) { const q = [w.za, w.zb].sort().join('|'); pairs.set(q, [...(pairs.get(q) || []), w]) }
    for (const [q, list] of pairs) {
      const [a, b] = q.split('|').map(z => spot(z, q)), chosen = list.find(w => w.id === S.wire), quiet = S.wire && !chosen && s.wires.some(w => w.id === S.wire && blue.has(w.za) && blue.has(w.zb))
      const ink = list[0].live ? INK.live : INK.signal, top = stage.arc(a, b, chosen ? INK.pick : ink, chosen ? 1.5 : quiet ? 0.35 : 0.8, 34 + Math.hypot(a[0] - b[0], a[1] - b[1]) * 0.16)
      if (!quiet && !(crowd && !chosen)) S.words.push({ text: chosen ? `${chosen.id}: ${chosen.a} → ${chosen.b}` : list.length === 1 ? list[0].id : `${list.length} wires`, p: top, kind: chosen ? 'pick' : list[0].live ? 'live' : 'wire' })
    }
  }
}

/** A place on top of a zone. Lines to different places start beside each other. */
function spot(z, salt) {
  const q = D.zones[z] ? D.zones[z][1] : [...D.parts[z].low, ...D.parts[z].high], f = 0.25 + ([...salt].reduce((a, c) => (a * 31 + c.charCodeAt(0)) % 997, 7) % 51) / 100, wide = q[3] - q[0] > q[4] - q[1]
  return [wide ? q[0] + (q[3] - q[0]) * f : (q[0] + q[3]) / 2, wide ? (q[1] + q[4]) / 2 : q[1] + (q[4] - q[1]) * f, q[5]]
}

function floorWords(s) {
  const names = s.label === 'box' ? ['box front left', 'box front right', 'box rear left', 'box rear right'] : s.label === 'all' ? s.shows : [s.label], q = names.filter(n => s.shows.includes(n)).map(n => D.parts[n])
  if (!q.length || S.explode || s.hold.length > 1) return []                     // four wall parts that lie apart: each has its own number
  const held = stage.poses.held(s, names[0]), low = [0, 1, 2].map(i => Math.min(...q.map(a => a.low[i]))), high = [0, 1, 2].map(i => Math.max(...q.map(a => a.high[i]))), far = s.label === 'box' ? 34 : 24
  return Object.entries(s.words || { FRONT: [1, -1], REAR: [1, 1], LEFT: [0, -1], RIGHT: [0, 1] }).map(([text, [axis, side]]) => {
    const p = low.map((v, i) => (v + high[i]) / 2), up = held[8 + axis] * side                                                      // does this side look up, when the group lies like in this step?
    p[axis] = side > 0 ? high[axis] + far : low[axis] - far
    const w = point(held, p)
    if (Math.abs(up) < 0.5) w[2] = s.floor
    return { text, p: w, kind: 'floor', up, seen: eye => !behind(s, held, low, high, w, axis, side, eye) }
  }).filter(w => w.up > -0.5)
}
/** Is a word hidden by its own group? Through the open top of the box we may look at a wall from inside: then the word behind this wall names it. */
function behind(s, held, low, high, word, axis, side, eye) {
  const back = p => { const q = [0, 1, 2].map(i => p[i] - held[i * 4 + 3]); return [0, 1, 2].map(c => held[c] * q[0] + held[4 + c] * q[1] + held[8 + c] * q[2]) }
  const a = back(eye), b = back(word)
  let into = 0, out = 1, first = null, last = null
  for (let i = 0; i < 3; i++) {
    const d = b[i] - a[i], u = (low[i] - a[i]) / d, v = (high[i] - a[i]) / d, [n, f] = u < v ? [u, v] : [v, u]
    if (Math.abs(d) < 1e-9) { if (a[i] < low[i] || a[i] > high[i]) return false; continue }
    if (n > into) { into = n; first = [i, d > 0 ? -1 : 1] }
    if (f < out) { out = f; last = [i, d > 0 ? 1 : -1] }
  }
  if (into >= out) return false
  const open = s.label === 'box' && !s.shows.some(n => n.startsWith('lid'))
  return !(open && (!first || (first[0] === 2 && first[1] === 1)) && last && last[0] === axis && last[1] === side)
}

/** The point of a part that carries its name: the head of a screw, otherwise the middle of its top. */
function anchor(n) { const q = D.parts[n], w = D.drivers[n]; return w ? w.top : fastener(n) ? middleOf(q) : [(q.low[0] + q.high[0]) / 2, (q.low[1] + q.high[1]) / 2, n.startsWith('lid') || n.startsWith('box') ? q.high[2] : (q.low[2] + 2 * q.high[2]) / 3] }

function buildNames(look) {
  const s = step(), d = s.do[doing()], out = [...floorWords(s), ...(S.words || [])], seen = new Set()
  const add = (n, kind) => { const q = look.items.get(n); if (!q || seen.has(n)) return; seen.add(n); out.push({ text: id(n), p: point(q.m, anchor(n)), kind, name: n, on: kind !== 'fast' || S.explode > 0 }) }                                    // a screw in its hole shines through the wall: its name stays there
  if (S.pick) add(S.pick, 'pick')
  if (kept.set.numbers) {
    for (const { name, late } of look.ghosts) if (late) out.push({ text: title(name), p: point(stage.poses.held(s, name), middleOf(D.parts[name])), kind: 'to' })
    for (const m of d.moves) {
      const big = m.parts.filter(n => !fastener(n)), list = fastener(m.parts[0]) ? m.parts : big.length > 6 ? big.filter(n => 'PE'.includes(group(n)) && !/leg|pin|strap|foot|clamp/.test(n)).slice(0, 7) : big
      list.forEach(n => add(n, fastener(n) ? 'fast' : 'now'))
    }
    const large = s.shows.filter(n => !fastener(n) && !/leg|pin |foot|strap|clamp|cable/.test(n)), boards = large.filter(n => group(n) === 'E')
    if (S.explode) { const all = s.shows.filter(n => !fastener(n) && !n.endsWith('cable')); (all.length > 30 ? large : all).forEach(n => add(n, 'plain')) }
    else if (s.key === 'joint') large.slice(0, 14).forEach(n => add(n, 'plain'))
    else if (!d.moves.length && d.kind !== 'check') (d.kind === 'wire' && boards.length ? boards : large).forEach(n => add(n, 'plain'))
  }
  return out
}

// ------------------------------------------------------------------ pages 2 to 4: a part, a measurement, a line of the report
const row = () => D.report[S.row[0]].rows[S.row[1]], rowView = () => row().view || D.whole
function partLook() {
  const k = D.kinds[S.kind], n = S.one || k.parts[0], items = new Map()
  if (S.where === 'alone' || LOOSE.has(n)) items.set(n, { m: shift([0, 0, 0]), alpha: 1, role: 'plain' })
  else {
    const lid = n.startsWith('lid')
    for (const q of NAMES) if (D.parts[q] && !LOOSE.has(q) && (!/^lid /.test(q) || lid) && q !== 'USB cable') items.set(q, { m: shift([0, 0, 0]), alpha: k.parts.includes(q) ? (q === n ? 1 : 0.5) : 0.07, role: k.parts.includes(q) ? (fastener(q) ? 'fast' : q === n ? 'now' : 'plain') : 'quiet', through: k.parts.includes(q) && q === n && fastener(q) })
  }
  return { items, marks: new Set(), floor: null, pick: null }
}

function viewLook(v) {
  const items = new Map()
  for (const n of new Set([...v.show, ...v.fade])) items.set(n, { m: shift(v.shift[n] || [0, 0, 0]), alpha: v.fade.includes(n) ? 0.16 : 1, role: v.shift[n] ? (fastener(n) ? 'fast' : 'now') : 'plain' })
  return { items, marks: new Set(marksOf(v.blue)), floor: v.floor, pick: null }
}

function viewExtras(v) {
  const m = shift([0, 0, 0])
  for (const z of zonesOf(v.blue)) zone(z, z === 'jack place' ? INK.ask : INK.to, m, v.blue.length < 12 && !z.startsWith('jack') ? true : z.startsWith('clip ') ? D.zones[z][2].split(' ').pop() : undefined)
  v.sizes.forEach(q => S.words.push({ text: /^\d/.test(q.text) ? `${q.text} mm`.replace(/mm deep mm|deep mm/, 'mm deep') : q.text, p: stage.size(q, INK.ask, m), kind: 'size' }))
  v.notes.forEach(([text, p]) => S.words.push({ text, p, kind: 'note' }))
  v.wires.forEach(([a, b]) => stage.arc(spot(a, a), spot(b, b), INK.signal, 0.8, 30))
}

// ------------------------------------------------------------------ one picture
let camSign = ''
function paint() {
  extras()
  let look, names
  if (S.tab === 'build') { look = buildLook(); names = buildNames(look) } else if (S.tab === 'parts') {
    look = partLook()
    const n = S.one || D.kinds[S.kind].parts[0]
    names = D.ids[n] ? [{ text: D.ids[n], p: anchor(n), kind: S.where === 'alone' ? 'plain' : fastener(n) ? 'fast' : 'now' }] : []
  } else {
    look = viewLook(S.tab === 'measure' ? D.asks.find(a => a.key === S.ask).view : rowView())
    names = S.words
  }
  stage.put(look)
  stage.names(names)
  aim()
}

/** The camera for the page that is open. In a step it follows the guide until somebody turns the picture. */
function aim() {
  const sign = S.tab === 'build' ? 'build' : S.tab === 'parts' ? `p|${S.kind}|${S.one}|${S.where}` : S.tab === 'measure' ? `m|${S.ask}` : `r|${S.row}`
  if (S.tab === 'build') { if (stage.auto && !stage.flight) stage.follow(step(), S.t); camSign = sign; return }
  if (sign === camSign || !stage.w) return
  camSign = sign
  if (S.tab === 'parts') {
    const k = D.kinds[S.kind], n = S.one || k.parts[0]
    if (S.where === 'alone' || LOOSE.has(n)) stage.fit(stage.boxOf([n]), k.dir, 300, 1.35)
    else { const c = middleOf(D.parts[n]), up = n.startsWith('lid') ? 34 : 46; stage.auto = false; stage.fly(c.map((v, i) => v * 0.6 + [246, 146, 40][i] * 0.4), direction(c[0] > 246 ? 24 : -24, up), stage.far(900), 300) }
  } else {
    const v = S.tab === 'measure' ? D.asks.find(a => a.key === S.ask).view : rowView()
    stage.auto = false
    stage.fly(v.cam[0], direction(v.cam[1], v.cam[2]), stage.far(v.cam[3]), 420)
  }
}

// ------------------------------------------------------------------ time
let last = 0
stage.onframe = now => {
  const dt = Math.min((now - last) / 1000, 0.1)
  last = now
  if (S.blast) {
    const q = S.blast, f = Math.min((now - q.start) / 900, 1)
    S.explode = q.from + (q.to - q.from) * f
    if (f >= 1) { S.blast = null; toolbar(); inside() }
    paint()
  }
  if (!S.playing || stage.flight || S.tab !== 'build') return
  const end = S.until ?? step().take
  S.t = Math.min(S.t + dt * kept.set.speed, end)
  if (S.t >= end - 1e-6) { S.playing = false; S.until = null; deck() }
  tick()
}
let shown = -1
function tick() {
  paint()
  const k = doing()
  if (k !== shown) { shown = k; markDoing() }
  slide()
}

function go(i, k = 0, { play = kept.set.play, fly = true, t, list = true } = {}) {
  const other = i !== S.step || S.tab !== 'build'
  S.step = Math.min(Math.max(i, 0), STEPS.length - 1)
  S.tab = 'build'
  const s = step(), d = s.do[Math.min(Math.max(k, 0), s.do.length - 1)]
  S.t = t ?? (k === 0 ? 0 : d.at)
  S.until = d.end
  S.playing = play && t === undefined
  S.wire = null
  if (other) { S.hidden.clear(); S.alpha.clear(); S.isolate = null; S.pick = null }
  if (other || S.explode) { S.explode = 0; S.blast = null }
  kept.at = { step: S.step, do: doing() }
  save()
  shown = -1
  if (fly) {
    const q = s.cams.reduce((a, c) => (c.t <= d.at + 1.11 ? c : a), s.cams[0]), wide = other && d === s.do[0] && overview(s)
    if (wide) stage.set(wide.aim, direction(wide.angle, wide.up), stage.far(wide.far))
    stage.fly(q.aim, direction(q.angle, q.up), stage.far(q.far), wide ? 1800 : other ? 520 : 380)
    stage.auto = true
  }
  pages()
  if (list) follow(true)
}
stage.onfree = () => $('own').classList.add('on')
stage.landed = () => { if (S.tab === 'build') paint() }
stage.onsize = () => { camSign = ''; if (S.tab === 'build' ? stage.auto : true) { if (S.tab !== 'build') stage.w && setTimeout(paint) ; else paint() } }
const home = () => { stage.auto = true; $('own').classList.remove('on'); if (S.tab === 'build') { const q = step().cams.reduce((a, c) => (c.t <= S.t ? c : a), step().cams[0]); stage.fly(q.aim, direction(q.angle, q.up), stage.far(q.far)) } else { camSign = ''; paint() } }
function next() { const s = step(), k = doing(); if (k < s.do.length - 1) go(S.step, k + 1, { fly: stage.auto }); else if (S.step < STEPS.length - 1) go(S.step + 1) }
function back() { const k = doing(); if (k > 0) go(S.step, k - 1, { fly: stage.auto }); else if (S.step > 0) go(S.step - 1, STEPS[S.step - 1].do.length - 1) }
/** A movement can only be seen when the parts are together. */
function together() { if (!S.explode && !S.blast) return; S.explode = 0; S.blast = null; toolbar(); inside(); home() }
function play() {
  together()
  if (S.playing) { S.playing = false; S.until = null } else { if (S.t >= step().take - 0.55) S.t = 0; S.until = null; S.playing = true }
  deck()
}
function replay() { go(S.step, doing(), { play: true, fly: false }) }

// ------------------------------------------------------------------ frame of the page
const TABS = [['build', 'Assemble'], ['parts', 'Parts'], ['measure', 'Measure'], ['report', 'Fit report']]
const VIEWS = [['Top', 0, 89.9], ['Bottom', 0, -89.9], ['Front', 0, 4], ['Rear', 180, 4], ['Left', -90, 4], ['Right', 90, 4]]
function look(angle, up) { stage.auto = false; if (S.tab === 'build') $('own').classList.add('on'); if (S.tab === 'build' && S.explode) { stage.fitParts(direction(angle, up)); return } const names = [...stage.parts.values()].filter(q => q.root.visible).map(q => q.name); stage.fit(stage.boxOf(names), direction(angle, up)) }

function frame() {
  $('tabs').replaceChildren(...TABS.map(([k, text]) => h('button', { class: S.tab === k ? 'on' : '', onclick: () => tab(k), 'data-tab': k }, text, k === 'measure' ? h('span', { class: 'count' }, D.asks.filter(a => !answered(a)).length) : null)))
  const n = doneCount()
  $('progress').replaceChildren(h('b', {}, `${n} of ${STEPS.length}`), ' steps done', h('i', {}, h('u', { style: `width:${n / STEPS.length * 100}%` })))
  document.body.dataset.tab = S.tab
}
function tab(k) { S.playing = false; if (k === 'build') { S.tab = k; go(S.step, doing(), { play: false, t: S.t }); return } S.tab = k; S.pick = null; camSign = ''; $('own').classList.remove('on'); pages() }

function toolbar() {
  $('bar').replaceChildren(...[
    h('div', { class: 'set' }, h('button', { onclick: home, title: 'Key 0', class: 'strong', id: 'home' }, 'Guide view'), VIEWS.map(([text, a, u], i) => h('button', { onclick: () => look(a, u), title: `Key ${i + 1}` }, text))),
    h('div', { class: 'set' }, h('button', { onclick: () => zoom(0.78), title: 'Zoom in, or use the wheel', 'aria-label': 'Zoom in' }, '+'), h('button', { onclick: () => zoom(1.28), title: 'Zoom out', 'aria-label': 'Zoom out' }, '−')),
    h('label', { class: 'check' }, h('input', { type: 'checkbox', checked: kept.set.numbers, onchange: e => { kept.set.numbers = e.target.checked; save(); paint() } }), 'Numbers'),
    S.tab === 'build' ? [h('button', { class: S.explode > 0 ? 'on' : '', id: 'explodebutton', title: 'Key E', onclick: explode }, 'Explode'),
      h('button', { class: S.parts ? 'on' : '', id: 'partsbutton', title: 'Hide parts, or make them see-through', onclick: () => { S.parts = !S.parts; inside(); toolbar() } }, 'Hide parts')] : []].flat())
}
/** Pulls all parts of the step apart, or together again. */
function explode() {
  const from = S.explode, to = from > 0 ? 0 : 1
  S.playing = false
  if (to) { const c = widest(step()), from_here = stage.auto ? direction(c.angle, c.up) : stage.look_from(); S.explode = 1; paint(); stage.fitParts(from_here, 900); $('own').classList.add('on') } else home()
  S.explode = from
  S.blast = { from, to, start: performance.now() }
  deck()
}
function zoom(f) { const d = stage.camera.position.clone().sub(stage.controls.target); stage.auto = false; if (S.tab === 'build') $('own').classList.add('on'); stage.fly(stage.controls.target.toArray(), d.clone().normalize().toArray(), Math.min(Math.max(d.length() * f, 40), 6500), 180) }

/** The panel with the sliders and the list of parts. */
function inside() {
  const e = $('inside')
  e.hidden = !(S.parts && S.tab === 'build')
  if (e.hidden) return
  const s = step(), list = s.shows.filter(n => n !== 'USB cable'), groups = {}
  for (const n of list) { const k = D.kindOf[n]; (groups[k] = groups[k] || []).push(n) }
  e.replaceChildren(
    h('label', { class: 'slider' }, h('span', {}, 'Pull apart'), h('input', { type: 'range', min: 0, max: 1, step: 0.01, value: S.explode, id: 'explode', oninput: q => { const was = S.explode; S.explode = +q.target.value; paint(); if (S.explode || was) { stage.fitParts(stage.look_from(), 1); $('own').classList.add('on') } } })),
    h('label', { class: 'slider' }, h('span', {}, 'Other parts'), h('input', { type: 'range', min: 0, max: 1, step: 0.05, value: kept.set.others, id: 'others', title: 'Left: see through. Right: solid', oninput: q => { kept.set.others = +q.target.value; save(); paint() } })),
    h('div', { class: 'line' }, h('button', { onclick: () => { S.hidden.clear(); S.alpha.clear(); S.isolate = null; kept.set.others = 1; S.explode = 0; save(); inside(); card(); paint(); home() } }, 'Show all again'), S.isolate ? h('em', {}, 'Only some parts are shown') : null),
    h('ul', {}, Object.values(groups).map(names => {
      const off = names.every(n => S.hidden.has(n)), some = names.some(n => S.hidden.has(n))
      return h('li', { class: off ? 'off' : '' }, h('label', {}, h('input', { type: 'checkbox', checked: !off, indeterminate: some && !off, onchange: q => { names.forEach(n => q.target.checked ? S.hidden.delete(n) : S.hidden.add(n)); inside(); paint() } }), h('b', {}, span(names))), h('a', { onclick: () => choose(names[0]) }, title(names[0]) + (names.length > 1 ? ` (${names.length})` : '')))
    })))
}

// ------------------------------------------------------------------ left side
function left() {
  const e = $('left')
  if (S.tab === 'build') {
    const out = []
    for (const [k, name] of Object.entries(D.phases)) {
      const list = STEPS.filter(s => s.phase === k)
      out.push(h('h3', {}, h('b', {}, k), name, h('span', {}, `${list.filter(s => kept.done[s.key]).length}/${list.length}`)), h('ol', {}, list.map(s => h('li', {
        class: `${s.n - 1 === S.step ? 'on' : ''} ${kept.done[s.key] ? 'done' : ''}`, onclick: () => go(s.n - 1), 'data-step': s.n,
      }, h('i', {}, kept.done[s.key] ? '✓' : s.n), h('span', {}, s.title)))))
    }
    e.replaceChildren(...out)
    const on = e.querySelector('li.on')
    on && on.scrollIntoView({ block: 'nearest' })
  } else if (S.tab === 'parts') partsList(e)
  else if (S.tab === 'measure') e.replaceChildren(h('p', { class: 'intro' }, 'We don’t know these things yet. Click one to see where to measure. A normal ruler is enough.'), h('ol', { class: 'asks' }, D.asks.map(a => h('li', { class: `${a.key === S.ask ? 'on' : ''} ${state(a)}`, onclick: () => { S.ask = a.key; pages() }, 'data-ask': a.key }, h('i', {}, { ok: '✓', bad: '!', some: '…', open: '?' }[state(a)]), h('span', {}, h('b', {}, a.title), h('small', {}, `Needed for: ${a.when}`))))))
  else e.replaceChildren(h('p', { class: 'intro' }, 'What fits, how we know it, and what is still open. Click a line to see it in 3D.'), ...D.report.flatMap((g, i) => [h('h3', {}, g.title), h('ol', { class: 'rows' }, g.rows.map((r, j) => h('li', { class: `${S.row[0] === i && S.row[1] === j ? 'on' : ''} ${r.good}`, onclick: () => { S.row = [i, j]; pages() }, 'data-row': `${i}.${j}` }, h('i', {}, { good: '✓', tight: '!', open: '?' }[r.good]), h('span', {}, r.title), h('b', {}, r.value))))]))
}

// ------------------------------------------------------------------ right side: a step
const chip = (n, text) => h('button', { class: `chip ${group(n)} ${D.nylon.includes(n) ? 'nylon' : ''} ${S.pick === n ? 'on' : ''}`, onclick: () => choose(n), title: title(n), 'data-chip': id(n) }, text || id(n))
function choose(n, near = false) {
  S.pick = n
  card()
  if (S.tab === 'build') {
    paint()
    if (n && !stage.parts.get(n).root.visible && HOME[n]) { card(); return }
    if (n && near) stage.fit(stage.boxOf([n]), stage.look_from(), 420, fastener(n) ? 7 : 2)
    document.querySelectorAll('#right .chip').forEach(e => e.classList.toggle('on', n && e.dataset.chip === id(n)))
  }
}

function need(s) {
  const printed = s.need.filter(n => group(n) === 'P'), boards = s.need.filter(n => group(n) === 'E'), metal = s.need.filter(n => screw(n) && !D.nylon.includes(n)), soft = s.need.filter(n => D.nylon.includes(n)), nuts = s.need.filter(n => nut(n)), other = s.need.filter(n => group(n) === 'A' && n !== 'USB cable')
  const byKind = list => { const q = {}; list.forEach(n => { const k = D.kindOf[n]; (q[k] = q[k] || []).push(n) }); return Object.values(q) }
  const lines = []
  s.ready.forEach(([text, key]) => lines.push(h('li', { class: 'ready' }, h('button', { class: 'link', onclick: () => go(KEY[key]) }, `step ${STEPS[KEY[key]].n}`), h('span', {}, text))))
  for (const list of [...byKind(printed), ...byKind(boards), ...byKind(other)]) lines.push(h('li', {}, h('div', { class: 'chips' }, list.map(n => chip(n))), h('span', {}, `${list.length > 1 ? `${list.length} × ` : ''}${title(list[0])}`)))
  if (metal.length) lines.push(h('li', { class: 'screws' }, h('div', { class: 'chips' }, metal.map(n => chip(n))), h('span', {}, h('b', {}, `${metal.length} × M3 × 10, metal`))))
  if (soft.length) lines.push(h('li', { class: 'screws' }, h('div', { class: 'chips' }, soft.map(n => chip(n))), h('span', {}, h('b', {}, `${soft.length} × M3 × 10, white nylon`))))
  s.also.forEach(text => lines.push(h('li', { class: 'also' }, h('span', {}, text))))
  if (nuts.length) lines.push(h('li', { class: 'screws' }, h('div', { class: 'chips' }, nuts.map(n => chip(n))), h('span', {}, h('b', {}, `${nuts.length} × M3 nut`))))
  return lines
}

function rightStep() {
  const s = step(), checks = kept.checks[s.key] = kept.checks[s.key] || [], used = STEPS.slice(0, S.step + 1).flatMap(q => q.need).filter(screw), soft = used.filter(n => D.nylon.includes(n)).length
  const waiting = s.ask.map(k => D.asks.find(a => a.key === k)).filter(a => !answered(a)), lines = need(s)
  return [
    h('div', { class: 'head' }, h('small', {}, `Step ${s.n} of ${STEPS.length} · ${D.phases[s.phase]}`), h('h2', {}, s.title)),
    lines.length ? h('section', {}, h('h4', {}, 'You need'), h('ul', { class: 'need' }, lines), used.length && s.need.some(screw) ? h('p', { class: 'small' }, `After this step, ${used.length - soft} metal and ${soft} nylon screws are in.`) : null) : null,
    h('section', { class: 'tools' }, h('h4', {}, 'Tools'), h('p', {}, s.tools.join(' · ')), s === STEPS[0] ? h('details', {}, h('summary', {}, 'All tools for the 30 steps'), h('ul', {}, TOOLS.map(([t, where]) => h('li', {}, t, h('small', {}, ` step ${where.join(', ')}`))))) : null),
    h('section', { class: 'up' }, h('h4', {}, 'Right way round'), h('p', {}, s.up)),
    s.warn.length ? h('section', { class: 'warn' }, h('h4', {}, 'Careful'), h('ul', {}, s.warn.map(t => h('li', {}, t)))) : null,
    h('section', { class: 'do' }, h('h4', {}, 'Do this'), h('ol', {}, s.do.map((d, k) => h('li', { onclick: () => go(S.step, k, { play: true, fly: true }), 'data-do': k, class: d.kind }, h('i', {}, k + 1), h('span', {}, d.text))))),
    s.wires.length ? wires(s) : null,
    h('section', { class: 'check' }, h('h4', {}, 'Check before you go on'), s.check.map((t, i) => h('label', {}, h('input', { type: 'checkbox', checked: Boolean(checks[i]), onchange: e => { checks[i] = e.target.checked; save(); remind(s) } }), h('span', {}, t)))),
    h('div', { class: 'finish' }, h('button', { class: `big ${kept.done[s.key] ? 'undo' : ''}`, id: 'done', onclick: () => finish(s) }, kept.done[s.key] ? 'Done. Click to undo' : S.step < STEPS.length - 1 ? 'Step done, go to the next' : 'Step done'), h('p', { class: 'small', id: 'remind' }, unticked(s))),
    waiting.length ? h('section', { class: 'ask' }, h('h4', {}, 'Still unknown'), h('ul', {}, waiting.map(a => h('li', {}, h('button', { class: 'link', onclick: () => { S.ask = a.key; tab('measure') } }, a.title))))) : null,
    h('section', { class: 'why' }, h('h4', {}, 'Why now?'), h('p', {}, s.why), h('p', { class: 'small' }, `In the film: ${inFilm(S.step)}`)),
    h('section', {}, h('h4', {}, 'Your notes'), h('textarea', { rows: 2, placeholder: 'For example: pin 49 used', value: kept.notes[s.key] || '', oninput: e => { kept.notes[s.key] = e.target.value; save() } })),
  ]
}
const unticked = s => { const q = kept.checks[s.key] || [], n = s.check.filter((t, i) => !q[i]).length; return n && !kept.done[s.key] ? `${n} of ${s.check.length} checks are not ticked yet.` : '' }
const remind = s => { const e = $('remind'); if (e) e.textContent = unticked(s) }
function finish(s) {
  if (kept.done[s.key]) { delete kept.done[s.key]; save(); pages(); return }
  kept.done[s.key] = true
  save()
  if (S.step < STEPS.length - 1) go(S.step + 1)
  else pages()
}
/** In step 1 the wires only get their numbers, so that step has ticks of its own. */
function wires(s) {
  const first = s.key === 'photos', ticks = first ? kept.labels : kept.wires, n = s.wires.filter(w => ticks[w.id]).length
  return h('section', { class: 'wires' }, h('h4', {}, first ? `Your wires (${n} of ${s.wires.length} have a number)` : `Wires (${n} of ${s.wires.length} connected)`), h('table', {}, h('tbody', {}, s.wires.map(w => h('tr', { class: `${ticks[w.id] ? 'done' : ''} ${S.wire === w.id ? 'on' : ''}`, 'data-wire': w.id },
    h('td', {}, h('input', { type: 'checkbox', checked: Boolean(ticks[w.id]), 'aria-label': `${w.id} ${first ? 'has its number' : 'connected'}`, onchange: e => { ticks[w.id] = e.target.checked; save(); rightSide() } })),
    h('td', { onclick: () => wire(s, w) }, h('b', { class: w.live ? 'live' : '' }, w.id)), h('td', { onclick: () => wire(s, w) }, `${w.a} → ${w.b}`, w.what ? h('small', {}, w.what) : null))))),
    first ? h('p', {}, h('b', {}, 'More wires than in this list? '), 'Write X1, X2 and so on, and note both ends below.') : null,
    h('p', { class: 'small' }, 'Click a wire to see both ends. The lines show which plugs belong together, not the real way of a cable. Copied from your wiring map: Group 1 and hot water.'))
}
function wire(s, w) {
  S.wire = S.wire === w.id ? null : w.id
  const k = s.do.findIndex(d => d.kind === 'wire' && d.blue.includes(w.za) && d.blue.includes(w.zb))
  if (S.wire && k >= 0 && k !== doing()) { const keep = S.wire; go(S.step, k, { play: false, list: false }); S.wire = keep }
  rightSide()
  paint()
  if (S.wire && k >= 0) {                                                       // both ends have to be in the picture
    const q = s.do[k], [a, b] = [w.za, w.zb].map(z => D.zones[z] ? D.zones[z][1] : [...D.parts[z].low, ...D.parts[z].high]), c = s.cams.reduce((u, v) => (v.t <= q.at + 1.11 ? v : u), s.cams[0]), box = new Box3()
    for (const u of [a, b]) box.expandByPoint(new Vector3(u[0] - 12, u[1] - 12, u[2])).expandByPoint(new Vector3(u[3] + 12, u[4] + 12, u[5] + 30))
    stage.fit(box, direction(c.angle, Math.max(c.up, 46)), 420, 1.25)
    $('own').classList.add('on')
  } else if (!S.wire) home()
}
function markDoing() {
  markList()
  kept.at = { step: S.step, do: doing() }
  deck()
  follow(false)
}
/** Marks the instruction of this moment in the list, and its wires in the table. */
function markList() {
  const k = doing(), own = wiresOf(step(), step().do[k]).map(w => w.id)
  document.querySelectorAll('#right .do li').forEach((e, i) => { e.classList.toggle('on', i === k); e.classList.toggle('past', i < k) })
  document.querySelectorAll('#right [data-wire]').forEach(e => e.classList.toggle('mine', own.includes(e.dataset.wire)))
}
let left_at = 0                                                                // where the app itself left the list on the right
/** The list on the right goes with the instruction: to its text or to its wires, and at the last instruction also to the checks. When you scrolled it yourself, it moves only if you go on (always). */
function follow(always) {
  const e = $('right'), k = doing(), on = e.querySelector('.do li.on')
  if (!on || (!always && Math.abs(e.scrollTop - left_at) > 2) || (k === 0 && e.scrollTop === 0 && always !== 'wires')) return
  const own = [...e.querySelectorAll('tr.mine')], end = k === step().do.length - 1 ? e.querySelector('.finish') : own[own.length - 1] || on
  const zero = e.getBoundingClientRect().top - e.scrollTop, a = (own[0] || on).getBoundingClientRect().top - zero - 50, z = end.getBoundingClientRect().bottom - zero + 40
  e.scrollTop = Math.max(Math.min(Math.max(e.scrollTop, z - e.clientHeight), a), 0)
  left_at = e.scrollTop
}

// ------------------------------------------------------------------ the small card of a clicked part
function facts(n) {
  const k = kindOf(n), q = D.screws[n], out = []
  if (q) out.push(['Where', q[0]], ['Holds', q[1]], ['Ends in', q[2]], ['Goes in from', q[3]])
  else if (k) out.push(['How to know it', k.know])
  if (TAKES[id(n)]) out.push(['Takes the screw', `${id(TAKES[id(n)])}: ${D.screws[TAKES[id(n)]][0]}`])
  if (k && k.mix) out.push([fastener(n) ? 'Careful' : 'Don’t mix it up', k.mix])
  return out
}
function card() {
  const e = $('card'), n = S.tab === 'build' ? S.pick : null
  e.hidden = !n
  if (!n) return
  const at = HOME[n], seen = stage.parts.get(n) && !S.hidden.has(n)
  e.replaceChildren(
    h('div', { class: 'name' }, chip(n), h('b', {}, title(n)), h('button', { class: 'x', onclick: () => choose(null), 'aria-label': 'Close' }, '×')),
    h('dl', {}, facts(n).map(([a, b]) => [h('dt', {}, a), h('dd', {}, b)])),
    h('div', { class: 'line' },
      at ? h('button', { onclick: () => { goesIn(n); S.pick = n; card(); paint() } }, `Show step ${STEPS[at.step].n}`) : null,
      h('button', { onclick: () => stage.fit(stage.boxOf([n]), stage.look_from(), 420, fastener(n) ? 7 : 2) }, 'Zoom to it'),
      h('button', { class: S.isolate && S.isolate.has(n) ? 'on' : '', onclick: () => { isolate(n) } }, S.isolate && S.isolate.has(n) ? 'Show others' : 'Only this'),
      h('button', { onclick: () => { hide(n) } }, seen ? 'Hide' : 'Show'),
      h('button', { onclick: () => { S.kind = D.kindOf[n]; S.one = n; S.where = 'alone'; tab('parts') } }, 'Details')),
    h('label', { class: 'slider' }, h('span', {}, 'See through'), h('input', { type: 'range', min: 0.05, max: 1, step: 0.05, value: S.alpha.get(n) ?? 1, oninput: q => { S.alpha.set(n, +q.target.value); paint() } })))
}
function isolate(n) { if (!n) return; S.isolate = S.isolate && S.isolate.has(n) ? null : new Set([n]); card(); inside(); paint(); stage.fit(S.isolate ? stage.boxOf([n]) : stage.bounds, stage.look_from(), 420, 1.5); $('own').classList.add('on') }
function hide(n) { if (!n) return; if (S.hidden.has(n)) S.hidden.delete(n); else S.hidden.add(n); card(); inside(); paint() }

// ------------------------------------------------------------------ page Parts
const pictures = new Map()
function picture(i) {
  if (!pictures.has(i)) { const k = D.kinds[i], n = k.parts[0]; pictures.set(i, stage.thumb([n], k.dir, 168, 126)) }
  return pictures.get(i)
}
function found() {
  const q = S.find, text = q.text.trim().toLowerCase(), size = parseFloat(String(q.size).replace(',', '.'))
  return D.kinds.map((k, i) => ({ k, i })).filter(({ k }) => {
    const ids = [...k.parts.map(n => D.ids[n] || ''), ...Object.keys(D.more).filter(v => k.parts.includes(D.more[v]))]
    if (q.group === 'buy' ? !k.buy : q.group && k.group !== q.group) return false
    if (text && !ids.some(v => v.toLowerCase() === text) && !`${k.name} ${k.know} ${k.made} ${ids.join(' ')}`.toLowerCase().includes(text)) return false
    if (size > 0 && !(k.size && Math.abs(k.size[0] - size) <= Math.max(2.5, size * 0.02))) return false
    return true
  })
}
function partsList(e) {
  const list = h('div', { class: 'grid' })
  const fill = () => {
    const q = found()
    list.replaceChildren(...(q.length ? q.map(({ k, i }) => h('button', { class: `tile ${S.kind === i ? 'on' : ''}`, onclick: () => { S.kind = i; S.one = null; pages() }, 'data-kind': i }, h('img', { src: picture(i), alt: '', width: 112, height: 84 }), h('b', {}, k.ids), h('span', {}, k.name), h('small', {}, k.count > 1 ? `${k.count} pieces` : ''))) : [h('p', { class: 'intro' }, 'Nothing found. Try another word, or a size that is a little different.')]))
  }
  e.replaceChildren(
    h('div', { class: 'find' }, h('input', { type: 'search', id: 'findtext', placeholder: 'P17, strap, S23 …', 'aria-label': 'Number or name', value: S.find.text, oninput: q => { S.find.text = q.target.value; fill() } }),
      h('label', {}, 'Longest side', h('input', { type: 'text', inputmode: 'decimal', id: 'findsize', placeholder: 'mm', value: S.find.size, oninput: q => { S.find.size = q.target.value; fill() } })),
      h('div', { class: 'set' }, [['', 'All'], ...Object.entries(GROUPS), ['buy', 'To buy']].map(([g, text]) => h('button', { class: S.find.group === g ? 'on' : '', onclick: () => { S.find.group = g; pages() } }, text)))),
    list)
  fill()
}
function rightPart() {
  const k = D.kinds[S.kind], n = S.one || k.parts[0], at = HOME[n], q = D.screws[n]
  const line = (a, b) => b ? [h('dt', {}, a), h('dd', {}, b)] : null
  return [
    h('div', { class: 'head' }, h('small', {}, k.ids), h('h2', {}, k.name)),
    h('section', {}, h('dl', {}, line('How to know it', k.know), line('Don’t mix it up', k.mix), line('Size', k.size ? `${k.size.map(mm).join(' × ')} mm` : ''), line('Made of', k.made), line('From', k.file), line('Pieces', k.count > 1 ? `${k.count}, all the same` : '1'), line('Still to buy', k.buy))),
    k.sure ? h('section', { class: 'ask' }, h('h4', {}, 'Not verified'), h('p', {}, k.sure)) : null,
    at || q ? h('section', {}, h('h4', {}, 'Where it goes'), k.parts.length > 1 ? h('div', { class: 'chips' }, k.parts.map(m => h('button', { class: `chip ${group(m)} ${m === n ? 'on' : ''}`, onclick: () => { S.one = m; S.where = 'box'; pages() }, 'data-one': id(m) }, id(m)))) : null,
      q ? h('p', {}, h('b', {}, `${id(n)}: `), q[0], h('br'), `Holds ${q[1]}. Ends in ${q[2]}. Goes in from ${q[3]}.`) : at ? h('p', {}, h('b', {}, `${id(n)}: `), TAKES[id(n)] ? `takes screw ${id(TAKES[id(n)])}. ${D.screws[TAKES[id(n)]][0]}. Goes in at step ${STEPS[at.step].n}.` : `goes in at step ${STEPS[at.step].n}, ${STEPS[at.step].title}.`) : null,
      at ? h('p', { class: 'quote' }, STEPS[at.step].do[at.at].text) : null) : null,
    k.ask ? h('section', { class: 'ask' }, h('h4', {}, 'This settles it'), h('button', { class: 'link', onclick: () => { S.ask = k.ask; tab('measure') } }, D.asks.find(a => a.key === k.ask).title)) : null,
    h('div', { class: 'finish two' }, at ? h('button', { class: 'big', id: 'showhow', onclick: () => { goesIn(n); S.pick = null; card() } }, 'Show how it goes in') : null,
      at && !LOOSE.has(n) ? h('button', { onclick: () => { S.where = S.where === 'box' ? 'alone' : 'box'; pages() }, id: 'inbox' }, S.where === 'box' ? 'Show it alone' : 'Show it in the box') : null),
  ]
}

// ------------------------------------------------------------------ page Measure
const given = (a, b) => (kept.answers[a.key] || {})[b.key]
function judge(b, v) {
  if (v === undefined || v === '') return null
  if (b.choice) return b.good.includes(v) ? ['ok', ''] : ['bad', /yet|no plug|no tray/.test(v) ? 'Still open.' : 'Stop here, and tell Claude before you go on.']
  if (b.unit === 'text') return ['ok', '']
  const x = parseFloat(String(v).replace(',', '.'))
  if (!(x >= 0)) return ['bad', 'Please type a number.']
  if (b.most !== null && x > b.most) return ['bad', `Too big by ${mm(x - b.most)} mm. Don’t print yet, and tell Claude.`]
  if (b.least !== null && x < b.least) return ['bad', `Too small by ${mm(b.least - x)} mm. Tell Claude.`]
  return ['ok', b.most !== null ? `Fits. ${mm(b.most - x)} mm are left.` : 'Fits.']
}
function state(a) { const q = a.boxes.map(b => judge(b, given(a, b))); if (q.some(v => v && v[0] === 'bad' && v[1] !== 'Still open.')) return 'bad'; const n = q.filter(v => v && v[0] === 'ok').length; return n === q.length ? 'ok' : n ? 'some' : 'open' }
const answered = a => state(a) === 'ok'
function rightAsk() {
  const a = D.asks.find(q => q.key === S.ask), i = D.asks.indexOf(a)
  const field = b => {
    const note = h('small', { class: 'note' }), tell = v => { const q = judge(b, v); note.className = `note ${q ? q[0] : ''}`; note.textContent = q ? q[1] : limit(b) }
    const set = v => { kept.answers[a.key] = { ...(kept.answers[a.key] || {}), [b.key]: v }; save(); tell(v); left(); frame() }
    const v = given(a, b)
    const input = b.choice ? h('div', { class: 'set' }, b.choice.map(c => h('button', { class: v === c ? 'on' : '', onclick: () => { set(v === c ? '' : c); rightSide() } }, c)))
      : h('span', { class: 'number' }, h('input', { type: 'text', inputmode: b.unit === 'text' ? 'text' : 'decimal', value: v || '', 'data-box': `${a.key}.${b.key}`, 'aria-label': b.label, oninput: e => set(e.target.value) }), b.unit === 'text' ? null : b.unit)
    tell(v)
    return h('div', { class: 'field' }, h('label', {}, b.label), input, note)
  }
  return [
    h('div', { class: 'head' }, h('small', {}, `Question ${i + 1} of ${D.asks.length} · needed for ${a.when}`), h('h2', {}, a.title)),
    h('section', {}, h('p', {}, a.why)),
    h('section', { class: 'do' }, h('h4', {}, 'How to do it'), h('ol', {}, a.how.map((t, k) => h('li', { class: 'flat' }, h('i', {}, k + 1), h('span', {}, t))))),
    a.photo ? h('section', { class: 'up' }, h('h4', {}, 'The photo has to show'), h('p', {}, a.photo)) : null,
    h('section', { class: 'answers' }, h('h4', {}, 'Your answer'), a.boxes.map(field)),
    h('div', { class: 'finish two' }, h('button', { class: 'big', onclick: () => { S.ask = D.asks[(i + 1) % D.asks.length].key; pages() } }, 'Next question'), h('button', { id: 'copy', onclick: e => copy(e.target) }, 'Copy all my answers')),
    h('p', { class: 'small' }, 'Paste the copied answers into the chat, and add your photos there.'),
  ]
}
const limit = b => b.choice || b.unit === 'text' ? '' : [b.guess !== null ? `We guessed ${mm(b.guess)}.` : '', b.most !== null && b.least !== null ? `It should be between ${mm(b.least)} and ${mm(b.most)}.` : b.most !== null ? `It may be ${mm(b.most)} at most.` : b.least !== null ? `It should be at least ${mm(b.least)}.` : ''].filter(Boolean).join(' ')
function answers() {
  const out = ['Answers from the assembly guide:']
  for (const a of D.asks) { const q = a.boxes.map(b => [b, given(a, b)]).filter(([, v]) => v !== undefined && v !== ''); if (q.length) out.push(`- ${a.title}: ${q.map(([b, v]) => `${b.label}: ${v}${b.unit && b.unit !== 'text' && !b.choice ? ` ${b.unit}` : ''}`).join('; ')}`) }
  for (const s of STEPS) if (kept.notes[s.key]) out.push(`- Note at step ${s.n}, ${s.title}: ${kept.notes[s.key]}`)
  return out.length > 1 ? out.join('\n') : 'No answers yet.'
}
async function copy(button) {
  const text = answers()
  try { await navigator.clipboard.writeText(text) } catch { const t = h('textarea', { value: text, style: 'position:fixed;opacity:0' }); document.body.append(t); t.select(); document.execCommand('copy'); t.remove() }
  button.textContent = 'Copied'
  setTimeout(() => { button.textContent = 'Copy all my answers' }, 1600)
}

// ------------------------------------------------------------------ page Report
function rightRow() {
  const r = row(), a = r.ask && D.asks.find(q => q.key === r.ask), n = { good: 0, tight: 0, open: 0 }
  D.report.forEach(g => g.rows.forEach(q => n[q.good]++))
  return [
    h('div', { class: 'head' }, h('small', {}, `${n.good} good · ${n.tight} tight · ${n.open} open`), h('h2', {}, r.title)),
    h('section', {}, h('dl', {}, h('dt', {}, 'Result'), h('dd', {}, h('b', { class: `value ${r.good}` }, r.value)), h('dt', {}, 'Needed'), h('dd', {}, r.need), h('dt', {}, 'How we know'), h('dd', {}, D.how[r.how]))),
    h('section', {}, h('p', {}, r.text)),
    a ? h('section', { class: 'ask' }, h('h4', {}, 'This settles it'), h('button', { class: 'link', onclick: () => { S.ask = a.key; tab('measure') } }, a.title)) : null,
    !r.view ? h('p', { class: 'small' }, 'This line is about the whole box, so the picture shows all of it.') : null,
    h('section', { class: 'why' }, h('h4', {}, 'Please read'), h('p', {}, 'A size in the 3D model is not a measurement, and no proof of electrical safety. A qualified person checks the finished box before it gets 220 V.')),
    S.row[0] === 0 && S.row[1] === 2 ? h('section', {}, h('h4', {}, 'What is different from the film plan with 13 steps'), h('dl', {}, D.changes.map(([x, y]) => [h('dt', {}, x), h('dd', {}, y)]))) : null,
  ]
}

let rightSign = ''
/** The same page keeps its place, a new one starts at its top. */
function rightSide() {
  const e = $('right'), y = e.scrollTop, sign = [S.tab, { build: S.step, parts: `${S.kind} ${S.one}`, measure: S.ask, report: S.row }[S.tab]].join(' '), same = sign === rightSign
  rightSign = sign
  e.replaceChildren(...{ build: rightStep, parts: rightPart, measure: rightAsk, report: rightRow }[S.tab]().filter(Boolean))
  e.scrollTop = same ? y : 0
  if (!same) left_at = 0
  if (S.tab === 'build') markList()
}

// ------------------------------------------------------------------ bottom: buttons and sliders
const FILM = script(STEPS, fastener)
const inFilm = i => clock(FILM.shots.find(q => q.step === i).at)
const START = STEPS.reduce((a, s) => [...a, a[a.length - 1] + s.take], [0]), ALL = START[STEPS.length]
function deck() {
  const e = $('deck')
  e.hidden = S.tab !== 'build'
  if (e.hidden) return
  const s = step(), k = doing(), lastOne = k === s.do.length - 1, text = h('p', {}, s.do[k].text)
  e.replaceChildren(
    h('div', { id: 'nowdo' }, h('i', {}, k + 1), text, h('div', {}, hands({ D, h, span, title, screw, nut }, s, s.do[k], h('button', { class: 'link', onclick: () => follow('wires') }, 'see the list')))),
    h('div', { class: 'buttons' },
      h('button', { onclick: () => go(S.step - 1), disabled: S.step === 0, id: 'prevstep' }, '⏮ Step before'),
      h('button', { onclick: back, disabled: S.step === 0 && k === 0, title: 'Key ←', id: 'back' }, '◀ Back'),
      h('button', { onclick: play, title: 'Space', id: 'play', class: 'strong' }, S.playing ? '❚❚ Pause' : '▶ Play'),
      h('button', { onclick: replay, title: 'Key R', id: 'replay' }, '↺ Again'),
      h('button', { onclick: next, disabled: S.step === STEPS.length - 1 && lastOne, title: 'Key →', class: 'strong', id: 'next' }, lastOne ? 'Next step ▶' : `Next: ${k + 2} of ${s.do.length} ▶`),
      h('button', { onclick: () => go(S.step + 1), disabled: S.step === STEPS.length - 1, id: 'nextstep' }, 'Step after ⏭'),
      h('label', {}, h('span', {}, 'Speed'), h('select', { id: 'speed', 'aria-label': 'Speed', onchange: q => { kept.set.speed = +q.target.value; save() } }, [0.25, 0.5, 1, 2].map(v => h('option', { value: String(v), selected: v === kept.set.speed }, `${v}×`)))),
      h('label', { class: 'check', title: 'The movement starts by itself when you open an instruction' }, h('input', { type: 'checkbox', checked: kept.set.play, onchange: q => { kept.set.play = q.target.checked; save() } }), 'Auto play')),
    h('div', { class: 'tracks' }, h('div', { class: 'track' }, h('span', {}, 'This step'), h('div', {}, h('div', { class: 'parts' }, s.do.map((d, i) => h('i', { style: `left:${d.at / s.take * 100}%;width:${(d.end - d.at) / s.take * 100}%`, class: i === k ? 'on' : '' }, i + 1))), h('input', { type: 'range', id: 'slide', min: 0, max: s.take, step: 0.01, value: S.t, 'aria-label': 'This step', oninput: q => { together(); S.playing = false; S.until = null; S.t = +q.target.value; tick() }, onchange: deck }))),
    h('div', { class: 'track all' }, h('span', {}, 'Whole build'), h('div', {}, h('div', { class: 'parts' }, Object.keys(D.phases).map(p => { const a = STEPS.findIndex(q => q.phase === p), b = STEPS.length - [...STEPS].reverse().findIndex(q => q.phase === p); return h('i', { style: `left:${START[a] / ALL * 100}%;width:${(START[b] - START[a]) / ALL * 100}%`, class: s.phase === p ? 'on' : '' }, p) })), h('input', { type: 'range', id: 'slideall', min: 0, max: ALL - 0.01, step: 0.05, value: START[S.step] + S.t, 'aria-label': 'Whole build', oninput: q => whole(+q.target.value), onchange: () => { pages() } })))))
  for (let size = 18; size > 12 && text.scrollHeight > text.clientHeight + 1; size--) text.style.fontSize = `${size - 1}px`      // two lines, also in a narrow window
}
function whole(v) {
  let i = 0
  while (i < STEPS.length - 1 && v >= START[i + 1]) i++
  const other = i !== S.step
  S.playing = false; S.until = null; S.step = i; S.t = v - START[i]
  if (other) { S.hidden.clear(); S.alpha.clear(); S.isolate = null; S.pick = null; S.wire = null; S.explode = 0; stage.auto = true; stage.flight = null; $('own').classList.remove('on'); kept.at = { step: i, do: 0 }; save(); left(); rightSide(); card(); inside() }
  tick()
}
function slide() { const a = $('slide'), b = $('slideall'); if (a) a.value = S.t; if (b) b.value = START[S.step] + S.t }

// ------------------------------------------------------------------ search at the top
function search(text) {
  const e = $('results'), q = text.trim().toLowerCase(), out = []
  if (q) {
    for (const [v, n] of Object.entries(BY_ID)) if (v.toLowerCase() === q || (q.length > 1 && v.toLowerCase().startsWith(q))) out.push([v, D.screws[n] ? D.screws[n][0] : TAKES[v] ? `Nut for screw ${id(TAKES[v])}: ${D.screws[TAKES[v]][0]}` : title(n), () => { S.kind = D.kindOf[n]; S.one = n; S.where = 'box'; tab('parts') }])
    D.kinds.forEach((k, i) => { if (`${k.name} ${k.know}`.toLowerCase().includes(q)) out.push([k.ids, k.name, () => { S.kind = i; S.one = null; S.where = 'alone'; tab('parts') }]) })
    STEPS.forEach((s, i) => { if (s.title.toLowerCase().includes(q) || `step ${s.n}` === q || String(s.n) === q) out.push([`Step ${s.n}`, s.title, () => go(i)]) })
    for (const s of STEPS.slice(1)) for (const w of s.wires) if (w.id.toLowerCase() === q || `${w.a} ${w.b}`.toLowerCase().includes(q)) out.push([w.id, `${w.a} → ${w.b}`, () => { go(s.n - 1, 0, { play: false }); wire(s, w) }])
  }
  e.hidden = !out.length
  e.replaceChildren(...out.slice(0, 9).map(([a, b, f]) => h('button', { onclick: () => { $('search').value = ''; e.hidden = true; f() } }, h('b', {}, a), b)))
}

// ------------------------------------------------------------------ all together
function pages() { frame(); toolbar(); left(); rightSide(); card(); deck(); inside(); legend(); S.tab === 'build' && stage.auto && $('own').classList.remove('on'); paint(); slide() }
function legend() {
  const q = S.tab === 'build' ? [['now', 'part of this step'], ['to', 'where it goes'], ['fast', 'screws and nuts'], ['ask', 'not verified']] : S.tab === 'parts' ? (S.where === 'box' ? [['now', 'this part'], ['fast', 'screws and nuts']] : []) : S.tab === 'measure' ? [['ask', 'measure here'], ['to', 'plugs and places']] : []
  $('legend').replaceChildren(...q.map(([k, text]) => h('span', {}, h('i', { style: `background:${INK[k]}` }), text)))
}
function menu() {
  $('menu').replaceChildren(
    h('button', { onclick: () => { const a = h('a', { href: URL.createObjectURL(new Blob([JSON.stringify(kept, null, 1)], { type: 'application/json' })), download: 'assembly_progress.json' }); a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000) }, id: 'export' }, 'Export'),
    h('label', { class: 'button' }, 'Import', h('input', { type: 'file', accept: '.json', hidden: true, id: 'import', onchange: async e => { try { read(await e.target.files[0].text()); save(); go(kept.at.step, kept.at.do, { play: false }) } catch { alert('This file is not from this guide.') } e.target.value = '' } })),
    h('button', { id: 'reset', onclick: () => { if (confirm('Delete all ticks, answers and notes? Export them first if you want to keep them.')) { kept = structuredClone(CLEAN); save(); go(0, 0, { play: false }) } } }, 'Reset'),
    h('button', { id: 'help', onclick: () => { $('helpbox').hidden = false } }, 'Help'))
}

stage.onpick = n => { if (S.tab !== 'build') return; choose(n === S.pick ? null : n) }
stage.onhover = (n, e) => {
  const q = $('hover')
  q.hidden = !n || S.tab !== 'build'
  if (q.hidden) return
  const r = $('picture').getBoundingClientRect(), at = HOME[n]
  q.replaceChildren(h('b', {}, id(n)), ` ${D.screws[n] ? D.screws[n][0] : title(n)}`, at ? h('small', {}, `step ${STEPS[at.step].n}`) : null)
  q.style.transform = `translate(${Math.min(e.clientX - r.left + 14, r.width - q.offsetWidth - 8)}px, ${Math.max(e.clientY - r.top - 34, 4)}px)`
}
$('search').oninput = e => search(e.target.value)
$('search').onkeydown = e => { if (e.key === 'Enter') { const b = $('results').querySelector('button'); b && b.click(); e.target.blur() } if (e.key === 'Escape') { e.target.value = ''; search(''); e.target.blur() } }
$('own').onclick = home
$('helpclose').onclick = $('start').onclick = () => { $('helpbox').hidden = true }
document.addEventListener('keydown', e => {
  if (/INPUT|TEXTAREA|SELECT/.test(e.target.tagName) && e.target.type !== 'range' && e.target.type !== 'checkbox') return
  if (e.ctrlKey || e.metaKey || e.altKey) return
  const k = e.key, b = S.tab === 'build'
  const f = k === 'ArrowRight' && b ? next : k === 'ArrowLeft' && b ? back : k === 'PageDown' && b ? () => go(S.step + 1) : k === 'PageUp' && b ? () => go(S.step - 1) : k === ' ' && b ? play : (k === 'r' || k === 'R') && b ? replay
    : k === '0' ? home : k >= '1' && k <= '6' ? () => look(VIEWS[+k - 1][1], VIEWS[+k - 1][2]) : (k === 'h' || k === 'H') && b ? () => hide(S.pick) : (k === 'i' || k === 'I') && b ? () => isolate(S.pick)
      : (k === 'e' || k === 'E') && b ? explode : (k === 'a' || k === 'A') && b ? () => { S.hidden.clear(); S.alpha.clear(); S.isolate = null; S.explode = 0; inside(); card(); paint(); home() } : k === '/' ? () => $('search').focus() : k === 'Escape' ? () => { $('helpbox').hidden = true; choose(null) } : null
  if (f) { e.preventDefault(); if (document.activeElement && document.activeElement !== document.body) document.activeElement.blur(); f() }
})

menu()
const ask = new URLSearchParams(location.search)
window.guide = { D, S, stage, kept: () => kept, go, tab, paint, tick, next, back, look, HOME, answers, judge, STEPS, START, ALL, direction, pages, choose, smooth }
if (ask.get('paper')) paper({ D, TOOLS, stage, h, which: ask.get('paper'), look: viewLook, extras: v => { extraSign = ''; stage.clearExtra(); S.words = []; viewExtras(v); return S.words }, limit, mm, span, HOME, STEPS, TAKES, id })
else if (ask.get('film')) film({ D, S, stage, h, paint, span, id, title, screw, nut })
else {
  $('helpbox').hidden = !fresh
  go(S.step, kept.at.do | 0, { play: false, fly: false })
  requestAnimationFrame(() => { stage.follow(step(), S.t); paint() })
}
document.body.classList.add('ready')
