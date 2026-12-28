import React from 'react';
import { AlertTriangle } from 'lucide-react';
import { useHil } from '../context/HilContext';
import { MIN_PRESSURE_BAR, READY_TEMP_C, STEAM_FULL_FROM_BAR, steamStrength } from '../domain/boilerModel';
import { GROUPS, STOP_BUTTON_INDEX, getBrewChecks, TELEMETRY_STALE_MS } from '../domain/brewControl';
import machineImage from '../assets/espresso-machine.png';
import cupGlass from '../assets/espresso-cup-glass.png';
import railFront from '../assets/espresso-rail-front.png';
import { espresso } from '../effects/espresso';
import { hotWater } from '../effects/hotWater';
import { steam } from '../effects/steam';
import { useNow } from '../hooks/useNow';
import EffectCanvas from './EffectCanvas';
import GaugeWater from './GaugeWater';
import MachineScreen from './MachineScreen';

const NOTICE_MS = 8000;

const PHASE_LABELS = {
  waiting_valve: 'Waiting for valve + pump',
  flowing: 'Flowmeter pulsing',
};

function GroupStatus({ group, hilState, now }) {
  const checks = getBrewChecks(hilState, group, now);
  const session = hilState.dose[group];
  const failed = checks.filter((c) => !c.ok);
  const [badge, badgeColor] = session ? ['DELIVERING', 'bg-blue-400/10 text-blue-400']
    : failed.length === 0 ? ['READY', 'bg-hilGreen/10 text-hilGreen']
      : failed.every((c) => c.warnOnly) ? ['BOILER NOT READY', 'bg-amber-400/10 text-amber-400']
        : ['NOT READY', 'bg-red-400/10 text-red-400'];
  const stopPress = session?.stopPress;
  let elapsed = null;
  if (session?.phase === 'flowing') {
    elapsed = ((now - session.flowStartedAt) / 1000).toFixed(1);
  }

  return (
    <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 flex-1 min-w-[260px]">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-bold text-white">{GROUPS[group].label}</h3>
        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${badgeColor}`}>{badge}</span>
      </div>

      {session ? (
        <div className="text-xs text-gray-300 flex flex-col gap-1">
          <span>
            <span className="text-gray-500">Button:</span> {session.label}
            {session.mode === 'board' && session.phase === 'flowing' && ' (programmed dose, press again to stop early)'}
            {session.mode === 'manual' && ' (button 5, pours until you press it again)'}
            {session.mode === 'external' && ' (started outside dashboard, flows while valve + pump on)'}
            {session.mode === 'test' && ' (automatic test on the Test Runner page)'}
          </span>
          <span><span className="text-gray-500">Phase:</span> {stopPress && !stopPress.ignored ? 'Waiting for the Aurelia to stop' : PHASE_LABELS[session.phase]}</span>
          {elapsed && <span><span className="text-gray-500">Flow time:</span> {elapsed} s</span>}
          {stopPress?.ignored && <span className="text-orange-400">The Aurelia did not stop on the last press. Water flows until it closes the valve.</span>}
          {session.pulsesSuppressed && <span className="text-orange-400">Pulses suppressed by fault injection</span>}
        </div>
      ) : (
        <ul className="flex flex-col gap-1">
          {checks.map((c) => (
            <li key={c.id} className={`text-xs flex items-center gap-2 ${c.ok ? 'text-gray-400' : c.warnOnly ? 'text-amber-400' : 'text-red-400'}`}>
              <span className={`w-1.5 h-1.5 rounded-full ${c.ok ? 'bg-hilGreen' : c.warnOnly ? 'bg-amber-400' : 'bg-red-400'}`} />
              {c.label}{!c.ok && c.warnOnly && ' - warning only, the press is still sent'}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

const MACHINE_HOTSPOTS = {
  // Estimated coordinates for the real photo of Aurelia II
  g1: [
    { x: 39.9, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Single' },
    { x: 42.9, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Double' },
    { x: 46.1, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Long' },
    { x: 49.1, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Too long' },
    { x: 52.5, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Stop' }
  ],
  g2: [
    { x: 66.0, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Single' },
    { x: 69.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Double' },
    { x: 72.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Long' },
    { x: 75.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Too long' },
    { x: 78.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Stop' }
  ]
};

// Hot-water key (✱, first key on the left keypad).
const HOT_WATER_KEY = { x: 21.4, y: 24.6, w: 2.8, h: 3.6, label: 'Hot water' };

// Mouth of the hot-water tap, tips of the two steam wands, and the drip tray under each. All
// measured on the machine photo, in % of it.
const HOT_WATER_TAP = { x: 21.2, y: 41.85, tray: 65.7 };
const STEAM_WANDS = {
  left: { x: 17.4, y: 60.2, tray: 66 },
  right: { x: 91.7, y: 59.3, tray: 66.2 },
};

function MachineHotspot({ spot, onClick, active, flashing }) {
  return (
    <button
      className={`machine-hotspot${active || flashing ? ' active' : ''}${flashing ? ' flashing' : ''}`}
      style={{
        left: `${spot.x}%`,
        top: `${spot.y}%`,
        width: `${spot.w}%`,
        height: `${spot.h}%`,
      }}
      title={spot.label}
      aria-label={spot.label}
      onClick={onClick}
    />
  );
}

// Espresso glass under each group, in % of the machine photo. It stands on the chrome cup rail; the
// rail's front bar is drawn over its base (espresso-rail-front.png) so it sits in the rail rather than
// floating in front of it.
const CUP = { width: 8.5, height: 11.787, top: 49.173 };
// x: middle of the glass. spouts: the outlets measured on the photo. Group 1's right outlet sits behind
// the handle, so that stream starts along the handle's slanted edge.
const CUPS = {
  g1: { x: 45.275, spouts: [{ x: 42.58, y: 45.72 }, { x: 48.0, y: 45.8, slant: 1.34 }] },
  g2: { x: 70.9, spouts: [{ x: 68.29, y: 45.42 }, { x: 73.55, y: 45.42 }] },
};
// Cut-out of the cup rail's front bar under the two glasses, placed back exactly where it is in the photo.
const RAIL_OVERLAY = { left: '38.674%', top: '59.853%', width: '38.674%' };

// The canvas draws the coffee and the view through the glass; the picture over it holds the glass's own
// lines and reflections. A new pour starts with a fresh glass, which then keeps its coffee until the next.
function EspressoCup({ x, spouts, brewing }) {
  return (
    <>
      <EffectCanvas className="espresso-pour" effect={espresso} x={x} y={CUP.top} spouts={spouts} open={brewing} />
      <img
        className="cup-glass"
        src={cupGlass}
        alt=""
        draggable="false"
        style={{ left: `${x - CUP.width / 2}%`, top: `${CUP.top}%`, width: `${CUP.width}%`, height: `${CUP.height}%` }}
      />
    </>
  );
}

const InteractiveMachine = () => {
  const { hilState, dispatch, pressGroupButton, pressHotWaterButton } = useHil();
  const { simulation, dose, connection } = hilState;
  const now = useNow(250);
  // Board outputs keep their last value after the link drops, so the machine only shows
  // them while frames arrive. Without live telemetry every output reads unknown.
  const telemetryLive = connection.serial === 'connected' && connection.lastTelemetryAt !== null
    && now - connection.lastTelemetryAt <= TELEMETRY_STALE_MS;
  const boardOutputs = telemetryLive ? hilState.boardOutputs : {};
  const onOff = (value, on, off) => (!telemetryLive ? 'UNKNOWN' : value === 1 ? on : off);

  // Last button result shown in the terminal: { text, blocked }
  const [lastCommand, setLastCommand] = React.useState(null);

  // Message over the machine for a few seconds: a press that was not sent (blocked), or a warning.
  const [notice, setNotice] = React.useState(null);
  React.useEffect(() => {
    if (!notice) return undefined;
    const timer = setTimeout(() => setNotice(null), NOTICE_MS);
    return () => clearTimeout(timer);
  }, [notice]);

  // Mechanical steam valves: nothing goes to the board, but the steam cools the virtual boiler.
  // Its pressure decides how strong the steam is, and it only runs while the board is connected.
  const { steamLeft, steamRight, boilerLive, boilerPressureBar } = simulation;
  const steamLevel = boilerLive ? steamStrength(boilerPressureBar) : 0;
  const steamWord = steamLevel === 0 ? 'no steam' : steamLevel < 1 ? 'weak steam' : 'strong steam';
  const openLevers = [steamLeft && 'LEFT', steamRight && 'RIGHT'].filter(Boolean).join(' + ');
  const toggleSteam = (lever) => {
    const opening = !simulation[lever];
    dispatch({ type: 'SET_SIMULATION', payload: { [lever]: opening } });
    setNotice(!opening || steamLevel > 0 ? null : {
      text: boilerLive
        ? `No steam: boiler pressure ${boilerPressureBar.toFixed(2)} bar. Steam starts at ${MIN_PRESSURE_BAR} bar.`
        : 'No steam: the simulated boiler runs only while the board is connected.',
    });
  };

  // The water flows when the pump (PM) and the respective brew valve (EV1/EV2) are both ON.
  const isG1Brewing = boardOutputs.pm === 1 && boardOutputs.ev1 === 1;
  const isG2Brewing = boardOutputs.pm === 1 && boardOutputs.ev2 === 1;
  const isFilling = boardOutputs.pm === 1 && boardOutputs.evl === 1;
  // The hot-water tap pours while the board holds its hot-water valve (EVHW) open. PM is not
  // required: the tap is fed through EVHW, and the bench PM indication currently stays ON.
  const isHotWater = boardOutputs.evhw === 1;

  // Virtual boiler level (rises while the board refills with EVL + PM)
  const waterLevel = simulation.boilerLevelPct;

  // Show a button result in the terminal, then clear it after 5 seconds
  const showButtonResult = (label, result) => {
    const entry = result.accepted
      ? { text: `> ${result.command}`, blocked: false }
      : { text: `${label} refused - ${result.reasons.join('; ')}`, blocked: true };
    setLastCommand(entry);
    if (!result.accepted) setNotice({ text: `${label} not sent: ${result.reasons.join('. ')}.`, blocked: true });
    else setNotice(result.warning ? { text: `${result.warning} The press was still sent, so watch what the Aurelia does.` } : null);
    setTimeout(() => {
      setLastCommand(prev => prev === entry ? null : prev);
    }, 5000);
  };

  const handleButtonPress = (group, index) => {
    showButtonResult(MACHINE_HOTSPOTS[group][index].label, pressGroupButton(group, index));
  };

  const handleHotWaterPress = () => {
    showButtonResult(HOT_WATER_KEY.label, pressHotWaterButton());
  };

  // Helper to click anywhere on the image and log the X/Y percentages for easy calibration
  const handleImageClick = (e) => {
    const rect = e.currentTarget.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 100;
    const y = ((e.clientY - rect.top) / rect.height) * 100;
    console.log(`Clicked coords: X: ${x.toFixed(2)}%, Y: ${y.toFixed(2)}%`);
  };

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-8 custom-scrollbar">
      <div>
        <div className="text-sm font-medium mb-4">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">Interactive Machine</span>
        </div>
        <h1 className="text-3xl font-bold text-white mb-1">Interactive Machine</h1>
        <p className="text-gray-400 text-sm">
          A physical representation of the Nuova Simonelli. Click the group buttons to send hardware commands.
          The water flow follows the Arduino's returned telemetry (EV1, EV2, EVHW, PM). The screen shows the messages the Aurelia should give for those signals. It is not read from the real display.
          Buttons 1–4 on each group run the dose programmed on the Aurelia, so the board decides when the coffee stops.
          To stop it early, press the same button again: the Aurelia gets a second press, and the coffee runs until it closes the valve. Press once more for a new coffee. Button 5 pours until you press it again.
          Each pour starts with an empty glass. Its level follows the pour time only; the bench does not measure volume.
          Below {READY_TEMP_C} °C or {MIN_PRESSURE_BAR} bar, coffee and hot water show a warning, but the press is still sent. The steam follows the simulated boiler pressure: none below {MIN_PRESSURE_BAR} bar, weak at first, strong from {STEAM_FULL_FROM_BAR} bar.
          The ✱ key presses the Aurelia’s hot-water button once. The board delivers hot water for its programmed time, and the tap pours while the board reports its hot-water valve (EVHW) open.
          Pressing ✱ again sends a second press, which should stop it early (Aurelia II manual; not yet confirmed on this board). Each press and its result is written to Logs as HOT_WATER.
        </p>
      </div>

      <div className="flex flex-wrap gap-4">
        <GroupStatus group="g1" hilState={hilState} now={now} />
        <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 min-w-[220px]">
          <h3 className="text-sm font-bold text-white mb-3">Pump &amp; Boiler</h3>
          <div className="text-xs text-gray-300 flex flex-col gap-1">
            {!telemetryLive && <span className="text-yellow-400">No live board telemetry</span>}
            <span><span className="text-gray-500">Pump (PM):</span> <span className={boardOutputs.pm === 1 ? 'text-hilGreen font-bold' : ''}>{onOff(boardOutputs.pm, 'ON', 'OFF')}</span></span>
            <span><span className="text-gray-500">Fill valve (EVL):</span> {onOff(boardOutputs.evl, 'OPEN', 'CLOSED')}</span>
            <span><span className="text-gray-500">Hot-water valve (EVHW):</span> <span className={isHotWater ? 'text-hilGreen font-bold' : ''}>{onOff(boardOutputs.evhw, 'OPEN', 'CLOSED')}</span></span>
            <span><span className="text-gray-500">Boiler level:</span> {waterLevel}% (LP {hilState.simulatedInputs.lp.toUpperCase()})</span>
            <span><span className="text-gray-500">Boiler (simulated):</span> {simulation.boilerLive ? `${simulation.boilerTempC.toFixed(1)} °C, ${simulation.boilerPressureBar.toFixed(2)} bar` : 'NOT CONNECTED'}</span>
            <span><span className="text-gray-500">Steam levers (simulated):</span> {openLevers ? `${openLevers} OPEN, ${steamWord}` : 'CLOSED'}</span>
            {isFilling && <span className="text-blue-400">Refilling boiler</span>}
            {boardOutputs.evl === 1 && boardOutputs.pm !== 1 && <span className="text-orange-400">EVL open but pump OFF - no refill</span>}
            {boardOutputs.pm === 1 && boardOutputs.ev1 !== 1 && boardOutputs.ev2 !== 1 && boardOutputs.evl !== 1 && boardOutputs.evhw !== 1 && (
              <span className="text-red-400">Pump ON with every valve closed - abnormal</span>
            )}
          </div>
        </div>
      </div>

      <div className="flex-1 flex items-center justify-center bg-hilCard/40 border border-gray-800/60 rounded-2xl p-6 relative">
        
        {/* Machine Canvas */}
        <div 
          className="machine-render-wrap max-w-5xl rounded-xl border border-gray-700/50 shadow-2xl relative"
          onClick={handleImageClick}
        >
          <img
            src={machineImage}
            alt="Espresso machine"
            className="rendered-machine"
            draggable="false"
          />

          <MachineScreen now={now} />

          {notice && (
            <div
              role="alert"
              className={`absolute top-[1.5%] left-1/2 -translate-x-1/2 z-30 w-max max-w-[94%] flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-semibold shadow-lg pointer-events-none ${
                notice.blocked ? 'bg-red-600 text-white' : 'bg-amber-400 text-gray-900'
              }`}
            >
              <AlertTriangle size={18} className="shrink-0" />
              {notice.text}
            </div>
          )}

          {/* Water Sight Glass (Blue bar) */}
          <GaugeWater level={waterLevel} moving={isFilling || (isHotWater && boardOutputs.pm === 1)} />

          {/* Espresso glasses and their streams, driven by PM + EV1 / EV2 telemetry */}
          <EspressoCup {...CUPS.g1} brewing={isG1Brewing} />
          <EspressoCup {...CUPS.g2} brewing={isG2Brewing} />
          <img className="cup-rail" src={railFront} alt="" draggable="false" style={RAIL_OVERLAY} />

          {/* Hot water while the board reports EVHW open, and steam as strong as the pressure allows. Always
              mounted, so the last water can fall and the cloud can clear after closing. */}
          <EffectCanvas className="hot-water-stream" effect={hotWater} {...HOT_WATER_TAP} open={isHotWater} />
          <EffectCanvas className="steam-jet" effect={steam} {...STEAM_WANDS.left} open={steamLeft ? steamLevel : 0} />
          <EffectCanvas className="steam-jet" effect={steam} {...STEAM_WANDS.right} open={steamRight ? steamLevel : 0} />

          {/* Steam Handles (mechanical, simulation only) */}
          <button 
            className="machine-hotspot" 
            style={{ left: '12.9%', top: '19%', width: '4%', height: '14%' }}
            onClick={() => toggleSteam('steamLeft')}
            title="Toggle Left Steam"
          />
          <button 
            className="machine-hotspot" 
            style={{ left: '87.5%', top: '19%', width: '4%', height: '14%' }}
            onClick={() => toggleSteam('steamRight')}
            title="Toggle Right Steam"
          />

          {/* Hot-water key: presses the Aurelia's real button; lit while EVHW is on */}
          <MachineHotspot
            spot={HOT_WATER_KEY}
            active={isHotWater}
            onClick={handleHotWaterPress}
          />

          {/* Clickable Buttons for Group 1 (Added faint red background to see them) */}
          {MACHINE_HOTSPOTS.g1.map((spot, index) => (
            <MachineHotspot
              key={`g1-${index}`}
              spot={spot}
              active={dose.g1?.button === index}
              flashing={index === STOP_BUTTON_INDEX && telemetryLive && hilState.display.brewError === 'delivery'}
              onClick={() => handleButtonPress('g1', index)}
            />
          ))}

          {/* Clickable Buttons for Group 2 */}
          {MACHINE_HOTSPOTS.g2.map((spot, index) => (
            <MachineHotspot
              key={`g2-${index}`}
              spot={spot}
              active={dose.g2?.button === index}
              onClick={() => handleButtonPress('g2', index)}
            />
          ))}
        </div>

        {/* Live Command Terminal */}
        <div className="absolute bottom-10 left-1/2 transform -translate-x-1/2 bg-[#0a0a0c] border border-gray-700/80 rounded-xl p-4 shadow-2xl w-96 flex flex-col gap-1.5 z-30 pointer-events-none">
          <div className="flex items-center gap-2 mb-1">
            <div className="w-2 h-2 rounded-full bg-green-500 animate-pulse" />
            <span className="text-[10px] font-bold text-gray-400 tracking-widest">SERIAL TX MONITOR</span>
          </div>
          <div className={`font-mono text-xs min-h-[16px] break-words ${lastCommand?.blocked ? 'text-red-400' : 'text-green-400'}`}>
            {lastCommand ? lastCommand.text : <span className="text-gray-600">Waiting for button press...</span>}
          </div>
        </div>

      </div>
    </div>
  );
};

export default InteractiveMachine;
