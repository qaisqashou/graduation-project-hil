// Where every part is, at every moment of a step. The same rules as Poses in film_plan.py and guide_plan.py; guide_test.py compares both.
// Matrices are 16 numbers, row by row, in mm. Nothing here knows about the screen.

export const IDENTITY = [1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1]
const clamp = (v, a = 0, b = 1) => Math.min(Math.max(v, a), b)
export const smooth = t => { t = clamp(t); return t * t * t * (t * (6 * t - 15) + 10) }

export function mul(a, b) {
  const out = new Array(16)
  for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) out[r * 4 + c] = a[r * 4] * b[c] + a[r * 4 + 1] * b[4 + c] + a[r * 4 + 2] * b[8 + c] + a[r * 4 + 3] * b[12 + c]
  return out
}
export const shift = v => [1, 0, 0, v[0], 0, 1, 0, v[1], 0, 0, 1, v[2], 0, 0, 0, 1]
export const point = (m, p) => [0, 1, 2].map(r => m[r * 4] * p[0] + m[r * 4 + 1] * p[1] + m[r * 4 + 2] * p[2] + m[r * 4 + 3])

/** Turned around x, then y, then z, in degrees. */
export function turned(turn) {
  let m = IDENTITY
  turn.forEach((angle, k) => {
    if (!angle) return
    const c = Math.cos(angle * Math.PI / 180), s = Math.sin(angle * Math.PI / 180), [i, j] = [[1, 2], [2, 0], [0, 1]][k], r = IDENTITY.slice()
    r[i * 5] = c; r[j * 5] = c; r[i * 4 + j] = -s; r[j * 4 + i] = s
    m = mul(r, m)
  })
  return m
}

/** A place on a way: turned around a point (without one: the middle of the group), then moved. */
export function matrix(place, middle) {
  const about = place.about || middle
  return mul(mul(mul(shift(place.by), shift(about)), turned(place.turn)), shift(about.map(v => -v)))
}

const length = (a, b) => Math.hypot(a[0] - b[0], a[1] - b[1], a[2] - b[2])
const mix = (a, b, f) => a.map((v, i) => v * (1 - f) + b[i] * f)

export class Poses {
  constructor(parts, exploded) {
    this.parts = parts
    this.exploded = exploded
    this.kept = new Map()
  }

  middle(names) {
    const key = names.length === 1 ? names[0] : names
    if (this.kept.has(key)) return this.kept.get(key)
    const q = names.filter(n => this.parts[n]).map(n => this.parts[n])
    const out = [0, 1, 2].map(i => (Math.min(...q.map(a => a.low[i])) + Math.max(...q.map(a => a.high[i]))) / 2)
    this.kept.set(key, out)
    return out
  }

  /** How far a part is on its way in a move: 0 waits, 1 is there. */
  progress(move, name, t) { return (t - move.at - move.parts.indexOf(name) * move.gap) / move.take }

  /** The matrix of one move for one of its parts. turning: false leaves out the turning of a screw. */
  step(move, name, t, turning = true) {
    const done = this.progress(move, name, t), places = move.places
    const group = move.gap ? this.middle([name]) : this.middle(move.parts)
    let legs = [1], u = smooth(done), k = 0
    if (places.length > 2) {
      const long = places.slice(1).map((b, i) => Math.max(length(places[i].by, b.by), places[i].turn.some((v, q) => v - b.turn[q]) ? 26 : 14))
      const sum = long.reduce((a, b) => a + b, 0)
      legs = long.map(v => v / sum)
    }
    while (k < legs.length - 1 && u > legs[k] + 1e-12) u -= legs[k++]
    const f = clamp(u / legs[k]), a = places[k], b = places[k + 1]
    let m = matrix({ by: mix(a.by, b.by, f), turn: mix(a.turn, b.turn, f), about: a.about || b.about }, group)
    if (move.turns && turning) {
      const way = places[0].by, axis = way.reduce((best, v, i) => Math.abs(v) > Math.abs(way[best]) ? i : best, 0), far = Math.abs(way[axis])
      const turn = [0, 0, 0]
      turn[axis] = Math.sign(way[axis]) * 360 * move.turns * Math.min((1 - smooth(done)) * far / 12, 1)
      m = mul(m, matrix({ by: [0, 0, 0], turn, about: null }, this.middle([name])))
    }
    return m
  }

  /** From the final place of a part to where it is now. */
  pose(scene, name, t, turning = true) {
    let m = IDENTITY
    for (const move of this.moves(scene, name)) m = mul(this.step(move, name, t, turning), m)
    return mul(this.held(scene, name), m)
  }

  /** How the whole group lies during this step: a box that stands on its front wall, for example. */
  held(scene, name) {
    let m = IDENTITY
    for (const [names, place] of scene.hold) if (names.includes(name)) m = mul(matrix(place, this.middle(names)), m)
    return m
  }

  moves(scene, name) {
    scene.byPart = scene.byPart || new Map()
    if (!scene.byPart.has(name)) scene.byPart.set(name, scene.moves.filter(q => q.parts.includes(name)).sort((a, b) => a.parts.length - b.parts.length))
    return scene.byPart.get(name)
  }

  /** How much of a part is there: 0 hidden, 1 full size. */
  there(scene, name, t) {
    scene.set = scene.set || new Set(scene.shows)
    if (!scene.set.has(name)) return 0
    const mine = scene.moves.filter(q => q.parts.includes(name)), late = mine.filter(q => q.appear !== null).map(q => q.appear)
    const start = late.length ? clamp((t - Math.min(...late)) / 0.25) : 1, last = mine[mine.length - 1]
    return start * (last && last.out ? 1 - clamp((t - last.end) / 0.25) : 1)
  }

  /** How far a part flies away in the exploded view. e: 0 together, 1 apart. */
  explode(name, e) {
    const [first, then] = this.exploded[name] || [[0, 0, 0], [0, 0, 0]], a = smooth(e / 0.72), b = smooth((e - 0.5) / 0.5)
    return first.map((v, i) => v * a + then[i] * b)
  }
}

/** The camera at a moment: smooth between its stops. */
export function camera(scene, t) {
  const q = scene.cams
  if (t <= q[0].t) return q[0]
  for (let i = 1; i < q.length; i++) {
    const a = q[i - 1], b = q[i]
    if (t > b.t) continue
    const g = (t - a.t) / (b.t - a.t), f = q.length > 2 ? smooth(g) : g * g * (3 - 2 * g), mixed = (u, v) => u + (v - u) * f
    return { t, aim: a.aim.map((v, k) => mixed(v, b.aim[k])), angle: mixed(a.angle, b.angle), up: mixed(a.up, b.up), far: mixed(a.far, b.far) }
  }
  return q[q.length - 1]
}

/** Where a step that starts with a close-up is seen from first, so that everybody knows which corner it is. Nothing for the other steps. */
export function overview(scene) {
  const wide = widest(scene)
  return scene.cams[0].far < 0.6 * wide.far ? wide : null
}
export const widest = scene => scene.cams.reduce((a, c) => (c.far > a.far ? c : a))

/** Where the camera stands, seen from its aim, as a direction of length 1. */
export function direction(angle, up) {
  const a = angle * Math.PI / 180, u = up * Math.PI / 180
  return [Math.sin(a) * Math.cos(u), -Math.cos(a) * Math.cos(u), Math.sin(u)]
}
