import { STAGES, formatDateTime } from "../constants";

/**
 * Vertical six-stage timeline. `history` holds the stages already reached,
 * each with a time and location; later stages are shown as pending.
 */
export default function StatusTimeline({ history = [], currentStatus }) {
  const reached = Object.fromEntries(history.map((entry) => [entry.status, entry]));
  const currentIndex = STAGES.findIndex((s) => s.value === currentStatus);

  return (
    <ol className="timeline">
      {STAGES.map((stage, index) => {
        const entry = reached[stage.value];
        const state = index < currentIndex ? "done" : index === currentIndex ? "current" : "pending";
        const location = entry?.branch ? `${entry.branch.name}, ${entry.branch.city}` : entry?.location;

        return (
          <li key={stage.value} className={`timeline-step ${state}`}>
            <span className="timeline-marker" aria-hidden="true">
              {state === "done" || (state === "current" && stage.value === "DELIVERED") ? "✓" : index + 1}
            </span>
            <div className="timeline-body">
              <div className="timeline-title">
                {stage.label}
                {state === "current" && stage.value !== "DELIVERED" && <span className="pill pill-live">Current</span>}
              </div>
              {entry ? (
                <div className="timeline-meta">
                  <span>{formatDateTime(entry.created_at)}</span>
                  {location && <span>{location}</span>}
                  {entry.updated_by && <span>by {entry.updated_by}</span>}
                </div>
              ) : (
                <div className="timeline-meta muted">Pending</div>
              )}
              {entry?.note && <p className="timeline-note">{entry.note}</p>}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
