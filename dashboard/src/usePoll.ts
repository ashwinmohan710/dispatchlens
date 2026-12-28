import { useEffect, useState } from "react";

export function usePoll<T>(path: string, ms = 2000) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState(false);
  useEffect(() => {
    let stopped = false;
    let timer: number;
    const tick = async () => {
      try {
        const response = await fetch(path, { signal: AbortSignal.timeout(10_000) });
        if (!response.ok) throw new Error();
        const next = (await response.json()) as T;
        if (!stopped) {
          setData(next);
          setError(false);
        }
      } catch {
        if (!stopped) setError(true);
      }
      if (!stopped) timer = window.setTimeout(tick, ms);
    };
    tick();
    return () => {
      stopped = true;
      window.clearTimeout(timer);
    };
  }, [path, ms]);
  return { data, error };
}
