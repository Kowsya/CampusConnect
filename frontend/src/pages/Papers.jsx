import { useEffect, useState } from "react";
import { api, apiOpenFile } from "../api.js";
import { useAuth } from "../auth.jsx";
import { Alert, Badge, Button, Card, Field, inputCls, useAction } from "../ui.jsx";

const PROGRAMS = ["MSc AI", "MCA", "MSc Data Science", "MBA", "Other"];

function UploadForm({ onUploaded }) {
  const [f, setF] = useState({ program: "MSc AI", subject: "", semester: "", title: "" });
  const [file, setFile] = useState(null);
  const { busy, error, ok, setOk, run } = useAction();
  const submit = (e) => {
    e.preventDefault();
    if (!file) return;
    const form = new FormData();
    Object.entries(f).forEach(([k, v]) => form.append(k, v));
    form.append("file", file);
    run(async () => {
      await api("/api/papers/upload", { method: "POST", form });
      setOk("Uploaded! It now appears in its program folder below.");
      setF({ ...f, subject: "", title: "" });
      setFile(null);
      onUploaded();
    });
  };
  return (
    <Card title="📄 Upload a question paper">
      <Alert>{error}</Alert><Alert kind="ok">{ok}</Alert>
      <form onSubmit={submit}>
        <div className="grid grid-cols-2 gap-3">
          <Field label="Program (folder)">
            <select className={inputCls} value={f.program} onChange={(e) => setF({ ...f, program: e.target.value })}>
              {PROGRAMS.map((p) => <option key={p}>{p}</option>)}
            </select>
          </Field>
          <Field label="Semester (optional)"><input className={inputCls} maxLength={20} value={f.semester} onChange={(e) => setF({ ...f, semester: e.target.value })} placeholder="Sem 1" /></Field>
        </div>
        <Field label="Subject"><input className={inputCls} required minLength={2} maxLength={100} value={f.subject} onChange={(e) => setF({ ...f, subject: e.target.value })} placeholder="Machine Learning" /></Field>
        <Field label="Title"><input className={inputCls} required minLength={2} maxLength={150} value={f.title} onChange={(e) => setF({ ...f, title: e.target.value })} placeholder="End Semester 2025" /></Field>
        <Field label="PDF file (max 15 MB)"><input type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files[0] || null)} className="text-sm" /></Field>
        <Button disabled={busy || !file}>{busy ? "Uploading…" : "Upload"}</Button>
      </form>
    </Card>
  );
}

export default function Papers() {
  const { user } = useAuth();
  const [folder, setFolder] = useState("MSc AI");
  const [papers, setPapers] = useState([]);
  const { error, run } = useAction();
  const dl = useAction();

  const load = () => run(async () => setPapers(await api("/api/papers", { params: { program: folder } })));
  useEffect(() => { load(); }, [folder]);

  const remove = (id) => run(async () => { await api(`/api/papers/${id}`, { method: "DELETE" }); load(); });
  const open = (id) => dl.run(() => apiOpenFile(`/api/papers/${id}/download`));

  return (
    <div className="mx-auto max-w-3xl space-y-4">
      <UploadForm onUploaded={load} />
      <div className="flex flex-wrap gap-2">
        {PROGRAMS.map((p) => (
          <button key={p} onClick={() => setFolder(p)} className={`rounded-full px-3 py-1 text-sm ${folder === p ? "bg-indigo-600 text-white" : "bg-slate-100 text-slate-600"}`}>📁 {p}</button>
        ))}
      </div>
      <Alert>{error}</Alert><Alert>{dl.error}</Alert>
      {papers.length === 0 && <Card>No question papers in {folder} yet - be the first to upload one.</Card>}
      {papers.map((p) => (
        <Card key={p.id}>
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <div className="font-semibold">{p.title} <Badge>{p.subject}</Badge>{p.semester && <Badge tone="blue">{p.semester}</Badge>}</div>
              <div className="text-xs text-slate-500">Uploaded by {p.uploaded_by} · {(p.size_bytes / 1024).toFixed(0)} KB</div>
            </div>
            <div className="flex gap-2">
              <Button onClick={() => open(p.id)} disabled={dl.busy}>Open</Button>
              {(p.uploaded_by === user.name || user.role === "admin") && <Button variant="danger" onClick={() => remove(p.id)}>Delete</Button>}
            </div>
          </div>
        </Card>
      ))}
    </div>
  );
}
