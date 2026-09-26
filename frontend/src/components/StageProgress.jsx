import { STAGES } from "../constants";

/** Compact six-segment bar used in lists and on the dashboard. */
export default function StageProgress({ stage }) {
  return (
    <div className="stage-progress" role="img" aria-label={`Stage ${stage + 1} of ${STAGES.length}`}>
      {STAGES.map((s, index) => (
        <span key={s.value} className={index <= stage ? "filled" : ""} title={s.label} />
      ))}
    </div>
  );
}
