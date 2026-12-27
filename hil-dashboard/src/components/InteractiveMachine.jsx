import React from 'react';
import { useHil } from '../context/HilContext';
import { GROUPS, STOP_BUTTON_INDEX, getBrewChecks, TELEMETRY_STALE_MS } from '../domain/brewControl';
import machineImage from '../assets/espresso-machine.png';
import { useNow } from '../hooks/useNow';
import MachineScreen from './MachineScreen';

const PHASE_LABELS = {
  waiting_valve: 'Waiting for valve + pump',
  flowing: 'Flowmeter pulsing',
  stopping: 'Waiting for valve to close',
};

function GroupStatus({ group, hilState, now }) {
  const checks = getBrewChecks(hilState, group, now);
  const session = hilState.dose[group];
  const ready = checks.every((c) => c.ok);
  let elapsed = null;
  if (session?.phase === 'flowing') {
    elapsed = ((now - session.flowStartedAt) / 1000).toFixed(1);
  }

  return (
    <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 flex-1 min-w-[260px]">
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-bold text-white">{GROUPS[group].label}</h3>
        <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full ${
          session ? 'bg-blue-400/10 text-blue-400'
            : ready ? 'bg-hilGreen/10 text-hilGreen' : 'bg-red-400/10 text-red-400'
        }`}>
          {session ? 'DELIVERING' : ready ? 'READY' : 'NOT READY'}
        </span>
      </div>

      {session ? (
        <div className="text-xs text-gray-300 flex flex-col gap-1">
          <span>
            <span className="text-gray-500">Button:</span> {session.label}
            {session.mode === 'board' && session.phase === 'flowing' && ' (programmed dose, press again to stop early)'}
            {session.mode === 'external' && ' (started outside dashboard, flows while valve + pump on)'}
            {session.mode === 'test' && ' (automatic test on the Test Runner page)'}
          </span>
          <span><span className="text-gray-500">Phase:</span> {PHASE_LABELS[session.phase]}</span>
          {elapsed && <span><span className="text-gray-500">Flow time:</span> {elapsed} s</span>}
          {session.pulsesSuppressed && <span className="text-orange-400">Pulses suppressed by fault injection</span>}
        </div>
      ) : (
        <ul className="flex flex-col gap-1">
          {checks.map((c) => (
            <li key={c.id} className={`text-xs flex items-center gap-2 ${c.ok ? 'text-gray-400' : 'text-red-400'}`}>
              <span className={`w-1.5 h-1.5 rounded-full ${c.ok ? 'bg-hilGreen' : 'bg-red-400'}`} />
              {c.label}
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

// Hot-water key (✱, first key on the left keypad) and the tip of the hot-water tap below it.
const HOT_WATER_KEY = { x: 21.4, y: 24.6, w: 2.8, h: 3.6, label: 'Hot water' };
const HOT_WATER_TAP_TIP = { left: '21.2%', top: '41.7%' };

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

// Double-spout outlets measured on the photo: x of each outlet and the y where its stream
// becomes visible. Group 1's right outlet sits behind the handle, so that stream starts below it.
const COFFEE_SPOUTS = {
  g1: [{ x: 42.55, top: 45.3 }, { x: 48.0, top: 46.2 }],
  g2: [{ x: 68.2, top: 45.3 }, { x: 73.6, top: 45.3 }],
};
// Top of the drip-tray grate, where the coffee lands.
const DRIP_TRAY_Y = 64.3;

// Always rendered so the streams can grow from the spout when brewing starts
// and drain into the tray when it stops; the "pouring" class drives both.
function CoffeePour({ spouts, pouring }) {
  return spouts.map((spout, i) => (
    <div
      key={i}
      className={`coffee-stream${pouring ? ' pouring' : ''}`}
      style={{
        left: `${spout.x}%`,
        top: `${spout.top}%`,
        height: `${(DRIP_TRAY_Y - spout.top).toFixed(2)}%`,
        '--phase': `${-0.13 * i}s`,
      }}
      aria-hidden="true"
    >
      <span className="coffee-body" />
      <span className="coffee-splash" />
    </div>
  ));
}

function HotWaterStream({ left, top }) {
  return (
    <div className="hot-water-stream" style={{ left, top }}>
      <span className="hw-core" />
      <span className="hw-splash" />
    </div>
  );
}

function SteamCloud({ left, top }) {
  return (
    <div className="steam-cloud" style={{ left, top }}>
      <span />
      <span />
      <span />
    </div>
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

  // Mechanical steam valves: nothing goes to the board, but open levers cool the virtual boiler.
  const { steamLeft, steamRight } = simulation;
  const toggleSteam = (lever) => dispatch({ type: 'SET_SIMULATION', payload: { [lever]: !simulation[lever] } });
  const openLevers = [steamLeft && 'LEFT', steamRight && 'RIGHT'].filter(Boolean).join(' + ');

  // Last button result shown in the terminal: { text, blocked }
  const [lastCommand, setLastCommand] = React.useState(null);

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
          Press the same button again while it’s brewing, or press Stop, to end it early.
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
            <span><span className="text-gray-500">Steam levers (simulated):</span> {openLevers ? `${openLevers} OPEN` : 'CLOSED'}</span>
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

          {/* Water Sight Glass (Blue bar) */}
          <div className="water-indicator" style={{ left: '31.1%', top: '50.1%', width: '1.2%', height: '8.5%', transform: 'none', '--level': `${waterLevel}%` }} />

          {/* Animated Water Streams */}
          <CoffeePour spouts={COFFEE_SPOUTS.g1} pouring={isG1Brewing} />
          <CoffeePour spouts={COFFEE_SPOUTS.g2} pouring={isG2Brewing} />

          {/* Hot-water tap stream (from the spout tip down to the drip tray), driven by EVHW */}
          {isHotWater && <HotWaterStream {...HOT_WATER_TAP_TIP} />}

          {/* Steam Wand Clouds */}
          {steamLeft && <SteamCloud left="12.5%" top="60%" />}
          {steamRight && <SteamCloud left="87.5%" top="60%" />}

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
