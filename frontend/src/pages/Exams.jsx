import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Alert, Badge, Button, Card, Field, inputCls, useAction } from "../ui.jsx";

function CreateExamForm({ onCreated }) {
  const [mode, setMode] = useState("text");
  const [f, setF] = useState({ subject: "", title: "", max_marks: 100, answer_key_text: "" });
  const [file, setFile] = useState(null);
  const { busy, error, ok, setOk, run } = useAction();

  const submitText = (e) => {
    e.preventDefault();
    run(async () => {
      await api("/api/exams", { method: "POST", json: { ...f, max_marks: Number(f.max_marks) } });
      setOk("Exam created. You can now enter marks below.");
      setF({ subject: "", title: "", max_marks: 100, answer_key_text: "" });
      onCreated();
    });
  };

  const submitPdf = (e) => {
    e.preventDefault();
    if (!file) return;
    const form = new FormData();
    form.append("subject", f.subject);
    form.append("title", f.title);
    form.append("max_marks", String(f.max_marks));
    form.append("file", file);
    run(async () => {
      await api("/api/exams/from-pdf", { method: "POST", form });
      setOk("Exam created - answer key text extracted from your PDF.");
      setF({ subject: "", title: "", max_marks: 100, answer_key_text: "" });
      setFile(null);
      onCreated();
    });
  };

  return (
    <Card title="📘 Create an exam / upload an answer key">
      <Alert>{error}</Alert><Alert kind="ok">{ok}</Alert>
      <div className="mb-3 flex gap-2 text-sm">
        <button type="button" onClick={() => setMode("text")} className={`rounded-md px-3 py-1 ${mode === "text" ? "bg-indigo-600 text-white" : "bg-slate-100"}`}>Paste answer key</button>
        <button type="button" onClick={() => setMode("pdf")} className={`rounded-md px-3 py-1 ${mode === "pdf" ? "bg-indigo-600 text-white" : "bg-slate-100"}`}>Upload PDF booklet</button>
      </div>
      <form onSubmit={mode === "text" ? submitText : submitPdf}>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Subject"><input className={inputCls} required minLength={2} value={f.subject} onChange={(e) => setF({ ...f, subject: e.target.value })} placeholder="AI Engineering" /></Field>
          <Field label="Exam / assignment title"><input className={inputCls} required minLength={2} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="Midterm" /></Field>
        </div>
        <Field label="Max marks"><input className={inputCls} type="number" min={1} max={1000} required value={f.max_marks} onChange={(e) => setF({ ...f, max_marks: e.target.value })} /></Field>
        {mode === "text" ? (
          <Field label="Answer key (model answers)"><textarea className={inputCls} rows={6} maxLength={20000} value={f.answer_key_text} onChange={(e) => setF({ ...f, answer_key_text: e.target.value })} placeholder="Q1: ... Q2: ..." /></Field>
        ) : (
          <Field label="Answer booklet PDF"><input type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files[0] || null)} className="text-sm" /></Field>
        )}
        <Button disabled={busy || (mode === "pdf" && !file)}>{busy ? "Saving…" : "Create exam"}</Button>
      </form>
    </Card>
  );
}

function MarksEntry({ exam }) {
  const [open, setOpen] = useState(false);
  const [rows, setRows] = useState([]);
  const [f, setF] = useState({ student_email: "", marks_obtained: "", remarks: "" });
  const { busy, error, ok, setOk, run } = useAction();

  const load = () => run(async () => setRows(await api(`/api/exams/${exam.id}/marks`)));
  const toggle = () => { setOpen(!open); if (!open) load(); };

  const addMark = (e) => {
    e.preventDefault();
    run(async () => {
      await api(`/api/exams/${exam.id}/marks`, { method: "POST", json: { ...f, marks_obtained: Number(f.marks_obtained) } });
      setOk(`Mark saved for ${f.student_email}`);
      setF({ student_email: "", marks_obtained: "", remarks: "" });
      load();
    });
  };

  return (
    <Card className="mb-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="font-semibold">{exam.title} <Badge>{exam.subject}</Badge></div>
          <div className="text-xs text-slate-500">Max marks: {exam.max_marks} · {exam.marks_entered} student(s) graded</div>
        </div>
        <Button variant="ghost" onClick={toggle}>{open ? "Hide" : "Enter marks"}</Button>
      </div>
      {open && (
        <div className="mt-3 border-t pt-3">
          <Alert>{error}</Alert><Alert kind="ok">{ok}</Alert>
          <form onSubmit={addMark} className="mb-3 grid grid-cols-4 gap-2">
            <input className={inputCls} type="email" required placeholder="student@campus.edu" value={f.student_email} onChange={(e) => setF({ ...f, student_email: e.target.value })} />
            <input className={inputCls} type="number" min={0} max={exam.max_marks} required placeholder="Marks" value={f.marks_obtained} onChange={(e) => setF({ ...f, marks_obtained: e.target.value })} />
            <input className={inputCls} placeholder="Remarks (optional)" maxLength={500} value={f.remarks} onChange={(e) => setF({ ...f, remarks: e.target.value })} />
            <Button disabled={busy}>Save</Button>
          </form>
          {rows.map((m) => (
            <div key={m.id} className="flex justify-between border-b py-1 text-sm last:border-0">
              <span>{m.student_name} ({m.student_email})</span>
              <span>{m.marks_obtained}/{exam.max_marks} {m.remarks && `· ${m.remarks}`}</span>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}

function StaffExams() {
  const [exams, setExams] = useState([]);
  const { error, run } = useAction();
  const load = () => run(async () => setExams(await api("/api/exams/mine")));
  useEffect(() => { load(); }, []);
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <CreateExamForm onCreated={load} />
      <h2 className="text-lg font-semibold">My exams</h2>
      <Alert>{error}</Alert>
      {exams.length === 0 && <Card>No exams created yet.</Card>}
      {exams.map((e) => <MarksEntry key={e.id} exam={e} />)}
    </div>
  );
}

function StudentMarks() {
  const [rows, setRows] = useState([]);
  const { error, run } = useAction();
  useEffect(() => { run(async () => setRows(await api("/api/exams/marks/mine"))); }, []);
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <h2 className="text-lg font-semibold">📘 My marks</h2>
      <Alert>{error}</Alert>
      {rows.length === 0 && <Card>No marks have been entered for you yet.</Card>}
      {rows.map((m) => (
        <Card key={m.id}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="font-semibold">{m.exam_title} <Badge>{m.exam_subject}</Badge></div>
            <Badge tone={m.marks_obtained / m.max_marks >= 0.5 ? "green" : "red"}>{m.marks_obtained} / {m.max_marks}</Badge>
          </div>
          {m.remarks && <p className="mt-1 text-sm text-slate-600">Remarks: {m.remarks}</p>}
          {m.answer_key_text && (
            <details className="mt-2 text-sm">
              <summary className="cursor-pointer text-indigo-700">Review answer key</summary>
              <p className="mt-1 whitespace-pre-wrap rounded-lg bg-slate-50 p-2">{m.answer_key_text}</p>
            </details>
          )}
        </Card>
      ))}
    </div>
  );
}

export default function Exams() {
  const { user } = useAuth();
  return user.role === "student" ? <StudentMarks /> : <StaffExams />;
}
