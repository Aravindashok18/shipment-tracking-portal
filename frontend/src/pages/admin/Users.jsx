import { useEffect, useState } from "react";
import api, { errorMessage } from "../../api/client";
import { useAuth } from "../../context/AuthContext";

const ROLES = [
  { value: "CUSTOMER", label: "Customer" },
  { value: "STAFF", label: "Branch staff" },
  { value: "ADMIN", label: "Admin" },
];

function UserRow({ user, branches, isSelf, onSaved, onError }) {
  const [role, setRole] = useState(user.role);
  const [branch, setBranch] = useState(user.branch?.id || "");
  const [saving, setSaving] = useState(false);

  const dirty = role !== user.role || String(branch) !== String(user.branch?.id || "");

  const save = async () => {
    setSaving(true);
    try {
      const payload = { role, branch: role === "STAFF" ? Number(branch) || null : null };
      const { data } = await api.patch(`/users/${user.id}/`, payload);
      onSaved(data);
    } catch (err) {
      onError(errorMessage(err));
    } finally {
      setSaving(false);
    }
  };

  const toggleActive = async () => {
    try {
      const { data } = await api.patch(`/users/${user.id}/`, { is_active: !user.is_active });
      onSaved(data);
    } catch (err) {
      onError(errorMessage(err));
    }
  };

  return (
    <tr className={user.is_active ? "" : "row-muted"}>
      <td data-label="User">
        <strong>{user.full_name}</strong>
        <div className="muted small">{user.email}</div>
      </td>
      <td data-label="Role">
        <select value={role} onChange={(e) => setRole(e.target.value)} disabled={isSelf}>
          {ROLES.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>
      </td>
      <td data-label="Branch">
        {role === "STAFF" ? (
          <select value={branch} onChange={(e) => setBranch(e.target.value)}>
            <option value="">Select branch</option>
            {branches.map((b) => (
              <option key={b.id} value={b.id}>
                {b.code} – {b.city}
              </option>
            ))}
          </select>
        ) : (
          <span className="muted">—</span>
        )}
      </td>
      <td data-label="Actions" className="actions">
        <button className="btn btn-primary btn-sm" onClick={save} disabled={!dirty || saving}>
          {saving ? "Saving…" : "Save"}
        </button>
        {!isSelf && (
          <button className="btn btn-ghost btn-sm" onClick={toggleActive}>
            {user.is_active ? "Deactivate" : "Activate"}
          </button>
        )}
      </td>
    </tr>
  );
}

export default function Users() {
  const { user: me } = useAuth();
  const [users, setUsers] = useState([]);
  const [branches, setBranches] = useState([]);
  const [roleFilter, setRoleFilter] = useState("");
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    api.get("/branches/").then(({ data }) => setBranches(data));
  }, []);

  useEffect(() => {
    api
      .get("/users/", { params: { role: roleFilter || undefined, page_size: 100 } })
      .then(({ data }) => setUsers(data.results))
      .catch((err) => setError(errorMessage(err)));
  }, [roleFilter]);

  const handleSaved = (updated) => {
    setUsers(users.map((u) => (u.id === updated.id ? updated : u)));
    setError("");
    setNotice(`Updated ${updated.email}`);
    setTimeout(() => setNotice(""), 2500);
  };

  return (
    <div className="page">
      <div className="page-head">
        <div>
          <h1>Users & roles</h1>
          <p className="muted">Promote customers to branch staff or admin. Staff must belong to a branch.</p>
        </div>
        <select value={roleFilter} onChange={(e) => setRoleFilter(e.target.value)}>
          <option value="">All roles</option>
          {ROLES.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>
      </div>

      {error && <div className="alert alert-error">{error}</div>}
      {notice && <div className="alert alert-success">{notice}</div>}

      <section className="card table-card">
        <table className="table">
          <thead>
            <tr>
              <th>User</th>
              <th>Role</th>
              <th>Branch</th>
              <th />
            </tr>
          </thead>
          <tbody>
            {users.map((u) => (
              <UserRow
                key={`${u.id}-${u.role}-${u.branch?.id}-${u.is_active}`}
                user={u}
                branches={branches}
                isSelf={u.id === me.id}
                onSaved={handleSaved}
                onError={setError}
              />
            ))}
          </tbody>
        </table>
      </section>
    </div>
  );
}
