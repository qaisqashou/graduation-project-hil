import { createContext, useContext, useReducer, useEffect, useCallback } from 'react';
import { useSerial } from '../hooks/useSerial';

// ─── Initial State ────────────────────────────────────────────────────────────

const initialState = {
  connection: {
    serial: 'disconnected',  // 'disconnected'|'connecting'|'connected'|'error'
    board: 'unknown',        // 'unknown'|'connected'|'offline'
    firmwareVersion: null,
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
    flow1Hz: 0,          // 0 = no_flow, 18.5 = good flow  (G1 optocoupler)
    flow2Hz: 0,          // G2 optocoupler
  },
  simulation: {
    machineState: 'standby', // 'standby'|'filling'|'heating'|'g1_brewing'|'g2_brewing'|'fault'
    boilerLevel: 'normal',
    boilerTempC: 20.0,
    boilerPressureBar: 0.0,
    pressureSwitchState: 'unknown', // computed: 'ok'|'heating_demand'|'heater_no_rise'|'unknown'
    faultMode: 'none',   // 'none'|'no_flow_g1'|'no_flow_g2'|'level_low'|'level_stuck'|'heater_no_rise'
    heatingSpeedCPerSec: 1.5,
    fillRateMlPerSec: 20,
  },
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

    case 'SET_SIMULATED_INPUTS':
      return { ...state, simulatedInputs: { ...state.simulatedInputs, ...action.payload } };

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
  const { boardOutputs, simulatedInputs, simulation, activeTest } = state;
  let { boilerTempC, boilerPressureBar, pressureSwitchState, machineState, faultMode, heatingSpeedCPerSec } = simulation;

  // ── Temperature physics ──
  if (boardOutputs.heater === 1 && faultMode !== 'heater_no_rise') {
    boilerTempC = Math.min(boilerTempC + heatingSpeedCPerSec, 100);
  } else if (boardOutputs.heater === 0) {
    boilerTempC = Math.max(boilerTempC - 0.05, 20); // slow cool-down
  }
  // heater_no_rise: temperature stays at whatever it currently is

  // ── Update temperature sensor emulation state from virtual temp ──
  let newTemperature = simulatedInputs.temperature;
  if (faultMode !== 'heater_no_rise') {
    if (boilerTempC >= 88) {
      newTemperature = 'hot';
    } else if (boilerTempC <= 35) {
      newTemperature = 'cold';
    }
    // Between 35-88: keep current state (hysteresis band)
  }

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
    simulatedInputs: {
      ...simulatedInputs,
      temperature: newTemperature,
    },
    simulation: {
      ...simulation,
      boilerTempC: Math.round(boilerTempC * 10) / 10,
      boilerPressureBar: Math.round(boilerPressureBar * 100) / 100,
      pressureSwitchState,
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
      if (d.heater   !== null) boardUpdate.heater   = d.heater;
      if (d.evhw     !== null) boardUpdate.evhw     = d.evhw;
      if (d.pressureSwitch !== null) boardUpdate.pressureSwitchTelemetry = d.pressureSwitch;

      if (Object.keys(boardUpdate).length > 0) {
        dispatch({ type: 'SET_BOARD_OUTPUTS', payload: boardUpdate });
      }
      dispatch({ type: 'SET_CONNECTION', payload: { board: 'connected' } });
    }
  }, []);

  // ── Handle serial connection state changes ──
  const handleConnectionChange = useCallback((serialState) => {
    dispatch({ type: 'SET_CONNECTION', payload: { serial: serialState.toLowerCase() } });
    if (serialState !== 'CONNECTED') {
      dispatch({ type: 'SET_CONNECTION', payload: { board: 'unknown' } });
    }
  }, []);

  const { connectionState, connect, disconnect, sendCommand } = useSerial(
    handleSerialMessage,
    handleConnectionChange,
  );

  // ── Physics simulation tick every second ──
  useEffect(() => {
    const interval = setInterval(() => dispatch({ type: 'PHYSICS_TICK' }), 1000);
    return () => clearInterval(interval);
  }, []);

  const contextValue = {
    hilState,
    dispatch,
    connectionState,
    connect,
    disconnect,
    sendCommand,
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
