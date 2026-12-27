import { createContext, useContext, useReducer, useEffect, useCallback, useRef } from 'react';
import { useSerial } from '../hooks/useSerial';
import { useAutoTestRunner } from './useAutoTestRunner';
import { CMD, buildSensorCommand, FLOW_GOOD_HZ, FLOW_NONE_HZ, HEATER_ENABLE_WIRED } from '../domain/serialProtocol';
import { COLD_BOILER, READY_TEMP_C, stepBoiler } from '../domain/boilerModel';
import { DISPLAY_IDLE, clearBrewError, stepDisplay } from '../domain/displayModel';
import {
  getGroupButton, GROUPS, STOP_BUTTON_INDEX, HOT_WATER_GROUP,
  TELEMETRY_STALE_MS, VALVE_OPEN_TIMEOUT_MS, VALVE_CLOSE_TIMEOUT_MS, failedBrewChecks,
} from '../domain/brewControl';

// Virtual boiler level (%). LP switches to FULL at LEVEL_FULL_PCT and back to LOW at LEVEL_LOW_PCT.
const LEVEL_FULL_PCT = 86;
const LEVEL_LOW_PCT = 20;
const DOSE_TICK_MS = 100;
const FLOW_KEEPALIVE_MS = 1000; // The Mega expires brew flow after 3 seconds.
// Pump ON with every valve closed for this long is logged as abnormal.
const PUMP_ALONE_MS = 2000;
const fmtSec = (ms) => `${(ms / 1000).toFixed(1)} s`;

// ─── Initial State ────────────────────────────────────────────────────────────

const initialState = {
  connection: {
    serial: 'disconnected',  // 'disconnected'|'connecting'|'connected'|'error'
    board: 'unknown',        // 'unknown'|'connected'|'offline'
    firmwareVersion: null,
    lastTelemetryAt: null,   // Date.now() of the last telemetry line
  },
  boardOutputs: {
    pm: 0,                                 // 1=on, 0=off  (pump)
    ev1: 0,                                // 1=open, 0=closed  (Group 1 valve)
    ev2: 0,                                // Group 2 valve
    evl: 0,                                // Fill valve
    heater: null,                          // Heater Enable (Outputs pin 10); null = not wired
    evhw: 0,                               // Hot-water valve (optional)
    pressureSwitchTelemetry: 'unknown',    // 'unknown'|'ok'|'heating_demand'
  },
  simulatedInputs: {
    lp: 'low',           // 'low'|'full'  (water level probe)
    temperature: 'cold', // 'cold'|'hot'|'missing'  (NTC emulation)
    flow1Hz: 0,          // 0 = no_flow, 18.5 = good flow  (G1 optocoupler)
    flow2Hz: 0,          // G2 optocoupler
  },
  simulation: {
    machineState: 'not_connected', // 'not_connected'|'standby'|'filling'|'heating'|'g1_brewing'|'g2_brewing'|'fault'
    boilerLevelPct: LEVEL_LOW_PCT, // rises while the board fills (EVL + PM), drives LP automatically
    boilerLive: false, // the virtual boiler only runs while board telemetry arrives
    // Simulated: boilerTempC, boilerPressureBar, heaterDemand,
    // pressureSwitchState ('ok'|'heating_demand'|'heater_no_rise')
    ...COLD_BOILER,
    faultMode: 'none',   // 'none'|'no_flow_g1'|'no_flow_g2'|'level_low'|'level_stuck'|'heater_no_rise'
    heatingSpeedCPerSec: 1.5,
    fillRatePctPerSec: 6.6,   // ~10 s from LOW to FULL
    drainRatePctPerSec: 3,    // hot-water draw (EVHW + PM)
    // On-screen steam levers. The real valves are mechanical, so the board has no signal for them.
    steamLeft: false,
    steamRight: false,
    clockOffsetMs: 0, // machine clock minus computer clock, set in the DATE/HOUR menu
  },
  // Active group delivery started from the Interactive Machine (null = idle)
  dose: { g1: null, g2: null },
  // Errors shown on the machine screen (displayModel.js)
  display: DISPLAY_IDLE,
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

    case 'SET_DISPLAY':
      return { ...state, display: action.payload };

    case 'DISPLAY_CLEAR':
      return { ...state, display: clearBrewError(state.display) };

    case 'DISPLAY_RESTART':
      return { ...state, display: DISPLAY_IDLE };

    case 'SET_ACTIVE_TEST':
      return { ...state, activeTest: { ...state.activeTest, ...action.payload } };

    case 'CLEAR_ACTIVE_TEST':
      return { ...state, activeTest: { ...initialState.activeTest } };

    case 'ADD_LOG':
      return { ...state, log: [...state.log, { ...action.payload, _id: Date.now() + Math.random() }] };

    case 'CLEAR_LOG':
      return { ...state, log: [] };

    case 'PHYSICS_TICK':
      return applyPhysicsTick(state, action.now);

    default:
      return state;
  }
}

// ─── Physics Simulation Tick ──────────────────────────────────────────────────

/**
 * Runs every second. Updates the virtual boiler (temperature, pressure, pressure switch and
 * Heater Demand, see boilerModel.js), its level, and the machine phase.
 * Without live telemetry the boiler is paused and the pages show NOT CONNECTED.
 * Does NOT auto-recover water level - that is controlled by the user or the test runner.
 */
function applyPhysicsTick(state, now) {
  const { boardOutputs, simulation, activeTest, connection } = state;
  let { boilerLevelPct } = simulation;
  let machineState;
  const { faultMode } = simulation;
  // Board outputs are kept after the link drops, so the level only follows them while frames arrive.
  const outputsLive = connection.serial === 'connected' && connection.lastTelemetryAt !== null
    && now - connection.lastTelemetryAt <= TELEMETRY_STALE_MS;

  // ── Boiler level physics ──
  // Refill needs both the fill valve and the pump (doc 07 / doc 14). EVL without PM does not fill.
  if (!outputsLive) {
    // No live frame: keep the level.
  } else if (boardOutputs.evl === 1 && boardOutputs.pm === 1 && faultMode !== 'level_stuck') {
    boilerLevelPct = Math.min(boilerLevelPct + simulation.fillRatePctPerSec, 100);
  } else if (boardOutputs.evhw === 1 && boardOutputs.pm === 1) {
    boilerLevelPct = Math.max(boilerLevelPct - simulation.drainRatePctPerSec, 0);
  }

  // ── Temperature, pressure, pressure switch and Heater Demand (simulated) ──
  const boiler = !outputsLive ? {} : stepBoiler(simulation, {
    hotWater: boardOutputs.evhw === 1 && boardOutputs.pm === 1,
    brewing: boardOutputs.ev1 === 1 && boardOutputs.pm === 1,
    steamLevers: Number(simulation.steamLeft) + Number(simulation.steamRight),
  });

  // ── Machine phase from board outputs, then from the simulated heater ──
  if (boardOutputs.ev1 === 1) {
    machineState = 'g1_brewing';
  } else if (boardOutputs.ev2 === 1) {
    machineState = 'g2_brewing';
  } else if (boardOutputs.evl === 1) {
    machineState = 'filling';
  } else if (boiler.heaterDemand) {
    machineState = 'heating';
  } else {
    machineState = 'standby';
  }

  // ── Fault mode override for machine state ──
  if (faultMode !== 'none') {
    machineState = 'fault';
  }
  if (!outputsLive) {
    machineState = 'not_connected';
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
      ...boiler,
      boilerLive: outputsLive,
      boilerLevelPct: Math.round(boilerLevelPct * 10) / 10,
      machineState,
    },
    activeTest: newActiveTest,
  };
}

// ─── Context ──────────────────────────────────────────────────────────────────

export const HilContext = createContext(null);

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
      if (HEATER_ENABLE_WIRED && d.heater !== null) boardUpdate.heater = d.heater;
      if (d.evhw     !== null) boardUpdate.evhw     = d.evhw;
      if (d.pressureSwitch !== null) boardUpdate.pressureSwitchTelemetry = d.pressureSwitch;

      if (Object.keys(boardUpdate).length > 0) {
        dispatch({ type: 'SET_BOARD_OUTPUTS', payload: boardUpdate });
      }
      dispatch({ type: 'SET_CONNECTION', payload: { board: 'connected', lastTelemetryAt: Date.now() } });
    }
  }, []);

  // ── Handle serial connection state changes ──
  const handleConnectionChange = useCallback((serialState) => {
    dispatch({ type: 'SET_CONNECTION', payload: { serial: serialState.toLowerCase() } });
    if (serialState !== 'CONNECTED') {
      dispatch({ type: 'SET_CONNECTION', payload: { board: 'unknown', lastTelemetryAt: null } });
    }
  }, []);

  const { connectionState, connect, disconnect, sendCommand } = useSerial(
    handleSerialMessage,
    handleConnectionChange,
  );

  // ── Physics simulation tick every second ──
  useEffect(() => {
    const interval = setInterval(() => dispatch({ type: 'PHYSICS_TICK', now: Date.now() }), 1000);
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
    sendCommand(buildSensorCommand(CMD.SET_LP, value));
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

  const setFlow = useCallback((group, on) => {
    const g = GROUPS[group];
    dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { [g.flowInput]: on ? FLOW_GOOD_HZ : FLOW_NONE_HZ } });
    sendCommand(buildSensorCommand(g.flowCmd, on ? 'good' : 'no_flow'));
  }, [sendCommand]);

  const sendButtonPress = useCallback((group, index) => {
    // A Group 1 coffee key also clears a brew error on the machine screen.
    if (group === 'g1') dispatch({ type: 'DISPLAY_CLEAR' });
    const cmdString = JSON.stringify({ cmd: 'btn_press', group, btn_index: index });
    sendCommand(cmdString + '\n');
    return cmdString;
  }, [sendCommand]);

  /** Stop the emulated flowmeter and wait for the board to close the group valve. */
  const endDelivery = useCallback((group, reason) => {
    const s = doseRef.current[group];
    if (!s || s.phase === 'stopping') return;
    if (s.phase === 'flowing' && !s.pulsesSuppressed) setFlow(group, false);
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
    const state = stateRef.current;
    const now = Date.now();

    // Stop is always accepted.
    if (button.mode === 'stop') {
      const command = sendButtonPress(group, index);
      if (session) endDelivery(group, 'Stop button');
      return { accepted: true, command, reasons: [] };
    }

    if (button.mode === 'board' && session?.button === index && session.phase === 'flowing') {
      const { serial, lastTelemetryAt } = state.connection;
      if (serial !== 'connected' || lastTelemetryAt === null || now - lastTelemetryAt > TELEMETRY_STALE_MS) {
        return { accepted: false, command: null, reasons: ['Waiting for live board telemetry'] };
      }
      if (state.boardOutputs[GROUPS[group].valve] !== 1) {
        return { accepted: false, command: null, reasons: ['Group valve is already closed'] };
      }

      const command = sendButtonPress(group, STOP_BUTTON_INDEX);
      endDelivery(group, `${button.label} pressed again`);
      return { accepted: true, command, reasons: [] };
    }

    const failed = failedBrewChecks({ ...state, dose: doseRef.current }, group, now);
    if (failed.length > 0) {
      return { accepted: false, command: null, reasons: failed.map((c) => c.label) };
    }

    const command = sendButtonPress(group, index);
    setDose(group, {
      button: index,
      label: button.label,
      mode: button.mode,
      phase: 'waiting_valve',
      pressedAt: now,
      flowStartedAt: null,
      stopRequestedAt: null,
      pulsesSuppressed: false,
    });
    return { accepted: true, command, reasons: [] };
  }, [sendButtonPress, endDelivery, setDose]);

  // Hot-water key check. press: the last ✱ press ({ at, wasOn }) until a frame newer than the
  // press shows the board's answer. runSince: frame time EVHW was first seen on.
  const hotWaterRef = useRef({ press: null, runSince: null });

  /**
   * Press the Aurelia's hot-water key (the Mega holds relay IN14 for 250 ms).
   * The dashboard never makes the water itself: the Interactive Machine pours while
   * telemetry reports EVHW on. Per the Aurelia manual one press delivers hot water for the
   * programmed time. A second press reaches the board the same way, and the Aurelia decides
   * whether it stops the water (Aurelia II and Wave manuals: it does; not yet seen on this board).
   */
  const pressHotWaterButton = useCallback(() => {
    const { connection, boardOutputs } = stateRef.current;
    if (connection.serial !== 'connected') {
      return { accepted: false, command: null, reasons: ['Arduino Mega not connected'] };
    }
    if (connection.lastTelemetryAt === null || Date.now() - connection.lastTelemetryAt > TELEMETRY_STALE_MS) {
      return { accepted: false, command: null, reasons: ['Waiting for live board telemetry'] };
    }
    const command = sendButtonPress(HOT_WATER_GROUP, 0);
    hotWaterRef.current.press = { at: Date.now(), wasOn: boardOutputs.evhw === 1 };
    return { accepted: true, command, reasons: [] };
  }, [sendButtonPress]);

  // A group whose dashboard dose ended with the valve still open must not be re-detected
  // as a new external brew until the valve has closed once.
  const valveMustCloseRef = useRef({ g1: false, g2: false });
  // Pump watchdog: PM ON while no valve is open (doc 07: abnormal state).
  const pumpAloneRef = useRef({ since: null, logged: false });
  // armed: the virtual boiler has been below READY_TEMP_C since the last automatic switch to Hot.
  const autoHotRef = useRef({ armed: true, wasLive: false });

  useEffect(() => {
    let lastFlowKeepaliveAt = null;
    let flowKeepalivePending = false;
    const tick = () => {
      const { boardOutputs, simulatedInputs, simulation, connection, activeTest } = stateRef.current;
      const now = Date.now();
      const connected = connection.serial === 'connected';
      const telemetryLive = connection.lastTelemetryAt !== null
        && now - connection.lastTelemetryAt <= TELEMETRY_STALE_MS;
      let keepFlowAlive = false;

      // ── Machine screen messages ──
      const { display } = stateRef.current;
      const nextDisplay = stepDisplay(display, {
        live: connected && telemetryLive,
        ev1Open: boardOutputs.ev1 === 1,
        evlOpen: boardOutputs.evl === 1,
        flowing: simulatedInputs.flow1Hz > 0,
        lpFull: simulatedInputs.lp === 'full',
      }, now);
      if (nextDisplay !== display) dispatch({ type: 'SET_DISPLAY', payload: nextDisplay });

      // ── Temperature sensor follows the virtual boiler: Cold -> Hot once per heat-up ──
      const autoHot = autoHotRef.current;
      const live = connected && telemetryLive;
      if (live && !autoHot.wasLive) {
        // The Mega starts on Cold and Low after a reset, so repeat the settings shown here.
        sendCommand(buildSensorCommand(CMD.SET_TEMP, simulatedInputs.temperature));
        sendCommand(buildSensorCommand(CMD.SET_LP, simulatedInputs.lp));
      }
      autoHot.wasLive = live;
      if (simulation.boilerTempC < READY_TEMP_C) {
        autoHot.armed = true;
      } else if (autoHot.armed && live && activeTest.result !== 'running') {
        // One switch only, so Cold or Missing chosen by hand afterwards stays. A guided test keeps its own inputs.
        autoHot.armed = false;
        if (simulatedInputs.temperature === 'cold') {
          dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { temperature: 'hot' } });
          sendCommand(buildSensorCommand(CMD.SET_TEMP, 'hot'));
          addEventLog('BOILER_READY', 'needs_review',
            `Virtual boiler reached ${READY_TEMP_C} °C - temperature sensor set HOT. Check that the Aurelia display changes to MACHINE READY`);
        }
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

      // ── Hot-water key: the board's answer to a ✱ press, and how long EVHW stayed open ──
      const hw = hotWaterRef.current;
      if (!connected || !telemetryLive) {
        if (hw.press) {
          addEventLog('HOT_WATER', 'needs_review',
            `${connected ? 'Board telemetry stopped' : 'Serial connection lost'} before the board answered the ✱ press`);
        }
        hw.press = null;
        hw.runSince = null;
      } else {
        const frameAt = connection.lastTelemetryAt;
        const hwOn = boardOutputs.evhw === 1;
        const answered = hw.press !== null && frameAt > hw.press.at;
        if (answered && !hw.press.wasOn && hwOn) {
          addEventLog('HOT_WATER', 'pass', `EVHW on ${fmtSec(frameAt - hw.press.at)} after the ✱ press`);
          hw.press = null;
        } else if (answered && hw.press.wasOn && !hwOn) {
          const ran = hw.runSince === null ? '' : `, after ${fmtSec(frameAt - hw.runSince)} of hot water`;
          addEventLog('HOT_WATER', 'pass', `Second ✱ press: EVHW off ${fmtSec(frameAt - hw.press.at)} later${ran}`);
          hw.press = null;
          hw.runSince = null; // already reported: not a board-ended delivery
        } else if (hw.press !== null && !hw.press.wasOn && now - hw.press.at > VALVE_OPEN_TIMEOUT_MS) {
          addEventLog('HOT_WATER', 'fail',
            `EVHW not seen within ${fmtSec(VALVE_OPEN_TIMEOUT_MS)} of the ✱ press. Check that relay 14 clicks (D40 -> IN14), its BTN20 13/17 contacts (NO14, not NC14) and the EVHW detector path (pin 7 -> L1 -> SO1 -> D25)`);
          hw.press = null;
        } else if (hw.press !== null && hw.press.wasOn && now - hw.press.at > VALVE_CLOSE_TIMEOUT_MS) {
          addEventLog('HOT_WATER', 'needs_review',
            `EVHW still on ${fmtSec(VALVE_CLOSE_TIMEOUT_MS)} after a second ✱ press. This board may not stop hot water on a second press (only the Aurelia II and Wave manuals say it does)`);
          hw.press = null;
        }
        if (hwOn && hw.runSince === null) {
          hw.runSince = frameAt;
        } else if (!hwOn && hw.runSince !== null) {
          addEventLog('HOT_WATER', 'pass', `Board ended hot water after ${fmtSec(frameAt - hw.runSince)} (its programmed time)`);
          hw.runSince = null;
        }
      }

      for (const group of Object.keys(GROUPS)) {
        const g = GROUPS[group];
        const valve = g.valve.toUpperCase();
        const valveOpen = boardOutputs[g.valve] === 1;
        const pumpOn = boardOutputs.pm === 1;
        const outputs = `${valve}=${valveOpen ? 'ON' : 'OFF'}, PM=${pumpOn ? 'ON' : 'OFF'}`;
        if (connected && telemetryLive && boardOutputs[g.valve] === 0) {
          valveMustCloseRef.current[group] = false;
        }

        const s = doseRef.current[group];
        if (!s) {
          // Brew started outside the Interactive Machine (machine keypad, test runner):
          // water flows whenever the board opens the valve and runs the pump, so pulse the flowmeter.
          if (connected && telemetryLive && valveOpen && pumpOn && !valveMustCloseRef.current[group]) {
            const suppressed = simulation.faultMode === g.noFlowFault;
            if (!suppressed) setFlow(group, true);
            setDose(group, {
              button: null,
              label: 'External',
              mode: 'external',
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
        // Automatic test sessions are graded and logged by useAutoTestRunner instead.
        const log = (result, note) => { if (s.mode !== 'test') addEventLog(testId, result, note); };

        if (!connected || !telemetryLive) {
          if (s.phase === 'flowing' && !s.pulsesSuppressed) setFlow(group, false);
          valveMustCloseRef.current[group] = true;
          setDose(group, null);
          const reason = connected ? 'Board telemetry stopped' : 'Serial connection lost';
          log('needs_review', `${reason} during delivery. Flow emulation stopped.`);
          continue;
        }

        if (s.phase === 'waiting_valve') {
          // Water only flows when the board opens the group valve AND runs the pump.
          if (valveOpen && pumpOn) {
            const suppressed = simulation.faultMode === g.noFlowFault;
            if (!suppressed) setFlow(group, true);
            setDose(group, { ...s, phase: 'flowing', flowStartedAt: now, pulsesSuppressed: suppressed });
          } else if (now - s.pressedAt > VALVE_OPEN_TIMEOUT_MS) {
            setDose(group, null);
            log('fail', `${valve} + PM not detected within ${VALVE_OPEN_TIMEOUT_MS / 1000} s of the button press (${outputs})`);
          }
        } else if (s.phase === 'flowing') {
          if (!valveOpen || !pumpOn) {
            // Board ended the delivery itself (its own dose count, or an error).
            if (!s.pulsesSuppressed) setFlow(group, false);
            setDose(group, null);
            const boardDose = s.mode === 'board';
            const result = s.pulsesSuppressed || boardDose ? 'needs_review' : 'pass';
            const displayCheck = boardDose ? '. Check the Aurelia display for a delivery error.' : '';
            log(result, `Board stopped delivery after ${((now - s.flowStartedAt) / 1000).toFixed(1)} s (${outputs})${displayCheck}`);
          } else if (!s.pulsesSuppressed && simulation.faultMode === g.noFlowFault) {
            setFlow(group, false);
            setDose(group, { ...s, pulsesSuppressed: true });
          } else if (!s.pulsesSuppressed && simulatedInputs[g.flowInput] > 0) {
            keepFlowAlive = true;
          }
        } else if (s.phase === 'stopping') {
          const flowed = `${((s.flowedMs ?? 0) / 1000).toFixed(1)} s`;
          if (!valveOpen) {
            setDose(group, null);
            log(s.pulsesSuppressed ? 'needs_review' : 'pass',
              `${s.stopReason}: flowmeter ran ${flowed}${s.pulsesSuppressed ? ' (pulses suppressed by fault)' : ''}, ${valve} closed (${outputs})`);
          } else if (now - s.stopRequestedAt > VALVE_CLOSE_TIMEOUT_MS) {
            valveMustCloseRef.current[group] = true;
            setDose(group, null);
            log('fail', `${s.stopReason}: flowmeter stopped after ${flowed} but ${valve} still open ${VALVE_CLOSE_TIMEOUT_MS / 1000} s later (${outputs})`);
          }
        }
      }

      if (keepFlowAlive && !flowKeepalivePending
          && (lastFlowKeepaliveAt === null || now - lastFlowKeepaliveAt >= FLOW_KEEPALIVE_MS)) {
        lastFlowKeepaliveAt = now;
        flowKeepalivePending = true;
        sendCommand(buildSensorCommand(CMD.FLOW_KEEPALIVE)).finally(() => {
          flowKeepalivePending = false;
        });
      }
    };
    const interval = setInterval(tick, DOSE_TICK_MS);
    return () => clearInterval(interval);
  }, [setFlow, setDose, sendCommand, addEventLog]);

  const { autoRun, runAutoTests, abortAutoTests } = useAutoTestRunner({
    stateRef, doseRef, dispatch, sendCommand, sendButtonPress, setDose,
  });

  const contextValue = {
    hilState,
    dispatch,
    connectionState,
    connect,
    disconnect,
    sendCommand,
    pressGroupButton,
    pressHotWaterButton,
    autoRun,
    runAutoTests,
    abortAutoTests,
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
