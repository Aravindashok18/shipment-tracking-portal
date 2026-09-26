import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const EMPTY = { first_name: "", last_name: "", email: "", phone: "", password: "" };

export default function Register() {
  const { register } = useAuth();
  const navigate = useNavigate();
  const [form, setForm] = useState(EMPTY);
  const [errors, setErrors] = useState({});
  const [submitting, setSubmitting] = useState(false);

  const handleChange = (e) => setForm({ ...form, [e.target.name]: e.target.value });

  const handleSubmit = async (e) => {
    e.preventDefault();
    setErrors({});
    setSubmitting(true);
    try {
      await register({ ...form, email: form.email.trim() });
      navigate("/", { replace: true });
    } catch (err) {
      setErrors(err.response?.data || { detail: "Could not create your account." });
    } finally {
      setSubmitting(false);
    }
  };

  const fieldError = (name) => errors[name] && <small className="field-error">{[].concat(errors[name])[0]}</small>;

  return (
    <div className="auth-page">
      <form className="card auth-card" onSubmit={handleSubmit}>
        <h1>Create an account</h1>
        <p className="muted">Book shipments and follow them stage by stage.</p>

        {(errors.detail || errors.non_field_errors) && (
          <div className="alert alert-error">{errors.detail || errors.non_field_errors[0]}</div>
        )}

        <div className="field-row">
          <label className="field">
            <span>First name</span>
            <input name="first_name" value={form.first_name} onChange={handleChange} required />
            {fieldError("first_name")}
          </label>
          <label className="field">
            <span>Last name</span>
            <input name="last_name" value={form.last_name} onChange={handleChange} />
          </label>
        </div>
        <label className="field">
          <span>Email</span>
          <input name="email" type="email" value={form.email} onChange={handleChange} required />
          {fieldError("email")}
        </label>
        <label className="field">
          <span>Phone</span>
          <input name="phone" type="tel" value={form.phone} onChange={handleChange} />
        </label>
        <label className="field">
          <span>Password</span>
          <input
            name="password"
            type="password"
            value={form.password}
            onChange={handleChange}
            minLength={8}
            required
            autoComplete="new-password"
          />
          {fieldError("password") || <small className="muted">At least 8 characters, not all numbers.</small>}
        </label>

        <button className="btn btn-primary btn-block" disabled={submitting}>
          {submitting ? "Creating account…" : "Sign up"}
        </button>
        <p className="auth-switch">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </form>
    </div>
  );
}
