import { useEffect, useState } from "react";
import { Link, NavLink, Navigate, Route, Routes } from "react-router-dom";
import { ping } from "./api.js";
import { useAuth } from "./auth.jsx";
import { Login, Register } from "./pages/Auth.jsx";
import Dashboard from "./pages/Dashboard.jsx";
import { FindRide, MyRides, OfferRide } from "./pages/Carpool.jsx";
import { Feedback, SubmitComplaint, TrackComplaint } from "./pages/Voice.jsx";
import { MyNotes, UploadPdf } from "./pages/Study.jsx";
import { AdminComplaints, AdminFeedback, AdminMentoring, AdminReview, AdminUsers } from "./pages/Admin.jsx";
import Mentoring from "./pages/Mentoring.jsx";
import Exams from "./pages/Exams.jsx";
import Papers from "./pages/Papers.jsx";

function Protected({ children, admin = false, staff = false }) {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-6 text-slate-500">Loading…</p>;
  if (!user) return <Navigate to="/login" replace />;
  if (admin && user.role !== "admin") return <Navigate to="/" replace />;
  if (staff && !["staff", "admin"].includes(user.role)) return <Navigate to="/" replace />;
  return children;
}

function WakeBanner() {
  const [awake, setAwake] = useState(true);
  useEffect(() => { ping().then(setAwake); }, []);
  return awake ? null : (
    <div className="bg-amber-100 px-4 py-2 text-center text-sm text-amber-800">
      The free server is waking up - this can take up to a minute. Please retry shortly.
    </div>
  );
}

export default function App() {
  const { user, logout } = useAuth();
  const link = ({ isActive }) => `rounded-md px-3 py-1.5 text-sm ${isActive ? "bg-indigo-600 text-white" : "text-slate-600 hover:bg-slate-200"}`;
  return (
    <>
      <WakeBanner />
      <header className="border-b bg-white">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center gap-2 px-4 py-3">
          <Link to="/" className="mr-4 text-lg font-bold text-indigo-700">🎓 CampusConnect</Link>
          {user && (
            <nav className="flex flex-wrap gap-1">
              <NavLink to="/carpool" className={link}>🚗 Travel</NavLink>
              <NavLink to="/voice" className={link}>🔒 Voice</NavLink>
              <NavLink to="/study" className={link}>📚 Study</NavLink>
              <NavLink to="/mentoring" className={link}>🧑‍🏫 Mentoring</NavLink>
              <NavLink to="/exams" className={link}>📘 Exams</NavLink>
              <NavLink to="/papers" className={link}>📄 Papers</NavLink>
              {user.role === "admin" && <NavLink to="/admin" className={link}>🛠 Admin</NavLink>}
            </nav>
          )}
          <div className="ml-auto flex items-center gap-3 text-sm">
            {user ? (<><span className="text-slate-500">{user.name}</span><button onClick={logout} className="text-indigo-700 hover:underline">Log out</button></>) : (<NavLink to="/login" className={link}>Log in</NavLink>)}
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-5xl px-4 py-6">
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/register" element={<Register />} />
          <Route path="/" element={<Protected><Dashboard /></Protected>} />
          <Route path="/carpool" element={<Protected><FindRide /></Protected>} />
          <Route path="/carpool/offer" element={<Protected><OfferRide /></Protected>} />
          <Route path="/carpool/mine" element={<Protected><MyRides /></Protected>} />
          <Route path="/voice" element={<Protected><SubmitComplaint /></Protected>} />
          <Route path="/voice/track" element={<Protected><TrackComplaint /></Protected>} />
          <Route path="/voice/feedback" element={<Protected><Feedback /></Protected>} />
          <Route path="/study" element={<Protected><UploadPdf /></Protected>} />
          <Route path="/study/notes" element={<Protected><MyNotes /></Protected>} />
          <Route path="/mentoring" element={<Protected><Mentoring /></Protected>} />
          <Route path="/exams" element={<Protected><Exams /></Protected>} />
          <Route path="/papers" element={<Protected><Papers /></Protected>} />
          <Route path="/admin" element={<Protected admin><AdminComplaints /></Protected>} />
          <Route path="/admin/feedback" element={<Protected admin><AdminFeedback /></Protected>} />
          <Route path="/admin/users" element={<Protected admin><AdminUsers /></Protected>} />
          <Route path="/admin/mentoring" element={<Protected admin><AdminMentoring /></Protected>} />
          <Route path="/admin/review" element={<Protected admin><AdminReview /></Protected>} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </>
  );
}
