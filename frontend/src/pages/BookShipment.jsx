import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import api, { errorMessage } from "../api/client";
import { PRICING, formatMoney } from "../constants";
import { useAuth } from "../context/AuthContext";

const emptyItem = () => ({ description: "", quantity: 1, weight_kg: "" });

export default function BookShipment() {
  const { user } = useAuth();
  const navigate = useNavigate();
  const [branches, setBranches] = useState([]);
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [form, setForm] = useState({
    origin_branch: "",
    destination_branch: "",
    service_type: "STANDARD",
    sender_name: user.full_name,
    sender_phone: user.phone || "",
    sender_address: "",
    receiver_name: "",
    receiver_phone: "",
    receiver_address: "",
  });
  const [items, setItems] = useState([emptyItem()]);

  useEffect(() => {
    api.get("/branches/").then(({ data }) => setBranches(data)).catch((err) => setError(errorMessage(err)));
  }, []);

  const totalWeight = useMemo(
    () => items.reduce((sum, item) => sum + (Number(item.weight_kg) || 0) * (Number(item.quantity) || 0), 0),
    [items]
  );
  const pricing = PRICING[form.service_type];
  const estimate = totalWeight > 0 ? pricing.base + pricing.perKg * totalWeight : 0;

  const setField = (e) => setForm({ ...form, [e.target.name]: e.target.value });
  const setItem = (index, field, value) =>
    setItems(items.map((item, i) => (i === index ? { ...item, [field]: value } : item)));
  const addItem = () => setItems([...items, emptyItem()]);
  const removeItem = (index) => setItems(items.filter((_, i) => i !== index));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.origin_branch && form.origin_branch === form.destination_branch) {
      setError("Pick a destination branch different from the origin.");
      return;
    }
    setSubmitting(true);
    try {
      const payload = {
        ...form,
        origin_branch: Number(form.origin_branch),
        destination_branch: Number(form.destination_branch),
        items: items.map((item) => ({ ...item, quantity: Number(item.quantity) })),
      };
      const { data } = await api.post("/shipments/", payload);
      navigate(`/shipments/${data.id}`, { state: { justBooked: true } });
    } catch (err) {
      setError(errorMessage(err));
      window.scrollTo({ top: 0, behavior: "smooth" });
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="page narrow">
      <div className="page-head">
        <div>
          <h1>Book a shipment</h1>
          <p className="muted">Drop the parcel at the origin branch or wait for pickup once booked.</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <form onSubmit={handleSubmit} className="book-form">
        <section className="card">
          <h2>Route & service</h2>
          <div className="field-row">
            <label className="field">
              <span>From branch</span>
              <select name="origin_branch" value={form.origin_branch} onChange={setField} required>
                <option value="">Select origin</option>
                {branches.map((b) => (
                  <option key={b.id} value={b.id}>
                    {b.city} – {b.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="field">
              <span>To branch</span>
              <select name="destination_branch" value={form.destination_branch} onChange={setField} required>
                <option value="">Select destination</option>
                {branches
                  .filter((b) => String(b.id) !== form.origin_branch)
                  .map((b) => (
                    <option key={b.id} value={b.id}>
                      {b.city} – {b.name}
                    </option>
                  ))}
              </select>
            </label>
          </div>

          <div className="service-options">
            {Object.entries(PRICING).map(([value, info]) => (
              <label key={value} className={`service-option ${form.service_type === value ? "selected" : ""}`}>
                <input
                  type="radio"
                  name="service_type"
                  value={value}
                  checked={form.service_type === value}
                  onChange={setField}
                />
                <strong>{info.label}</strong>
                <span className="muted small">
                  {formatMoney(info.base)} + {formatMoney(info.perKg)}/kg · {info.note}
                </span>
              </label>
            ))}
          </div>
        </section>

        <div className="two-col">
          <section className="card">
            <h2>Sender</h2>
            <label className="field">
              <span>Name</span>
              <input name="sender_name" value={form.sender_name} onChange={setField} required />
            </label>
            <label className="field">
              <span>Phone</span>
              <input name="sender_phone" type="tel" value={form.sender_phone} onChange={setField} required />
            </label>
            <label className="field">
              <span>Pickup address</span>
              <textarea name="sender_address" rows="3" value={form.sender_address} onChange={setField} required />
            </label>
          </section>

          <section className="card">
            <h2>Receiver</h2>
            <label className="field">
              <span>Name</span>
              <input name="receiver_name" value={form.receiver_name} onChange={setField} required />
            </label>
            <label className="field">
              <span>Phone</span>
              <input name="receiver_phone" type="tel" value={form.receiver_phone} onChange={setField} required />
            </label>
            <label className="field">
              <span>Delivery address</span>
              <textarea name="receiver_address" rows="3" value={form.receiver_address} onChange={setField} required />
            </label>
          </section>
        </div>

        <section className="card">
          <div className="card-head">
            <h2>Items</h2>
            <button type="button" className="btn btn-ghost btn-sm" onClick={addItem} disabled={items.length >= 20}>
              + Add item
            </button>
          </div>
          {items.map((item, index) => (
            <div key={index} className="item-row">
              <label className="field grow">
                <span>Description</span>
                <input
                  value={item.description}
                  onChange={(e) => setItem(index, "description", e.target.value)}
                  required
                  maxLength={200}
                />
              </label>
              <label className="field">
                <span>Qty</span>
                <input
                  type="number"
                  min="1"
                  max="1000"
                  value={item.quantity}
                  onChange={(e) => setItem(index, "quantity", e.target.value)}
                  required
                />
              </label>
              <label className="field">
                <span>Weight each (kg)</span>
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  value={item.weight_kg}
                  onChange={(e) => setItem(index, "weight_kg", e.target.value)}
                  required
                />
              </label>
              <button
                type="button"
                className="icon-btn"
                aria-label="Remove item"
                onClick={() => removeItem(index)}
                disabled={items.length === 1}
              >
                ×
              </button>
            </div>
          ))}
        </section>

        <section className="card summary-bar">
          <div>
            <span className="muted small">Total weight</span>
            <strong>{totalWeight.toFixed(2)} kg</strong>
          </div>
          <div>
            <span className="muted small">Estimated charge</span>
            <strong>{formatMoney(estimate)}</strong>
          </div>
          <button className="btn btn-primary" disabled={submitting}>
            {submitting ? "Booking…" : "Confirm booking"}
          </button>
        </section>
      </form>
    </div>
  );
}
