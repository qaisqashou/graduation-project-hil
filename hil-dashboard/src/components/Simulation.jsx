import { Settings2, Gauge, Flame, Zap, RotateCcw, AlertTriangle } from 'lucide-react';
import { useHil } from '../context/HilContext';
import { COLD_BOILER, HEATER_ON_BELOW_BAR, HEATER_OFF_AT_BAR } from '../domain/boilerModel';
import { CMD, TEMP_COLD_KOHM, TEMP_HOT_KOHM, buildSensorCommand, flowStateToHz } from '../domain/serialProtocol';

// ─── Gauge bar ────────────────────────────────────────────────────────────────
const GaugeBar = ({ label, value, max, unit, color = 'bg-hilOrange', warnThreshold, live = true }) => {
  const pct = live ? Math.min((value / max) * 100, 100) : 0;
  const isWarn = live && warnThreshold !== undefined && value >= warnThreshold;
  return (
    <div>
      <div className="flex justify-between mb-1">
        <span className="text-xs font-bold text-gray-400 tracking-wider">{label}</span>
        <span className={`text-xs font-bold ${!live ? 'text-gray-500' : isWarn ? 'text-red-400' : 'text-hilGreen'}`}>{live ? `${Number(value.toFixed(2))} ${unit}` : 'NOT CONNECTED'}</span>
      </div>
      <div className="h-2 w-full bg-gray-800 rounded-full overflow-hidden">
        <div
          className={`h-full rounded-full transition-all duration-1000 ${isWarn ? 'bg-red-500' : color}`}
          style={{ width: `${pct}%` }}
        />
      </div>
    </div>
  );
};

// ─── Toggle button ────────────────────────────────────────────────────────────
const ToggleButton = ({ label, options, current, onChange }) => (
  <div>
    <p className="text-[10px] font-bold tracking-widest text-gray-500 mb-2">{label}</p>
    <div className="flex gap-2">
      {options.map((opt) => (
        <button
          key={opt.value}
          onClick={() => onChange(opt.value)}
          className={`flex-1 py-2 text-xs font-bold rounded-xl border transition-all ${
            current === opt.value
              ? `${opt.activeClass ?? 'bg-hilOrange/20 text-hilOrange border-hilOrange/40'}`
              : 'bg-gray-800/50 text-gray-400 border-gray-700/50 hover:border-gray-500 hover:text-white'
          }`}
        >
          {opt.label}
        </button>
      ))}
    </div>
  </div>
);

// ─── Pressure switch status ────────────────────────────────────────────────────
const PressureSwitchCard = ({ state }) => {
  const styles = {
    ok:             { cls: 'border-hilGreen/30 bg-hilGreen/5 text-hilGreen',    label: 'OK - Pressure Satisfied' },
    heating_demand: { cls: 'border-red-400/30 bg-red-400/5 text-red-400',       label: 'Heating Demand / Pressure Low' },
    heater_no_rise: { cls: 'border-orange-400/30 bg-orange-400/5 text-orange-400', label: 'FAULT: Heater No Rise' },
    not_connected:  { cls: 'border-gray-700/50 bg-gray-800/30 text-gray-500',   label: 'NOT CONNECTED' },
    unknown:        { cls: 'border-gray-700/50 bg-gray-800/30 text-gray-400',   label: 'Unknown' },
  };
  const s = styles[state] ?? styles.unknown;
  return (
    <div className={`p-3 rounded-xl border flex items-center gap-3 ${s.cls}`}>
      <Gauge className="w-5 h-5 flex-shrink-0" />
      <div>
        <p className="text-[10px] font-bold tracking-widest opacity-70 mb-0.5">PRESSURE SWITCH (SIMULATED)</p>
        <p className="text-sm font-bold">{s.label}</p>
      </div>
    </div>
  );
};

// ─── Simulation page ──────────────────────────────────────────────────────────
const Simulation = () => {
  const { hilState, dispatch, sendCommand } = useHil();
  const { simulatedInputs, simulation, boardOutputs } = hilState;

  // ── Control handlers ──────────────────────────────────────────────────────
  const setTemperature = (val) => {
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { temperature: val } });
    sendCommand(buildSensorCommand(CMD.SET_TEMP, val));
  };

  const setG1Flow = (val) => {
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow1Hz: flowStateToHz(val) } });
    sendCommand(buildSensorCommand(CMD.SET_FLOW1, val));
  };

  const setG2Flow = (val) => {
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow2Hz: flowStateToHz(val) } });
    sendCommand(buildSensorCommand(CMD.SET_FLOW2, val));
  };

  const setLevel = (val) => {
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { lp: val } });
    sendCommand(buildSensorCommand(CMD.SET_LP, val));
  };

  const setFaultMode = (val) => {
    dispatch({ type: 'SET_SIMULATION', payload: { faultMode: val } });
  };

  const setHeatingSpeed = (val) => {
    dispatch({ type: 'SET_SIMULATION', payload: { heatingSpeedCPerSec: parseFloat(val) } });
  };

  const resetSimulation = () => {
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { temperature: 'cold', lp: 'low', flow1Hz: 0, flow2Hz: 0 } });
    dispatch({ type: 'SET_SIMULATION', payload: { faultMode: 'none', steamLeft: false, steamRight: false, ...COLD_BOILER } });
    sendCommand(buildSensorCommand(CMD.SET_TEMP, 'cold'));
    sendCommand(buildSensorCommand(CMD.SET_LP, 'low'));
    sendCommand(buildSensorCommand(CMD.SET_FLOW1, 'no_flow'));
    sendCommand(buildSensorCommand(CMD.SET_FLOW2, 'no_flow'));
  };

  const hasFault = simulation.faultMode !== 'none';

  // ── Machine phase label ──────────────────────────────────────────────────
  const phaseColors = {
    standby:    'text-gray-400',
    heating:    'text-red-400',
    filling:    'text-blue-400',
    g1_brewing: 'text-hilGreen',
    g2_brewing: 'text-hilGreen',
    fault:      'text-orange-400',
  };

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-8 custom-scrollbar">

      {/* Header */}
      <div>
        <div className="text-sm font-medium mb-4">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">Simulation</span>
        </div>
        <div className="flex items-center gap-4 mb-1">
          <h1 className="text-3xl font-bold text-white">Virtual Machine</h1>
          <span className={`text-xs font-bold px-3 py-1 rounded-full border flex items-center gap-1.5 ${
            hasFault
              ? 'bg-orange-400/10 text-orange-400 border-orange-400/20'
              : 'bg-blue-400/10 text-blue-400 border-blue-400/20'
          }`}>
            <span className="w-1.5 h-1.5 rounded-full bg-current" />
            {hasFault ? 'FAULT ACTIVE' : simulation.machineState.toUpperCase().replace('_', ' ')}
          </span>
        </div>
        <p className="text-gray-400 text-sm">
          The boiler level follows the board's EVL, EVHW and PM outputs. Temperature, pressure, the pressure switch and Heater Demand are simulated, and only run while the Arduino is connected. Sensor controls update real HIL hardware state.
          No manual button emulation in this version.
        </p>
      </div>

      {hasFault && (
        <div className="flex items-center gap-3 p-4 rounded-xl border border-orange-400/30 bg-orange-400/5 text-orange-400">
          <Zap className="w-5 h-5 flex-shrink-0" />
          <div>
            <p className="text-sm font-bold">Fault Injection Active: {simulation.faultMode}</p>
            <p className="text-xs opacity-80">Sensor emulation is overriding normal physics for this fault mode.</p>
          </div>
        </div>
      )}

      <div className="grid grid-cols-3 gap-6">

        {/* ── Left: controls ─────────────────────────────────────────────── */}
        <div className="col-span-1 flex flex-col gap-4">

          <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
            <div className="flex items-center gap-3 mb-5 border-b border-gray-800/80 pb-4">
              <Settings2 className="w-5 h-5 text-hilOrange" />
              <h2 className="text-base font-bold text-white">Simulation Controls</h2>
            </div>

            <div className="flex flex-col gap-5">

              {/* Fault mode */}
              <div>
                <p className="text-[10px] font-bold tracking-widest text-gray-500 mb-2">FAULT MODE</p>
                <select
                  value={simulation.faultMode}
                  onChange={(e) => setFaultMode(e.target.value)}
                  className="w-full bg-gray-800 border border-gray-700 text-white text-sm font-bold py-2.5 px-3 rounded-xl focus:outline-none focus:border-hilOrange"
                >
                  <option value="none">None (Normal)</option>
                  <option value="no_flow_g1">no_flow_g1 - G1 No Flow</option>
                  <option value="no_flow_g2">no_flow_g2 - G2 No Flow</option>
                  <option value="level_low">level_low - Water Level Low</option>
                  <option value="level_stuck">level_stuck - Level Stuck Low</option>
                  <option value="heater_no_rise">heater_no_rise - Heater No Rise</option>
                </select>
              </div>

              {/* Temperature sensor */}
              <ToggleButton
                label="TEMPERATURE SENSOR (NTC)"
                options={[
                  { value: 'cold',    label: `Cold (${TEMP_COLD_KOHM} kΩ)`, activeClass: 'bg-blue-400/20 text-blue-400 border-blue-400/40' },
                  { value: 'hot',     label: `Hot (${TEMP_HOT_KOHM} kΩ)`, activeClass: 'bg-red-400/20 text-red-400 border-red-400/40' },
                  { value: 'missing', label: 'Missing',      activeClass: 'bg-yellow-400/20 text-yellow-400 border-yellow-400/40' },
                ]}
                current={simulatedInputs.temperature}
                onChange={setTemperature}
              />

              {/* G1 Flow */}
              <ToggleButton
                label="G1 FLOWMETER (DOS1)"
                options={[
                  { value: 'no_flow', label: 'No Flow', activeClass: 'bg-gray-700 text-gray-200 border-gray-600' },
                  { value: 'good',    label: `Good (18.5 Hz)`, activeClass: 'bg-blue-400/20 text-blue-400 border-blue-400/40' },
                ]}
                current={simulatedInputs.flow1Hz > 0 ? 'good' : 'no_flow'}
                onChange={setG1Flow}
              />

              {/* G2 Flow */}
              <ToggleButton
                label="G2 FLOWMETER (DOS2)"
                options={[
                  { value: 'no_flow', label: 'No Flow', activeClass: 'bg-gray-700 text-gray-200 border-gray-600' },
                  { value: 'good',    label: `Good (18.5 Hz)`, activeClass: 'bg-blue-400/20 text-blue-400 border-blue-400/40' },
                ]}
                current={simulatedInputs.flow2Hz > 0 ? 'good' : 'no_flow'}
                onChange={setG2Flow}
              />

              {/* Water level */}
              <ToggleButton
                label="WATER LEVEL (LP)"
                options={[
                  { value: 'low',  label: 'Low',  activeClass: 'bg-red-400/20 text-red-400 border-red-400/40' },
                  { value: 'full', label: 'Full', activeClass: 'bg-hilGreen/20 text-hilGreen border-hilGreen/40' },
                ]}
                current={simulatedInputs.lp}
                onChange={setLevel}
              />

              {/* Heating speed slider */}
              <div>
                <div className="flex justify-between mb-2">
                  <span className="text-[10px] font-bold text-gray-400 tracking-wider">BOILER HEATING SPEED</span>
                  <span className="text-[10px] font-bold text-hilGreen">{simulation.heatingSpeedCPerSec} deg C / sec</span>
                </div>
                <input
                  type="range"
                  className="w-full h-1.5 bg-gray-800 rounded-lg appearance-none cursor-pointer accent-hilOrange"
                  min="0.1" max="5.0" step="0.1"
                  value={simulation.heatingSpeedCPerSec}
                  onChange={(e) => setHeatingSpeed(e.target.value)}
                />
              </div>

              {/* Reset */}
              <button
                onClick={resetSimulation}
                className="w-full bg-gray-800 hover:bg-gray-700 text-white py-2.5 rounded-xl font-bold transition-colors flex items-center justify-center gap-2 text-sm"
              >
                <RotateCcw className="w-4 h-4" /> Reset Simulation
              </button>

            </div>
          </div>

          {/* Safety note */}
          <div className="bg-red-500/5 border border-red-500/20 rounded-2xl p-4">
            <div className="flex items-start gap-2">
              <AlertTriangle className="w-4 h-4 text-red-400 flex-shrink-0 mt-0.5" />
              <div>
                <p className="text-[10px] font-bold text-red-400 tracking-widest mb-1">SAFETY REMINDER</p>
                <p className="text-xs text-gray-400">
                  Button emulation is deferred. Group 1/2 brew must be triggered manually.
                  All board outputs (EV1, EV2, PM, Heater) operate on AC mains voltage.
                  Only read through isolated AC detectors.
                </p>
              </div>
            </div>
          </div>

        </div>

        {/* ── Right: virtual machine state ───────────────────────────────── */}
        <div className="col-span-2 flex flex-col gap-4">

          {/* Machine state summary */}
          <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
            <div className="flex items-center justify-between mb-4 border-b border-gray-800/80 pb-3">
              <h2 className="text-base font-bold text-white">Virtual Machine State</h2>
              <span className={`text-sm font-bold tracking-wide ${phaseColors[simulation.machineState] ?? 'text-gray-400'}`}>
                PHASE: {simulation.machineState.toUpperCase().replace('_', ' ')}
              </span>
            </div>

            <div className="grid grid-cols-2 gap-5 mb-5">
              <div className="flex flex-col gap-4">
                <GaugeBar label="BOILER TEMPERATURE" value={simulation.boilerTempC} max={140} unit="deg C" color="bg-red-500" warnThreshold={130} live={simulation.boilerLive} />
                <GaugeBar label="BOILER PRESSURE" value={simulation.boilerPressureBar} max={2} unit="bar" color="bg-hilOrange" warnThreshold={1.5} live={simulation.boilerLive} />
              </div>
              <div className="flex flex-col gap-4">
                <div>
                  <p className="text-xs font-bold text-gray-400 tracking-wider mb-1">G1 FLOW PULSE RATE</p>
                  <p className={`text-xl font-bold ${simulatedInputs.flow1Hz > 0 ? 'text-blue-400' : 'text-gray-500'}`}>
                    {simulatedInputs.flow1Hz} Hz
                    <span className="text-xs ml-2 text-gray-500">{simulatedInputs.flow1Hz > 0 ? '(GOOD)' : '(NO FLOW)'}</span>
                  </p>
                </div>
                <div>
                  <p className="text-xs font-bold text-gray-400 tracking-wider mb-1">G2 FLOW PULSE RATE</p>
                  <p className={`text-xl font-bold ${simulatedInputs.flow2Hz > 0 ? 'text-blue-400' : 'text-gray-500'}`}>
                    {simulatedInputs.flow2Hz} Hz
                    <span className="text-xs ml-2 text-gray-500">{simulatedInputs.flow2Hz > 0 ? '(GOOD)' : '(NO FLOW)'}</span>
                  </p>
                </div>
              </div>
            </div>

            {/* Pressure Switch auto status */}
            <div className="grid grid-cols-2 gap-3">
              <PressureSwitchCard state={simulation.boilerLive ? simulation.pressureSwitchState : 'not_connected'} />
              <div className={`p-3 rounded-xl border flex items-center gap-3 ${
                simulation.boilerLive && simulation.heaterDemand ? 'border-red-400/30 bg-red-400/5 text-red-400' : 'border-gray-700/50 bg-gray-800/30 text-gray-400'
              }`}>
                <Flame className="w-5 h-5 flex-shrink-0" />
                <div>
                  <p className="text-[10px] font-bold tracking-widest opacity-70 mb-0.5">HEATER DEMAND (SIMULATED)</p>
                  <p className="text-sm font-bold">{!simulation.boilerLive ? 'NOT CONNECTED' : simulation.heaterDemand ? 'ON' : 'OFF'}</p>
                </div>
              </div>
            </div>
            <p className="text-xs text-gray-500 mt-2">
              Turns ON below {HEATER_ON_BELOW_BAR.toFixed(1)} bar and OFF at {HEATER_OFF_AT_BAR.toFixed(1)} bar. No real heater is switched.
            </p>
          </div>

          {/* Board command → simulation mapping */}
          <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
            <h3 className="text-sm font-bold text-white mb-3">Board Command - Simulation Response</h3>
            <div className="grid grid-cols-3 gap-3 text-xs">
              {[
                { signal: 'Heater Enable (pin 10)', boardVal: boardOutputs.heater, desc: 'Board allows heating', active: boardOutputs.heater === 1 },
                { signal: 'Fill Valve (EVL)', boardVal: boardOutputs.evl, desc: 'Fills boiler level', active: boardOutputs.evl === 1 },
                { signal: 'G1 Valve (EV1)', boardVal: boardOutputs.ev1, desc: 'Opens G1 group', active: boardOutputs.ev1 === 1 },
                { signal: 'G2 Valve (EV2)', boardVal: boardOutputs.ev2, desc: 'Opens G2 group', active: boardOutputs.ev2 === 1 },
                { signal: 'Pump (PM)', boardVal: boardOutputs.pm, desc: 'Drives water flow', active: boardOutputs.pm === 1 },
              ].map(({ signal, boardVal, desc, active }) => (
                <div key={signal} className={`p-3 rounded-xl border ${active ? 'border-hilGreen/20 bg-hilGreen/5' : 'border-gray-800/50'}`}>
                  <p className={`font-bold mb-0.5 ${active ? 'text-hilGreen' : 'text-gray-400'}`}>{signal}</p>
                  <p className="text-gray-500">{boardVal === null ? 'NOT WIRED' : boardVal === 1 ? 'ON' : 'OFF'} - {desc}</p>
                </div>
              ))}
            </div>
          </div>



        </div>
      </div>
    </div>
  );
};

export default Simulation;
