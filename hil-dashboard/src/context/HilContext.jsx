import { createContext, useContext, useReducer, useEffect, useCallback, useRef } from 'react';
import { useSerial } from '../hooks/useSerial';
import { liveMirror } from '../diagnostics/liveMirror';
import { CMD, buildSensorCommand } from '../domain/serialProtocol';
import {
  getGroupButton, GROUPS, STOP_BUTTON_INDEX,
  TELEMETRY_STALE_MS, VALVE_OPEN_TIMEOUT_MS, VALVE_CLOSE_TIMEOUT_MS, failedBrewChecks,
} from '../domain/brewControl';

// Virtual boiler level (%). LP switches to FULL at LEVEL_FULL_PCT and back to LOW at LEVEL_LOW_PCT.
const LEVEL_FULL_PCT = 86;
const LEVEL_LOW_PCT = 20;
const DOSE_TICK_MS = 100;
// Pump ON with every valve closed for this long is logged as abnormal.
const PUMP_ALONE_MS = 2000;

// ─── Initial State ────────────────────────────────────────────────────────────

const initialState = {
  connection: {
    serial: 'disconnected',  // 'disconnected'|'connecting'|'connected'|'error'
    board: 'unknown',        // 'unknown'|'connected'|'offline'
    firmwareVersion: null,
    reportsFlowModes: false,
    lastTelemetryAt: null,   // Date.now() of the last telemetry line
  },
  boardOutputs: {
    pm: 0,                                 // 1=on, 0=off  (pump)
    ev1: 0,                                // 1=open, 0=closed  (Group 1 valve)
    ev2: 0,                                // Group 2 valve
    evl: 0,                                // Fill valve
    heater: 0,                             // Heater demand
    evhw: 0,                               // Hot-water valve (optional)
    pressureSwitchTelemetry: 'unknown',    // 'unknown'|'ok'|'heating_demand'
  },
  simulatedInputs: {
    lp: 'low',           // 'low'|'full'  (water level probe)
    temperature: 'cold', // 'cold'|'hot'|'missing'  (NTC emulation)
    flow1Hz: null,       // Active generator rates reported by the Mega
    flow2Hz: null,
    flow1Mode: 'no_flow',
    flow2Mode: 'no_flow',
  },
  simulation: {
    machineState: 'standby', // 'standby'|'filling'|'heating'|'g1_brewing'|'g2_brewing'|'fault'
    boilerLevelPct: LEVEL_LOW_PCT, // rises while the board fills (EVL + PM), drives LP automatically
    boilerTempC: 20.0,
    boilerPressureBar: 0.0,
    pressureSwitchState: 'unknown', // computed: 'ok'|'heating_demand'|'heater_no_rise'|'unknown'
    faultMode: 'none',   // 'none'|'no_flow_g1'|'no_flow_g2'|'level_low'|'level_stuck'|'heater_no_rise'
    heatingSpeedCPerSec: 1.5,
    fillRatePctPerSec: 6.6,   // ~10 s from LOW to FULL
    drainRatePctPerSec: 3,    // hot-water draw (EVHW + PM)
  },
  // Active group delivery started from the Interactive Machine (null = idle)
  dose: { g1: null, g2: null },
  activeTest: {
    id: null,
    name: null,
    stepIndex: 0,
    totalSteps: 0,
    startedAt: null,
    elapsedMs: 0,
    result: 'not_started', // 'not_started'|'running'|'pass'|'fail'|'needs_review'|'unsafe_to_test'
    expectedOutputs: null,
    actualOutputs: null,
    steps: [],
  },
  log: [], // Array of HIL log row objects
};

// ─── Reducer ──────────────────────────────────────────────────────────────────

function hilReducer(state, action) {
  switch (action.type) {

    case 'SET_CONNECTION':
      return { ...state, connection: { ...state.connection, ...action.payload } };

    case 'SET_BOARD_OUTPUTS':
      return { ...state, boardOutputs: { ...state.boardOutputs, ...action.payload } };

    case 'SET_SIMULATED_INPUTS': {
      const next = { ...state, simulatedInputs: { ...state.simulatedInputs, ...action.payload } };
      // Keep the virtual boiler consistent with an LP state set by hand or by a test step.
      if (action.payload.lp === 'full') {
        next.simulation = { ...state.simulation, boilerLevelPct: Math.max(state.simulation.boilerLevelPct, LEVEL_FULL_PCT) };
      } else if (action.payload.lp === 'low') {
        next.simulation = { ...state.simulation, boilerLevelPct: Math.min(state.simulation.boilerLevelPct, LEVEL_LOW_PCT) };
      }
      return next;
    }

    case 'SET_DOSE':
      return { ...state, dose: { ...state.dose, [action.payload.group]: action.payload.session } };

    case 'SET_SIMULATION':
      return { ...state, simulation: { ...state.simulation, ...action.payload } };

    case 'SET_ACTIVE_TEST':
      return { ...state, activeTest: { ...state.activeTest, ...action.payload } };

    case 'CLEAR_ACTIVE_TEST':
      return { ...state, activeTest: { ...initialState.activeTest } };

    case 'ADD_LOG':
      return { ...state, log: [...state.log, { ...action.payload, _id: Date.now() + Math.random() }] };

    case 'CLEAR_LOG':
      return { ...state, log: [] };

    case 'PHYSICS_TICK':
      return applyPhysicsTick(state);

    default:
      return state;
  }
}

// ─── Physics Simulation Tick ──────────────────────────────────────────────────

/**
 * Runs every second. Updates virtual boiler temperature, pressure, pressure-switch
 * state, and machine phase from the current board outputs and fault mode.
 * Does NOT auto-recover water level - that is controlled by the user or the test runner.
 */
function applyPhysicsTick(state) {
  const { boardOutputs, simulation, activeTest } = state;
  let { boilerTempC, boilerPressureBar, boilerLevelPct, pressureSwitchState, machineState, faultMode, heatingSpeedCPerSec } = simulation;

  // ── Boiler level physics ──
  // Refill needs both the fill valve and the pump (doc 07 / doc 14). EVL without PM does not fill.
  if (boardOutputs.evl === 1 && boardOutputs.pm === 1 && faultMode !== 'level_stuck') {
    boilerLevelPct = Math.min(boilerLevelPct + simulation.fillRatePctPerSec, 100);
  } else if (boardOutputs.evhw === 1 && boardOutputs.pm === 1) {
    boilerLevelPct = Math.max(boilerLevelPct - simulation.drainRatePctPerSec, 0);
  }

  // ── Temperature physics ──
  if (boardOutputs.heater === 1 && faultMode !== 'heater_no_rise') {
    boilerTempC = Math.min(boilerTempC + heatingSpeedCPerSec, 100);
  } else if (boardOutputs.heater === 0) {
    boilerTempC = Math.max(boilerTempC - 0.05, 20); // slow cool-down
  }
  // heater_no_rise: temperature stays at whatever it currently is

  // ── Pressure computed from temperature ──
  boilerPressureBar = boilerTempC > 60 ? ((boilerTempC - 60) / 40) * 1.2 : 0;

  // ── Pressure switch state ──
  if (boilerPressureBar >= 1.0) {
    pressureSwitchState = 'ok';
  } else if (boardOutputs.heater === 1 && faultMode === 'heater_no_rise') {
    pressureSwitchState = 'heater_no_rise';
  } else if (boardOutputs.heater === 1) {
    pressureSwitchState = 'heating_demand';
  } else {
    pressureSwitchState = 'unknown';
  }

  // ── Machine phase from board outputs ──
  if (boardOutputs.ev1 === 1) {
    machineState = 'g1_brewing';
  } else if (boardOutputs.ev2 === 1) {
    machineState = 'g2_brewing';
  } else if (boardOutputs.evl === 1) {
    machineState = 'filling';
  } else if (boardOutputs.heater === 1) {
    machineState = 'heating';
  } else {
    machineState = 'standby';
  }

  // ── Fault mode override for machine state ──
  if (faultMode !== 'none') {
    machineState = 'fault';
  }

  // ── Active test elapsed time ──
  let newActiveTest = activeTest;
  if (activeTest.result === 'running') {
    newActiveTest = { ...activeTest, elapsedMs: activeTest.elapsedMs + 1000 };
  }

  return {
    ...state,
    simulation: {
      ...simulation,
      boilerTempC: Math.round(boilerTempC * 10) / 10,
      boilerPressureBar: Math.round(boilerPressureBar * 100) / 100,
      boilerLevelPct: Math.round(boilerLevelPct * 10) / 10,
      pressureSwitchState,
      machineState,
    },
    activeTest: newActiveTest,
  };
}

// ─── Context ──────────────────────────────────────────────────────────────────

export const HilContext = createContext(null);

function suppressBrewPulses(group, simulation, activeTest) {
  if (simulation.faultMode === GROUPS[group].noFlowFault) return true;
  if (activeTest.result !== 'running') return false;
  const signal = group === 'g1' ? 'flow1' : 'flow2';
  const step = activeTest.steps.slice(0, activeTest.stepIndex + 1).findLast(step => step.signal === signal);
  return step?.isFault === true && step.value === 'no_flow';
}

/**
 * HilProvider wraps the entire app.
 * Provides hilState, dispatch, and serial connection helpers to all pages.
 */
export function HilProvider({ children }) {
  const [hilState, dispatch] = useReducer(hilReducer, initialState);

  // ── Handle incoming serial telemetry ──
  const handleSerialMessage = useCallback((msg) => {
    if (msg.type === 'TELEMETRY') {
      const d = msg.data;
      const boardUpdate = {};
      if (d.pm       !== null) boardUpdate.pm       = d.pm;
      if (d.ev1      !== null) boardUpdate.ev1      = d.ev1;
      if (d.ev2      !== null) boardUpdate.ev2      = d.ev2;
      if (d.evl      !== null) boardUpdate.evl      = d.evl;
      if (d.heater   !== null) boardUpdate.heater   = d.heater;
      boardUpdate.evhw = d.evhw;
      if (d.pressureSwitch !== null) boardUpdate.pressureSwitchTelemetry = d.pressureSwitch;

      if (Object.keys(boardUpdate).length > 0) {
        dispatch({ type: 'SET_BOARD_OUTPUTS', payload: boardUpdate });
      }
      const flow = { flow1Hz: d.flow1Hz, flow2Hz: d.flow2Hz };
      if (d.flow1Mode !== null) flow.flow1Mode = d.flow1Mode;
      if (d.flow2Mode !== null) flow.flow2Mode = d.flow2Mode;
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: flow });
      dispatch({ type: 'SET_CONNECTION', payload: {
        board: 'connected', lastTelemetryAt: Date.now(),
        reportsFlowModes: d.flow1Mode !== null && d.flow2Mode !== null,
      } });
    }
  }, []);

  // ── Handle serial connection state changes ──
  const handleConnectionChange = useCallback((serialState) => {
    dispatch({ type: 'SET_CONNECTION', payload: { serial: serialState.toLowerCase() } });
    if (serialState !== 'CONNECTED') {
      dispatch({ type: 'SET_CONNECTION', payload: { board: 'unknown', lastTelemetryAt: null, reportsFlowModes: false } });
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: {
        flow1Hz: null, flow2Hz: null, flow1Mode: 'no_flow', flow2Mode: 'no_flow',
      } });
    }
  }, []);

  const { connectionState, connect, disconnect, sendCommand } = useSerial(
    handleSerialMessage,
    handleConnectionChange,
    liveMirror,
  );

  const { id: scenario, stepIndex, result } = hilState.activeTest;
  const g1 = hilState.dose.g1?.phase ?? null;
  const g2 = hilState.dose.g2?.phase ?? null;
  const fault = hilState.simulation.faultMode;
  const stepFault = hilState.activeTest.steps[stepIndex]?.isFault === true;
  useEffect(() => {
    liveMirror.observe('context', { scenario, stepIndex, result, fault, stepFault, g1, g2 });
  }, [scenario, stepIndex, result, fault, stepFault, g1, g2]);

  const { serial, lastTelemetryAt } = hilState.connection;
  const heartbeatPending = useRef(false);
  useEffect(() => {
    if (serial === 'connected' && lastTelemetryAt !== null && !heartbeatPending.current) {
      heartbeatPending.current = true;
      sendCommand(buildSensorCommand(CMD.FLOW_KEEPALIVE), 'heartbeat').finally(() => { heartbeatPending.current = false; });
    }
  }, [serial, lastTelemetryAt, sendCommand]);

  // ── Physics simulation tick every second ──
  useEffect(() => {
    const interval = setInterval(() => dispatch({ type: 'PHYSICS_TICK' }), 1000);
    return () => clearInterval(interval);
  }, []);

  // Latest state for timers and button handlers.
  const stateRef = useRef(hilState);
  useEffect(() => { stateRef.current = hilState; }, [hilState]);

  const addEventLog = useCallback((testId, result, note) => {
    const s = stateRef.current;
    dispatch({
      type: 'ADD_LOG',
      payload: {
        test_id: testId,
        timestamp: new Date().toISOString(),
        machine_state: s.simulation.machineState,
        expected_outputs: null,
        actual_outputs: s.boardOutputs,
        simulated_inputs: s.simulatedInputs,
        fault_injected: s.simulation.faultMode,
        result,
        note,
        ai_diagnosis: null,
      },
    });
  }, []);

  const setLevelProbe = useCallback((value) => {
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { lp: value } });
    sendCommand(buildSensorCommand(CMD.SET_LP, value), 'level controller');
  }, [sendCommand]);

  // ── Automatic level probe: board refill (EVL + PM) raises the virtual level until LP reads FULL ──
  const { boilerLevelPct } = hilState.simulation;
  const { lp } = hilState.simulatedInputs;
  useEffect(() => {
    if (lp === 'low' && boilerLevelPct >= LEVEL_FULL_PCT) {
      setLevelProbe('full');
      addEventLog('REFILL', 'pass', `Virtual boiler reached ${boilerLevelPct}% - LP set FULL, board should stop EVL and PM`);
    } else if (lp === 'full' && boilerLevelPct <= LEVEL_LOW_PCT) {
      setLevelProbe('low');
      addEventLog('REFILL', 'needs_review', `Virtual boiler dropped to ${boilerLevelPct}% - LP set LOW, board should start EVL and PM`);
    }
  }, [boilerLevelPct, lp, setLevelProbe, addEventLog]);

  // ── Group delivery (dose) controller ──
  // doseRef is the source of truth for the timers; state.dose mirrors it for the UI.
  const doseRef = useRef({ g1: null, g2: null });

  const setDose = useCallback((group, session) => {
    doseRef.current = { ...doseRef.current, [group]: session };
    dispatch({ type: 'SET_DOSE', payload: { group, session } });
  }, []);

  const setFlow = useCallback((group, mode, source = 'dose controller') => {
    const g = GROUPS[group];
    if (!stateRef.current.connection.reportsFlowModes) {
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { [g.flowMode]: mode } });
    }
    sendCommand(buildSensorCommand(g.flowCmd, mode), source);
  }, [sendCommand]);

  const sendButtonPress = useCallback((group, index, source = 'interactive button') => {
    const cmdString = JSON.stringify({ cmd: 'btn_press', group, btn_index: index });
    sendCommand(cmdString + '\n', source);
    return cmdString;
  }, [sendCommand]);

  /** Stop the emulated flowmeter and wait for the board to close the group valve. */
  const endDelivery = useCallback((group, reason) => {
    const s = doseRef.current[group];
    if (!s || s.phase === 'stopping') return;
    setFlow(group, 'no_flow');
    const now = Date.now();
    setDose(group, {
      ...s,
      phase: 'stopping',
      stopReason: reason,
      stopRequestedAt: now,
      flowedMs: s.flowStartedAt ? now - s.flowStartedAt : 0,
    });
  }, [setFlow, setDose]);

  /**
   * Handle a group button from the Interactive Machine.
   * Returns { accepted, command, reasons } so the UI can show why a press was refused.
   */
  const pressGroupButton = useCallback((group, index) => {
    const button = getGroupButton(group, index);
    const session = doseRef.current[group];

    // Stop is always accepted.
    if (button.mode === 'stop') {
      const command = sendButtonPress(group, index);
      if (session) endDelivery(group, 'Stop button');
      return { accepted: true, command, reasons: [] };
    }

    // Second press of Manual ends a manual delivery.
    if (button.mode === 'manual' && session?.mode === 'manual') {
      const command = sendButtonPress(group, index);
      endDelivery(group, 'Manual button pressed again');
      return { accepted: true, command, reasons: [] };
    }

    const failed = failedBrewChecks({ ...stateRef.current, dose: doseRef.current }, group, Date.now());
    if (failed.length > 0) {
      return { accepted: false, command: null, reasons: failed.map((c) => c.label) };
    }

    const command = sendButtonPress(group, index);
    setDose(group, {
      button: index,
      label: button.label,
      mode: button.mode,
      flowMs: button.flowMs ?? null,
      phase: 'waiting_valve',
      pressedAt: Date.now(),
      flowStartedAt: null,
      stopRequestedAt: null,
      pulsesSuppressed: false,
    });
    return { accepted: true, command, reasons: [] };
  }, [sendButtonPress, endDelivery, setDose]);

  // A group whose dashboard dose ended with the valve still open must not be re-detected
  // as a new external brew until the valve has closed once.
  const valveMustCloseRef = useRef({ g1: false, g2: false });
  // Pump watchdog: PM ON while no valve is open (doc 07: abnormal state).
  const pumpAloneRef = useRef({ since: null, logged: false });

  useEffect(() => {
    const tick = () => {
      const { boardOutputs, simulation, simulatedInputs, connection, activeTest } = stateRef.current;
      const now = Date.now();
      const connected = connection.serial === 'connected' && connection.lastTelemetryAt !== null
        && now - connection.lastTelemetryAt <= TELEMETRY_STALE_MS;
      if (!connected && connection.serial === 'connected' && connection.board === 'connected') {
        dispatch({ type: 'SET_CONNECTION', payload: { board: 'offline' } });
        dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow1Hz: null, flow2Hz: null } });
      }

      // ── Pump watchdog ──
      const anyValveOpen = boardOutputs.ev1 === 1 || boardOutputs.ev2 === 1
        || boardOutputs.evl === 1 || boardOutputs.evhw === 1;
      const pumpAlone = connected && boardOutputs.pm === 1 && !anyValveOpen;
      if (!pumpAlone) {
        pumpAloneRef.current = { since: null, logged: false };
      } else if (pumpAloneRef.current.since === null) {
        pumpAloneRef.current.since = now;
      } else if (!pumpAloneRef.current.logged && now - pumpAloneRef.current.since >= PUMP_ALONE_MS) {
        pumpAloneRef.current.logged = true;
        addEventLog('PUMP_CHECK', 'fail',
          `PM ON for ${PUMP_ALONE_MS / 1000} s with EV1, EV2, EVL and EVHW all OFF - check board pin 5 voltage and AC detector SO3 (D26)`);
      }

      for (const group of Object.keys(GROUPS)) {
        const g = GROUPS[group];
        const valve = g.valve.toUpperCase();
        const valveOpen = boardOutputs[g.valve] === 1;
        const pumpOn = boardOutputs.pm === 1;
        const outputs = `${valve}=${valveOpen ? 'ON' : 'OFF'}, PM=${pumpOn ? 'ON' : 'OFF'}`;
        if (connected && !valveOpen) valveMustCloseRef.current[group] = false;

        let s = doseRef.current[group];
        if (!s) {
          // Brew started outside the Interactive Machine (machine keypad, test runner):
          // water flows whenever the board opens the valve and runs the pump, so pulse the flowmeter.
          if (connected && valveOpen && pumpOn && !valveMustCloseRef.current[group]) {
            const suppressed = suppressBrewPulses(group, simulation, activeTest);
            setFlow(group, suppressed ? 'no_flow' : 'good');
            setDose(group, {
              button: null,
              label: 'External',
              mode: 'external',
              flowMs: null,
              phase: 'flowing',
              pressedAt: now,
              flowStartedAt: now,
              stopRequestedAt: null,
              pulsesSuppressed: suppressed,
            });
          }
          continue;
        }
        const testId = `${group.toUpperCase()}_${s.label.toUpperCase()}`;

        if (!connected) {
          if (connection.serial === 'connected') setFlow(group, 'no_flow');
          valveMustCloseRef.current[group] = true;
          setDose(group, null);
          addEventLog(testId, 'needs_review', 'Lost live telemetry during delivery. Check the board and its display.');
          continue;
        }

        if (s.phase === 'waiting_valve') {
          // Water only flows when the board opens the group valve AND runs the pump.
          if (valveOpen && pumpOn) {
            const suppressed = suppressBrewPulses(group, simulation, activeTest);
            setFlow(group, suppressed ? 'no_flow' : 'good');
            setDose(group, { ...s, phase: 'flowing', flowStartedAt: now, pulsesSuppressed: suppressed });
          } else if (now - s.pressedAt > VALVE_OPEN_TIMEOUT_MS) {
            setDose(group, null);
            addEventLog(testId, 'fail',
              `${valve} + PM not detected within ${VALVE_OPEN_TIMEOUT_MS / 1000} s of the button press (${outputs})`);
          }
        } else if (s.phase === 'flowing') {
          if (!valveOpen || !pumpOn) {
            // Board ended the delivery itself (its own dose count, or an error).
            setFlow(group, 'no_flow');
            valveMustCloseRef.current[group] = valveOpen;
            setDose(group, null);
            addEventLog(testId, 'needs_review',
              `Board stopped delivery after ${((now - s.flowStartedAt) / 1000).toFixed(1)} s (${outputs}). Check the Aurelia display for dose completion or a flow alarm.`);
            continue;
          }
          if (connection.lastTelemetryAt > s.flowStartedAt) {
            const rate = simulatedInputs[g.flowInput];
            const normalFlow = connection.reportsFlowModes && simulatedInputs[g.flowMode] === 'good' && rate > 0;
            if (normalFlow && !s.flowObserved) {
              s = { ...s, flowObserved: true };
              setDose(group, s);
            } else if (!normalFlow && s.flowObserved && !s.flowInterrupted) {
              s = { ...s, flowInterrupted: true };
              setDose(group, s);
            }
          }
          if (s.mode === 'timed' && now - s.flowStartedAt >= s.flowMs) {
            // Dose time reached: stop pulses and press Stop so the board closes the valve.
            endDelivery(group, `${s.flowMs / 1000} s dose reached`);
            sendButtonPress(group, STOP_BUTTON_INDEX, 'timed Stop');
          }
        } else if (s.phase === 'stopping') {
          const flowed = `${((s.flowedMs ?? 0) / 1000).toFixed(1)} s`;
          const otherGroupValve = group === 'g1' ? boardOutputs.ev2 : boardOutputs.ev1;
          const sharedPumpInUse = otherGroupValve === 1 || boardOutputs.evl === 1 || boardOutputs.evhw === 1;
          const freshStopSample = connection.lastTelemetryAt > s.stopRequestedAt;
          if (freshStopSample && !valveOpen && (!pumpOn || sharedPumpInUse)) {
            setDose(group, null);
            const flowConfirmed = s.flowObserved && !s.flowInterrupted && !s.pulsesSuppressed && simulatedInputs[g.flowInput] === 0;
            addEventLog(testId, flowConfirmed ? 'pass' : 'needs_review',
              `${s.stopReason} after ${flowed}. ${valve} closed (${outputs}). ${flowConfirmed ? 'Mega reported brew pulses and then zero.' : 'Brew pulses and cutoff could not be confirmed.'} Check the Aurelia display for alarms.`);
          } else if (now - s.stopRequestedAt > VALVE_CLOSE_TIMEOUT_MS) {
            valveMustCloseRef.current[group] = true;
            setDose(group, null);
            addEventLog(testId, 'fail',
              `${s.stopReason}. Expected ${valve} closed and PM off or serving another open valve within ${VALVE_CLOSE_TIMEOUT_MS / 1000} s (${outputs}).`);
          }
        }
      }
    };
    const interval = setInterval(tick, DOSE_TICK_MS);
    return () => clearInterval(interval);
  }, [setFlow, setDose, endDelivery, sendButtonPress, addEventLog]);

  const contextValue = {
    hilState,
    dispatch,
    connectionState,
    connect,
    disconnect,
    sendCommand,
    setFlow,
    pressGroupButton,
  };

  return (
    <HilContext.Provider value={contextValue}>
      {children}
    </HilContext.Provider>
  );
}

/**
 * Hook to access HIL state and actions from any component.
 * Must be used inside <HilProvider>.
 */
export function useHil() {
  const ctx = useContext(HilContext);
  if (!ctx) throw new Error('useHil must be used within HilProvider');
  return ctx;
}
