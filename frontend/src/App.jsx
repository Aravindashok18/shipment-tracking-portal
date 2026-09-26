import { Link, Route, Routes } from "react-router-dom";
import Navbar from "./components/Navbar";
import ProtectedRoute from "./components/ProtectedRoute";
import BookShipment from "./pages/BookShipment";
import Dashboard from "./pages/Dashboard";
import Login from "./pages/Login";
import Register from "./pages/Register";
import ShipmentDetail from "./pages/ShipmentDetail";
import Shipments from "./pages/Shipments";
import Track from "./pages/Track";
import Branches from "./pages/admin/Branches";
import Users from "./pages/admin/Users";

function NotFound() {
  return (
    <div className="page narrow">
      <h1>Page not found</h1>
      <p className="muted">
        <Link to="/">Go to the dashboard</Link> or <Link to="/track">track a shipment</Link>.
      </p>
    </div>
  );
}

export default function App() {
  return (
    <>
      <Navbar />
      <main>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/track" element={<Track />} />
          <Route path="/track/:trackingNumber" element={<Track />} />

          <Route path="/" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
          <Route path="/shipments" element={<ProtectedRoute><Shipments /></ProtectedRoute>} />
          <Route
            path="/shipments/new"
            element={<ProtectedRoute roles={["CUSTOMER"]}><BookShipment /></ProtectedRoute>}
          />
          <Route path="/shipments/:id" element={<ProtectedRoute><ShipmentDetail /></ProtectedRoute>} />
          <Route
            path="/admin/branches"
            element={<ProtectedRoute roles={["ADMIN"]}><Branches /></ProtectedRoute>}
          />
          <Route path="/admin/users" element={<ProtectedRoute roles={["ADMIN"]}><Users /></ProtectedRoute>} />

          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
    </>
  );
}
