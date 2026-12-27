import { useEffect, useState } from 'react';

/** Current time, refreshed every intervalMs, for timers and freshness checks in render. */
export function useNow(intervalMs) {
  const [now, setNow] = useState(() => Date.now());
  useEffect(() => {
    const id = setInterval(() => setNow(Date.now()), intervalMs);
    return () => clearInterval(id);
  }, [intervalMs]);
  return now;
}
