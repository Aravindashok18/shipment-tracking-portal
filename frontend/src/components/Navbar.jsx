import { useState } from "react";
import { Link, NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const ROLE_LABEL = { CUSTOMER: "Customer", STAFF: "Branch staff", ADMIN: "Admin" };

export default function Navbar() {
  const { user, logout, isAdmin, isCustomer } = useAuth();
  const [open, setOpen] = useState(false);
  const navigate = useNavigate();

  const close = () => setOpen(false);
  const handleLogout = () => {
    logout();
    close();
    navigate("/login");
  };

  return (
    <header className="navbar">
      <div className="navbar-inner">
        <Link to="/" className="brand" onClick={close}>
          <img src="/favicon.svg" alt="" width="28" height="28" />
          ShipTrack
        </Link>

        <button
          className="nav-toggle"
          aria-label="Toggle navigation"
          aria-expanded={open}
          onClick={() => setOpen((v) => !v)}
        >
          ☰
        </button>

        <nav className={`nav-links ${open ? "open" : ""}`}>
          {user && (
            <>
              <NavLink to="/" end onClick={close}>Dashboard</NavLink>
              <NavLink to="/shipments" end onClick={close}>Shipments</NavLink>
              {isCustomer && <NavLink to="/shipments/new" onClick={close}>Book shipment</NavLink>}
              {isAdmin && <NavLink to="/admin/branches" onClick={close}>Branches</NavLink>}
              {isAdmin && <NavLink to="/admin/users" onClick={close}>Users</NavLink>}
            </>
          )}
          <NavLink to="/track" onClick={close}>Track</NavLink>

          <div className="nav-user">
            {user ? (
              <>
                <span className="nav-user-name">
                  {user.full_name}
                  <small>
                    {ROLE_LABEL[user.role]}
                    {user.branch ? ` · ${user.branch.name}` : ""}
                  </small>
                </span>
                <button className="btn btn-ghost btn-sm" onClick={handleLogout}>Log out</button>
              </>
            ) : (
              <>
                <NavLink to="/login" onClick={close}>Log in</NavLink>
                <Link to="/register" className="btn btn-primary btn-sm" onClick={close}>Sign up</Link>
              </>
            )}
          </div>
        </nav>
      </div>
    </header>
  );
}
