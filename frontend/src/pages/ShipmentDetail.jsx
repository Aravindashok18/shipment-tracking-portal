import { useCallback, useState } from "react";
import { Link, useLocation, useParams } from "react-router-dom";
import api, { errorMessage } from "../api/client";
import LiveIndicator from "../components/LiveIndicator";
import StatusBadge from "../components/StatusBadge";
import StatusTimeline from "../components/StatusTimeline";
import { ORIGIN_STAGES, POLL_INTERVAL_MS, STAGE_LABEL, formatDate, formatMoney } from "../constants";
import { useAuth } from "../context/AuthContext";
import usePolling from "../hooks/usePolling";

function StatusUpdatePanel({ shipment, onUpdated }) {
  const { user, isAdmin } = useAuth();
  const [note, setNote] = useState("");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");

  const next = shipment.next_status;
  if (!next) return null;

  const responsible = ORIGIN_STAGES.includes(next) ? shipment.origin_branch : shipment.destination_branch;
  const allowed = isAdmin || user.branch?.id === responsible.id;

  const submit = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      const { data } = await api.post(`/shipments/${shipment.id}/status/`, { status: next, note });
      setNote("");
      onUpdated(data);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  return (
    <section className="card update-panel">
      <h2>Update status</h2>
      {allowed ? (
        <form onSubmit={submit}>
          <p className="muted small">
            Next stage: <strong>{STAGE_LABEL[next]}</strong> at {responsible.name}
          </p>
          <label className="field">
            <span>Note (optional)</span>
            <input value={note} onChange={(e) => setNote(e.target.value)} maxLength={255} placeholder="e.g. Loaded on truck TN-09-4521" />
          </label>
          {error && <div className="alert alert-error">{error}</div>}
          <button className="btn btn-primary btn-block" disabled={saving}>
            {saving ? "Saving…" : `Mark as ${STAGE_LABEL[next]}`}
          </button>
        </form>
      ) : (
        <p className="muted small">
          The next stage ({STAGE_LABEL[next]}) is recorded by staff at {responsible.name}.
        </p>
      )}
    </section>
  );
}

export default function ShipmentDetail() {
  const { id } = useParams();
  const location = useLocation();
  const { isCustomer } = useAuth();
  const [shipment, setShipment] = useState(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get(`/shipments/${id}/`);
      setShipment(data);
      setError("");
    } catch (err) {
      setError(err.response?.status === 404 ? "Shipment not found." : errorMessage(err));
      throw err;
    }
  }, [id]);

  const lastUpdated = usePolling(load, POLL_INTERVAL_MS);

  const copyTracking = async () => {
    try {
      await navigator.clipboard.writeText(shipment.tracking_number);
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard blocked */
    }
  };

  if (error && !shipment) {
    return (
      <div className="page">
        <div className="alert alert-error">{error}</div>
        <Link to="/shipments">← Back to shipments</Link>
      </div>
    );
  }
  if (!shipment) return <div className="page-loading">Loading shipment…</div>;

  return (
    <div className="page">
      <Link to="/shipments" className="back-link">
        ← All shipments
      </Link>

      {location.state?.justBooked && (
        <div className="alert alert-success">
          Booked! Your tracking number is <strong>{shipment.tracking_number}</strong>.
        </div>
      )}

      <div className="page-head">
        <div>
          <h1 className="tracking-heading">
            {shipment.tracking_number}
            <button className="btn btn-ghost btn-sm" onClick={copyTracking}>
              {copied ? "Copied" : "Copy"}
            </button>
          </h1>
          <p className="muted">
            {shipment.origin_branch.city} → {shipment.destination_branch.city} · {shipment.service_type.toLowerCase()} ·{" "}
            <LiveIndicator lastUpdated={lastUpdated} />
          </p>
        </div>
        <StatusBadge status={shipment.status} />
      </div>

      <div className="detail-grid">
        <section className="card">
          <h2>Tracking timeline</h2>
          <StatusTimeline history={shipment.history} currentStatus={shipment.status} />
        </section>

        <div className="detail-side">
          {!isCustomer && <StatusUpdatePanel shipment={shipment} onUpdated={setShipment} />}

          <section className="card">
            <h2>Summary</h2>
            <dl className="kv">
              <dt>Expected delivery</dt>
              <dd>{shipment.status === "DELIVERED" ? "Delivered" : formatDate(shipment.expected_delivery)}</dd>
              <dt>Weight</dt>
              <dd>{shipment.total_weight_kg} kg</dd>
              <dt>Charge</dt>
              <dd>{formatMoney(shipment.charge)}</dd>
              <dt>Booked</dt>
              <dd>{formatDate(shipment.created_at)}</dd>
              {!isCustomer && (
                <>
                  <dt>Customer</dt>
                  <dd>{shipment.customer_name}</dd>
                </>
              )}
            </dl>
          </section>

          <section className="card">
            <h2>Addresses</h2>
            <div className="address">
              <span className="muted small">From</span>
              <strong>{shipment.sender_name}</strong>
              <span>{shipment.sender_phone}</span>
              <span>{shipment.sender_address}</span>
            </div>
            <div className="address">
              <span className="muted small">To</span>
              <strong>{shipment.receiver_name}</strong>
              <span>{shipment.receiver_phone}</span>
              <span>{shipment.receiver_address}</span>
            </div>
          </section>

          <section className="card">
            <h2>Items</h2>
            <ul className="item-list">
              {shipment.items.map((item) => (
                <li key={item.id}>
                  <span>
                    {item.quantity} × {item.description}
                  </span>
                  <span className="muted">{item.weight_kg} kg each</span>
                </li>
              ))}
            </ul>
          </section>
        </div>
      </div>
    </div>
  );
}
