import { useState } from 'react';
import { Play, CheckCircle, XCircle, AlertTriangle, Clock, ChevronRight, SkipForward, Square, RotateCcw, Zap } from 'lucide-react';
import { useHil } from '../context/HilContext';
import { TEST_CASES } from '../domain/testCases';
import { AUTO_TESTS } from '../domain/autoTests';
import { CMD, buildSensorCommand, flowStateToHz } from '../domain/serialProtocol';
import { useNow } from '../hooks/useNow';

// ─── Result badge ─────────────────────────────────────────────────────────────
const ResultBadge = ({ result }) => {
  const styles = {
    not_started:   { text: 'text-gray-400',   bg: 'bg-gray-800/50',    icon: Clock,         label: 'Not Started' },
    running:       { text: 'text-blue-400',   bg: 'bg-blue-400/10',   icon: Play,          label: 'Running' },
    pass:          { text: 'text-hilGreen',   bg: 'bg-hilGreen/10',   icon: CheckCircle,   label: 'PASS' },
    fail:          { text: 'text-red-400',    bg: 'bg-red-400/10',    icon: XCircle,       label: 'FAIL' },
    needs_review:  { text: 'text-yellow-400', bg: 'bg-yellow-400/10', icon: AlertTriangle, label: 'Needs Review' },
    unsafe_to_test:{ text: 'text-orange-400', bg: 'bg-orange-400/10', icon: AlertTriangle, label: 'Unsafe to Test' },
  };
  const s = styles[result] ?? styles.not_started;
  const Icon = s.icon;
  return (
    <span className={`inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-bold ${s.bg} ${s.text}`}>
      <Icon className="w-3.5 h-3.5" />
      {s.label}
    </span>
  );
};

// ─── Automatic key tests ──────────────────────────────────────────────────────
const AutoTestPanel = () => {
  const { hilState, autoRun, runAutoTests, abortAutoTests } = useHil();
  const now = useNow(250);
  const connected = hilState.connection.serial === 'connected';
  const { running, currentId, step, stepStartedAt, message, results } = autoRun;
  const stepTime = running && stepStartedAt ? ` · ${Math.max(0, (now - stepStartedAt) / 1000).toFixed(1)} s` : '';

  return (
    <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5 flex flex-col gap-4">
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-[11px] font-bold tracking-widest text-gray-400 mb-1">AUTOMATIC · GROUP 1 BUTTONS AND HOT WATER</p>
          <p className="text-sm text-gray-300">
            Runs on the real board through the Arduino. The dashboard sets the boiler hot and the level full,
            presses each button, supplies flow while EV1 is open and grades the board's EV1, PM and EVHW telemetry.
            Buttons 1–4 and ✱ (hot water) run for as long as they are programmed on the Aurelia, and each test reports the time it measured.
            Button 5 is pressed twice: the first press starts the water and the second one stops it.
            Times come from 500 ms frames, so they are accurate to about ±0.5 s.
          </p>
        </div>
        {running ? (
          <button onClick={abortAutoTests} className="flex-shrink-0 bg-red-400/10 hover:bg-red-400/20 text-red-400 border border-red-400/30 px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
            <Square className="w-4 h-4" /> Abort
          </button>
        ) : (
          <button
            onClick={() => runAutoTests(AUTO_TESTS.map((t) => t.id))}
            disabled={!connected}
            className="flex-shrink-0 bg-hilOrange hover:bg-orange-600 disabled:opacity-40 disabled:hover:bg-hilOrange text-white px-6 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
          >
            <Play className="w-4 h-4 fill-current" /> Run all
          </button>
        )}
      </div>

      {!connected && !running && (
        <p className="text-xs text-yellow-400">Connect the Arduino on Overview to run these tests.</p>
      )}
      {(running || message) && (
        <p className={`text-xs font-mono ${running ? 'text-blue-400' : 'text-gray-300'}`}>
          {running ? `${currentId ?? 'Preparing'} · ${step}${stepTime}` : message}
        </p>
      )}

      <div className="flex flex-col gap-2">
        {AUTO_TESTS.map((t) => {
          const r = results[t.id];
          return (
            <div key={t.id} className={`p-3 rounded-xl border transition-all ${
              currentId === t.id ? 'border-hilOrange/40 bg-hilOrange/5' : 'border-gray-800/60'
            }`}>
              <div className="flex items-center justify-between gap-3">
                <div className="min-w-0">
                  <span className="text-[10px] font-bold tracking-widest text-hilOrange">{t.id}</span>
                  <p className="text-sm text-white font-medium">{t.name}</p>
                  <p className="text-[11px] text-gray-500">{t.checks.join(' · ')}</p>
                </div>
                <div className="flex items-center gap-2 flex-shrink-0">
                  {r?.pourMs != null && (
                    <span className="text-xs font-mono text-gray-300" title="Time the valve stayed open, measured in this run">
                      {(r.pourMs / 1000).toFixed(1)} s
                    </span>
                  )}
                  <ResultBadge result={r?.result ?? 'not_started'} />
                  <button
                    onClick={() => runAutoTests([t.id])}
                    disabled={running || !connected}
                    className="bg-gray-800 hover:bg-gray-700 disabled:opacity-40 disabled:hover:bg-gray-800 text-gray-300 px-4 py-1.5 rounded-full font-bold transition-colors text-xs"
                  >
                    Run
                  </button>
                </div>
              </div>
              {r?.summary && <p className="text-xs text-gray-300 mt-2">{r.summary}</p>}
            </div>
          );
        })}
      </div>

      <ul className="flex flex-col gap-1">
        {[
          'No pour time is fixed here. A dose test waits for the board to end the dose, up to its 120 s delivery limit. A dose that only ends at that limit fails, and the run stops so you can clear the error.',
          'The hot-water time is set on the Aurelia: PROGRAM. DOSES, hot-water button, SECONDS (two minutes at most). If the board has not stopped the water after 125 s, the test fails and presses ✱ again to close it.',
          'Button 5 is pressed the second time only while the latest frame still shows EV1 open. On a closed valve the same press would start the water again.',
          'Abort during the button 5 or hot-water test presses the key once more to stop the water.',
          'Before relying on the button 5 result, confirm relay 8 lands on BTN20 pins 1 and 7 (wiring dispute X2). On pins 2 and 5 it would press button 4 instead.',
          'The Aurelia display is not read. Check it if a result looks wrong.',
        ].map((note) => (
          <li key={note} className="text-[11px] text-gray-500 flex items-start gap-2">
            <AlertTriangle className="w-3 h-3 mt-0.5 flex-shrink-0 text-gray-600" />
            {note}
          </li>
        ))}
      </ul>
    </div>
  );
};

// ─── TestRunner page ──────────────────────────────────────────────────────────
const TestRunner = () => {
  const { hilState, dispatch, sendCommand } = useHil();
  const [selectedTestId, setSelectedTestId] = useState(TEST_CASES[0].id);

  const { activeTest, boardOutputs, simulatedInputs } = hilState;
  const selectedTest = TEST_CASES.find((t) => t.id === selectedTestId);

  // ── Apply a step's sensor command ─────────────────────────────────────────
  const applyStep = (step) => {
    if (!step.signal || !step.value) return;

    if (step.signal === 'temperature') {
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { temperature: step.value } });
      sendCommand(buildSensorCommand(CMD.SET_TEMP, step.value));
    } else if (step.signal === 'lp') {
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { lp: step.value } });
      sendCommand(buildSensorCommand(CMD.SET_LP, step.value));
    } else if (step.signal === 'flow1') {
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow1Hz: flowStateToHz(step.value) } });
      sendCommand(buildSensorCommand(CMD.SET_FLOW1, step.value));
    } else if (step.signal === 'flow2') {
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { flow2Hz: flowStateToHz(step.value) } });
      sendCommand(buildSensorCommand(CMD.SET_FLOW2, step.value));
    } else if (step.signal === 'faultMode') {
      dispatch({ type: 'SET_SIMULATION', payload: { faultMode: step.value } });
    }
  };

  // ── Start the selected test ────────────────────────────────────────────────
  const handleStart = () => {
    if (!selectedTest) return;
    dispatch({
      type: 'SET_ACTIVE_TEST',
      payload: {
        id: selectedTest.id,
        name: selectedTest.name,
        stepIndex: 0,
        totalSteps: selectedTest.steps.length,
        startedAt: Date.now(),
        elapsedMs: 0,
        result: 'running',
        expectedOutputs: selectedTest.expectedOutputs,
        actualOutputs: null,
        steps: selectedTest.steps,
      },
    });
    // Apply first step automatically if it has a signal
    if (selectedTest.steps[0]?.signal) {
      applyStep(selectedTest.steps[0]);
    }
  };

  // ── Advance to next step ────────────────────────────────────────────────────
  const handleNextStep = () => {
    if (activeTest.result !== 'running') return;
    const nextIndex = activeTest.stepIndex + 1;
    if (nextIndex < activeTest.totalSteps) {
      dispatch({ type: 'SET_ACTIVE_TEST', payload: { stepIndex: nextIndex } });
      const nextStep = activeTest.steps[nextIndex];
      if (nextStep?.signal) applyStep(nextStep);
    }
  };

  // ── Record result ──────────────────────────────────────────────────────────
  const recordResult = (result) => {
    const logRow = {
      test_id: activeTest.id,
      timestamp: new Date().toISOString(),
      machine_state: hilState.simulation.machineState,
      expected_outputs: activeTest.expectedOutputs,
      actual_outputs: boardOutputs,
      simulated_inputs: simulatedInputs,
      fault_injected: hilState.simulation.faultMode,
      result,
      ai_diagnosis: null,
    };
    dispatch({ type: 'SET_ACTIVE_TEST', payload: { result, actualOutputs: boardOutputs } });
    dispatch({ type: 'ADD_LOG', payload: logRow });
  };

  // ── Expected vs Actual comparison ─────────────────────────────────────────
  const renderComparison = () => {
    const expected = activeTest.expectedOutputs ?? selectedTest?.expectedOutputs;
    if (!expected) return null;

    return (
      <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
        <h3 className="text-sm font-bold text-white mb-4">Expected vs Actual Board Outputs</h3>
        <div className="grid grid-cols-4 gap-3">
          {Object.entries(expected).map(([signal, exp]) => {
            const actual = boardOutputs[signal];
            if (actual === null) {
              return (
                <div key={signal} className="p-3 rounded-xl border border-gray-700/50 bg-gray-800/30">
                  <p className="text-[10px] font-bold tracking-widest text-gray-400 mb-2">{signal.toUpperCase()}</p>
                  <p className="text-xs text-gray-400">NOT WIRED - not checked</p>
                </div>
              );
            }
            const match = actual === exp;
            return (
              <div key={signal} className={`p-3 rounded-xl border ${match ? 'border-hilGreen/30 bg-hilGreen/5' : 'border-red-400/30 bg-red-400/5'}`}>
                <p className="text-[10px] font-bold tracking-widest text-gray-400 mb-2">{signal.toUpperCase()}</p>
                <div className="flex flex-col gap-1">
                  <span className="text-xs text-gray-400">Expected: <span className="text-white font-bold">{exp === 1 ? 'ON/OPEN' : 'OFF/CLOSED'}</span></span>
                  <span className="text-xs text-gray-400">Actual: <span className={`font-bold ${match ? 'text-hilGreen' : 'text-red-400'}`}>{actual === 1 ? 'ON/OPEN' : 'OFF/CLOSED'}</span></span>
                </div>
                {match
                  ? <CheckCircle className="w-4 h-4 text-hilGreen mt-2" />
                  : <XCircle className="w-4 h-4 text-red-400 mt-2" />}
              </div>
            );
          })}
        </div>
      </div>
    );
  };

  const isRunning = activeTest.result === 'running' && activeTest.id === selectedTestId;
  const elapsed = (() => {
    const s = Math.floor(activeTest.elapsedMs / 1000);
    const m = Math.floor(s / 60);
    return `${String(m).padStart(2, '0')}:${String(s % 60).padStart(2, '0')}`;
  })();

  return (
    <div className="w-full p-8 flex flex-col gap-6 flex-1 min-h-0 overflow-y-auto pb-8 custom-scrollbar">

      {/* Header */}
      <div>
        <div className="text-sm font-medium mb-4">
          <span className="text-gray-500">ECB-HIL-AI / </span>
          <span className="text-white">Test Runner</span>
        </div>
        <div className="flex items-center gap-4 mb-1">
          <h1 className="text-3xl font-bold text-white">Test Runner</h1>
          <ResultBadge result={isRunning ? 'running' : activeTest.result} />
        </div>
        <p className="text-gray-400 text-sm">Run the automatic button and hot-water tests, or step through the documented manual test cases and record the result.</p>
      </div>

      <AutoTestPanel />

      <p className="text-[11px] font-bold tracking-widest text-gray-400 -mb-2">MANUAL TEST CASES</p>
      <div className="grid grid-cols-3 gap-6">

        {/* ── Left: test case list ────────────────────────────────────────── */}
        <div className="col-span-1 flex flex-col gap-2">
          <p className="text-[11px] font-bold tracking-widest text-gray-400 mb-1">SELECT TEST</p>
          {TEST_CASES.map((tc) => (
            <button
              key={tc.id}
              onClick={() => setSelectedTestId(tc.id)}
              className={`text-left p-4 rounded-xl border transition-all ${
                selectedTestId === tc.id
                  ? 'border-hilOrange/50 bg-hilOrange/5 text-white'
                  : 'border-gray-800/80 bg-[#131316] text-gray-400 hover:border-gray-600 hover:text-white'
              }`}
            >
              <div className="flex items-center gap-2 mb-1">
                {tc.faultMode !== 'none' && <Zap className="w-3 h-3 text-orange-400 flex-shrink-0" />}
                <span className="text-[10px] font-bold tracking-widest text-hilOrange">{tc.id}</span>
              </div>
              <span className="text-sm font-medium">{tc.name}</span>
            </button>
          ))}
        </div>

        {/* ── Right: test details + controls ─────────────────────────────── */}
        <div className="col-span-2 flex flex-col gap-4">
          {selectedTest && (
            <>
              {/* Test info */}
              <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
                <div className="flex items-start justify-between mb-3">
                  <div>
                    <div className="flex items-center gap-2 mb-1">
                      <span className="text-hilOrange text-xs font-bold tracking-widest">{selectedTest.id}</span>
                      {selectedTest.faultMode !== 'none' && (
                        <span className="text-orange-400 text-[10px] font-bold bg-orange-400/10 px-2 py-0.5 rounded-full border border-orange-400/20">
                          FAULT INJECTION
                        </span>
                      )}
                    </div>
                    <h2 className="text-xl font-bold text-white">{selectedTest.name}</h2>
                    <p className="text-gray-400 text-sm mt-1">{selectedTest.description}</p>
                  </div>
                  {isRunning && (
                    <div className="text-right flex-shrink-0 ml-4">
                      <p className="text-hilGreen font-bold text-lg">{elapsed}</p>
                      <p className="text-gray-500 text-xs">elapsed</p>
                    </div>
                  )}
                </div>

                {/* Preconditions */}
                <div className="mt-3">
                  <p className="text-[10px] font-bold tracking-widest text-gray-500 mb-2">PRECONDITIONS</p>
                  <ul className="flex flex-col gap-1">
                    {selectedTest.preconditions.map((p, i) => (
                      <li key={i} className="text-xs text-gray-300 flex items-start gap-2">
                        <ChevronRight className="w-3 h-3 text-gray-500 mt-0.5 flex-shrink-0" />
                        {p}
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Safety notes */}
                {selectedTest.safetyNotes.length > 0 && (
                  <div className="mt-4 bg-red-500/5 border border-red-500/20 rounded-xl p-3">
                    <p className="text-[10px] font-bold tracking-widest text-red-400 mb-2">SAFETY NOTES</p>
                    {selectedTest.safetyNotes.map((n, i) => (
                      <p key={i} className="text-xs text-red-300 flex items-start gap-2">
                        <AlertTriangle className="w-3 h-3 mt-0.5 flex-shrink-0 text-red-400" />
                        {n}
                      </p>
                    ))}
                  </div>
                )}
              </div>

              {/* Steps */}
              <div className="bg-[#131316] border border-gray-800/80 rounded-2xl p-5">
                <p className="text-[11px] font-bold tracking-widest text-gray-400 mb-4">TEST STEPS</p>
                <div className="flex flex-col gap-2">
                  {selectedTest.steps.map((step, i) => {
                    const isCurrent = isRunning && activeTest.stepIndex === i;
                    const isDone = isRunning && activeTest.stepIndex > i;
                    return (
                      <div key={i} className={`flex items-start gap-3 p-3 rounded-xl border transition-all ${
                        isCurrent  ? 'border-hilOrange/40 bg-hilOrange/5' :
                        isDone     ? 'border-hilGreen/20 bg-hilGreen/5 opacity-60' :
                                    'border-gray-800/50 opacity-50'
                      }`}>
                        <div className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold flex-shrink-0 ${
                          isDone ? 'bg-hilGreen text-black' : isCurrent ? 'bg-hilOrange text-white' : 'bg-gray-800 text-gray-500'
                        }`}>
                          {isDone ? '✓' : i + 1}
                        </div>
                        <div className="flex-1">
                          <p className={`text-sm ${isCurrent ? 'text-white font-medium' : 'text-gray-400'}`}>{step.instruction}</p>
                          {step.signal && (
                            <p className="text-[10px] text-gray-600 mt-0.5">
                              Signal: <span className="text-gray-400">{step.signal}</span>
                              {step.value ? ` = ${step.value}` : ''}
                              {step.isFault && <span className="ml-2 text-orange-400 font-bold">[FAULT]</span>}
                            </p>
                          )}
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              {/* Expected vs actual */}
              {renderComparison()}

              {/* Controls */}
              <div className="flex gap-3 flex-wrap">
                {!isRunning ? (
                  <button
                    onClick={handleStart}
                    className="bg-hilOrange hover:bg-orange-600 text-white px-6 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
                  >
                    <Play className="w-4 h-4 fill-current" /> Start Test
                  </button>
                ) : (
                  <>
                    <button
                      onClick={handleNextStep}
                      disabled={activeTest.stepIndex >= activeTest.totalSteps - 1}
                      className="bg-blue-600 hover:bg-blue-700 disabled:opacity-40 text-white px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
                    >
                      <SkipForward className="w-4 h-4" /> Next Step
                    </button>
                    <button onClick={() => recordResult('pass')} className="bg-hilGreen/10 hover:bg-hilGreen/20 text-hilGreen border border-hilGreen/30 px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
                      <CheckCircle className="w-4 h-4" /> Pass
                    </button>
                    <button onClick={() => recordResult('fail')} className="bg-red-400/10 hover:bg-red-400/20 text-red-400 border border-red-400/30 px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
                      <XCircle className="w-4 h-4" /> Fail
                    </button>
                    <button onClick={() => recordResult('needs_review')} className="bg-yellow-400/10 hover:bg-yellow-400/20 text-yellow-400 border border-yellow-400/30 px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
                      <AlertTriangle className="w-4 h-4" /> Needs Review
                    </button>
                    <button onClick={() => dispatch({ type: 'CLEAR_ACTIVE_TEST' })} className="bg-gray-800 hover:bg-gray-700 text-gray-300 px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm">
                      <Square className="w-4 h-4" /> Stop
                    </button>
                  </>
                )}
                <button
                  onClick={() => { dispatch({ type: 'CLEAR_ACTIVE_TEST' }); dispatch({ type: 'SET_SIMULATION', payload: { faultMode: 'none' } }); }}
                  className="bg-gray-800 hover:bg-gray-700 text-gray-300 px-5 py-2.5 rounded-full font-bold transition-colors flex items-center gap-2 text-sm"
                >
                  <RotateCcw className="w-4 h-4" /> Reset
                </button>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};

export default TestRunner;
