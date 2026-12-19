import React from 'react';
import { useHil } from '../context/HilContext';
import { GROUPS, getBrewChecks } from '../domain/brewControl';
import machineImage from '../assets/espresso-machine.png';

const PHASE_LABELS = {
  waiting_valve: 'Waiting for valve + pump',
  flowing: 'Flowmeter pulsing',
  stopping: 'Waiting for valve to close',
};

// Re-render periodically so telemetry freshness and dose timers stay current.
function useNow(intervalMs) {
  const [now, setNow] = React.useState(() => Date.now());
  React.useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), intervalMs);
    return () => clearInterval(id);
  }, [intervalMs]);
  return now;
}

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
            {session.mode === 'timed' && ` (${session.flowMs / 1000} s)`}
            {session.mode === 'board' && session.phase === 'flowing' && ' (press again to stop)'}
            {session.mode === 'manual' && ' (press again to stop)'}
            {session.mode === 'external' && ' (started outside dashboard, flows while valve + pump on)'}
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
    { x: 49.1, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Manual' },
    { x: 52.5, y: 25.5, w: 2.8, h: 4.5, label: 'G1 Stop' }
  ],
  g2: [
    { x: 66.0, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Single' },
    { x: 69.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Double' },
    { x: 72.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Long' },
    { x: 75.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Manual' },
    { x: 78.5, y: 25.5, w: 2.8, h: 4.5, label: 'G2 Stop' }
  ]
};

function MachineHotspot({ spot, onClick, active }) {
  return (
    <button
      className={`machine-hotspot${active ? ' active' : ''}`}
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

function BrewStream({ left, top }) {
  return (
    <div className="render-brew-stream" style={{ left, top }}>
      <span />
      <span />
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
  const { hilState, pressGroupButton } = useHil();
  const { boardOutputs, simulation, dose } = hilState;
  const now = useNow(250);

  // Local state for mechanical steam valves (these don't go to the board)
  const [steamingLeft, setSteamingLeft] = React.useState(false);
  const [steamingRight, setSteamingRight] = React.useState(false);

  // Last button result shown in the terminal: { text, blocked }
  const [lastCommand, setLastCommand] = React.useState(null);

  // The water flows when the pump (PM) and the respective brew valve (EV1/EV2) are both ON.
  const isG1Brewing = boardOutputs.pm === 1 && boardOutputs.ev1 === 1;
  const isG2Brewing = boardOutputs.pm === 1 && boardOutputs.ev2 === 1;
  const isFilling = boardOutputs.pm === 1 && boardOutputs.evl === 1;

  // Virtual boiler level (rises while the board refills with EVL + PM)
  const waterLevel = simulation.boilerLevelPct;

  const handleButtonPress = (group, index) => {
    const label = MACHINE_HOTSPOTS[group][index].label;
    const result = pressGroupButton(group, index);
    const entry = result.accepted
      ? { text: `> ${result.command}`, blocked: false }
      : { text: `${label} refused - ${result.reasons.join('; ')}`, blocked: true };
    setLastCommand(entry);

    // Clear it after 5 seconds
    setTimeout(() => {
      setLastCommand(prev => prev === entry ? null : prev);
    }, 5000);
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
          The water flow and digital display are driven directly by the Arduino's returned telemetry (EV1, EV2, PM).
          Group 1 Single runs the Aurelia’s programmed dose. Press Single again while it’s brewing to stop it.
          Group 2 Single runs for 4 s. Double and Long run for 8 s and 12 s.
        </p>
      </div>

      <div className="flex flex-wrap gap-4">
        <GroupStatus group="g1" hilState={hilState} now={now} />
        <GroupStatus group="g2" hilState={hilState} now={now} />
        <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 min-w-[220px]">
          <h3 className="text-sm font-bold text-white mb-3">Pump &amp; Boiler</h3>
          <div className="text-xs text-gray-300 flex flex-col gap-1">
            <span><span className="text-gray-500">Pump (PM):</span> <span className={boardOutputs.pm === 1 ? 'text-hilGreen font-bold' : ''}>{boardOutputs.pm === 1 ? 'ON' : 'OFF'}</span></span>
            <span><span className="text-gray-500">Fill valve (EVL):</span> {boardOutputs.evl === 1 ? 'OPEN' : 'CLOSED'}</span>
            <span><span className="text-gray-500">Boiler level:</span> {waterLevel}% (LP {hilState.simulatedInputs.lp.toUpperCase()})</span>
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

          {/* Virtual Display Screen (Temp Screen) */}
          <div className="live-machine-screen" style={{ left: '23.5%', top: '14.8%', width: '13%', height: '3.5%', transform: 'none', padding: '0.1vw' }}>
            <span style={{ fontSize: '0.7em' }}>{simulation.machineState.toUpperCase().replace('_', ' ')}</span>
            <strong style={{ fontSize: '0.9em' }}>{simulation.boilerTempC.toFixed(1)} C</strong>
          </div>

          {/* Water Sight Glass (Blue bar) */}
          <div className="water-indicator" style={{ left: '31.1%', top: '50.1%', width: '1.2%', height: '8.5%', transform: 'none', '--level': `${waterLevel}%` }} />

          {/* Animated Water Streams */}
          {isG1Brewing && <BrewStream left="46.5%" top="44%" />}
          {isG2Brewing && <BrewStream left="72%" top="44%" />}

          {/* Steam Wand Clouds */}
          {steamingLeft && <SteamCloud left="12.5%" top="60%" />}
          {steamingRight && <SteamCloud left="87.5%" top="60%" />}

          {/* Steam Handles (Mechanical, local state only) */}
          <button 
            className="machine-hotspot" 
            style={{ left: '12.9%', top: '19%', width: '4%', height: '14%' }}
            onClick={() => setSteamingLeft(!steamingLeft)}
            title="Toggle Left Steam"
          />
          <button 
            className="machine-hotspot" 
            style={{ left: '87.5%', top: '19%', width: '4%', height: '14%' }}
            onClick={() => setSteamingRight(!steamingRight)}
            title="Toggle Right Steam"
          />

          {/* Clickable Buttons for Group 1 (Added faint red background to see them) */}
          {MACHINE_HOTSPOTS.g1.map((spot, index) => (
            <MachineHotspot
              key={`g1-${index}`}
              spot={spot}
              active={dose.g1?.button === index}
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
