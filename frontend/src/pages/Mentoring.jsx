import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Alert, Badge, Button, Card, Field, inputCls, statusTone, useAction } from "../ui.jsx";

const CATEGORIES = ["Cannot Code", "Concept Not Clear", "Project Help", "Career Guidance", "Personal", "Other"];

function RequestCard({ r, children }) {
  return (
    <Card className="mb-3">
      <div className="flex flex-wrap items-center gap-2">
        <Badge>{r.category}</Badge>
        <Badge tone={statusTone(r.status)}>{r.status}</Badge>
        <span className="text-xs text-slate-500">{new Date(r.created_at).toLocaleDateString()}</span>
      </div>
      <p className="mt-2 text-sm">{r.description}</p>
      {r.staff_name && <p className="mt-1 text-xs text-slate-500">Mentor: {r.staff_name}</p>}
      {r.response && <p className="mt-2 rounded-lg bg-indigo-50 p-2 text-sm text-indigo-900">Response: {r.response}</p>}
      {children}
    </Card>
  );
}

function SubmitForm() {
  const [f, setF] = useState({ category: "Cannot Code", description: "" });
  const { busy, error, ok, setOk, run } = useAction();
  const submit = (e) => {
    e.preventDefault();
    run(async () => {
      await api("/api/mentoring/requests", { method: "POST", json: f });
      setF({ ...f, description: "" });
      setOk("Request sent! A mentor will respond here soon.");
    });
  };
  return (
    <Card title="🧑‍🏫 Ask for help">
      <Alert>{error}</Alert><Alert kind="ok">{ok}</Alert>
      <form onSubmit={submit}>
        <Field label="What kind of difficulty?">
          <select className={inputCls} value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}>
            {CATEGORIES.map((c) => <option key={c}>{c}</option>)}
          </select>
        </Field>
        <Field label="Describe it (10-1000 characters)">
          <textarea className={inputCls} rows={4} required minLength={10} maxLength={1000} value={f.description}
                   onChange={(e) => setF({ ...f, description: e.target.value })}
                   placeholder="e.g. I can't get my FastAPI backend running locally - it crashes on startup." />
        </Field>
        <Button disabled={busy}>{busy ? "Sending…" : "Request a mentor"}</Button>
      </form>
    </Card>
  );
}

export function StudentMentoring() {
  const [rows, setRows] = useState([]);
  const { error, run } = useAction();
  const load = () => run(async () => setRows(await api("/api/mentoring/requests/mine")));
  useEffect(() => { load(); }, []);
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <SubmitForm />
      <h2 className="text-lg font-semibold">My requests</h2>
      <Alert>{error}</Alert>
      {rows.length === 0 && <Card>No requests yet.</Card>}
      {rows.map((r) => <RequestCard key={r.id} r={r} />)}
    </div>
  );
}

function RespondBox({ r, onDone }) {
  const [status, setStatus] = useState("In Progress");
  const [response, setResponse] = useState(r.response || "");
  const { busy, error, run } = useAction();
  const submit = (e) => {
    e.preventDefault();
    run(async () => { await api(`/api/mentoring/requests/${r.id}/respond`, { method: "POST", json: { status, response } }); onDone(); });
  };
  return (
    <form onSubmit={submit} className="mt-3 space-y-2 border-t pt-3">
      <Alert>{error}</Alert>
      <textarea className={inputCls} rows={2} maxLength={1500} value={response} onChange={(e) => setResponse(e.target.value)} placeholder="Write your reply…" />
      <div className="flex gap-2">
        <select className={`${inputCls} w-40`} value={status} onChange={(e) => setStatus(e.target.value)}>
          <option>In Progress</option><option>Resolved</option>
        </select>
        <Button disabled={busy}>Save reply</Button>
      </div>
    </form>
  );
}

export function StaffMentoring() {
  const [rows, setRows] = useState([]);
  const { error, run } = useAction();
  const load = () => run(async () => setRows(await api("/api/mentoring/assigned")));
  useEffect(() => { load(); }, []);
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h2 className="text-lg font-semibold">🧑‍🏫 Students assigned to me</h2>
      <Alert>{error}</Alert>
      {rows.length === 0 && <Card>No one is waiting on you right now.</Card>}
      {rows.map((r) => (
        <RequestCard key={r.id} r={r}>
          {r.status !== "Resolved" && <RespondBox r={r} onDone={load} />}
        </RequestCard>
      ))}
    </div>
  );
}

export default function Mentoring() {
  const { user } = useAuth();
  return user.role === "student" ? <StudentMentoring /> : <StaffMentoring />;
}
