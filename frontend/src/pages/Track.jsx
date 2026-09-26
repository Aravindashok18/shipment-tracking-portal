import { useCallback, useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import api from "../api/client";
import LiveIndicator from "../components/LiveIndicator";
import StatusBadge from "../components/StatusBadge";
import StatusTimeline from "../components/StatusTimeline";
import { POLL_INTERVAL_MS, formatDate } from "../constants";
import usePolling from "../hooks/usePolling";

export default function Track() {
  const { trackingNumber } = useParams();
  const navigate = useNavigate();
  const [input, setInput] = useState(trackingNumber || "");
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  useEffect(() => {
    setInput(trackingNumber || "");
    setResult(null);
    setError("");
  }, [trackingNumber]);

  const load = useCallback(async () => {
    try {
      const { data } = await api.get(`/track/${encodeURIComponent(trackingNumber)}/`);
      setResult(data);
      setError("");
    } catch (err) {
      setResult(null);
      setError(err.response?.status === 404 ? "No shipment found with that tracking number." : "Could not load tracking details.");
      throw err;
    }
  }, [trackingNumber]);

  const lastUpdated = usePolling(load, POLL_INTERVAL_MS, Boolean(trackingNumber));

  const submit = (e) => {
    e.preventDefault();
    const value = input.trim().toUpperCase();
    if (value) navigate(`/track/${value}`);
  };

  return (
    <div className="page narrow">
      <section className="track-hero">
        <h1>Track a shipment</h1>
        <p className="muted">Enter the tracking number from your booking confirmation. No login needed.</p>
        <form onSubmit={submit} className="track-form">
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="e.g. SP2609A1B2C3"
            aria-label="Tracking number"
            autoFocus
          />
          <button className="btn btn-primary">Track</button>
        </form>
      </section>

      {error && <div className="alert alert-error">{error}</div>}

      {result && (
        <section className="card">
          <div className="card-head">
            <div>
              <h2>{result.tracking_number}</h2>
              <p className="muted small">
                {result.origin_city} → {result.destination_city} ·{" "}
                {result.status === "DELIVERED" ? "Delivered" : `Expected by ${formatDate(result.expected_delivery)}`}
              </p>
            </div>
            <StatusBadge status={result.status} />
          </div>
          <LiveIndicator lastUpdated={lastUpdated} />
          <StatusTimeline history={result.history} currentStatus={result.status} />
        </section>
      )}
    </div>
  );
}
