import { useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Alert, Badge, Button, Card, Field, inputCls, Stars, statusTone, useAction } from "../ui.jsx";

const CATEGORIES = ["Academic", "Infrastructure", "Hostel", "Transport", "Facilities", "Harassment", "Other"];

export function SubmitComplaint() {
  const [f, setF] = useState({ category: "Academic", description: "" });
  const [code, setCode] = useState("");
  const { busy, error, run } = useAction();
  const submit = (e) => { e.preventDefault(); run(async () => { const r = await api("/api/voice/complaints", { method: "POST", json: f }); setCode(r.tracking_code); setF({ ...f, description: "" }); }); };
  return (
    <div className="mx-auto max-w-xl space-y-4">
      <Card title="🔒 Submit an anonymous complaint">
        <p className="mb-3 rounded-lg bg-indigo-50 p-3 text-sm text-indigo-800">Your identity is not stored with the complaint and is never shown to administrators. You need to be logged in only to prevent spam.</p>
        <Alert>{error}</Alert>
        {code && (
          <div className="mb-3 rounded-lg bg-emerald-50 p-4 text-sm text-emerald-900">
            <p className="font-semibold">Complaint submitted. Save your tracking code now:</p>
            <p className="my-2 select-all rounded bg-white px-3 py-2 font-mono text-lg tracking-wider">{code}</p>
            <p>We cannot recover it for you - that is what keeps you anonymous. <Link className="underline" to="/voice/track">Track a complaint →</Link></p>
          </div>
        )}
        <form onSubmit={submit}>
          <Field label="Category"><select className={inputCls} value={f.category} onChange={(e) => setF({ ...f, category: e.target.value })}>{CATEGORIES.map((c) => <option key={c}>{c}</option>)}</select></Field>
          <Field label="Complaint (10–2000 characters)"><textarea className={inputCls} rows={5} required minLength={10} maxLength={2000} value={f.description} onChange={(e) => setF({ ...f, description: e.target.value })} placeholder="The projector in Lab 2 has not been working for the past two weeks." /></Field>
          <Button disabled={busy}>{busy ? "Submitting…" : "Submit anonymously"}</Button>
        </form>
      </Card>
    </div>
  );
}

export function TrackComplaint() {
  const [code, setCode] = useState("");
  const [res, setRes] = useState(null);
  const { busy, error, run } = useAction();
  const submit = (e) => { e.preventDefault(); setRes(null); run(async () => setRes(await api(`/api/voice/complaints/track/${encodeURIComponent(code.trim())}`))); };
  return (
    <Card title="Track a complaint" className="mx-auto max-w-xl">
      <Alert>{error}</Alert>
      <form onSubmit={submit} className="flex gap-2">
        <input className={inputCls} required placeholder="ANON-XXXX-XXXX-XXXX" value={code} onChange={(e) => setCode(e.target.value)} />
        <Button disabled={busy}>Check</Button>
      </form>
      {res && (
        <div className="mt-4 rounded-lg bg-slate-50 p-4 text-sm">
          <p>Reference #{res.reference} · {res.category} · filed {res.created_on}</p>
          <p className="mt-1">Status: <Badge tone={statusTone(res.status)}>{res.status}</Badge></p>
          {res.admin_note && <p className="mt-2 text-slate-600">Note from administration: {res.admin_note}</p>}
        </div>
      )}
    </Card>
  );
}

const ASPECTS = [["clarity", "Clarity"], ["pace", "Teaching pace"], ["examples", "Examples"], ["practical", "Practical content"]];

export function Feedback() {
  const [f, setF] = useState({ course: "", lecture_topic: "", overall: 4, clarity: 4, pace: 4, examples: 4, practical: 4, what_clear: "", what_improve: "" });
  const { busy, error, ok, setOk, run } = useAction();
  const submit = (e) => { e.preventDefault(); run(async () => { await api("/api/voice/feedback", { method: "POST", json: f }); setOk("Thank you! Your feedback is anonymous."); }); };
  return (
    <Card title="📝 Lecture feedback (anonymous)" className="mx-auto max-w-xl">
      <Alert>{error}</Alert><Alert kind="ok">{ok}</Alert>
      <form onSubmit={submit}>
        <Field label="Course / subject"><input className={inputCls} required minLength={2} maxLength={100} value={f.course} onChange={(e) => setF({ ...f, course: e.target.value })} placeholder="Machine Learning" /></Field>
        <Field label="Lecture topic (optional)"><input className={inputCls} maxLength={150} value={f.lecture_topic} onChange={(e) => setF({ ...f, lecture_topic: e.target.value })} /></Field>
        <div className="mb-3"><div className="text-sm font-medium">Overall rating</div><Stars value={f.overall} onChange={(n) => setF({ ...f, overall: n })} /></div>
        <div className="mb-3 grid grid-cols-2 gap-3">{ASPECTS.map(([k, label]) => <div key={k}><div className="text-sm font-medium">{label}</div><Stars value={f[k]} onChange={(n) => setF({ ...f, [k]: n })} /></div>)}</div>
        <Field label="What was clear?"><textarea className={inputCls} rows={2} maxLength={1000} value={f.what_clear} onChange={(e) => setF({ ...f, what_clear: e.target.value })} /></Field>
        <Field label="What can improve?"><textarea className={inputCls} rows={2} maxLength={1000} value={f.what_improve} onChange={(e) => setF({ ...f, what_improve: e.target.value })} /></Field>
        <Button disabled={busy}>{busy ? "Sending…" : "Submit feedback"}</Button>
      </form>
    </Card>
  );
}
