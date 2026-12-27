import { AlignVerticalSpaceAround, Fan, Flame, Power, Thermometer, Beaker, Waves, Gauge, ArrowRight, ArrowLeft, AlertTriangle, CheckCircle, HelpCircle } from 'lucide-react';
import { useHil } from '../context/HilContext';
import { TEMP_COLD_KOHM, TEMP_HOT_KOHM } from '../domain/serialProtocol';
import { HEATER_ON_BELOW_BAR, HEATER_OFF_AT_BAR } from '../domain/boilerModel';

// ─── Evidence status badge ────────────────────────────────────────────────────
const EvidenceBadge = ({ status }) => {
  const styles = {
    confirmed:      'bg-hilGreen/10 text-hilGreen border-hilGreen/20',
    found:          'bg-blue-400/10 text-blue-400 border-blue-400/20',
    to_be_verified: 'bg-yellow-400/10 text-yellow-400 border-yellow-400/20',
    to_be_measured: 'bg-orange-400/10 text-orange-400 border-orange-400/20',
    assumption:     'bg-gray-700/50 text-gray-400 border-gray-600/50',
  };
  const labels = {
    confirmed:      'Confirmed',
    found:          'Found',
    to_be_verified: 'To Be Verified',
    to_be_measured: 'To Be Measured',
    assumption:     'Assumption',
  };
  const s = styles[status] ?? styles.assumption;
  return (
    <span className={`text-[9px] font-bold px-2 py-0.5 rounded-full border uppercase tracking-wider ${s}`}>
      {labels[status] ?? status}
    </span>
  );
};

// ─── Signal row ───────────────────────────────────────────────────────────────
const SignalRow = ({ icon: Icon, name, direction, pin, interfaceMethod, evidence, value, valueColor, safety }) => (
  <div className="grid grid-cols-6 gap-3 items-center px-4 py-3 border-b border-gray-800/50 hover:bg-gray-800/20 transition-colors">
    <div className="flex items-center gap-3 col-span-1">
      <Icon className={`w-4 h-4 ${valueColor ?? 'text-gray-500'}`} />
      <span className="text-sm font-bold text-white">{name}</span>
    </div>
    <div className="flex items-center gap-1 text-gray-400">
      {direction === 'board_output' ? (
        <><ArrowRight className="w-3 h-3 text-hilOrange" /><span className="text-[10px]">Board Out</span></>
      ) : direction === 'board_input' ? (
        <><ArrowLeft className="w-3 h-3 text-blue-400" /><span className="text-[10px]">HIL In</span></>
      ) : (
        <><span className="text-[10px] text-gray-500">Auto / Derived</span></>
      )}
    </div>
    <div className="text-[10px] text-gray-400 font-mono">{pin ?? '-'}</div>
    <div className="text-[10px] text-gray-400">{interfaceMethod ?? '-'}</div>
    <div><EvidenceBadge status={evidence} /></div>
    <div className="flex items-center justify-between">
      <span className={`text-sm font-bold ${valueColor ?? 'text-gray-300'}`}>{value}</span>
      {safety === 'high_voltage' && (
        <span title="High voltage signal - do not probe directly">
          <AlertTriangle className="w-3.5 h-3.5 text-red-400" />
        </span>
      )}
      {safety === 'safe' && <CheckCircle className="w-3.5 h-3.5 text-hilGreen" />}
      {safety === 'unknown' && <HelpCircle className="w-3.5 h-3.5 text-gray-500" />}
    </div>
  </div>
);

// ─── LiveSignals page ─────────────────────────────────────────────────────────
const LiveSignals = () => {
  const { hilState } = useHil();
  const { boardOutputs, simulatedInputs, simulation } = hilState;

  const valveLabel = (v) => v === 1 ? 'OPEN' : 'CLOSED';
  const onOffLabel = (v) => v === 1 ? 'ON' : 'OFF';
  const flowLabel = (hz) => hz > 0 ? `GOOD (${hz} Hz)` : 'NO FLOW (0 Hz)';

  const boardOutputSignals = [
    {
      icon: Fan,
      name: 'PM (Pump)',
      direction: 'board_output',
      pin: 'AC isolated input',
      interfaceMethod: 'AC optocoupler detector',
      evidence: 'to_be_verified',
      value: onOffLabel(boardOutputs.pm),
      valueColor: boardOutputs.pm === 1 ? 'text-hilGreen' : 'text-gray-400',
      safety: 'high_voltage',
    },
    {
      icon: AlignVerticalSpaceAround,
      name: 'EV1 (Group 1 Valve)',
      direction: 'board_output',
      pin: 'AC isolated input',
      interfaceMethod: 'AC optocoupler detector',
      evidence: 'to_be_verified',
      value: valveLabel(boardOutputs.ev1),
      valueColor: boardOutputs.ev1 === 1 ? 'text-hilGreen' : 'text-gray-400',
      safety: 'high_voltage',
    },
    {
      icon: AlignVerticalSpaceAround,
      name: 'EV2 (Group 2 Valve)',
      direction: 'board_output',
      pin: 'Not connected',
      interfaceMethod: 'Not monitored (no detector channel)',
      evidence: 'to_be_verified',
      value: valveLabel(boardOutputs.ev2),
      valueColor: boardOutputs.ev2 === 1 ? 'text-hilGreen' : 'text-gray-400',
      safety: 'high_voltage',
    },
    {
      icon: AlignVerticalSpaceAround,
      name: 'EVL (Fill Valve)',
      direction: 'board_output',
      pin: 'AC isolated input',
      interfaceMethod: 'AC optocoupler detector',
      evidence: 'to_be_verified',
      value: valveLabel(boardOutputs.evl),
      valueColor: boardOutputs.evl === 1 ? 'text-blue-400' : 'text-gray-400',
      safety: 'high_voltage',
    },
    {
      icon: Power,
      name: 'Heater Enable (ON/OFF)',
      direction: 'board_output',
      pin: 'Outputs pin 10 -> L4 -> SO4 -> D27',
      interfaceMethod: 'AC optocoupler detector',
      evidence: 'to_be_measured',
      value: boardOutputs.heater === null ? 'NOT WIRED' : onOffLabel(boardOutputs.heater),
      valueColor: boardOutputs.heater === 1 ? 'text-red-400' : 'text-gray-400',
      safety: 'high_voltage',
    },
    {
      icon: AlignVerticalSpaceAround,
      name: 'EVHW (Hot Water Valve)',
      direction: 'board_output',
      pin: 'Outputs pin 7 -> L1 -> SO1 -> D25',
      interfaceMethod: 'AC optocoupler detector',
      evidence: 'to_be_measured',
      value: onOffLabel(boardOutputs.evhw),
      valueColor: boardOutputs.evhw === 1 ? 'text-hilGreen' : 'text-gray-400',
      safety: 'high_voltage',
    },
  ];

  const boardInputSignals = [
    {
      icon: Thermometer,
      name: 'Temperature Sensor (NTC)',
      direction: 'board_input',
      pin: 'Pin 18 - Pin 15 (resistor relay)',
      interfaceMethod: `Relay-selected resistor (${TEMP_COLD_KOHM} kΩ cold / ${TEMP_HOT_KOHM} kΩ hot)`,
      evidence: 'to_be_verified',
      value: simulatedInputs.temperature.toUpperCase(),
      valueColor: simulatedInputs.temperature === 'hot' ? 'text-red-400' : simulatedInputs.temperature === 'cold' ? 'text-blue-400' : 'text-yellow-400',
      safety: 'safe',
    },
    {
      icon: Waves,
      name: 'G1 Flowmeter (DOS1)',
      direction: 'board_input',
      pin: 'Pin 26 DOS1 / Pin 25 GND1 (PC817 OUT1/G)',
      interfaceMethod: 'Optocoupler pulse output',
      evidence: 'to_be_verified',
      value: flowLabel(simulatedInputs.flow1Hz),
      valueColor: simulatedInputs.flow1Hz > 0 ? 'text-blue-400' : 'text-gray-400',
      safety: 'safe',
    },
    {
      icon: Waves,
      name: 'G2 Flowmeter (DOS2)',
      direction: 'board_input',
      pin: 'Pin 23 DOS2 / Pin 22 GND2 (PC817 OUT2/G)',
      interfaceMethod: 'Optocoupler pulse output',
      evidence: 'to_be_verified',
      value: flowLabel(simulatedInputs.flow2Hz),
      valueColor: simulatedInputs.flow2Hz > 0 ? 'text-blue-400' : 'text-gray-400',
      safety: 'safe',
    },
    {
      icon: Beaker,
      name: 'Water Level Probe (LP)',
      direction: 'board_input',
      pin: 'Pin 13 - Pin 14 (relay dry contact)',
      interfaceMethod: 'Relay dry contact (closed=full, open=low)',
      evidence: 'to_be_verified',
      value: simulatedInputs.lp === 'full' ? 'FULL (contact closed)' : 'LOW (contact open)',
      valueColor: simulatedInputs.lp === 'full' ? 'text-hilGreen' : 'text-red-400',
      safety: 'safe',
    },
  ];

  const derivedSignals = [
    {
      icon: Flame,
      name: 'Heater Demand (simulated)',
      direction: 'derived',
      pin: null,
      interfaceMethod: `ON below ${HEATER_ON_BELOW_BAR.toFixed(1)} bar, OFF at ${HEATER_OFF_AT_BAR.toFixed(1)} bar (virtual boiler)`,
      evidence: 'assumption',
      value: simulation.boilerLive ? onOffLabel(simulation.heaterDemand ? 1 : 0) : 'NOT CONNECTED',
      valueColor: simulation.boilerLive && simulation.heaterDemand ? 'text-red-400' : 'text-gray-400',
      safety: 'unknown',
    },
    {
      icon: Gauge,
      name: 'Pressure Switch (simulated)',
      direction: 'derived',
      pin: null,
      interfaceMethod: 'Same calculation as Heater Demand',
      evidence: 'assumption',
      value: simulation.boilerLive ? simulation.pressureSwitchState.toUpperCase().replaceAll('_', ' ') : 'NOT CONNECTED',
      valueColor: !simulation.boilerLive ? 'text-gray-400' : simulation.pressureSwitchState === 'ok' ? 'text-hilGreen' : simulation.pressureSwitchState === 'heating_demand' ? 'text-red-400' : simulation.pressureSwitchState === 'heater_no_rise' ? 'text-orange-400' : 'text-gray-400',
      safety: 'unknown',
    },
  ];

  const tableHeader = (
    <div className="grid grid-cols-6 gap-3 px-4 py-2 border-b border-gray-700">
      {['SIGNAL', 'DIRECTION', 'PIN / CONNECTOR', 'INTERFACE', 'EVIDENCE', 'LAST VALUE'].map((h) => (
        <p key={h} className="text-[10px] font-bold tracking-widest text-gray-500">{h}</p>
      ))}
    </div>
  );

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-8 custom-scrollbar">

      <div>
        <div className="text-sm font-medium mb-4">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">Live Signals</span>
        </div>
        <h1 className="text-3xl font-bold text-white mb-1">Live Signals</h1>
        <p className="text-gray-400 text-sm">Real-time signal map for all HIL-monitored and HIL-generated signals.</p>
      </div>

      {/* Legend */}
      <div className="flex gap-6 text-xs text-gray-400">
        <span className="flex items-center gap-1.5"><ArrowRight className="w-3 h-3 text-hilOrange" /> Board Output (read by HIL)</span>
        <span className="flex items-center gap-1.5"><ArrowLeft className="w-3 h-3 text-blue-400" /> Board Input (generated by HIL)</span>
        <span className="flex items-center gap-1.5"><AlertTriangle className="w-3 h-3 text-red-400" /> High voltage - do not probe directly</span>
        <span className="flex items-center gap-1.5"><CheckCircle className="w-3 h-3 text-hilGreen" /> Safe to inspect</span>
      </div>

      {/* Board Outputs section */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl overflow-hidden shrink-0">
        <div className="px-4 py-3 border-b border-gray-800/80">
          <p className="text-[11px] font-bold tracking-widest text-hilOrange">BOARD OUTPUTS - READ BY HIL (ISOLATED AC DETECTION)</p>
          <p className="text-xs text-gray-500 mt-0.5">These signals come FROM the espresso machine board, read by HIL through optocoupler AC detectors.</p>
        </div>
        {tableHeader}
        {boardOutputSignals.map((s) => <SignalRow key={s.name} {...s} />)}
      </div>

      {/* Board Inputs section */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl overflow-hidden shrink-0">
        <div className="px-4 py-3 border-b border-gray-800/80">
          <p className="text-[11px] font-bold tracking-widest text-blue-400">BOARD INPUTS - GENERATED BY HIL (SENSOR EMULATION)</p>
          <p className="text-xs text-gray-500 mt-0.5">These signals are fed INTO the board by HIL hardware (relays, resistors, optocouplers). Current dashboard version: flow only has GOOD/NO FLOW (low-flow threshold not yet measured).</p>
        </div>
        {tableHeader}
        {boardInputSignals.map((s) => <SignalRow key={s.name} {...s} />)}
      </div>

      {/* Derived signals */}
      <div className="bg-hilCard/40 border border-gray-800/60 rounded-2xl overflow-hidden shrink-0">
        <div className="px-4 py-3 border-b border-gray-800/80">
          <p className="text-[11px] font-bold tracking-widest text-purple-400">DERIVED / AUTOMATIC SIGNALS</p>
          <p className="text-xs text-gray-500 mt-0.5">Computed from virtual simulation state. Not manually toggled.</p>
        </div>
        {tableHeader}
        {derivedSignals.map((s) => <SignalRow key={s.name} {...s} />)}
      </div>

    </div>
  );
};

export default LiveSignals;
