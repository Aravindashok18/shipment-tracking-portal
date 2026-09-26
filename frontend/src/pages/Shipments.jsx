import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import api, { errorMessage } from "../api/client";
import StageProgress from "../components/StageProgress";
import StatusBadge from "../components/StatusBadge";
import { STAGES, formatDate, formatMoney } from "../constants";
import { useAuth } from "../context/AuthContext";

export default function Shipments() {
  const { isCustomer, isStaff } = useAuth();
  const [params, setParams] = useSearchParams();
  const [data, setData] = useState({ count: 0, results: [], next: null, previous: null });
  const [search, setSearch] = useState(params.get("search") || "");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const page = Number(params.get("page") || 1);
  const query = params.toString();

  useEffect(() => {
    let active = true;
    setLoading(true);
    api
      .get("/shipments/", { params: Object.fromEntries(new URLSearchParams(query)) })
      .then(({ data }) => active && (setData(data), setError("")))
      .catch((err) => active && setError(errorMessage(err)))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [query]);

  const updateParam = (key, value) => {
    const next = new URLSearchParams(params);
    if (value) next.set(key, value);
    else next.delete(key);
    if (key !== "page") next.delete("page");
    setParams(next);
  };

  const submitSearch = (e) => {
    e.preventDefault();
    updateParam("search", search.trim());
  };

  const totalPages = Math.max(1, Math.ceil(data.count / 10));

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Shipments</h1>
          <p className="muted">{data.count} found</p>
        </div>
        {isCustomer && (
          <Link to="/shipments/new" className="btn btn-primary">
            + Book a shipment
          </Link>
        )}
      </div>

      <div className="filters card">
        <form onSubmit={submitSearch} className="filter-search">
          <input
            type="search"
            placeholder="Tracking number or receiver name"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <button className="btn btn-ghost">Search</button>
        </form>
        <select value={params.get("status") || ""} onChange={(e) => updateParam("status", e.target.value)}>
          <option value="">All stages</option>
          {STAGES.map((s) => (
            <option key={s.value} value={s.value}>
              {s.label}
            </option>
          ))}
        </select>
        {isStaff && (
          <select value={params.get("direction") || ""} onChange={(e) => updateParam("direction", e.target.value)}>
            <option value="">Incoming & outgoing</option>
            <option value="outgoing">Outgoing from my branch</option>
            <option value="incoming">Incoming to my branch</option>
          </select>
        )}
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="card table-card">
        <table className="table">
          <thead>
            <tr>
              <th>Tracking #</th>
              <th>Route</th>
              <th>Receiver</th>
              {!isCustomer && <th>Customer</th>}
              <th>Status</th>
              <th>Charge</th>
              <th>ETA</th>
            </tr>
          </thead>
          <tbody>
            {data.results.map((s) => (
              <tr key={s.id}>
                <td data-label="Tracking #">
                  <Link to={`/shipments/${s.id}`} className="tracking">
                    {s.tracking_number}
                  </Link>
                </td>
                <td data-label="Route">
                  {s.origin_branch.city} → {s.destination_branch.city}
                </td>
                <td data-label="Receiver">{s.receiver_name}</td>
                {!isCustomer && <td data-label="Customer">{s.customer_name}</td>}
                <td data-label="Status">
                  <div className="status-cell">
                    <StatusBadge status={s.status} />
                    <StageProgress stage={s.stage} />
                  </div>
                </td>
                <td data-label="Charge">{formatMoney(s.charge)}</td>
                <td data-label="ETA">{s.status === "DELIVERED" ? "—" : formatDate(s.expected_delivery)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {!loading && data.results.length === 0 && <p className="empty">No shipments match these filters.</p>}
      </div>

      {data.count > 10 && (
        <div className="pagination">
          <button className="btn btn-ghost btn-sm" disabled={!data.previous} onClick={() => updateParam("page", page - 1)}>
            ← Previous
          </button>
          <span className="muted">
            Page {page} of {totalPages}
          </span>
          <button className="btn btn-ghost btn-sm" disabled={!data.next} onClick={() => updateParam("page", page + 1)}>
            Next →
          </button>
        </div>
      )}
    </div>
  );
}
