// Everything here is in pixels of the machine photo (1448 x 1086), measured from the top left corner
// of the glass that shows in the gauge's window. The tube's black bore starts at BORE_X.
const GLASS = { left: '30.23%', top: '50.57%', width: '2.54%', height: '8.01%' };
const BORE_X = 12.4;

// LOW (20%) and FULL (86%) in HilContext land on the lines under MIN and MAX beside the glass.
const EMPTY_Y = 87.2;
const PX_PER_PCT = 0.9231;

// Below, 0 is the water surface and x runs across the bore. The surface curves up at the glass.
const SURFACE = 'M0 -1.7 C.5 -.5 2.6 0 8.6 0 S16.7 -.5 17.2 -1.7';
const WATER = `${SURFACE} V100 H0 Z`;
const CURVED_EDGE = 'M0 -1.7 C.5 -2.6 3 -3 8.6 -3 S16.7 -2.6 17.2 -1.7 C16.7 -.5 14.6 0 8.6 0 S.5 -.5 0 -1.7 Z';
const BUBBLES = [[3.3, 8.5, 0.8], [13.4, 15.5, 1], [12.2, 18.6, 0.55], [4.6, 29, 0.6], [14.1, 40, 0.75], [3.2, 52, 0.9], [12.6, 66, 0.7]];

/** One gradient from [offset, colour, opacity] stops: across from left to right, or down from y1 to y2. */
function Gradient({ id, stops, y1, y2 }) {
  const direction = y2 === undefined ? {} : { gradientUnits: 'userSpaceOnUse', x1: 0, x2: 0, y1, y2 };
  return (
    <linearGradient id={id} {...direction}>
      {stops.map(([offset, color, opacity = 1]) => <stop key={offset} offset={offset} stopColor={color} stopOpacity={opacity} />)}
    </linearGradient>
  );
}

/**
 * The water in the glass tube of the machine's level gauge. `level` is the virtual boiler level in %;
 * `moving` is true while water flows into or out of the boiler, and makes the surface bob.
 */
export default function GaugeWater({ level, moving }) {
  return (
    <svg className={`gauge-glass ${moving ? 'moving' : ''}`} viewBox="0 0 36.8 87" preserveAspectRatio="none" style={GLASS} aria-hidden="true">
      <defs>
        {/* Light comes from the left, as in the photo, and the round water gathers it on the right */}
        <Gradient id="gauge-body" stops={[[0, '#0d1d28'], [0.045, '#264a60'], [0.1, '#a6c5d5'], [0.15, '#4a758e'], [0.28, '#2c556d'], [0.5, '#23475d'], [0.7, '#2f5b74'], [0.84, '#5b8aa5'], [0.94, '#386680'], [1, '#10212c']]} />
        <Gradient id="gauge-depth" y1={0} y2={80} stops={[[0, '#d8f0f8', 0.3], [0.05, '#d8f0f8', 0.12], [0.13, '#d8f0f8', 0.02], [0.2, '#03121a', 0], [0.34, '#03121a', 0.13], [0.42, '#03121a', 0.06], [0.6, '#03121a', 0.2], [0.72, '#03121a', 0.17], [1, '#03121a', 0.5]]} />
        <Gradient id="gauge-rim" stops={[[0, '#cfe6ef', 0.15], [0.12, '#f4fbfd', 0.95], [0.3, '#fff', 0.9], [0.55, '#d5e9f1', 0.55], [0.8, '#e6f4f9', 0.8], [0.93, '#cfe6ef', 0.45], [1, '#cfe6ef', 0.1]]} />
        <Gradient id="gauge-edge" y1={-3} y2={0} stops={[[0, '#bcd8e3', 0], [1, '#bcd8e3', 0.42]]} />
        <Gradient id="gauge-wall" y1={-3} y2={6} stops={[[0, '#7fb4ca', 0], [1, '#7fb4ca', 0.17]]} />
        <Gradient id="gauge-shine" stops={[[0, '#cfdcea', 0], [0.2, '#cfdcea', 0.09], [0.34, '#cfdcea', 0.07], [0.55, '#cfdcea', 0], [0.86, '#cfdcea', 0.02], [1, '#cfdcea', 0]]} />
        <Gradient id="gauge-shade" y1={0} y2={87} stops={[[0, '#000', 0.8], [0.03, '#000', 0.35], [0.09, '#000', 0], [0.91, '#000', 0], [0.96, '#000', 0.45], [1, '#000', 0.95]]} />
      </defs>

      {/* A faint reflection, so the empty part of the tube looks like glass too */}
      <rect x={BORE_X} width="17.2" height="87" fill="url(#gauge-shine)" />

      <g className="gauge-water" style={{ transform: `translate(${BORE_X}px, ${EMPTY_Y - level * PX_PER_PCT}px)` }}>
        <g className="gauge-bob">
          {/* The glass on both sides picks up some of the water's colour */}
          <path d="M-6.2 -3 H0 V100 H-6.2 Z M17.2 -3 H22.8 V100 H17.2 Z" fill="url(#gauge-wall)" />
          <path d={WATER} fill="url(#gauge-body)" />
          <path d={WATER} fill="url(#gauge-depth)" />
          {BUBBLES.map(([x, y, r]) => (
            <g key={y}>
              <circle cx={x} cy={y} r={r} fill="#0a2230" fillOpacity=".35" stroke="#e4f4fa" strokeOpacity=".62" strokeWidth=".42" />
              <circle cx={x - r * 0.35} cy={y - r * 0.4} r={r * 0.34} fill="#fff" fillOpacity=".9" />
            </g>
          ))}
          <path d={CURVED_EDGE} fill="url(#gauge-edge)" />
          <path d={SURFACE} transform="translate(0 1.5)" fill="none" stroke="#04121a" strokeOpacity=".38" strokeWidth="1.4" />
          <path d={SURFACE} fill="none" stroke="url(#gauge-rim)" strokeWidth="1.05" />
        </g>
      </g>

      {/* The window's frame shades the top and the bottom of the tube */}
      <rect x={BORE_X} width="17.2" height="87" fill="url(#gauge-shade)" />
    </svg>
  );
}
