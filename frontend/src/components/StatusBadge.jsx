import { STAGE_LABEL } from "../constants";

export default function StatusBadge({ status }) {
  return <span className={`badge badge-${status.toLowerCase()}`}>{STAGE_LABEL[status] || status}</span>;
}
