import { useEffect, useState } from 'react';

const TICK_INTERVAL_MS = 1000;

export function useElapsedSeconds(): number {
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const startedAt = Date.now();
    const id = window.setInterval(() => {
      setElapsed(Math.floor((Date.now() - startedAt) / TICK_INTERVAL_MS));
    }, TICK_INTERVAL_MS);
    return () => window.clearInterval(id);
  }, []);

  return elapsed;
}
