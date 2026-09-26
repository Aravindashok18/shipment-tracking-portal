import { useEffect, useState } from "react";
import api, { errorMessage } from "../../api/client";

const EMPTY = { code: "", name: "", city: "", address: "", phone: "" };

export default function Branches() {
  const [branches, setBranches] = useState([]);
  const [form, setForm] = useState(EMPTY);
  const [error, setError] = useState("");
  const [saving, setSaving] = useState(false);

  const load = () =>
    api
      .get("/branches/")
      .then(({ data }) => setBranches(data))
      .catch((err) => setError(errorMessage(err)));

  useEffect(() => {
    load();
  }, []);

  const setField = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const create = async (e) => {
    e.preventDefault();
    setSaving(true);
    setError("");
    try {
      await api.post("/branches/", form);
      setForm(EMPTY);
      load();
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async (branch) => {
    try {
      const { data } = await api.patch(`/branches/${branch.id}/`, { is_active: !branch.is_active });
      setBranches(branches.map((b) => (b.id === data.id ? data : b)));
    } catch (err) {
      setError(errorMessage(err));
    }
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Branches</h1>
          <p className="muted">Inactive branches can't be picked for new bookings.</p>
        </div>
      </div>

      {error && <div className="alert alert-error">{error}</div>}

      <div className="admin-grid">
        <section className="card table-card">
          <table className="table">
            <thead>
              <tr>
                <th>Code</th>
                <th>Name</th>
                <th>City</th>
                <th>Phone</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {branches.map((b) => (
                <tr key={b.id} className={b.is_active ? "" : "row-muted"}>
                  <td data-label="Code"><strong>{b.code}</strong></td>
                  <td data-label="Name">{b.name}</td>
                  <td data-label="City">{b.city}</td>
                  <td data-label="Phone">{b.phone || "—"}</td>
                  <td data-label="Status">
                    <button className="btn btn-ghost btn-sm" onClick={() => toggleActive(b)}>
                      {b.is_active ? "Active · deactivate" : "Inactive · activate"}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>

        <form className="card" onSubmit={create}>
          <h2>Add branch</h2>
          <div className="field-row">
            <label className="field">
              <span>Code</span>
              <input name="code" value={form.code} onChange={setField} maxLength={10} required placeholder="PUN" />
            </label>
            <label className="field">
              <span>City</span>
              <input name="city" value={form.city} onChange={setField} required />
            </label>
          </div>
          <label className="field">
            <span>Name</span>
            <input name="name" value={form.name} onChange={setField} required />
          </label>
          <label className="field">
            <span>Phone</span>
            <input name="phone" value={form.phone} onChange={setField} />
          </label>
          <label className="field">
            <span>Address</span>
            <textarea name="address" rows="2" value={form.address} onChange={setField} />
          </label>
          <button className="btn btn-primary btn-block" disabled={saving}>
            {saving ? "Saving…" : "Add branch"}
          </button>
        </form>
      </div>
    </div>
  );
}
