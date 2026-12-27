import { useState, useEffect } from 'react';
import {
  AlignVerticalSpaceAround, Fan, Thermometer, Beaker, Waves,
  Power, RotateCcw, FlaskConical, Play, Link, Unlink, Wand2, Gauge, Flame,
} from 'lucide-react';
import { useHil } from '../context/HilContext';
import { CMD, buildSensorCommand, flowStateToHz } from '../domain/serialProtocol';

// ─── Small reusable components ────────────────────────────────────────────────

const StatusDot = ({ active, color = 'hilGreen' }) => (
  <span className={`w-2 h-2 rounded-full inline-block ${active ? `bg-${color}` : 'bg-gray-600'}`} />
);

const OutputCard = ({ label, icon: Icon, isActive, activeColor, inactiveColor = 'text-gray-600', valueLabel }) => (
  <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 flex flex-col items-center justify-between h-[175px]">
    <span className="text-[9px] font-bold tracking-widest text-gray-400 text-center leading-tight">{label}</span>
    <Icon className={`w-12 h-12 stroke-[1] ${isActive ? activeColor : inactiveColor}`} />
    <div className={`px-2 py-1 rounded-full text-[10px] font-bold flex items-center gap-1.5 border ${
      isActive
        ? `${activeColor.replace('text-', 'bg-').replace(')', '/10)')}/10 ${activeColor} border-${activeColor.replace('text-', '').replace('-500','').replace('-400','')}-500/20`
        : 'bg-gray-800/50 text-gray-400 border-gray-700/50'
    }`}>
      <span className={`w-1.5 h-1.5 rounded-full ${isActive ? activeColor.replace('text-', 'bg-') : 'bg-gray-500'}`} />
      {valueLabel}
    </div>
  </div>
);

// ─── Main Dashboard (Overview) ────────────────────────────────────────────────

const Dashboard = () => {
  const { hilState, dispatch, connectionState, connect, disconnect, sendCommand } = useHil();
  const [currentTime, setCurrentTime] = useState(new Date().toLocaleTimeString('en-GB'));
  const [selectedSensor, setSelectedSensor] = useState(null);

  useEffect(() => {
    const t = setInterval(() => setCurrentTime(new Date().toLocaleTimeString('en-GB')), 1000);
    return () => clearInterval(t);
  }, []);

  const { boardOutputs, simulatedInputs, simulation, activeTest, connection } = hilState;
  const isConnected = connectionState === 'CONNECTED';
  const hasFault = simulation.faultMode !== 'none';
  const hasActiveTest = activeTest.result === 'running';

  // ── Sensor toggle handlers ─────────────────────────────────────────────────
  const cycleTemperature = () => {
    const states = ['cold', 'hot', 'missing'];
    const cur = simulatedInputs.temperature;
    const next = states[(states.indexOf(cur) + 1) % states.length];
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { temperature: next } });
    sendCommand(buildSensorCommand(CMD.SET_TEMP, next));
  };

  const cycleG1Flow = () => {
    const isGood = simulatedInputs.flow1Hz > 0;
    const next = isGood ? 'no_flow' : 'good';
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow1Hz: flowStateToHz(next) } });
    sendCommand(buildSensorCommand(CMD.SET_FLOW1, next));
  };

  const cycleG2Flow = () => {
    const isGood = simulatedInputs.flow2Hz > 0;
    const next = isGood ? 'no_flow' : 'good';
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow2Hz: flowStateToHz(next) } });
    sendCommand(buildSensorCommand(CMD.SET_FLOW2, next));
  };

  const toggleLevel = () => {
    const next = simulatedInputs.lp === 'full' ? 'low' : 'full';
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { lp: next } });
    sendCommand(buildSensorCommand(CMD.SET_LP, next));
  };

  // ── Pressure switch display ────────────────────────────────────────────────
  const psStyles = {
    ok:              { text: 'text-hilGreen', bg: 'bg-hilGreen/10',   border: 'border-hilGreen/20',   dot: 'bg-hilGreen',   label: 'OK - Pressure Satisfied' },
    heating_demand:  { text: 'text-red-400',  bg: 'bg-red-400/10',    border: 'border-red-400/20',    dot: 'bg-red-400',    label: 'HEATING DEMAND / LOW' },
    heater_no_rise:  { text: 'text-orange-400', bg: 'bg-orange-400/10', border: 'border-orange-400/20', dot: 'bg-orange-400', label: 'FAULT: NO RISE' },
    unknown:         { text: 'text-gray-400', bg: 'bg-gray-800/50',   border: 'border-gray-700/50',   dot: 'bg-gray-500',   label: 'UNKNOWN' },
  };
  const ps = psStyles[simulation.pressureSwitchState] ?? psStyles.unknown;

  // Heater Demand and the pressure switch come from the same calculation (boilerModel.js).
  const demandStyle = simulation.heaterDemand ? psStyles.heating_demand : psStyles.unknown;
  const boilerCards = [
    { label: 'HEATER DEMAND',      icon: Flame,       style: demandStyle, value: simulation.heaterDemand ? 'ON' : 'OFF' },
    { label: 'PRESSURE SWITCH',    icon: Gauge,       style: ps,          value: ps.label },
    { label: 'BOILER PRESSURE',    icon: Gauge,       style: ps,          value: `${simulation.boilerPressureBar.toFixed(2)} bar` },
    { label: 'BOILER TEMPERATURE', icon: Thermometer, style: ps,          value: `${simulation.boilerTempC.toFixed(1)} °C` },
  ];

  // ── Elapsed time formatter ─────────────────────────────────────────────────
  const elapsed = (() => {
    const s = Math.floor(activeTest.elapsedMs / 1000);
    const m = Math.floor(s / 60);
    return `${String(m).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  })();

  // ── Board output card definitions ──────────────────────────────────────────
  const outputCards = [
    { key: 'ev1',    label: 'GROUP 1 VALVE\n(EV1)',    icon: AlignVerticalSpaceAround, isValve: true,  activeColor: 'text-hilGreen' },
    { key: 'ev2',    label: 'GROUP 2 VALVE\n(EV2)',    icon: AlignVerticalSpaceAround, isValve: true,  activeColor: 'text-hilGreen' },
    { key: 'evl',    label: 'FILL VALVE\n(EVL)',       icon: AlignVerticalSpaceAround, isValve: true,  activeColor: 'text-blue-400' },
    { key: 'pm',     label: 'PUMP\n(PM)',               icon: Fan,                      isValve: false, activeColor: 'text-hilGreen' },
    { key: 'heater', label: 'HEATER ENABLE\n(ON/OFF, pin 10)', icon: Power,             isValve: false, activeColor: 'text-red-400' },
  ];

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-32 custom-scrollbar">

      {/* ── 1. TOP NAV BAR ─────────────────────────────────────────────────── */}
      <div className="flex justify-between items-center w-full">
        <div className="text-sm font-medium">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">Overview</span>
        </div>
        <div className="flex items-center gap-5">
          <div className="text-right leading-tight">
            <div className="text-white font-bold text-sm tracking-wider">{currentTime}</div>
            <div className={`text-[10px] font-bold tracking-widest ${isConnected ? 'text-hilGreen' : 'text-gray-500'}`}>
              HIL-01 - {connectionState}
            </div>
          </div>
          <button
            onClick={isConnected ? disconnect : connect}
            title={isConnected ? 'Disconnect serial' : 'Connect serial'}
            className={`w-9 h-9 rounded-full border flex justify-center items-center transition-colors ${
              isConnected
                ? 'bg-hilGreen/10 border-hilGreen/30 text-hilGreen hover:bg-hilGreen/20'
                : 'bg-transparent border-gray-800 text-gray-400 hover:text-white hover:bg-gray-800'
            }`}
          >
            {isConnected ? <Unlink className="w-4 h-4" /> : <Link className="w-4 h-4" />}
          </button>
        </div>
      </div>

      {/* ── 2. PAGE HEADER ─────────────────────────────────────────────────── */}
      <div className="flex justify-between items-start">
        <div>
          <div className="flex items-center gap-4 mb-3">
            <h1 className="text-3xl font-bold text-white tracking-tight">Coffee Machine HIL</h1>
            <span className={`px-3 py-1 rounded-full text-xs font-bold border flex items-center gap-2 ${
              hasFault
                ? 'bg-red-500/10 text-red-400 border-red-500/20'
                : isConnected
                  ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20'
                  : 'bg-gray-800/50 text-gray-400 border-gray-700/50'
            }`}>
              <span className={`w-2 h-2 rounded-full ${hasFault ? 'bg-red-500' : isConnected ? 'bg-hilGreen' : 'bg-gray-500'}`} />
              {hasFault ? 'Fault Active' : isConnected ? 'Connected' : 'Disconnected'}
            </span>
          </div>
          <div className="flex gap-6 text-xs text-hilText">
            <span className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${isConnected ? 'bg-hilGreen' : 'bg-gray-600'}`} />
              Serial: {connection.serial}
            </span>
            <span className="flex items-center gap-2">
              <span className={`w-2 h-2 rounded-full ${connection.board === 'connected' ? 'bg-hilGreen' : 'bg-gray-600'}`} />
              Board: {connection.board}
            </span>
            <span className="flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-blue-400" />
              Phase: {simulation.machineState}
            </span>
            {hasFault && (
              <span className="flex items-center gap-2">
                <span className="w-2 h-2 rounded-full bg-orange-400" />
                Fault: {simulation.faultMode}
              </span>
            )}
          </div>
        </div>
        <div className="flex gap-3">
          <button className="bg-hilOrange hover:bg-orange-600 text-white px-5 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <Play className="w-4 h-4 fill-current" /> Test Runner
          </button>
          <button className="bg-[#242137] border border-[#322d4f] hover:bg-[#2c2844] text-indigo-300 px-5 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <Wand2 className="w-4 h-4" /> AI Diagnostics
          </button>
        </div>
      </div>

      {/* ── 3. STATUS STRIP ────────────────────────────────────────────────── */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl p-5 grid grid-cols-4 gap-4">
        {[
          { label: 'SERIAL', value: connectionState, active: isConnected },
          { label: 'CONTROL BOARD', value: connection.board, active: connection.board === 'connected' },
          { label: 'MACHINE PHASE', value: simulation.machineState, active: true, color: 'bg-blue-400' },
          { label: 'FAULT MODE', value: simulation.faultMode, active: hasFault, color: hasFault ? 'bg-orange-400' : 'bg-gray-600', textColor: hasFault ? 'text-orange-400' : 'text-gray-400' },
        ].map(({ label, value, active, color, textColor }) => (
          <div key={label}>
            <p className="text-[10px] text-gray-500 font-bold tracking-widest mb-1">{label}</p>
            <p className={`font-bold flex items-center gap-2 text-sm ${textColor ?? (active ? 'text-white' : 'text-gray-500')}`}>
              <span className={`w-2 h-2 rounded-full ${color ?? (active ? 'bg-hilGreen' : 'bg-gray-600')}`} />
              {value}
            </p>
          </div>
        ))}
      </div>

      {/* ── 4. BOARD OUTPUTS (read-only) ───────────────────────────────────── */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl p-6">
        <p className="text-[11px] font-bold tracking-widest text-gray-400 border-b border-gray-800/80 pb-3 mb-5">
          BOARD OUTPUTS - READ BY HIL (ISOLATED AC DETECTION) - READ ONLY
        </p>
        <div className="grid grid-cols-5 gap-4">
          {outputCards.map(({ key, label, icon: Icon, isValve, activeColor }) => {
            const val = boardOutputs[key];
            const isActive = val === 1;
            const display = val === null ? 'NOT WIRED' : isActive ? (isValve ? 'OPEN' : 'ON') : (isValve ? 'CLOSED' : 'OFF');
            const dotColor = activeColor.replace('text-', 'bg-');
            return (
              <div key={key} className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 flex flex-col items-center justify-between h-[170px]">
                <span className="text-[9px] font-bold tracking-widest text-gray-400 text-center whitespace-pre-line leading-tight">{label}</span>
                <Icon className={`w-11 h-11 stroke-[1] ${isActive ? activeColor : 'text-gray-600'}`} />
                <div className={`px-2 py-1 rounded-full text-[10px] font-bold flex items-center gap-1.5 border ${
                  isActive
                    ? `${dotColor.replace('bg-', 'bg-').replace('hilGreen', '[#22C55E]')}/10 ${activeColor} border-current/20`
                    : 'bg-gray-800/50 text-gray-400 border-gray-700/50'
                }`}>
                  <span className={`w-1.5 h-1.5 rounded-full ${isActive ? dotColor : 'bg-gray-500'}`} />
                  {display}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* ── 4b. SIMULATED BOILER (automatic, not board readings) ────────────── */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl p-6">
        <p className="text-[11px] font-bold tracking-widest text-purple-400 border-b border-gray-800/80 pb-3 mb-5">
          SIMULATED BOILER - CALCULATED BY THE DASHBOARD - AUTOMATIC, NOT READ FROM THE BOARD
        </p>
        <div className="grid grid-cols-4 gap-4">
          {boilerCards.map(({ label, icon: Icon, style, value }) => (
            <div key={label} className="bg-[#131316] border border-gray-800/80 rounded-2xl p-4 flex flex-col items-center justify-between h-[170px]">
              <span className="text-[9px] font-bold tracking-widest text-gray-400 text-center leading-tight">
                {label}<br /><span className="text-purple-400">SIMULATED</span>
              </span>
              <Icon className={`w-11 h-11 stroke-[1] ${style.text}`} />
              <div className={`px-2 py-1 rounded-full text-[10px] font-bold flex items-center gap-1.5 border text-center ${style.bg} ${style.text} ${style.border}`}>
                <span className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${style.dot}`} />
                {value}
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* ── 5. SIMULATED INPUTS (clickable to toggle) ──────────────────────── */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl p-6">
        <p className="text-[11px] font-bold tracking-widest text-gray-400 border-b border-gray-800/80 pb-3 mb-5">
          SIMULATED BOARD INPUTS - GENERATED BY HIL - CLICK CARD TO CHANGE
        </p>
        <div className="grid grid-cols-4 gap-4">

          {/* Temperature sensor */}
          <div
            onClick={() => { setSelectedSensor('temperature'); cycleTemperature(); }}
            className={`bg-[#131316] border ${selectedSensor === 'temperature' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[175px] cursor-pointer`}
          >
            <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">TEMPERATURE SENSOR<br/>(NTC / pin 18-15)</span>
            <Thermometer className={`w-12 h-12 stroke-[1] ${
              simulatedInputs.temperature === 'hot' ? 'text-red-400' :
              simulatedInputs.temperature === 'cold' ? 'text-blue-400' : 'text-yellow-400'
            }`} />
            <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${
              simulatedInputs.temperature === 'hot'     ? 'bg-red-400/10    text-red-400    border-red-400/20' :
              simulatedInputs.temperature === 'cold'    ? 'bg-blue-400/10   text-blue-400   border-blue-400/20' :
                                                          'bg-yellow-400/10 text-yellow-400 border-yellow-400/20'
            }`}>
              <span className={`w-2 h-2 rounded-full ${
                simulatedInputs.temperature === 'hot' ? 'bg-red-400' :
                simulatedInputs.temperature === 'cold' ? 'bg-blue-400' : 'bg-yellow-400'
              }`} />
              {simulatedInputs.temperature.toUpperCase()}
            </div>
          </div>

          {/* G1 Flowmeter */}
          <div
            onClick={() => { setSelectedSensor('g1Flow'); cycleG1Flow(); }}
            className={`bg-[#131316] border ${selectedSensor === 'g1Flow' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[175px] cursor-pointer`}
          >
            <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">G1 FLOWMETER<br/>(DOS1 / pins 26-25)</span>
            <Waves className={`w-12 h-12 stroke-[1] ${simulatedInputs.flow1Hz > 0 ? 'text-blue-400' : 'text-gray-600'}`} />
            <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${
              simulatedInputs.flow1Hz > 0 ? 'bg-blue-400/10 text-blue-400 border-blue-400/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'
            }`}>
              <span className={`w-2 h-2 rounded-full ${simulatedInputs.flow1Hz > 0 ? 'bg-blue-400' : 'bg-gray-500'}`} />
              {simulatedInputs.flow1Hz > 0 ? 'GOOD FLOW' : 'NO FLOW'}
            </div>
          </div>

          {/* G2 Flowmeter */}
          <div
            onClick={() => { setSelectedSensor('g2Flow'); cycleG2Flow(); }}
            className={`bg-[#131316] border ${selectedSensor === 'g2Flow' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[175px] cursor-pointer`}
          >
            <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">G2 FLOWMETER<br/>(DOS2 / pins 23-22)</span>
            <Waves className={`w-12 h-12 stroke-[1] ${simulatedInputs.flow2Hz > 0 ? 'text-blue-400' : 'text-gray-600'}`} />
            <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${
              simulatedInputs.flow2Hz > 0 ? 'bg-blue-400/10 text-blue-400 border-blue-400/20' : 'bg-gray-800/50 text-gray-400 border-gray-700/50'
            }`}>
              <span className={`w-2 h-2 rounded-full ${simulatedInputs.flow2Hz > 0 ? 'bg-blue-400' : 'bg-gray-500'}`} />
              {simulatedInputs.flow2Hz > 0 ? 'GOOD FLOW' : 'NO FLOW'}
            </div>
          </div>

          {/* Water Level (LP) */}
          <div
            onClick={() => { setSelectedSensor('level'); toggleLevel(); }}
            className={`bg-[#131316] border ${selectedSensor === 'level' ? 'border-blue-500 ring-1 ring-blue-500' : 'border-gray-800/80 hover:border-gray-600'} transition-colors rounded-2xl p-4 flex flex-col items-center justify-between h-[175px] cursor-pointer`}
          >
            <span className="text-[10px] font-bold tracking-widest text-gray-400 text-center">WATER LEVEL<br/>(LP / pin 13-14)</span>
            <Beaker className={`w-12 h-12 stroke-[1] ${simulatedInputs.lp === 'full' ? 'text-hilGreen' : 'text-red-400'}`} />
            <div className={`px-3 py-1 rounded-full text-[10px] font-bold flex items-center gap-2 border ${
              simulatedInputs.lp === 'full' ? 'bg-hilGreen/10 text-hilGreen border-hilGreen/20' : 'bg-red-400/10 text-red-400 border-red-400/20'
            }`}>
              <span className={`w-2 h-2 rounded-full ${simulatedInputs.lp === 'full' ? 'bg-hilGreen' : 'bg-red-400'}`} />
              {simulatedInputs.lp === 'full' ? 'FULL' : 'LOW'}
            </div>
          </div>
        </div>
      </div>

      {/* ── 6. BOTTOM BAR - real active test status ─────────────────────────── */}
      <div className="absolute bottom-6 left-8 right-8 bg-[#131316] border border-gray-800/80 rounded-full py-3 px-6 flex items-center justify-between shadow-2xl">
        <div className="flex items-center gap-4">
          <div className={`w-10 h-10 rounded-full border flex items-center justify-center ${
            hasActiveTest ? 'border-hilGreen bg-hilGreen/10 text-hilGreen' : 'border-gray-700 bg-gray-800/30 text-gray-600'
          }`}>
            <FlaskConical className="w-5 h-5" />
          </div>
          <div>
            {hasActiveTest ? (
              <>
                <div className="flex items-center gap-2">
                  <span className="text-hilGreen font-bold text-sm">TEST RUNNING</span>
                  <span className="text-white font-bold text-sm">{activeTest.name ?? activeTest.id}</span>
                </div>
                <p className="text-gray-500 text-xs">
                  Step {activeTest.stepIndex + 1} / {activeTest.totalSteps} - elapsed {elapsed}
                </p>
              </>
            ) : (
              <>
                <span className="text-gray-500 font-bold text-sm">NO TEST RUNNING</span>
                <p className="text-gray-600 text-xs">Go to Test Runner to start a test</p>
              </>
            )}
          </div>
        </div>

        {hasActiveTest && (
          <div className="flex-1 max-w-xs mx-8">
            <div className="h-1.5 w-full bg-gray-800 rounded-full overflow-hidden">
              <div
                className="h-full bg-hilGreen rounded-full transition-all duration-1000"
                style={{ width: `${activeTest.totalSteps > 0 ? ((activeTest.stepIndex) / activeTest.totalSteps) * 100 : 0}%` }}
              />
            </div>
          </div>
        )}

        <div className="flex items-center gap-3">
          {hasActiveTest && (
            <button
              onClick={() => dispatch({ type: 'CLEAR_ACTIVE_TEST' })}
              className="bg-transparent border border-gray-700 hover:bg-gray-800 text-white px-4 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-xs"
            >
              <Power className="w-3 h-3" /> Stop
            </button>
          )}
          <button
            onClick={() => {
              dispatch({ type: 'CLEAR_ACTIVE_TEST' });
              dispatch({ type: 'SET_SIMULATION', payload: { faultMode: 'none' } });
            }}
            className="bg-transparent border border-gray-700 hover:bg-gray-800 text-white px-4 py-2 rounded-full font-bold transition-colors flex items-center gap-2 text-xs"
          >
            <RotateCcw className="w-3 h-3" /> Reset
          </button>
        </div>
      </div>

    </div>
  );
};

export default Dashboard;
