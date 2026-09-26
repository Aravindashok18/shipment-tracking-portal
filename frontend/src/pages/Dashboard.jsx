import { useCallback, useState } from "react";
import { Link } from "react-router-dom";
import api, { errorMessage } from "../api/client";
import LiveIndicator from "../components/LiveIndicator";
import StageProgress from "../components/StageProgress";
import StatusBadge from "../components/StatusBadge";
import { POLL_INTERVAL_MS, STAGES, formatDate, formatDateTime } from "../constants";
import { useAuth } from "../context/AuthContext";
import usePolling from "../hooks/usePolling";

export default function Dashboard() {
  const { user, isCustomer, isStaff } = useAuth();
  const [data, setData] = useState(null);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    try {
      const response = await api.get("/dashboard/");
      setData(response.data);
      setError("");
    } catch (err) {
      setError(errorMessage(err));
      throw err;
    }
  }, []);

  const lastUpdated = usePolling(load, POLL_INTERVAL_MS);

  const heading = isStaff && user.branch ? `${user.branch.name} branch` : isCustomer ? "My shipments" : "All branches";

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Hello, {user.first_name || user.full_name}</h1>
          <p className="muted">
            {heading} <LiveIndicator lastUpdated={lastUpdated} />
          </p>
        </div>
        {isCustomer && (
          <Link to="/shipments/new" className="btn btn-primary">
            + Book a shipment
          </Link>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      {data && (
        <>
          <section className="stat-grid">
            <div className="stat-card stat-total">
              <span className="stat-value">{data.counts.total}</span>
              <span className="stat-label">Total shipments</span>
            </div>
            {STAGES.map((stage) => (
              <Link
                key={stage.value}
                to={`/shipments?status=${stage.value}`}
                className={`stat-card stat-${stage.value.toLowerCase()}`}
              >
                <span className="stat-value">{data.counts[stage.value]}</span>
                <span className="stat-label">{stage.short}</span>
              </Link>
            ))}
          </section>

          <section className="card">
            <div className="card-head">
              <h2>Recent shipments</h2>
              <Link to="/shipments">View all →</Link>
            </div>

            {data.recent.length === 0 ? (
              <p className="empty">
                No shipments yet.{" "}
                {isCustomer && <Link to="/shipments/new">Book your first one</Link>}
              </p>
            ) : (
              <ul className="shipment-list">
                {data.recent.map((shipment) => (
                  <li key={shipment.id}>
                    <Link to={`/shipments/${shipment.id}`} className="shipment-row">
                      <div className="shipment-main">
                        <span className="tracking">{shipment.tracking_number}</span>
                        <span className="route">
                          {shipment.origin_branch.city} → {shipment.destination_branch.city}
                        </span>
                        <span className="muted small">
                          To {shipment.receiver_name} · {shipment.item_count} item{shipment.item_count === 1 ? "" : "s"}
                          {!isCustomer && ` · ${shipment.customer_name}`}
                        </span>
                      </div>
                      <div className="shipment-status">
                        <StatusBadge status={shipment.status} />
                        <StageProgress stage={shipment.stage} />
                        <span className="muted small">
                          {shipment.last_update
                            ? `${formatDateTime(shipment.last_update.created_at)} · ${shipment.last_update.branch.city}`
                            : ""}
                        </span>
                      </div>
                      <div className="shipment-eta muted small">
                        {shipment.status === "DELIVERED" ? "Delivered" : `ETA ${formatDate(shipment.expected_delivery)}`}
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </>
      )}
    </div>
  );
}
