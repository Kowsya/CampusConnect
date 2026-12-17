import { useEffect, useState } from "react";
import { NavLink } from "react-router-dom";
import { api } from "../api.js";
import { Alert, Badge, Button, Card, inputCls, statusTone, useAction } from "../ui.jsx";

const STATUSES = ["Pending", "Under Review", "Resolved", "Rejected"];
const tabCls = ({ isActive }) => `rounded-md px-3 py-1.5 whitespace-nowrap ${isActive ? "bg-slate-800 text-white" : "bg-slate-200"}`;
const Tabs = () => (
  <div className="mb-4 flex flex-wrap gap-2 text-sm">
    <NavLink end to="/admin" className={tabCls}>Complaints</NavLink>
    <NavLink to="/admin/feedback" className={tabCls}>Lecture feedback</NavLink>
    <NavLink to="/admin/users" className={tabCls}>Users &amp; roles</NavLink>
    <NavLink to="/admin/mentoring" className={tabCls}>Mentoring</NavLink>
    <NavLink to="/admin/review" className={tabCls}>System review</NavLink>
  </div>
);

function ComplaintRow({ c, onSaved }) {
  const [status, setStatus] = useState(c.status);
  const [note, setNote] = useState(c.admin_note || "");
  const { busy, error, run } = useAction();
  const save = () => run(async () => { await api(`/api/admin/complaints/${c.id}`, { method: "PATCH", json: { status, admin_note: note } }); onSaved(); });
  return (
    <Card>
      <div className="flex flex-wrap items-center gap-2"><h3 className="font-semibold">Anonymous Complaint #{c.id}</h3><Badge>{c.category}</Badge><Badge tone={statusTone(c.status)}>{c.status}</Badge><span className="text-xs text-slate-500">{c.created_on}</span></div>
      <p className="my-2 whitespace-pre-wrap text-sm">{c.description}</p>
      <Alert>{error}</Alert>
      <div className="flex flex-wrap gap-2">
        <select className={`${inputCls} w-40`} value={status} onChange={(e) => setStatus(e.target.value)}>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select>
        <input className={`${inputCls} flex-1`} maxLength={1000} placeholder="Note visible to the student via tracking code" value={note} onChange={(e) => setNote(e.target.value)} />
        <Button onClick={save} disabled={busy}>Save</Button>
      </div>
    </Card>
  );
}

export function AdminComplaints() {
  const [rows, setRows] = useState([]);
  const [filter, setFilter] = useState("");
  const { error, run } = useAction();
  const load = () => run(async () => setRows(await api("/api/admin/complaints", { params: filter ? { status: filter } : undefined })));
  useEffect(() => { load(); }, [filter]);
  return (
    <div className="space-y-3">
      <Tabs /><Alert>{error}</Alert>
      <select className={`${inputCls} w-48`} value={filter} onChange={(e) => setFilter(e.target.value)}><option value="">All statuses</option>{STATUSES.map((s) => <option key={s}>{s}</option>)}</select>
      {rows.length === 0 && <Card>No complaints.</Card>}
      {rows.map((c) => <ComplaintRow key={c.id + c.status} c={c} onSaved={load} />)}
    </div>
  );
}

const Bar = ({ label, value }) => (
  <div className="flex items-center gap-2 text-sm"><span className="w-36">{label}</span><div className="h-3 flex-1 rounded bg-slate-100"><div className="h-3 rounded bg-indigo-500" style={{ width: `${(value / 5) * 100}%` }} /></div><span className="w-8 text-right">{value}</span></div>
);

export function AdminFeedback() {
  const [rows, setRows] = useState([]);
  const { error, run } = useAction();
  useEffect(() => { run(async () => setRows(await api("/api/admin/feedback/summary"))); }, []);
  return (
    <div className="space-y-3">
      <Tabs /><Alert>{error}</Alert>
      {rows.length === 0 && <Card>No feedback yet.</Card>}
      {rows.map((r) => (
        <Card key={r.course} title={`${r.course} · ${r.responses} response(s)`}>
          <Bar label="Overall" value={r.overall} /><Bar label="Clarity" value={r.clarity} /><Bar label="Teaching pace" value={r.pace} /><Bar label="Examples" value={r.examples} /><Bar label="Practical content" value={r.practical} />
          {r.comments.length === 0 ? <p className="mt-3 text-xs text-slate-500">Comments are hidden until at least 3 students have responded (protects anonymity).</p>
            : <ul className="mt-3 space-y-1 text-sm">{r.comments.map((c, i) => <li key={i} className="rounded bg-slate-50 p-2">👍 {c.clear || "-"} · 🔧 {c.improve || "-"}</li>)}</ul>}
        </Card>
      ))}
    </div>
  );
}

const ROLES = ["student", "staff", "admin"];

export function AdminUsers() {
  const [rows, setRows] = useState([]);
  const { error, run } = useAction();
  const load = () => run(async () => setRows(await api("/api/admin/users")));
  useEffect(() => { load(); }, []);
  const setRole = (id, role) => run(async () => { await api(`/api/admin/users/${id}/role`, { method: "PATCH", json: { role } }); load(); });
  return (
    <div className="space-y-3">
      <Tabs /><Alert>{error}</Alert>
      <Card title="Users &amp; roles">
        <p className="mb-3 text-sm text-slate-500">"staff" covers both mentors (Mentoring module) and teachers (Exams module). Promote a student here to give them that access.</p>
        <div className="space-y-2">
          {rows.map((u) => (
            <div key={u.id} className="flex flex-wrap items-center justify-between gap-2 border-b py-2 text-sm last:border-0">
              <span>{u.name} <span className="text-slate-500">({u.email})</span></span>
              <select className={`${inputCls} w-36`} value={u.role} onChange={(e) => setRole(u.id, e.target.value)}>
                {ROLES.map((r) => <option key={r}>{r}</option>)}
              </select>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

export function AdminMentoring() {
  const [rows, setRows] = useState([]);
  const [staff, setStaff] = useState([]);
  const { error, run } = useAction();
  const load = () => run(async () => {
    setRows(await api("/api/admin/mentoring"));
    const users = await api("/api/admin/users");
    setStaff(users.filter((u) => u.role === "staff" || u.role === "admin"));
  });
  useEffect(() => { load(); }, []);
  const assign = (requestId, staffId) => {
    if (!staffId) return;
    run(async () => {
      await api(`/api/admin/mentoring/${requestId}/assign`, { method: "POST", params: { staff_id: staffId } });
      await load();
    });
  };
  return (
    <div className="space-y-3">
      <Tabs /><Alert>{error}</Alert>
      <Card title="All mentoring requests">
        {rows.length === 0 && <p className="text-sm text-slate-500">No requests yet.</p>}
        {staff.length === 0 && rows.length > 0 && <p className="mb-2 text-sm text-amber-600">No staff members yet - promote a user to "staff" in Users &amp; roles first.</p>}
        <div className="space-y-2">
          {rows.map((r) => (
            <div key={r.id} className="flex flex-wrap items-center justify-between gap-2 border-b py-2 text-sm last:border-0">
              <span><Badge>{r.category}</Badge> {r.student} → {r.staff || "unassigned"}</span>
              <div className="flex items-center gap-2">
                <select className={`${inputCls} w-44`} value="" onChange={(e) => assign(r.id, e.target.value)}>
                  <option value="">{r.staff ? "Reassign to…" : "Assign to…"}</option>
                  {staff.map((u) => <option key={u.id} value={u.id}>{u.name} ({u.role})</option>)}
                </select>
                <Badge tone={statusTone(r.status)}>{r.status}</Badge>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </div>
  );
}

const reviewTone = { pass: "green", warn: "amber", fail: "red" };

export function AdminReview() {
  const [report, setReport] = useState(null);
  const { busy, error, run } = useAction();
  const load = () => run(async () => setReport(await api("/api/admin/review")));
  useEffect(() => { load(); }, []);
  return (
    <div className="space-y-3">
      <Tabs />
      <Card title="🩺 System review">
        <p className="mb-3 text-sm text-slate-500">A rule-based health check of the live database - no AI model involved, same rules every time. Checks anonymity design, data integrity, and whether anything (complaints, mentoring requests, exams) is stuck unattended.</p>
        <Alert>{error}</Alert>
        <Button onClick={load} disabled={busy}>{busy ? "Running…" : "Run review again"}</Button>
        {report && (
          <div className="mt-4 space-y-2">
            <p className="font-semibold">Overall: <Badge tone={reviewTone[report.overall]}>{report.overall.toUpperCase()}</Badge></p>
            {report.checks.map((c) => (
              <div key={c.check} className="flex flex-wrap items-center gap-2 border-b py-2 text-sm last:border-0">
                <Badge tone={reviewTone[c.status]}>{c.status}</Badge>
                <span className="font-medium">{c.check}:</span>
                <span className="text-slate-600">{c.detail}</span>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
