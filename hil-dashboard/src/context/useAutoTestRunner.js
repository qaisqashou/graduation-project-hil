import { useCallback, useEffect, useRef, useState } from 'react';
import { CMD, buildSensorCommand } from '../domain/serialProtocol';
import { GROUP_BUTTONS, HOT_WATER_GROUP, STOP_BUTTON_INDEX, TELEMETRY_STALE_MS } from '../domain/brewControl';
import { AUTO_TESTS, AUTO_LIMITS, keyName } from '../domain/autoTests';

const GROUP = 'g1';
// The two keys that stop their own water when pressed again, and the valve each one opens.
const BUTTON_5 = { group: GROUP, index: STOP_BUTTON_INDEX, valve: 'ev1' };
const HOT_WATER = { group: HOT_WATER_GROUP, index: 0, valve: 'evhw' };
const POLL_MS = 100;

/** Ends a run early: operator abort or a lost link to the board. */
class RunStopped extends Error {}

const sleep = (ms) => new Promise((resolve) => setTimeout(resolve, ms));
const sec = (ms) => `${(ms / 1000).toFixed(1)} s`;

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
 * Runs the automatic key tests (domain/autoTests.js) on the real board.
 * Keys are pressed through the Mega and graded from EV1, PM and EVHW telemetry (500 ms frames).
 * Flow pulses come from the delivery controller in HilContext: each Group 1 test opens a
 * 'test' session, which that controller feeds like any delivery but leaves unlogged.
 * Times are measured, never assumed: the doses and the hot-water time are programmed on the Aurelia.
 */
export function useAutoTestRunner({ stateRef, doseRef, dispatch, sendCommand, sendButtonPress, pressHotWaterButton, setDose }) {
  const [autoRun, setAutoRun] = useState({
    running: false, currentId: null, step: '', stepStartedAt: null, message: '', results: {},
  });
  const runningRef = useRef(false);
  const abortRef = useRef(false);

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

    const step = (testId, text, startedAt = Date.now()) =>
      setAutoRun((prev) => ({ ...prev, currentId: testId, step: text, stepStartedAt: startedAt }));
    const setResult = (testId, result, summary, pourMs = null) =>
      setAutoRun((prev) => ({ ...prev, results: { ...prev.results, [testId]: { result, summary, pourMs } } }));

    // Set while closeIfOpen() finishes a test, so that polling goes on after Abort.
    let closing = false;

    // Poll the latest state until pred(state, now) holds. Returns false on timeout.
    const waitFor = async (pred, timeoutMs) => {
      const start = Date.now();
      for (;;) {
        if (abortRef.current && !closing) throw new RunStopped('Aborted by the operator');
        const s = stateRef.current;
        const now = Date.now();
        const lost = linkProblem(s, now);
        if (lost) throw new RunStopped(lost);
        if (pred(s, now)) return true;
        if (now - start >= timeoutMs) return false;
        await sleep(Math.min(POLL_MS, timeoutMs - (now - start)));
      }
    };
    const pause = (ms) => waitFor(() => false, ms);
    const lastFrameAt = () => stateRef.current.connection.lastTelemetryAt;

    // A frame newer than `since` showing the delivery open (all these outputs on) or closed (its
    // valve, listed first, off). PM alone cannot show the end: on the bench it stays ON (open issue).
    const deliveryAfter = (since, open, outputs = ['ev1', 'pm']) => (s) =>
      s.connection.lastTelemetryAt > since
      && (open ? outputs.every((o) => s.boardOutputs[o] === 1) : s.boardOutputs[outputs[0]] === 0);

    const isIdle = (s) => s.boardOutputs.ev1 === 0 && s.boardOutputs.evl !== 1 && s.boardOutputs.evhw !== 1
      && !doseRef.current[GROUP];

    // Every monitored valve closed and no delivery session, and it stays that way for settleMs.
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
        pressedAt, flowStartedAt: null, stopPress: null, pulsesSuppressed: false,
      });
      sendButtonPress(GROUP, index);
      return pressedAt;
    };

    // Press button 5 or ✱. Returns the press time.
    const pressKey = (key) => {
      const pressedAt = Date.now();
      if (key === HOT_WATER) pressHotWaterButton({ forTest: true });
      else sendButtonPress(key.group, key.index);
      return pressedAt;
    };

    // Press button 5 or ✱ to stop the water, only while a fresh frame shows its valve open: on a closed
    // valve the same press would start the water. Returns the press time, or null if it was closed.
    // Without a fresh frame waitFor throws, because the link counts as lost before this wait is over.
    const pressIfOpen = async (key) => {
      await waitFor((s, now) => now - s.connection.lastTelemetryAt <= AUTO_LIMITS.freshFrameMs, 2 * TELEMETRY_STALE_MS);
      return stateRef.current.boardOutputs[key.valve] === 1 ? pressKey(key) : null;
    };

    // Button 5 pours until the next press and hot water can run for two minutes, so a test that stops
    // early must not leave them running. Give the board time to answer the last press, then press once
    // more if the valve is open. Returns true if it was pressed.
    const closeIfOpen = async (key, lastPressAt) => {
      closing = true;
      try {
        await pause(lastPressAt + AUTO_LIMITS.stopMs - Date.now());
        return (await pressIfOpen(key)) !== null;
      } catch {
        return false; // the link is gone, so no key can be pressed
      } finally {
        closing = false;
      }
    };

    const runDose = async (test) => {
      const key = keyName(test.button);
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
        return { result: 'pass', pourMs, summary: `${started} The board ended the dose by itself after ${sec(pourMs)}.` };
      }

      // Not ended, not even by the 120 s limit: close it with B5 (EV1 is open, so it cannot start a delivery).
      const late = `${started} EV1 still open ${sec(AUTO_LIMITS.deliveryLimitMs)} later, past the board's 120 s limit.`;
      step(test.id, 'No end: pressing B5 to close');
      const b5At = await pressIfOpen(BUTTON_5);
      if (b5At === null) return { result: 'fail', summary: `${late} It closed just after that.` };
      if (await waitFor(deliveryAfter(b5At, false), AUTO_LIMITS.stopMs)) {
        return { result: 'fail', summary: `${late} B5 closed it.` };
      }
      return { result: 'fail', summary: `${late} B5 did not close it either.`, stopSuite: STUCK_STOP };
    };

    // Button 5: the first press starts the water, the second one stops it.
    // Times in the summary count from the first press.
    const runButton5 = async (test) => {
      const holdMs = test.holdMs();
      const closedAfter = (since) => deliveryAfter(since, false);
      step(test.id, 'Pressing Button 5');
      const pressedAt = pressToStart(STOP_BUTTON_INDEX, 'Button 5');
      let lastPressAt = pressedAt;
      const at = (time) => sec(time - pressedAt);

      try {
        step(test.id, 'Waiting for EV1 + PM');
        if (!(await waitFor(deliveryAfter(pressedAt, true), AUTO_LIMITS.startMs))) {
          await closeIfOpen(BUTTON_5, lastPressAt); // EV1 may be open without PM
          return {
            result: 'fail',
            summary: `EV1 + PM not seen within ${sec(AUTO_LIMITS.startMs)} of the first press. Check the Aurelia display for an error, that relay 8 clicks, and its wires to BTN20 pins 1 and 7.`,
          };
        }
        const onAt = lastFrameAt();
        const started = `EV1 + PM on ${at(onAt)} after the first press.`;

        step(test.id, `EV1 open: pressing Button 5 again at ${sec(holdMs)}`, pressedAt);
        await waitFor(closedAfter(onAt), pressedAt + holdMs - Date.now());
        const againAt = await pressIfOpen(BUTTON_5);
        if (againAt === null) {
          return {
            result: 'fail', pourMs: lastFrameAt() - onAt,
            summary: `${started} EV1 closed by itself at ${at(lastFrameAt())}, before the second press was due at ${sec(holdMs)}, so the key was not pressed again (it would start the water again). Button 5 should pour until it is pressed again. Relay 8 may be pressing a dose button instead: check COM8 to BTN20 pin 1 and NO8 to pin 7 (wiring dispute X2).`,
          };
        }
        lastPressAt = againAt;

        step(test.id, 'Pressed again: waiting for EV1 to close');
        if (await waitFor(closedAfter(againAt), AUTO_LIMITS.stopMs)) {
          return {
            result: 'pass', pourMs: lastFrameAt() - onAt,
            summary: `${started} Pressed again at ${at(againAt)}: EV1 closed ${sec(lastFrameAt() - againAt)} later.`,
          };
        }

        // Flow is still supplied, so the board can end the delivery itself.
        const ignored = `${started} Pressed again at ${at(againAt)}, but EV1`;
        step(test.id, 'The second press did not close EV1: waiting for the board to end it');
        if (await waitFor(closedAfter(againAt), AUTO_LIMITS.deliveryLimitMs - (againAt - onAt))) {
          const pourMs = lastFrameAt() - onAt;
          return {
            result: 'fail', pourMs, stopSuite: pourMs >= AUTO_LIMITS.cutoffMs ? CUTOFF_STOP : undefined,
            summary: `${ignored} stayed open until ${at(lastFrameAt())}, when the board ended it itself. The second press was ignored.`,
          };
        }
        await closeIfOpen(BUTTON_5, lastPressAt);
        return {
          result: 'fail', stopSuite: STUCK_STOP,
          summary: `${ignored} was still open ${sec(AUTO_LIMITS.deliveryLimitMs)} after it opened. The key was pressed once more. The second press was ignored.`,
        };
      } catch (err) {
        if (await closeIfOpen(BUTTON_5, lastPressAt)) err.note = 'Button 5 was pressed again to close EV1.';
        throw err;
      }
    };

    // ✱: one press starts the hot water, and the board stops it after the time programmed on the Aurelia.
    const runHotWater = async (test) => {
      const evhwAfter = (since, open) => deliveryAfter(since, open, [HOT_WATER.valve]);
      step(test.id, 'Pressing ✱');
      const pressedAt = pressKey(HOT_WATER);
      let lastPressAt = pressedAt;

      try {
        step(test.id, 'Waiting for EVHW');
        if (!(await waitFor(evhwAfter(pressedAt, true), AUTO_LIMITS.startMs))) {
          return {
            result: 'fail',
            summary: `EVHW not seen within ${sec(AUTO_LIMITS.startMs)} of the ✱ press. Check that relay 14 clicks, its wires (COM14 to BTN20 pin 13, NO14 to pin 17) and detector channel 1 (Outputs pin 7 to L1).`,
          };
        }
        const onAt = lastFrameAt();
        const started = `EVHW on ${sec(onAt - pressedAt)} after the press.`;
        step(test.id, 'Hot water running: waiting for the board to stop it');
        if (await waitFor(evhwAfter(onAt, false), AUTO_LIMITS.deliveryLimitMs)) {
          const pourMs = lastFrameAt() - onAt;
          return { result: 'pass', pourMs, summary: `${started} The board stopped the hot water by itself after ${sec(pourMs)}.` };
        }

        // Longer than the longest time the Aurelia can be set to: close it with ✱.
        const late = `${started} EVHW still open ${sec(AUTO_LIMITS.deliveryLimitMs)} later: the board did not stop the hot water. Check the hot-water time set on the Aurelia (0 s may mean no limit).`;
        step(test.id, 'No end: pressing ✱ to close');
        const againAt = await pressIfOpen(HOT_WATER);
        if (againAt === null) return { result: 'fail', summary: `${late} It closed just after that.` };
        lastPressAt = againAt;
        if (await waitFor(evhwAfter(againAt, false), AUTO_LIMITS.stopMs)) {
          return { result: 'fail', summary: `${late} A second ✱ press closed it.` };
        }
        return {
          result: 'fail', stopSuite: 'Stopped: EVHW is still open. Check the Aurelia.',
          summary: `${late} A second ✱ press did not close it either.`,
        };
      } catch (err) {
        if (await closeIfOpen(HOT_WATER, lastPressAt)) err.note = '✱ was pressed again to close EVHW.';
        throw err;
      }
    };

    const runTest = { dose: runDose, button_5: runButton5, hot_water: runHotWater };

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
        step(test.id, 'Waiting for the valves to close (EV1, EVL and EVHW off)');
        if (!(await settle())) {
          record(test, { result: 'needs_review', summary: `The valves did not all close within ${sec(AUTO_LIMITS.boardLimitMs)} (EV1, EVL or EVHW stayed on). Test not run.` });
          message = 'Stopped: a valve stayed open.';
          break;
        }
        const outcome = await runTest[test.kind](test);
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
      const note = err.note ? ` ${err.note}` : '';
      if (current) record(current, { result: 'needs_review', summary: `${reason}. Test not completed.${note}` });
      if (!abortRef.current) message = `Stopped: ${reason}.`;
      else if (note) message = `Aborted.${note}`;
      else if (stateRef.current.boardOutputs.ev1 === 1) message = 'Aborted. The dashboard keeps supplying flow until the board closes EV1.';
      else message = 'Aborted.';
    } finally {
      runningRef.current = false;
      setAutoRun((prev) => ({
        ...prev,
        running: false, currentId: null, step: '', stepStartedAt: null, message,
        results: Object.fromEntries(Object.entries(prev.results).map(([id, r]) =>
          [id, r.summary === 'Queued' ? { ...r, summary: 'Not run' } : r])),
      }));
    }
  }, [stateRef, doseRef, dispatch, sendCommand, sendButtonPress, pressHotWaterButton, setDose]);

  const abortAutoTests = useCallback(() => {
    if (!runningRef.current) return;
    abortRef.current = true;
    setAutoRun((prev) => ({ ...prev, step: 'Aborting' }));
  }, []);

  return { autoRun, runAutoTests, abortAutoTests };
}
