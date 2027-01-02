// The 3D picture: parts, colours, helper shapes, names, camera and mouse. It knows nothing about the pages around it.
import {
  Box3, BoxGeometry, BufferAttribute, BufferGeometry, CircleGeometry, Color, ConeGeometry, CylinderGeometry, DirectionalLight, DoubleSide, EdgesGeometry, GridHelper, Group, HemisphereLight,
  LineBasicMaterial, LineSegments, Mesh, MeshBasicMaterial, MeshStandardMaterial, MOUSE, OrbitControls, PerspectiveCamera, PlaneGeometry, QuadraticBezierCurve3, Quaternion,
  Raycaster, RingGeometry, Scene, ShadowMaterial, SphereGeometry, SRGBColorSpace, TextureLoader, toCreasedNormals, TubeGeometry, Vector2, Vector3, WebGLRenderer,
} from './vendor/three.js'
import { camera as cameraAt, direction, IDENTITY, matrix, mul, point, Poses, shift, smooth } from './motion.js'

export const INK = { now: '#16a34a', to: '#1668e3', fast: '#f5b800', ask: '#ea6a0a', pick: '#a21caf', live: '#dc2626', signal: '#0f766e' }
const FOV = 26, HIGH = 2 * Math.tan(FOV / 2 * Math.PI / 180)
const UP = new Vector3(0, 0, 1)

const bytes = text => { const raw = atob(text), out = new Uint8Array(raw.length); for (let i = 0; i < raw.length; i++) out[i] = raw.charCodeAt(i); return out.buffer }
const middleOf = q => [0, 1, 2].map(i => (q.low[i] + q.high[i]) / 2)

export class Stage {
  /** canvas, over: the layer for names, lines: a 2D canvas for the thin lines to the names. */
  constructor({ canvas, over, lines, data }) {
    Object.assign(this, { canvas, over, lines, data })
    this.poses = new Poses(data.parts, data.exploded)
    this.renderer = new WebGLRenderer({ canvas, antialias: true, alpha: true, powerPreference: 'high-performance' })
    this.renderer.shadowMap.enabled = true
    this.scene = new Scene()
    this.camera = new PerspectiveCamera(FOV, 1, 4, 14000)
    this.camera.up.copy(UP)
    this.camera.position.set(-600, -1100, 800)
    this.controls = new OrbitControls(this.camera, canvas)
    Object.assign(this.controls, { enableDamping: false, screenSpacePanning: true, minDistance: 30, maxDistance: 7000, zoomSpeed: 1.1, rotateSpeed: 0.9 })
    this.controls.mouseButtons = { LEFT: MOUSE.ROTATE, MIDDLE: MOUSE.PAN, RIGHT: MOUSE.PAN }
    this.auto = true
    this.controls.addEventListener('start', () => { this.flight = null; if (this.auto) { this.auto = false; this.onfree && this.onfree() } })
    this.controls.addEventListener('change', () => this.need())
    this.lights()
    this.table()
    this.paints = new Map()
    this.parts = new Map()
    this.byMesh = new Map()
    this.load()
    this.helpers()
    this.labels = []
    this.tags = []
    this.mouse()
    this.dirty = true
    const loop = now => { this.tick(now); requestAnimationFrame(loop) }
    requestAnimationFrame(loop)
  }

  need() { this.dirty = true }

  lights() {
    this.scene.add(new HemisphereLight(0xffffff, 0xb4bcc8, 1.75))
    const sun = this.sun = new DirectionalLight(0xffffff, 1.7)
    sun.castShadow = true
    sun.shadow.mapSize.set(2048, 2048)
    sun.shadow.bias = -0.0005
    sun.shadow.normalBias = 0.8
    sun.shadow.radius = 3
    this.scene.add(sun, sun.target)
    this.head = new DirectionalLight(0xffffff, 0.75)
    this.scene.add(this.head, this.head.target)
  }

  table() {
    this.floor = new Group()
    const shade = new Mesh(new PlaneGeometry(6000, 6000), new ShadowMaterial({ opacity: 0.2 }))
    shade.receiveShadow = true
    const grid = new GridHelper(2000, 40, 0xc3cad4, 0xd9dee5)
    grid.rotation.x = Math.PI / 2
    grid.position.z = -0.4
    grid.material.transparent = true
    grid.material.opacity = 0.75
    grid.material.depthWrite = false
    this.floor.add(shade, grid)
    this.scene.add(this.floor)
  }

  // ---------------------------------------------------------------- models
  load() {
    const { model, bin, photos } = this.data, buffer = bytes(bin), loader = new TextureLoader()
    this.photos = {}
    for (const [name, url] of Object.entries(photos)) {
      const t = this.photos[name] = loader.load(url, () => { this.need(); this.onphoto && this.onphoto() })
      t.colorSpace = SRGBColorSpace
      t.anisotropy = 4
      t.flipY = true
    }
    const shapes = model.meshes.map(spec => {
      const raw = new Uint16Array(buffer, spec.v[0], spec.v[1] * 3), pos = new Float32Array(raw.length)
      for (let i = 0; i < raw.length; i++) pos[i] = raw[i] / 65535 * spec.size[i % 3]
      const g = new BufferGeometry()
      g.setAttribute('position', new BufferAttribute(pos, 3))
      if (spec.uv !== undefined) {
        const r = new Uint16Array(buffer, spec.uv, spec.v[1] * 2), uv = new Float32Array(r.length)
        for (let i = 0; i < r.length; i++) uv[i] = r[i] / 65535
        g.setAttribute('uv', new BufferAttribute(uv, 2))
      }
      g.setIndex(new BufferAttribute(spec.i[2] === 32 ? new Uint32Array(buffer, spec.i[0], spec.i[1]) : new Uint16Array(buffer, spec.i[0], spec.i[1]), 1))
      spec.groups.forEach(([start, count], k) => g.addGroup(start, count, k))
      return { edges: new EdgesGeometry(g, 28), body: toCreasedNormals(g, 0.6), inks: spec.groups.map(q => q[2]) }
    })
    this.marks = {}
    for (const [name, q] of [...Object.entries(model.parts), ...Object.entries(model.extra).filter(([, v]) => v.mesh !== undefined)]) {
      const shape = shapes[q.mesh], root = new Group()
      root.matrixAutoUpdate = false
      const mesh = new Mesh(shape.body, shape.inks.map(k => this.paint(k, 'plain', 1)))
      mesh.castShadow = mesh.receiveShadow = true
      const edges = new LineSegments(shape.edges, this.edge(1))
      root.add(mesh, edges)
      root.visible = false
      this.scene.add(root)
      this.parts.set(name, { name, root, mesh, edges, shape, at: q.at, look: '' })
      this.byMesh.set(mesh, name)
      shape.inks.forEach(k => { if (k.startsWith('mark ')) this.marks[k.slice(5)] = name })
    }
    const q = this.data.parts.jack                                             // the free place for the 5 V jack: only a block
    if (q) {
      const size = q.high.map((v, i) => v - q.low[i]), body = new BoxGeometry(...size), root = new Group(), edges = new LineSegments(new EdgesGeometry(body), this.edge(1))
      body.translate(...size.map(v => v / 2))
      edges.geometry.translate(...size.map(v => v / 2))
      body.clearGroups()
      body.addGroup(0, Infinity, 0)
      root.matrixAutoUpdate = false
      const mesh = new Mesh(body, [this.paint('jack', 'plain', 1)])
      root.add(mesh, edges)
      root.visible = false
      this.scene.add(root)
      this.parts.set('jack', { name: 'jack', root, mesh, edges, shape: { body, edges: edges.geometry, inks: ['jack'] }, at: q.low, look: '' })
      this.byMesh.set(mesh, 'jack')
    }
  }

  /** The paint of one material in one role. Roles: plain, now (green), fast (yellow), to (blue), ask (orange), quiet. */
  paint(name, role, alpha) {
    const key = `${name}|${role}|${alpha.toFixed(2)}`
    if (this.paints.has(key)) return this.paints.get(key)
    const q = this.data.model.materials[name], m = new MeshStandardMaterial({ roughness: 0.62, metalness: 0 }), c = new Color(q.color)
    if (q.photo) { m.map = this.photos[q.photo]; c.set('#ffffff') }
    if (role === 'quiet') c.lerp(new Color('#d7dbe0'), 0.55)
    else if (role !== 'plain') {
      const ink = new Color(INK[role])
      if (q.photo) { c.lerp(ink, 0.38); m.emissive = ink; m.emissiveIntensity = 0.16 } else { c.lerp(ink, role === 'now' ? 0.72 : 0.9); m.emissive = ink; m.emissiveIntensity = 0.12 }
    }
    m.color = c
    if (alpha < 1) Object.assign(m, { transparent: true, opacity: alpha, depthWrite: false })
    m.polygonOffset = true
    m.polygonOffsetFactor = 1
    m.polygonOffsetUnits = 1
    this.paints.set(key, m)
    return m
  }

  edge(alpha, ink = '#1b2430') {
    const key = `edge|${ink}|${alpha.toFixed(2)}`
    if (!this.paints.has(key)) this.paints.set(key, new LineBasicMaterial({ color: ink, transparent: true, opacity: ink === '#1b2430' ? 0.42 * alpha : alpha, depthWrite: false }))
    return this.paints.get(key)
  }

  /** A see-through copy of a part: where it goes, or a screw behind a wall. */
  shell(part, key, ink, front, behind) {
    if (!part[key]) {
      const g = part[key] = new Group()
      g.matrixAutoUpdate = false
      const flat = (opacity, depthTest, order) => { const m = new Mesh(part.shape.body, new MeshBasicMaterial({ color: ink, transparent: true, opacity, depthTest, depthWrite: false })); m.renderOrder = order; return m }
      const line = (opacity, depthTest, order) => { const m = new LineSegments(part.shape.edges, new LineBasicMaterial({ color: ink, transparent: true, opacity, depthTest, depthWrite: false })); m.renderOrder = order; return m }
      if (front) g.add(flat(front, true, 6), line(0.95, true, 7))
      g.add(flat(behind, false, 4), line(behind * 2, false, 5))
      this.scene.add(g)
    }
    return part[key]
  }

  // ---------------------------------------------------------------- helper shapes
  helpers() {
    const solid = (color, more = {}) => new MeshStandardMaterial({ color, roughness: 0.5, ...more })
    const rod = (r, long, z, paint, r2 = r) => { const m = new Mesh(new CylinderGeometry(r2, r, long, 28), paint); m.rotation.x = Math.PI / 2; m.position.z = z + long / 2; m.castShadow = true; return m }
    const steel = solid('#aab2bd'), dark = solid('#334155'), band = solid('#f1f5f9')
    this.driver = new Group()
    this.driver.add(rod(1.1, 4, 0, steel, 2.5), rod(2.5, 76, 4, steel), rod(9, 6, 80, dark, 11), rod(11, 70, 86, dark), rod(11.15, 5, 108, band), rod(11, 8, 156, dark, 8))
    this.bit = new Group()
    this.bit.add(rod(0.3, 2, 0, steel, 1.25), rod(1.25, 10, 2, steel), rod(1.7, 5, 12, solid('#dc2626')), rod(1.25, 24, 17, steel), rod(6, 8, 41, dark, 10), rod(10, 26, 49, dark))
    for (const g of [this.driver, this.bit]) { g.matrixAutoUpdate = false; g.visible = false; this.scene.add(g) }
    this.extra = new Group()                                                 // everything that is made new for a picture: zones, lines, sizes, posts, holes
    this.scene.add(this.extra)
    this.pick = new Group()
    this.pick.matrixAutoUpdate = false
    this.scene.add(this.pick)
  }

  clearExtra() {
    for (const o of [...this.extra.children]) { this.extra.remove(o); o.traverse(q => { q.geometry && q.geometry.dispose(); q.material && q.material.dispose && q.material.dispose() }) }
  }

  block(low, high, ink, m = IDENTITY, { fill = 0.3, through = 0.14, line = 1 } = {}) {
    const g = new Group(), size = high.map((v, i) => v - low[i]), box = new BoxGeometry(...size)
    const add = (opacity, depthTest, order) => { const q = new Mesh(box, new MeshBasicMaterial({ color: ink, transparent: true, opacity, depthTest, depthWrite: false, side: DoubleSide })); q.renderOrder = order; g.add(q) }
    if (fill) add(fill, true, 8)
    if (through) add(through, false, 7)
    if (line) { const q = new LineSegments(new EdgesGeometry(box), new LineBasicMaterial({ color: ink, transparent: true, opacity: line, depthTest: false })); q.renderOrder = 9; g.add(q) }
    g.matrixAutoUpdate = false
    g.matrix.set(...mul(m, shift(low.map((v, i) => v + size[i] / 2))))
    this.extra.add(g)
    return g
  }

  /** A line between two places, as an arc above them. */
  arc(a, b, ink, thick, high) {
    const A = new Vector3(...a), B = new Vector3(...b), mid = A.clone().add(B).multiplyScalar(0.5)
    mid.z = Math.max(a[2], b[2]) + high
    const curve = new QuadraticBezierCurve3(A, mid, B)
    const q = new Mesh(new TubeGeometry(curve, 36, thick, 8), new MeshBasicMaterial({ color: ink, transparent: true, opacity: 0.92, depthTest: false }))
    q.renderOrder = 12
    this.extra.add(q)
    for (const p of [A, B]) { const s = new Mesh(new SphereGeometry(thick * 2.1, 14, 10), new MeshBasicMaterial({ color: ink, depthTest: false, transparent: true })); s.position.copy(p); s.renderOrder = 13; this.extra.add(s) }
    return curve.getPoint(0.5).toArray()
  }

  /** A size line with arrows, moved away from the two points. */
  size(q, ink, m) {
    const a = q.a.map((v, i) => v + q.off[i]), b = q.b.map((v, i) => v + q.off[i]), put = p => point(m, p), pts = [put(a), put(b)]
    for (const [u, v] of [[q.a, a], [q.b, b]]) pts.push(put(u), put(v.map((w, i) => w + (q.off[i] ? Math.sign(q.off[i]) * 2 : 0))))
    const g = new BufferGeometry().setAttribute('position', new BufferAttribute(new Float32Array(pts.flat()), 3))
    const line = new LineSegments(g, new LineBasicMaterial({ color: ink, depthTest: false, transparent: true }))
    line.renderOrder = 14
    this.extra.add(line)
    const A = new Vector3(...pts[0]), B = new Vector3(...pts[1]), way = B.clone().sub(A), long = way.length(), head = Math.min(long * 0.34, 5)
    way.normalize()
    for (const [p, d] of [[A, way.clone().negate()], [B, way]]) {
      const c = new Mesh(new ConeGeometry(head * 0.3, head, 14), new MeshBasicMaterial({ color: ink, depthTest: false, transparent: true }))
      c.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), d)
      c.position.copy(p).addScaledVector(d, -head / 2)
      c.renderOrder = 15
      this.extra.add(c)
    }
    return A.add(B).multiplyScalar(0.5).toArray()
  }

  // ---------------------------------------------------------------- what to show
  /** look: {items: Map name -> {m, alpha, role, scale, through}, marks: names of blue pieces, ghosts: [{name, m}], floor, ...} */
  put(look) {
    this.look = look
    const box = new Box3().makeEmpty(), v = new Vector3()
    for (const [name, part] of this.parts) {
      const q = look.items.get(name), show = Boolean(q) && q.alpha > 0.01 && (q.scale === undefined || q.scale > 0.01)
      part.root.visible = show
      if (part.glow) part.glow.visible = false
      if (part.ghost) part.ghost.visible = false
      if (!show) continue
      let m = q.m
      if (q.scale !== undefined && q.scale < 1 && this.data.parts[name]) { const c = middleOf(this.data.parts[name]), k = q.scale; m = mul(mul(m, shift(c)), mul([k, 0, 0, 0, 0, k, 0, 0, 0, 0, k, 0, 0, 0, 0, 1], shift(c.map(w => -w)))) }
      const place = mul(m, shift(part.at))
      part.root.matrix.set(...place)
      part.place = m
      const alpha = Math.round(q.alpha * 20) / 20, blue = part.shape.inks.some(k => k.startsWith('mark ')) ? part.shape.inks.filter(k => look.marks.has(k.slice(5))).join() : ''
      const sign = `${q.role}|${alpha}|${blue}`
      if (part.look !== sign) {
        part.look = sign
        part.mesh.material = part.shape.inks.map(k => blue && look.marks.has(k.slice(5)) ? this.paint(k, 'to', Math.max(alpha, 0.85)) : this.paint(k, q.role, alpha))
        part.edges.material = this.edge(Math.max(alpha, 0.25))
        part.mesh.castShadow = alpha > 0.5
      }
      part.solid = alpha > 0.34
      if (q.through) { const g = this.shell(part, 'glow', INK.fast, 0, 0.3); g.visible = true; g.matrix.set(...place) }
      const s = this.data.parts[name]
      if (s && name !== 'mains cable' && name !== 'USB cable') for (const x of [s.low[0], s.high[0]]) for (const y of [s.low[1], s.high[1]]) for (const z of [s.low[2], s.high[2]]) box.expandByPoint(v.set(...point(m, [x, y, z])))
    }
    for (const { name, m } of look.ghosts || []) { const part = this.parts.get(name), g = this.shell(part, 'ghost', INK.to, 0.34, 0.12); g.visible = true; g.matrix.set(...mul(m, shift(part.at))) }
    this.bounds = box
    this.floor.visible = look.floor !== null && look.floor !== undefined
    if (this.floor.visible) this.floor.position.z = look.below && !box.isEmpty() ? Math.min(look.floor, box.min.z - 1) : look.floor          // pulled apart, some parts go lower than the table
    this.driver.visible = Boolean(look.driver)
    if (look.driver) this.driver.matrix.set(...look.driver)
    this.bit.visible = Boolean(look.bit)
    if (look.bit) this.bit.matrix.set(...look.bit)
    this.pick.clear()
    this.pick.visible = false
    const chosen = look.pick && this.parts.get(look.pick)
    if (chosen && chosen.root.visible) {
      const line = new LineSegments(chosen.shape.edges, this.pickInk || (this.pickInk = new LineBasicMaterial({ color: INK.pick, depthTest: false, transparent: true })))
      line.renderOrder = 20
      this.pick.add(line)
      this.pick.matrix.copy(chosen.root.matrix)
      this.pick.visible = true
    }
    const c = box.isEmpty() ? new Vector3(246, 146, 40) : box.getCenter(new Vector3()), r = box.isEmpty() ? 300 : Math.max(box.getSize(new Vector3()).length() / 2, 60)
    this.sun.position.set(c.x - r * 0.9, c.y - r * 1.1, c.z + r * 2.2)
    this.sun.target.position.copy(c)
    const cam = this.sun.shadow.camera
    Object.assign(cam, { left: -r * 1.25, right: r * 1.25, top: r * 1.25, bottom: -r * 1.25, near: r * 0.4, far: r * 5 })
    cam.updateProjectionMatrix()
    this.need()
  }

  /** Names beside the parts. Each one: {text, p: [x, y, z], kind, name, on}. on: the name must stand on its own part, and a part behind another one gets no name. */
  names(list) {
    while (this.tags.length < list.length) { const e = document.createElement('div'); this.over.append(e); this.tags.push(e) }
    this.tags.forEach((e, i) => {
      const q = list[i]
      e.style.display = q ? '' : 'none'
      if (!q) return
      if (e.textContent !== q.text) e.textContent = q.text
      const kind = `tag ${q.kind || ''}`
      if (e.className !== kind) { e.className = kind; q.wide = 0 }
      e.onclick = q.name ? () => this.onpick && this.onpick(q.name) : null
    })
    this.labels = list
    this.sized = false
    this.need()
  }

  // ---------------------------------------------------------------- camera
  resize() {
    const w = this.canvas.clientWidth, h = this.canvas.clientHeight, ratio = Math.min(window.devicePixelRatio || 1, 2)
    if (!w || !h) return
    if (this.w === w && this.h === h && this.ratio === ratio) return
    Object.assign(this, { w, h, ratio })
    this.renderer.setPixelRatio(ratio)
    this.renderer.setSize(w, h, false)
    this.lines.width = w * ratio
    this.lines.height = h * ratio
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.need()
    this.onsize && this.onsize()
  }

  /** The guide gives its cameras for a wide film picture. Here the picture can be narrow, so the camera goes back. */
  far(wide) { return wide * Math.max(0.877, 1.2 / Math.max(this.camera.aspect, 0.3)) }

  set(aim, dir, far) {
    this.controls.target.set(...aim)
    this.camera.position.set(...aim).addScaledVector(new Vector3(...dir), far)
    this.camera.lookAt(this.controls.target)
    this.controls.update()
  }

  /** The camera of a step at a moment. */
  follow(scene, t, wider = 1) {
    const q = cameraAt(scene, t)
    this.set(q.aim, direction(q.angle, q.up), this.far(q.far) * wider)
  }

  /** Flies there in half a second. */
  fly(aim, dir, far, ms = 480) {
    const from = this.camera.position.clone().sub(this.controls.target), d0 = from.length()
    this.flight = { start: performance.now(), ms, aim0: this.controls.target.clone(), aim1: new Vector3(...aim), dir0: from.normalize(), dir1: new Vector3(...dir).normalize(), d0, d1: far }
    this.need()
  }

  flying(now) {
    const q = this.flight, f = smooth((now - q.start) / q.ms)
    const turn = new Quaternion().slerpQuaternions(new Quaternion().setFromUnitVectors(UP, q.dir0), new Quaternion().setFromUnitVectors(UP, q.dir1), f)
    const aim = q.aim0.clone().lerp(q.aim1, f), dir = f >= 1 ? q.dir1 : UP.clone().applyQuaternion(turn)
    this.set(aim.toArray(), dir.toArray(), q.d0 + (q.d1 - q.d0) * f)
    if (f >= 1) { this.flight = null; this.landed && this.landed() }
    this.need()
  }

  /** Looks at a box from a side, so that it fills the picture. */
  fit(box, dir, ms = 480, air = 1.12) {
    if (box.isEmpty()) return
    const c = box.getCenter(new Vector3()), d = new Vector3(...dir).normalize(), up = Math.abs(d.z) > 0.999 ? new Vector3(0, 1, 0) : UP
    const side = new Vector3().crossVectors(up, d).normalize(), top = new Vector3().crossVectors(d, side), v = new Vector3()
    let far = 0
    for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) {
      v.set(x, y, z).sub(c)
      far = Math.max(far, v.dot(d) + Math.abs(v.dot(top)) * 2 / HIGH * air, v.dot(d) + Math.abs(v.dot(side)) * 2 / (HIGH * this.camera.aspect) * air)
    }
    this.auto = false
    this.fly(c.toArray(), d.toArray(), Math.max(far, 60), ms)
  }

  /** Looks at all visible parts from a side, so that together they fill the picture. A box around parts that lie apart would be mostly empty.
   * The upper edge stays free for the button and for names, the lower edge for the colours. */
  fitParts(dir, ms = 480) {
    const d = new Vector3(...dir).normalize(), up = Math.abs(d.z) > 0.999 ? new Vector3(0, 1, 0) : UP, side = new Vector3().crossVectors(up, d).normalize(), top = new Vector3().crossVectors(d, side), v = new Vector3(), all = []
    for (const [name, part] of this.parts) {
      const q = this.data.parts[name]
      if (!q || !part.root.visible || name.endsWith('cable')) continue
      for (const x of [q.low[0], q.high[0]]) for (const y of [q.low[1], q.high[1]]) for (const z of [q.low[2], q.high[2]]) { v.set(...point(part.place, [x, y, z])); all.push([v.dot(side), v.dot(top), v.dot(d)]) }
    }
    if (!all.length) return
    const wide = HIGH / 2 * this.camera.aspect * (1 - 52 / this.w), up_to = HIGH / 2 * (1 - 124 / this.h), down_to = HIGH / 2 * (1 - 72 / this.h)
    const c = [0, 1, 2].map(i => { let a = Infinity, b = -Infinity; for (const p of all) { a = Math.min(a, p[i]); b = Math.max(b, p[i]) } return (a + b) / 2 })
    const away = () => all.reduce((far, p) => Math.max(far, p[2] - c[2] + Math.max(Math.abs(p[0] - c[0]) / wide, (p[1] - c[1]) / up_to, (c[1] - p[1]) / down_to)), 60)
    for (let round = 0; round < 8; round++) {                                // near parts look larger, so the middle of the picture is not the middle of the parts
      const far = away(), q = [Infinity, -Infinity, Infinity, -Infinity]
      for (const p of all) { const deep = far - p[2] + c[2], x = (p[0] - c[0]) / deep, y = (p[1] - c[1]) / deep; q[0] = Math.min(q[0], x); q[1] = Math.max(q[1], x); q[2] = Math.min(q[2], y); q[3] = Math.max(q[3], y) }
      c[0] += (q[0] + q[1]) / 2 * far
      c[1] += (q[2] + q[3] - up_to + down_to) / 2 * far
    }
    this.auto = false
    this.fly(side.multiplyScalar(c[0]).addScaledVector(top, c[1]).addScaledVector(d, c[2]).toArray(), d.toArray(), away(), ms)
  }

  boxOf(names) {
    const box = new Box3().makeEmpty(), v = new Vector3()
    for (const n of names) {
      const part = this.parts.get(n), q = this.data.parts[n]
      if (!part || !part.root.visible || !q) continue
      const s = n.endsWith('cable') ? { low: q.low, high: [Math.min(q.high[0], 560), Math.min(q.high[1], 360), q.high[2]] } : q
      for (const x of [s.low[0], s.high[0]]) for (const y of [s.low[1], s.high[1]]) for (const z of [s.low[2], s.high[2]]) box.expandByPoint(v.set(...point(part.place, [x, y, z])))
    }
    return box
  }

  look_from() { const d = this.camera.position.clone().sub(this.controls.target).normalize(); return d.toArray() }

  // ---------------------------------------------------------------- mouse
  mouse() {
    const ray = new Raycaster(), at = new Vector2()
    let down = null
    this.partAt = (x, y) => {                                                // from the left and from the top, 0 to 1
      ray.setFromCamera(at.set(x * 2 - 1, 1 - y * 2), this.camera)
      const list = []
      for (const part of this.parts.values()) if (part.root.visible && part.solid) list.push(part.mesh)
      const q = ray.intersectObjects(list, false)[0]
      return q ? this.byMesh.get(q.object) : null
    }
    this.hit = e => { const r = this.canvas.getBoundingClientRect(); return this.partAt((e.clientX - r.left) / r.width, (e.clientY - r.top) / r.height) }
    this.canvas.addEventListener('pointerdown', e => { down = [e.clientX, e.clientY]; this.onhover && this.onhover(null) })
    this.canvas.addEventListener('pointerup', e => { if (down && Math.hypot(e.clientX - down[0], e.clientY - down[1]) < 5 && e.button === 0) this.onpick && this.onpick(this.hit(e)); down = null })
    let wait = 0
    this.canvas.addEventListener('pointermove', e => {
      if (down || e.buttons) return
      cancelAnimationFrame(wait)
      wait = requestAnimationFrame(() => this.onhover && this.onhover(this.hit(e), e))
    })
    this.canvas.addEventListener('pointerleave', () => this.onhover && this.onhover(null))
    this.canvas.addEventListener('dblclick', e => { const n = this.hit(e); if (n) this.fit(this.boxOf([n]), this.look_from(), 420, 1.9) })
  }

  // ---------------------------------------------------------------- drawing
  tick(now) {
    this.resize()
    if (this.flight) this.flying(now)
    this.onframe && this.onframe(now)
    if (!this.dirty || !this.w) return
    this.dirty = false
    this.draw()
  }

  draw() {
    this.head.position.copy(this.camera.position)
    this.head.target.position.copy(this.controls.target)
    this.camera.near = Math.max(this.camera.position.distanceTo(this.controls.target) / 60, 2)
    this.camera.updateProjectionMatrix()
    this.floor.traverse(o => { if (o.isLineSegments) o.visible = this.camera.position.z > this.floor.position.z })
    if (this.labels.some(q => q.on)) this.findParts()
    this.renderer.render(this.scene, this.camera)
    this.drawNames()
  }

  /** Where can the parts with a name be seen? Every part is drawn in its own flat colour into a corner of the picture, and these pixels are read. Right after that, the real picture covers them.
   * found: name -> [x, y] on the screen, or null for a part behind others. A see-through part is not in it. */
  findParts() {
    const R = this.renderer, gl = R.getContext(), part_of = this.flat ? this.flat.list : []
    if (!this.flat) {
      this.flat = { scene: new Scene(), list: part_of, number: new Map() }
      for (const part of this.parts.values()) {
        const k = part_of.length, mesh = new Mesh(part.shape.body, new MeshBasicMaterial({ color: new Color().setRGB(((k & 31) * 8 + 4) / 255, ((k >> 5) * 8 + 4) / 255, 1, SRGBColorSpace) }))
        mesh.matrixAutoUpdate = false
        this.flat.scene.add(mesh)
        this.flat.number.set(part.name, k + 1)
        part_of.push({ part, mesh })
      }
    }
    for (const { part, mesh } of part_of) { mesh.visible = part.root.visible && Boolean(part.solid); if (mesh.visible) { mesh.matrix.copy(part.root.matrix); mesh.matrixWorldNeedsUpdate = true } }
    const f = Math.min(1, 640 / (this.w * this.ratio)), W = Math.round(this.w * this.ratio * f), H = Math.round(this.h * this.ratio * f)
    R.setViewport(0, 0, W / this.ratio, H / this.ratio)
    R.render(this.flat.scene, this.camera)
    if (!this.pixels || this.pixels.length !== W * H * 4) { this.pixels = new Uint8Array(W * H * 4); this.numbers = new Uint16Array(W * H) }
    const px = this.pixels, ids = this.numbers
    gl.readPixels(0, 0, W, H, gl.RGBA, gl.UNSIGNED_BYTE, px)
    R.setViewport(0, 0, this.w, this.h)
    for (let i = 0; i < ids.length; i++) ids[i] = px[i * 4 + 2] > 250 ? (px[i * 4] >> 3) + ((px[i * 4 + 1] >> 3) << 5) + 1 : 0
    const inside = i => ids[i - 1] === ids[i] && ids[i + 1] === ids[i] && ids[i - W] === ids[i] && ids[i + W] === ids[i]           // not on an edge, where two colours mix
    const sums = new Map(), v = new Vector3()
    this.found = new Map()
    for (const q of this.labels) { const k = q.on && this.flat.number.get(q.name); if (k && part_of[k - 1].mesh.visible) sums.set(k, { q, n: 0, x: 0, y: 0, all: 0, ax: 0, ay: 0, low: [W, H], high: [0, 0] }) }
    for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) {
      const i = y * W + x, s = ids[i] && sums.get(ids[i])
      if (!s) continue
      s.all++; s.ax += x; s.ay += y
      s.low[0] = Math.min(s.low[0], x); s.low[1] = Math.min(s.low[1], y); s.high[0] = Math.max(s.high[0], x); s.high[1] = Math.max(s.high[1], y)
      if (inside(i)) { s.n++; s.x += x; s.y += y }
    }
    for (const [k, s] of sums) {
      const thin = s.n < 6
      if (thin && s.all < 8) { this.found.set(s.q.name, null); continue }
      v.set(...s.q.p).project(this.camera)
      // the place on the part that is next to a point. If the point itself is on the part, it stays where it is, so that the name moves smoothly
      const next = (px, py, far) => {
        let best = far * far, at = null
        for (let y = Math.max(s.low[1], Math.floor(py - far)); y <= Math.min(s.high[1], py + far); y++) for (let x = Math.max(s.low[0], Math.floor(px - far)); x <= Math.min(s.high[0], px + far); x++) {
          const d = (x + 0.5 - px) ** 2 + (y + 0.5 - py) ** 2
          if (d < best && ids[y * W + x] === k && (thin || inside(y * W + x))) { best = d; at = [x + 0.5, y + 0.5] }
        }
        return at && Math.abs(at[0] - px) <= 0.5 && Math.abs(at[1] - py) <= 0.5 ? [px, py] : at
      }
      const own = next((v.x + 1) / 2 * W, (v.y + 1) / 2 * H, 12) || (thin ? next(s.ax / s.all + 0.5, s.ay / s.all + 0.5, W) : next(s.x / s.n + 0.5, s.y / s.n + 0.5, W))           // its usual place, or the middle of what can be seen
      const at = own && [own[0] / W, 1 - own[1] / H]
      this.found.set(s.q.name, at && (!thin || this.partAt(...at) === s.q.name) ? [at[0] * this.w, at[1] * this.h] : null)
    }
  }

  drawNames() {
    const list = this.labels, v = new Vector3(), g = this.lines.getContext('2d'), k = this.ratio
    g.setTransform(k, 0, 0, k, 0, 0)
    g.clearRect(0, 0, this.w, this.h)
    if (!list.length) return
    if (!this.sized) { list.forEach((q, i) => { const e = this.tags[i]; q.wide = e.offsetWidth; q.tall = e.offsetHeight }); this.sized = true }
    const on = [], shown = new Set()                                          // the USB cable and its plug are one part with one number: it stands on the plug, if that can be seen
    list.forEach((q, i) => {
      v.set(...q.p).project(this.camera)
      const at = q.on ? this.found.get(q.name) : undefined
      const seen = (at || ((at !== null || q.kind === 'pick') && v.z < 1 && Math.abs(v.x) < 1.15 && Math.abs(v.y) < 1.15 && (!q.seen || q.seen(this.camera.position.toArray())))) && !(q.on && shown.has(q.text))
      if (seen && q.on) shown.add(q.text)
      this.tags[i].style.visibility = seen ? '' : 'hidden'
      if (!seen) return
      q.sx = at ? at[0] : (v.x + 1) / 2 * this.w
      q.sy = at ? at[1] : (1 - v.y) / 2 * this.h
      q.x = q.sx
      q.y = q.kind && q.kind.includes('floor') ? q.sy : q.sy - 20
      on.push(q)
    })
    on.sort((a, b) => a.y - b.y)
    for (let round = 0; round < 24; round++) {                              // names that lie on each other move apart
      let moved = false
      for (let i = 0; i < on.length; i++) for (let j = i + 1; j < on.length; j++) {
        const a = on[i], b = on[j], dx = (a.wide + b.wide) / 2 + 3 - Math.abs(a.x - b.x), dy = (a.tall + b.tall) / 2 + 2 - Math.abs(a.y - b.y)
        if (dx <= 0 || dy <= 0) continue
        moved = true
        if (dy <= dx) { const s = (a.y <= b.y ? 1 : -1) * dy / 2; a.y -= s; b.y += s } else { const s = (a.x <= b.x ? 1 : -1) * dx / 2; a.x -= s; b.x += s }
      }
      if (!moved) break
    }
    list.forEach((q, i) => {
      if (q.x === undefined || this.tags[i].style.visibility === 'hidden') return
      q.x = Math.min(Math.max(q.x, q.wide / 2 + 4), this.w - q.wide / 2 - 4)
      q.y = Math.min(Math.max(q.y, q.tall / 2 + 4), this.h - q.tall / 2 - 4)
      this.tags[i].style.transform = `translate(${Math.round(q.x - q.wide / 2)}px, ${Math.round(q.y - q.tall / 2)}px)`
      if (q.kind && (q.kind.includes('floor') || q.kind.includes('size'))) return
      if (Math.abs(q.y - q.sy) < q.tall / 2 && Math.abs(q.x - q.sx) < q.wide / 2) return
      g.strokeStyle = 'rgba(27,36,48,.55)'
      g.lineWidth = 1
      g.beginPath()
      g.moveTo(q.x, q.y + (q.sy > q.y ? q.tall / 2 : -q.tall / 2))
      g.lineTo(q.sx, q.sy)
      g.stroke()
      g.fillStyle = 'rgba(27,36,48,.8)'
      g.beginPath()
      g.arc(q.sx, q.sy, 2, 0, 7)
      g.fill()
    })
  }

  /** A small picture of some parts, as a data address. */
  thumb(names, dir, w, h, turn = [0, 0, 0]) {
    const before = { look: this.look, labels: this.labels, cam: this.camera.clone(), aim: this.controls.target.clone(), flight: this.flight, w: this.w, h: this.h, auto: this.auto }
    const items = new Map(names.map(n => [n, { m: matrix({ by: [0, 0, 0], turn, about: null }, this.data.parts[n] ? middleOf(this.data.parts[n]) : [0, 0, 0]), alpha: 1, role: 'plain' }]))
    this.put({ items, marks: new Set(), floor: null })
    this.renderer.setPixelRatio(1)
    this.renderer.setSize(w, h, false)
    this.camera.aspect = w / h
    this.camera.updateProjectionMatrix()
    this.fit(this.boxOf(names), dir, 1, 1.1)
    const f = this.flight
    this.set(f.aim1.toArray(), f.dir1.toArray(), f.d1)
    this.head.position.copy(this.camera.position)
    this.head.target.position.copy(this.controls.target)
    this.camera.near = Math.max(f.d1 / 60, 1)
    this.camera.updateProjectionMatrix()
    this.renderer.render(this.scene, this.camera)
    const c = document.createElement('canvas')
    c.width = w; c.height = h
    c.getContext('2d').drawImage(this.canvas, 0, 0, w, h)
    const url = c.toDataURL('image/png')
    this.w = 0
    this.camera.copy(before.cam)
    this.controls.target.copy(before.aim)
    Object.assign(this, { flight: before.flight, auto: before.auto })
    this.resize()
    if (before.look) this.put(before.look)
    return url
  }
}

export { Box3, CircleGeometry, direction, DoubleSide, IDENTITY, matrix, Mesh, MeshBasicMaterial, middleOf, mul, point, Quaternion, RingGeometry, shift, smooth, Vector3 }
