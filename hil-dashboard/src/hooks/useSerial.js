import { useState, useRef } from 'react';

export const useSerial = (onMessage) => {
  const [connectionState, setConnectionState] = useState('DISCONNECTED');
  const portRef = useRef(null);
  const readerRef = useRef(null);
  const keepReadingRef = useRef(true);

  const connect = async () => {
    if (!('serial' in navigator)) {
      alert('Web Serial API is not supported in this browser. Please use Chrome or Edge.');
      return;
    }
    
    try {
      const port = await navigator.serial.requestPort();
      await port.open({ baudRate: 115200 }); // Standard baud rate for ESP32/Arduino
      portRef.current = port;
      setConnectionState('CONNECTED');
      keepReadingRef.current = true;
      readLoop(port);
    } catch (error) {
      console.error('Connection error:', error);
      setConnectionState('ERROR');
    }
  };

  const disconnect = async () => {
    keepReadingRef.current = false;
    setConnectionState('DISCONNECTED');
    
    if (readerRef.current) {
      await readerRef.current.cancel();
    }
    if (portRef.current) {
      await portRef.current.close();
      portRef.current = null;
    }
  };

  const sendCommand = async (commandObj) => {
    if (!portRef.current) {
      console.warn('Cannot send command, hardware is not connected.');
      return;
    }
    try {
      const encoder = new TextEncoder();
      const writer = portRef.current.writable.getWriter();
      const payload = JSON.stringify(commandObj) + '\n';
      await writer.write(encoder.encode(payload));
      writer.releaseLock();
    } catch (error) {
      console.error('Write error:', error);
    }
  };

  const readLoop = async (port) => {
    while (port.readable && keepReadingRef.current) {
      const textDecoder = new TextDecoderStream();
      port.readable.pipeTo(textDecoder.writable);
      const reader = textDecoder.readable.getReader();
      readerRef.current = reader;

      try {
        let buffer = '';
        while (true) {
          const { value, done } = await reader.read();
          if (done) break;
          
          buffer += value;
          const lines = buffer.split('\n');
          buffer = lines.pop(); // keep the incomplete line in the buffer
          
          for (const line of lines) {
            const trimmed = line.trim();
            if (trimmed && onMessage) {
              try {
                const parsed = JSON.parse(trimmed);
                onMessage(parsed);
              } catch {
                console.warn("Received non-JSON serial data:", trimmed);
              }
            }
          }
        }
      } catch (error) {
        console.error('Serial read error:', error);
      } finally {
        reader.releaseLock();
      }
    }
  };

  return { connectionState, connect, disconnect, sendCommand };
};
