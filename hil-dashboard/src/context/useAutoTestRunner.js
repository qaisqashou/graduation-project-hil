import { useCallback, useEffect, useRef, useState } from 'react';
import { CMD, buildSensorCommand } from '../domain/serialProtocol';
import { GROUP_BUTTONS, STOP_BUTTON_INDEX, TELEMETRY_STALE_MS } from '../domain/brewControl';
import { AUTO_TESTS, AUTO_LIMITS, STOP_TEST_DEFAULT_BUTTON, keyName } from '../domain/autoTests';

const GROUP = 'g1';
const POLL_MS = 100;

/** Ends a run early: operator abort or a lost link to the board. */
class RunStopped extends Error {}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const sec = (ms) => `${(ms / 1000).toFixed(1)} s`;
const clock = (at) => new Date(at).toLocaleTimeString();

const CUTOFF_STOP = 'Stopped: the board ended a delivery at its 120 s limit and may show DELIVERY ERROR. '
  + 'Check the display and clear the error on the Aurelia before running the remaining tests.';
const STUCK_STOP = 'Stopped: Group 1 EV1 is still open past the board\'s 120 s limit. '
  + 'The dashboard keeps supplying flow until EV1 closes. Check the Aurelia.';

function linkProblem(state, now) {
  const { serial, lastTelemetryAt } = state.connection;
  if (serial !== 'connected') return 'Serial connection lost';
  if (lastTelemetryAt === null || now - lastTelemetryAt > TELEMETRY_STALE_MS) return 'Board telemetry stopped';
  return null;
}

/**
 * Runs the automatic Group 1 key tests (domain/autoTests.js) on the real board.
 * Keys are pressed through the Mega and graded from EV1/PM telemetry (500 ms frames).
 * Flow pulses come from the delivery controller in HilContext: each test opens a
 * 'test' session, which that controller feeds like any delivery but leaves unlogged.
 * Pour times are measured, never assumed: the doses are programmed on the Aurelia.
 */
export function useAutoTestRunner({ stateRef, doseRef, dispatch, sendCommand, sendButtonPress, setDose }) {
  const [autoRun, setAutoRun] = useState({
    running: false, currentId: null, step: '', stepStartedAt: null, message: '', results: {},
  });
  const runningRef = useRef(false);
  const abortRef = useRef(false);
  // Pour time of each Group 1 key from its last passing dose test: { [index]: { ms, at } }.
  const poursRef = useRef({});

  // Stop polling if the app unmounts mid-run.
  useEffect(() => () => { abortRef.current = true; }, []);

  const runAutoTests = useCallback(async (ids) => {
    if (runningRef.current) return;
    const problem = linkProblem(stateRef.current, Date.now());
    if (problem) {
      const message = problem === 'Serial connection lost'
        ? 'Connect the Arduino on Overview first.'
        : 'Waiting for live board telemetry.';
      setAutoRun((prev) => ({ ...prev, message }));
      return;
    }

    const step = (testId, text) =>
      setAutoRun((prev) => ({ ...prev, currentId: testId, step: text, stepStartedAt: Date.now() }));
    const setResult = (testId, result, summary, pourMs = null) =>
      setAutoRun((prev) => ({ ...prev, results: { ...prev.results, [testId]: { result, summary, pourMs } } }));

    // Poll the latest state until pred(state, now) holds. Returns false on timeout.
    const waitFor = async (pred, timeoutMs) => {
      const start = Date.now();
      for (;;) {
        if (abortRef.current) throw new RunStopped('Aborted by the operator');
        const s = stateRef.current;
        const now = Date.now();
        const lost = linkProblem(s, now);
        if (lost) throw new RunStopped(lost);
        if (pred(s, now)) return true;
        if (now - start >= timeoutMs) return false;
        await sleep(POLL_MS);
      }
    };
    const pause = (ms) => waitFor(() => false, ms);
    const lastFrameAt = () => stateRef.current.connection.lastTelemetryAt;

    // A frame newer than `since` showing the delivery open (EV1 + PM) or closed (EV1 off).
    // PM alone cannot show the end: on the bench it stays ON (open issue).
    const deliveryAfter = (since, open) => (s) =>
      s.connection.lastTelemetryAt > since
      && (open ? s.boardOutputs.ev1 === 1 && s.boardOutputs.pm === 1 : s.boardOutputs.ev1 === 0);

    const isIdle = (s) => s.boardOutputs.ev1 === 0 && s.boardOutputs.evl !== 1 && !doseRef.current[GROUP];

    // EV1 closed, no refill and no delivery session, and it stays that way for settleMs.
    const settle = async () => {
      const deadline = Date.now() + AUTO_LIMITS.boardLimitMs;
      for (;;) {
        if (!(await waitFor(isIdle, Math.max(0, deadline - Date.now())))) return false;
        await pause(AUTO_LIMITS.settleMs);
        if (isIdle(stateRef.current)) return true;
      }
    };

    // Open a 'test' session first, so the controller feeds flow instead of seeing an
    // external delivery, then press the key.
    const pressToStart = (index, label) => {
      const pressedAt = Date.now();
      setDose(GROUP, {
        button: index, label, mode: 'test', phase: 'waiting_valve',
        pressedAt, flowStartedAt: null, stopRequestedAt: null, pulsesSuppressed: false,
      });
      sendButtonPress(GROUP, index);
      return pressedAt;
    };

    // Button 5 only while a fresh frame shows EV1 open: at idle it would most likely start a
    // continuous delivery. Returns the press time, or null when it was not pressed.
    const pressB5IfDelivering = async () => {
      const fresh = await waitFor((s, now) => now - s.connection.lastTelemetryAt <= AUTO_LIMITS.freshFrameMs, 1000);
      if (!fresh || stateRef.current.boardOutputs.ev1 !== 1) return null;
      const pressedAt = Date.now();
      sendButtonPress(GROUP, STOP_BUTTON_INDEX);
      return pressedAt;
    };

    // The button 5 test needs a delivery that would run well past the B5 deadline by itself.
    // Buttons 1-3 come first: under wiring dispute X2 the "B5" relay closes button 4's own contacts.
    // Returns null when pour times were measured but every one is too short.
    const pickStopStart = () => {
      const pours = poursRef.current;
      const longEnough = (b) => pours[b] !== undefined && pours[b].ms >= AUTO_LIMITS.minStopPourMs;
      const [best] = [0, 1, 2].filter(longEnough).sort((a, b) => pours[b].ms - pours[a].ms);
      if (best !== undefined) return { button: best, pour: pours[best] };
      if (longEnough(3)) return { button: 3, pour: pours[3] };
      if (Object.keys(pours).length === 0) return { button: STOP_TEST_DEFAULT_BUTTON, pour: null };
      return null;
    };

    const runDose = async (test) => {
      const key = keyName(test.button);
      delete poursRef.current[test.button]; // measure again: the dose may have been reprogrammed
      step(test.id, `Pressing G1 ${key}`);
      const pressedAt = pressToStart(test.button, GROUP_BUTTONS[test.button].label);
      step(test.id, 'Waiting for EV1 + PM');
      if (!(await waitFor(deliveryAfter(pressedAt, true), AUTO_LIMITS.startMs))) {
        return { result: 'fail', summary: `EV1 + PM not seen within ${sec(AUTO_LIMITS.startMs)} of the ${key} press.` };
      }
      const onAt = lastFrameAt();
      const started = `EV1 + PM on ${sec(onAt - pressedAt)} after the press.`;
      step(test.id, `Pouring ${key}: waiting for the board to end the dose`);
      if (await waitFor(deliveryAfter(onAt, false), AUTO_LIMITS.deliveryLimitMs)) {
        const pourMs = lastFrameAt() - onAt;
        if (pourMs >= AUTO_LIMITS.cutoffMs) {
          return {
            result: 'fail', pourMs, stopSuite: CUTOFF_STOP,
            summary: `${started} EV1 closed after ${sec(pourMs)}: the board's 120 s delivery limit, not the programmed dose. Check the display for DELIVERY ERROR and that the flow pulses reach the board.`,
          };
        }
        poursRef.current[test.button] = { ms: pourMs, at: Date.now() };
        return { result: 'pass', pourMs, summary: `${started} The board ended the dose by itself after ${sec(pourMs)}.` };
      }

      // Not ended, not even by the 120 s limit: close it with B5 (EV1 is open, so it cannot start a delivery).
      const late = `${started} EV1 still open ${sec(AUTO_LIMITS.deliveryLimitMs)} later, past the board's 120 s limit.`;
      step(test.id, 'No end: pressing B5 to close');
      const b5At = await pressB5IfDelivering();
      if (b5At === null) return { result: 'fail', summary: `${late} It closed just after that.` };
      if (await waitFor(deliveryAfter(b5At, false), AUTO_LIMITS.stopMs)) {
        return { result: 'fail', summary: `${late} B5 closed it.` };
      }
      return { result: 'fail', summary: `${late} B5 did not close it either.`, stopSuite: STUCK_STOP };
    };

    const runStop = async (test) => {
      const start = pickStopStart();
      if (!start) {
        const longest = Math.max(...Object.values(poursRef.current).map((p) => p.ms));
        return {
          result: 'needs_review',
          summary: `Not run: the longest pour measured is ${sec(longest)}. B5 is pressed ${sec(AUTO_LIMITS.stopAfterMs)} into the delivery and must close EV1 within ${sec(AUTO_LIMITS.stopMs)}, so the delivery has to pour at least ${sec(AUTO_LIMITS.minStopPourMs)} by itself to show what B5 did. Program a longer dose on one of buttons 1–4 and use Run all.`,
        };
      }
      const key = keyName(start.button);
      step(test.id, `Pressing G1 ${key} to start a delivery`);
      const pressedAt = pressToStart(start.button, `${GROUP_BUTTONS[start.button].label} + Stop`);
      step(test.id, 'Waiting for EV1 + PM');
      if (!(await waitFor(deliveryAfter(pressedAt, true), AUTO_LIMITS.startMs))) {
        return { result: 'fail', summary: `${key} did not start a delivery (no EV1 + PM within ${sec(AUTO_LIMITS.startMs)}), so B5 was not tested.` };
      }
      const onAt = lastFrameAt();
      step(test.id, `Delivering with ${key}`);
      await pause(AUTO_LIMITS.stopAfterMs);
      step(test.id, 'Pressing B5 to close');
      const b5At = await pressB5IfDelivering();
      if (b5At === null) {
        const remeasure = start.pour ? ' Its dose may have been reprogrammed: use Run all to measure it again.' : '';
        return {
          result: 'needs_review',
          summary: `EV1 closed ${sec(lastFrameAt() - onAt)} into the ${key} delivery, before B5 was due, so B5 was not pressed (at idle it could start a delivery).${remeasure}`,
        };
      }
      const into = `B5 pressed ${sec(b5At - onAt)} into the ${key} delivery`;
      if (await waitFor(deliveryAfter(b5At, false), AUTO_LIMITS.stopMs)) {
        const closed = `${into}. EV1 closed ${sec(lastFrameAt() - b5At)} later.`;
        if (!start.pour) {
          return {
            result: 'needs_review',
            summary: `${closed} ${key}'s own pour time is not known yet, so this does not rule out the dose ending by itself. Use Run all, which measures it first.`,
          };
        }
        return { result: 'pass', summary: `${closed} By itself ${key} poured ${sec(start.pour.ms)} (its dose test at ${clock(start.pour.at)}).` };
      }

      // Flow is still supplied, so if B5 was ignored the dose ends by itself.
      step(test.id, 'B5 did not close EV1: waiting for the dose to end');
      if (await waitFor(deliveryAfter(b5At, false), AUTO_LIMITS.deliveryLimitMs - (b5At - onAt))) {
        const ranMs = lastFrameAt() - onAt;
        return {
          result: 'fail',
          stopSuite: ranMs >= AUTO_LIMITS.cutoffMs ? CUTOFF_STOP : undefined,
          summary: `${into}, but EV1 stayed open until ${sec(ranMs)} into the delivery, when the board ended it itself. B5 looks ignored during a dose, or relay 8 pressed another key (wiring dispute X2).`,
        };
      }
      return { result: 'fail', summary: `${into}, but EV1 was still open past the board's 120 s limit.`, stopSuite: STUCK_STOP };
    };

    const record = (test, outcome) => {
      const s = stateRef.current;
      dispatch({
        type: 'ADD_LOG',
        payload: {
          test_id: test.id,
          timestamp: new Date().toISOString(),
          machine_state: s.simulation.machineState,
          expected_outputs: test.expectedOutputs,
          actual_outputs: s.boardOutputs,
          simulated_inputs: s.simulatedInputs,
          fault_injected: s.simulation.faultMode,
          result: outcome.result,
          note: `Automatic: ${outcome.summary}`,
          ai_diagnosis: null,
        },
      });
      setResult(test.id, outcome.result, outcome.summary, outcome.pourMs);
    };

    const tests = AUTO_TESTS.filter((t) => ids.includes(t.id));
    runningRef.current = true;
    abortRef.current = false;
    setAutoRun((prev) => ({
      ...prev,
      running: true, currentId: null, step: 'Setting inputs', stepStartedAt: Date.now(), message: '',
      results: { ...prev.results, ...Object.fromEntries(tests.map((t) => [t.id, { result: 'not_started', summary: 'Queued', pourMs: null }])) },
    }));

    let current = null;
    let message = 'Finished.';
    try {
      // Normal-behaviour inputs: boiler hot, level full, no flow, no injected fault.
      dispatch({ type: 'SET_SIMULATION', payload: { faultMode: 'none' } });
      dispatch({ type: 'SET_SIMULATED_INPUTS', payload: { temperature: 'hot', lp: 'full', flow1Hz: 0 } });
      sendCommand(buildSensorCommand(CMD.SET_TEMP, 'hot'));
      sendCommand(buildSensorCommand(CMD.SET_LP, 'full'));
      sendCommand(buildSensorCommand(CMD.SET_FLOW1, 'no_flow'));

      for (const test of tests) {
        current = test;
        setResult(test.id, 'running', '');
        step(test.id, 'Waiting for Group 1 to be idle (EV1 and EVL off)');
        if (!(await settle())) {
          record(test, { result: 'needs_review', summary: `Group 1 did not become idle within ${sec(AUTO_LIMITS.boardLimitMs)} (EV1 or EVL stayed on). Test not run.` });
          message = 'Stopped: Group 1 did not become idle.';
          break;
        }
        const outcome = test.kind === 'stop' ? await runStop(test) : await runDose(test);
        record(test, outcome);
        current = null;
        if (outcome.stopSuite) {
          message = outcome.stopSuite;
          break;
        }
      }
    } catch (err) {
      const reason = err instanceof RunStopped ? err.message : `Runner error: ${err.message}`;
      if (!(err instanceof RunStopped)) console.error('[useAutoTestRunner]', err);
      if (current) record(current, { result: 'needs_review', summary: `${reason}. Test not completed.` });
      message = abortRef.current
        ? 'Aborted. The dashboard keeps supplying flow until the board closes EV1.'
        : `Stopped: ${reason}.`;
    } finally {
      runningRef.current = false;
      setAutoRun((prev) => ({
        ...prev,
        running: false, currentId: null, step: '', stepStartedAt: null, message,
        results: Object.fromEntries(Object.entries(prev.results).map(([id, r]) =>
          [id, r.summary === 'Queued' ? { ...r, summary: 'Not run' } : r])),
      }));
    }
  }, [stateRef, doseRef, dispatch, sendCommand, sendButtonPress, setDose]);

  const abortAutoTests = useCallback(() => {
    if (!runningRef.current) return;
    abortRef.current = true;
    setAutoRun((prev) => ({ ...prev, step: 'Aborting' }));
  }, []);

  return { autoRun, runAutoTests, abortAutoTests };
}
