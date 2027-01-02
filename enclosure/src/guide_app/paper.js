// The same facts on paper: pictures of all parts, the list of missing measurements, and the fit report. guide_test.py prints them as PDF files.
import { direction, INK } from './stage.js'

const CSS = `
@page { size: A4; margin: 13mm 12mm 13mm; }
#sheet { font: 10pt/1.38 "Segoe UI", sans-serif; color: #1b2430; }
#sheet h1 { font-size: 19pt; margin: 0 0 2mm; } #sheet h2 { font-size: 13pt; margin: 6mm 0 2mm; break-after: avoid; } #sheet p { margin: 0 0 2mm; }
.cards { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 3mm; padding-right: .5mm; }
.item { border: .3mm solid #d3d9e0; border-radius: 2mm; padding: 2mm; break-inside: avoid; display: grid; gap: .6mm; align-content: start; font-size: 8.6pt; line-height: 1.3; }
.item img { width: 100%; height: 23mm; object-fit: contain; } .item .no { font-size: 11.5pt; font-weight: 700; } .item b.name { font-size: 9.6pt; } .item .mix { color: #a64600; }
.q { border: .3mm solid #d3d9e0; border-radius: 2mm; padding: 2.4mm 3mm; margin: 0 0 3mm; break-inside: avoid; display: grid; grid-template-columns: 72mm 1fr; gap: 1mm 4mm; font-size: 8.9pt; line-height: 1.3; }
.q p { margin: 0 0 1mm !important; } .q small { font-size: 8.2pt !important; }
.q h3 { grid-column: 1 / -1; margin: 0; font-size: 11.5pt; } .q small { color: #5b6675; }
.q ol { margin: 0 0 1mm; padding-left: 4.5mm; list-style: decimal; } .q table { width: 100%; border-collapse: collapse; } .q td { padding: .7mm 0; border-top: .2mm solid #e3e7ec; vertical-align: bottom; } .q td:last-child { width: 30mm; border-bottom: .3mm solid #1b2430; text-align: right; color: #5b6675; font-size: 8pt; }
.shot { position: relative; width: 72mm; height: 54mm; border-radius: 1.5mm; overflow: hidden; background: #f4f6f9; } .shot img { width: 100%; height: 100%; }
.shot span { position: absolute; transform: translate(-50%, -50%); font-size: 7.4pt; font-weight: 700; padding: .2mm 1mm; border-radius: 1mm; background: #fff; border: .25mm solid #334155; white-space: nowrap; line-height: 1.25; }
.shot span.size { background: ${INK.ask}; border-color: ${INK.ask}; color: #fff; font-size: 8.4pt; } .shot span.to { border-color: ${INK.to}; color: #0d4fb3; } .shot span.ask { border-color: ${INK.ask}; color: #a64600; }
table.rows { width: 100%; border-collapse: collapse; font-size: 8.8pt; } .rows th { text-align: left; color: #5b6675; font-weight: 600; } .rows td, .rows th { padding: 1.3mm 2mm 1.3mm 0; border-top: .2mm solid #dfe4ea; vertical-align: top; } .rows tr { break-inside: avoid; }
.rows td:nth-child(1) { width: 40mm; font-weight: 600; } .rows td:nth-child(2) { width: 32mm; } .rows td:nth-child(3) { width: 34mm; }
.dot { display: inline-block; width: 2.6mm; height: 2.6mm; border-radius: 50%; margin-right: 1.5mm; } .good .dot { background: #16a34a; } .tight .dot { background: #e0a100; } .open .dot { background: ${INK.ask}; }
.tick { text-align: center !important; } .tick i { display: inline-block; width: 3.2mm; height: 3.2mm; border: .3mm solid #1b2430; border-radius: .5mm; vertical-align: middle; } .own td { height: 7.5mm; }
.wirelist { table-layout: fixed; } .wirelist th:nth-child(1) { width: 11mm; } .wirelist th:nth-child(2), .wirelist th:nth-child(3) { width: 42mm; } .wirelist th.tick, .wirelist th.step { width: 17mm; }
table.screws { width: 100%; border-collapse: collapse; font-size: 8.4pt; } .screws td, .screws th { padding: .7mm 2mm .7mm 0; border-top: .2mm solid #e3e7ec; text-align: left; } .screws tr { break-inside: avoid; }
.pages { break-before: page; }
`

export async function paper({ D, TOOLS, stage, h, which, look, extras, limit, mm, span, HOME, STEPS, TAKES, id }) {
  document.body.classList.add('paper')
  const sheet = h('div', { id: 'sheet' }), W = 1040, H = 780
  document.head.append(h('style', {}, CSS))
  document.body.append(sheet)
  await new Promise(done => setTimeout(done, 700))                          // the photos on the boards need a moment
  const shot = v => {
    const words = extras(v)
    stage.put(look(v))
    const c = stage.canvas, r = stage.renderer
    r.setPixelRatio(1); r.setSize(W, H, false)
    stage.camera.aspect = W / H
    stage.camera.updateProjectionMatrix()
    stage.set(v.cam[0], direction(v.cam[1], v.cam[2]), stage.far(v.cam[3]))
    stage.head.position.copy(stage.camera.position)
    stage.head.target.position.copy(stage.controls.target)
    stage.camera.near = Math.max(stage.camera.position.distanceTo(stage.controls.target) / 60, 2)
    stage.camera.updateProjectionMatrix()
    r.render(stage.scene, stage.camera)
    const copy = h('canvas', { width: W, height: H })
    const g = copy.getContext('2d')
    g.fillStyle = '#f4f6f9'
    g.fillRect(0, 0, W, H)
    g.drawImage(c, 0, 0)
    const place = words.map(w => { const p = stage.controls.target.clone().set(...w.p).project(stage.camera); return { ...w, x: (p.x + 1) * 50, y: (1 - p.y) * 50 - (w.kind === 'size' ? 0 : 4) } }).filter(w => w.x > 0 && w.x < 100 && w.y > 0 && w.y < 100)
    for (let n = 0; n < 40; n++) for (const a of place) for (const b of place) {
      const wide = (a.text.length + b.text.length) * 0.95 + 2.5
      if (a !== b && Math.abs(a.y - b.y) < 6.2 && Math.abs(a.x - b.x) < wide) { const s = a.y < b.y || (a.y === b.y && a.text < b.text) ? 0.4 : -0.4; a.y -= s; b.y += s }
    }
    return h('div', { class: 'shot' }, h('img', { src: copy.toDataURL('image/jpeg', 0.9) }), place.map(w => h('span', { class: w.kind, style: `left:${Math.min(Math.max(w.x, 2 + w.text.length * 0.95), 98 - w.text.length * 0.95)}%;top:${Math.min(Math.max(w.y, 5), 95)}%` }, w.text)))
  }
  if (which === 'parts') {
    const names = { P: 'Printed parts', E: 'Electronics', S: 'Screws', N: 'Nuts', A: 'Accessories' }
    sheet.append(h('h1', {}, 'All parts, with their numbers'), h('p', {}, 'Write the number on the part, or on its bag. The assembly guide uses the same numbers. All metal screws are the same: their number only says where they go.'),
      h('h2', {}, 'Still to buy'), h('table', { class: 'screws' }, h('tbody', {}, D.kinds.filter(k => k.buy).map(k => h('tr', {}, h('td', {}, k.name), h('td', {}, k.buy))))),
      h('h2', {}, 'Tools for the whole build'), h('table', { class: 'screws' }, h('tbody', {}, TOOLS.map(([t, where]) => h('tr', {}, h('td', {}, t), h('td', {}, `${where.length > 1 ? 'Steps' : 'Step'} ${where.join(', ')}`))))))
    for (const [g, name] of Object.entries(names)) sheet.append(h('h2', {}, name), h('div', { class: 'cards' }, D.kinds.filter(k => k.group === g).map(k => h('div', { class: 'item' }, h('img', { src: stage.thumb([k.parts[0]], k.dir, 560, 380) }), h('span', { class: 'no' }, k.ids), h('b', { class: 'name' }, `${k.count > 1 ? `${k.count} × ` : ''}${k.name}`), h('span', {}, k.know), k.size ? h('span', {}, `${k.size.map(mm).join(' × ')} mm · ${k.made}`) : h('span', {}, k.made),
      HOME[k.parts[0]] ? h('span', {}, `Step ${[...new Set(k.parts.map(n => STEPS[HOME[n].step].n))].join(', ')}`) : h('span', {}, 'Place not chosen yet'), k.mix ? h('span', { class: 'mix' }, k.mix) : null))))
    sheet.append(h('h2', { class: 'pages' }, 'Every screw'), h('table', { class: 'screws' }, h('thead', {}, h('tr', {}, ['No.', 'Step', 'Where', 'Holds', 'Ends in', 'Kind'].map(t => h('th', {}, t)))), h('tbody', {}, Object.keys(D.screws).sort((a, b) => id(a) < id(b) ? -1 : 1).map(n => h('tr', {}, [id(n), STEPS[HOME[n].step].n, D.screws[n][0], D.screws[n][1], D.screws[n][2], D.nylon.includes(n) ? 'nylon' : 'metal'].map(t => h('td', {}, String(t))))), h('tr', {}, ['S77 to S82', STEPS[HOME['clip screw'].step].n, 'Cable clips. You choose their places', 'P51 to P56', 'blocks on P30 and P36, hole of 2.9', 'metal'].map(t => h('td', {}, String(t)))))),
      h('h2', {}, 'Every nut'), h('table', { class: 'screws' }, h('thead', {}, h('tr', {}, ['No.', 'Step', 'Takes the screw', 'Where'].map(t => h('th', {}, t)))), h('tbody', {}, Object.keys(TAKES).sort().map(v => { const n = Object.keys(D.ids).find(q => D.ids[q] === v), s = TAKES[v]; return h('tr', {}, [v, STEPS[HOME[n].step].n, id(s), D.screws[s][0]].map(t => h('td', {}, String(t)))) }))))
    const box = () => h('td', { class: 'tick' }, h('i', {})), all = STEPS[0].wires, when = w => STEPS.slice(1).find(s => s.wires.some(q => q.id === w.id)).n
    sheet.append(h('h2', { class: 'pages' }, 'Every wire'), h('p', {}, `For step 1: put tape on both ends, write the number on it, and take a photo of each plug. Copied from your wiring map: Group 1 and hot water. The map leaves some points open, so your photos count more than this list.`),
      h('table', { class: 'screws wirelist' }, h('thead', {}, h('tr', {}, ['No.', 'From', 'To', 'What for', 'Connect in step', 'Number on it', 'Photo'].map((t, i) => h('th', { class: i > 4 ? 'tick' : i === 4 ? 'step' : '' }, t)))), h('tbody', {}, all.map(w => h('tr', {}, [w.id, w.a, w.b, w.what, when(w)].map(t => h('td', {}, String(t))), box(), box())))),
      h('h2', {}, 'Your other wires'), h('p', {}, 'A wire that is not in the list gets its own number. Write down both ends.'),
      h('table', { class: 'screws own wirelist' }, h('thead', {}, h('tr', {}, ['No.', 'From', 'To', 'What for', 'Number on it', 'Photo'].map((t, i) => h('th', { class: i > 3 ? 'tick' : '' }, t)))), h('tbody', {}, Array.from({ length: 12 }, (_, i) => h('tr', {}, h('td', {}, `X${i + 1}`), h('td', {}), h('td', {}), h('td', {}), box(), box())))))
  } else if (which === 'measure') {
    sheet.append(h('h1', {}, 'What we still need from you'), h('p', {}, 'A normal ruler is enough. Write your answer on the line, or type it on the page Measure of the assembly guide. It tells you at once if the size fits.'))
    D.asks.forEach((a, i) => sheet.append(h('div', { class: 'q' }, h('h3', {}, `${i + 1}. ${a.title}`), shot(a.view), h('div', {}, h('small', {}, `Needed for: ${a.when}`), h('p', {}, a.why), h('ol', {}, a.how.map(t => h('li', {}, t))), a.photo ? h('p', {}, h('b', {}, 'Photo: '), a.photo) : null,
      h('table', {}, h('tbody', {}, a.boxes.map(b => h('tr', {}, h('td', {}, b.label, h('br'), h('small', {}, b.choice ? b.choice.join(' / ') : limit(b))), h('td', {}, b.choice || b.unit === 'text' ? '' : b.unit)))))))))
  } else {
    const n = { good: 0, tight: 0, open: 0 }
    D.report.forEach(g => g.rows.forEach(r => n[r.good]++))
    sheet.append(h('h1', {}, 'Fit and clearance report'), h('p', {}, `Made on ${D.made}. ${n.good} lines are good, ${n.tight} are tight, and ${n.open} are open. Sizes are in mm.`), h('p', {}, h('b', {}, 'Please read: '), 'nothing of the real box is printed yet. Most numbers come from the 3D model, and the heights of your boards are estimates from photos. A size in a model is no proof that parts fit, and no proof of electrical safety. A qualified person checks the finished box before it gets 220 V.'),
      h('p', { class: 'good' }, h('i', { class: 'dot' }), 'good   ', h('span', { class: 'tight' }, h('i', { class: 'dot' }), 'tight: measure or try it first   '), h('span', { class: 'open' }, h('i', { class: 'dot' }), 'open: nobody has checked it yet')))
    for (const g of D.report) sheet.append(h('h2', {}, g.title), h('table', { class: 'rows' }, h('thead', {}, h('tr', {}, ['What', 'Result', 'Needed', 'How we know it'].map(t => h('th', {}, t)))), h('tbody', {}, g.rows.map(r => h('tr', { class: r.good }, h('td', {}, h('i', { class: 'dot' }), r.title), h('td', {}, r.value), h('td', {}, r.need), h('td', {}, h('b', {}, `${D.how[r.how]}. `), r.text))))))
    sheet.append(h('h2', {}, 'What changed against the 13 steps of the storyboard'), h('table', { class: 'rows' }, h('tbody', {}, D.changes.map(([a, b]) => h('tr', {}, h('td', {}, a), h('td', { colspan: 3 }, b))))))
  }
  await Promise.all([...sheet.querySelectorAll('img')].map(e => e.decode().catch(() => null)))
  document.body.classList.add('printed')
}
