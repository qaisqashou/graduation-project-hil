import { useState, useRef, useCallback } from 'react';
import { parseTelemetry } from '../domain/serialProtocol';

/**
 * useSerial - Web Serial API hook for HIL dashboard.
 *
 * @param {function} onMessage           - called with { type: 'TELEMETRY'|'RAW', data }
 * @param {function} onConnectionChange  - called with the new state string: 'CONNECTING'|'CONNECTED'|'DISCONNECTED'|'ERROR'
 */
export const useSerial = (onMessage, onConnectionChange, observer) => {
  const [connectionState, setConnectionState] = useState('DISCONNECTED');
  const portRef         = useRef(null);
  const readerRef       = useRef(null);
  const keepReadingRef  = useRef(false);
  const reconnectTimer  = useRef(null);
  const writeId = useRef(0);

  const updateState = useCallback((state) => {
    observer?.observe('link', { state });
    setConnectionState(state);
    onConnectionChange?.(state);
  }, [onConnectionChange, observer]);

  // ── Connect ──────────────────────────────────────────────────────────────────
  const connect = useCallback(async () => {
    if (!('serial' in navigator)) {
      alert('Web Serial API is not supported in this browser. Please use Chrome or Edge.');
      return;
    }
    try {
      updateState('CONNECTING');
      const port = await navigator.serial.requestPort();
      await port.open({ baudRate: 115200 });
      portRef.current = port;
      keepReadingRef.current = true;
      updateState('CONNECTED');
      readLoop(port);
    } catch (err) {
      console.error('[useSerial] Connection error:', err);
      updateState('ERROR');
    }
  }, [updateState]);

  // ── Disconnect ────────────────────────────────────────────────────────────────
  const disconnect = useCallback(async () => {
    keepReadingRef.current = false;
    clearTimeout(reconnectTimer.current);

    try { await readerRef.current?.cancel(); } catch {}

    if (portRef.current) {
      try { await portRef.current.close(); } catch {}
      portRef.current = null;
    }
    updateState('DISCONNECTED');
  }, [updateState]);

  // ── Send command string ───────────────────────────────────────────────────────
  // Writes are queued: the port has a single writer lock, so two commands sent
  // back-to-back (e.g. flow off + Stop press) would otherwise drop the second one.
  const writeQueueRef = useRef(Promise.resolve());

  const sendCommand = useCallback((commandStr, source = 'dashboard') => {
    const port = portRef.current;
    const connection = observer?.connection;
    const evidence = { id: ++writeId.current, line: commandStr, source };
    observer?.observe('tx.request', evidence, connection);
    const write = async () => {
      if (port !== portRef.current || !port?.writable) {
        observer?.observe('tx.failed', { ...evidence, reason: 'port unavailable or replaced' }, connection);
        console.warn('[useSerial] Cannot send: not connected.', commandStr.trim());
        return;
      }
      let writer;
      try {
        writer = port.writable.getWriter();
        await writer.write(new TextEncoder().encode(commandStr));
        observer?.observe('tx.written', evidence, connection);
      } catch (err) {
        observer?.observe('tx.failed', { ...evidence, reason: err.name }, connection);
        console.error('[useSerial] Write error:', err, commandStr.trim());
      } finally {
        writer?.releaseLock();
      }
    };
    writeQueueRef.current = writeQueueRef.current.then(write, write);
    return writeQueueRef.current;
  }, [observer]);

  // ── Internal read loop ────────────────────────────────────────────────────────
  const readLoop = useCallback(async (port) => {
    while (port.readable && keepReadingRef.current) {
      const textDecoder = new TextDecoderStream();
      const pipePromise = port.readable.pipeTo(textDecoder.writable).catch(() => {});
      const reader = textDecoder.readable.getReader();
      readerRef.current = reader;

      let buffer = '';
      try {
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;

          buffer += value;
          const lines = buffer.split('\n');
          buffer = lines.pop(); // keep incomplete last chunk

          for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed) continue;

            const telemetry = parseTelemetry(trimmed);
            observer?.observe(telemetry ? 'rx.telemetry' : 'rx.invalid', { line });
            if (telemetry) {
              onMessage?.({ type: 'TELEMETRY', data: telemetry });
            } else {
              // Non-JSON serial output (debug prints, etc.)
              onMessage?.({ type: 'RAW', data: trimmed });
            }
          }
        }
      } catch (err) {
        if (keepReadingRef.current) {
          console.error('[useSerial] Read error:', err);
          updateState('ERROR');
          // Attempt reconnect in 3 s if port still available
          reconnectTimer.current = setTimeout(() => {
            if (keepReadingRef.current && port.readable) {
              readLoop(port);
            }
          }, 3000);
          return;
        }
      } finally {
        try { reader.releaseLock(); } catch {}
        await pipePromise;
      }
    }
  }, [onMessage, updateState, observer]);

  return { connectionState, connect, disconnect, sendCommand };
};
