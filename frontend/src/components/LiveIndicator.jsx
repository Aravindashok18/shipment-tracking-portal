import { useEffect, useState } from "react";

export default function LiveIndicator({ lastUpdated }) {
  const [, forceTick] = useState(0);

  useEffect(() => {
    const id = setInterval(() => forceTick((n) => n + 1), 5000);
    return () => clearInterval(id);
  }, []);

  if (!lastUpdated) return null;
  const seconds = Math.max(0, Math.round((Date.now() - lastUpdated.getTime()) / 1000));
  const label = seconds < 5 ? "just now" : seconds < 60 ? `${seconds}s ago` : `${Math.round(seconds / 60)}m ago`;

  return (
    <span className="live-indicator" title="Refreshes automatically every 15 seconds">
      <span className="live-dot" /> Live · updated {label}
    </span>
  );
}
