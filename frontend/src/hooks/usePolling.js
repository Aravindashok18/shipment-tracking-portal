import { useEffect, useRef, useState } from "react";

/**
 * Calls `fetcher` straight away and then every `interval` ms while the tab is
 * visible, so timelines pick up status changes without a page refresh.
 * Returns the time of the last successful fetch.
 */
export default function usePolling(fetcher, interval, enabled = true) {
  const saved = useRef(fetcher);
  const [lastUpdated, setLastUpdated] = useState(null);

  useEffect(() => {
    saved.current = fetcher;
  }, [fetcher]);

  useEffect(() => {
    if (!enabled) return undefined;
    let cancelled = false;

    const fetchNow = async () => {
      try {
        await saved.current();
        if (!cancelled) setLastUpdated(new Date());
      } catch {
        // The page shows its own error state; keep polling.
      }
    };
    // Background tabs skip the timer ticks and catch up when shown again.
    const tick = () => !document.hidden && fetchNow();

    fetchNow();
    const id = setInterval(tick, interval);
    const onVisible = () => !document.hidden && tick();
    document.addEventListener("visibilitychange", onVisible);
    return () => {
      cancelled = true;
      clearInterval(id);
      document.removeEventListener("visibilitychange", onVisible);
    };
  }, [interval, enabled]);

  return lastUpdated;
}
