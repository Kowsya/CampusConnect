import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Alert, Badge, Button, Card, useAction } from "../ui.jsx";

export function NoteView({ note }) {
  return (
    <Card>
      <div className="mb-2 flex flex-wrap items-center gap-2"><h3 className="font-semibold">📄 {note.filename}</h3><Badge>{note.pages} page(s)</Badge><Badge tone="blue">{note.provider}</Badge></div>
      <h4 className="mt-3 text-sm font-semibold text-slate-500">SHORT SUMMARY</h4>
      <p className="text-sm leading-relaxed">{note.summary}</p>
      <h4 className="mt-3 text-sm font-semibold text-slate-500">IMPORTANT POINTS</h4>
      <ul className="list-disc space-y-1 pl-5 text-sm">{note.important_points.map((p, i) => <li key={i}>{p}</li>)}</ul>
      <h4 className="mt-3 text-sm font-semibold text-slate-500">KEYWORDS</h4>
      <div className="mt-1 flex flex-wrap gap-2">{note.keywords.map((k, i) => <Badge key={i} tone="green">{k}</Badge>)}</div>
    </Card>
  );
}

export function UploadPdf() {
  const [file, setFile] = useState(null);
  const [note, setNote] = useState(null);
  const { busy, error, run } = useAction();
  const submit = (e) => {
    e.preventDefault();
    if (!file) return;
    const form = new FormData();
    form.append("file", file);
    run(async () => setNote(await api("/api/study/upload", { method: "POST", form })));
  };
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Card title="📚 Upload lecture PDF → short notes">
        <Alert>{error}</Alert>
        <form onSubmit={submit} className="flex flex-wrap items-center gap-3">
          <input type="file" accept="application/pdf,.pdf" onChange={(e) => setFile(e.target.files[0] || null)} className="text-sm" />
          <Button disabled={busy || !file}>{busy ? "Generating notes…" : "Upload & summarize"}</Button>
        </form>
        <p className="mt-2 text-xs text-slate-500">PDF only, up to 10 MB. Your file is processed in memory and not stored - only the generated notes are saved. <Link className="text-indigo-700 underline" to="/study/notes">My notes</Link></p>
      </Card>
      {note && <NoteView note={note} />}
    </div>
  );
}

export function MyNotes() {
  const [notes, setNotes] = useState([]);
  const { error, run } = useAction();
  useEffect(() => { run(async () => setNotes(await api("/api/study/documents"))); }, []);
  return (
    <div className="mx-auto max-w-2xl space-y-4">
      <Alert>{error}</Alert>
      {notes.length === 0 && <Card>No notes yet. <Link className="text-indigo-700 underline" to="/study">Upload a PDF</Link></Card>}
      {notes.map((n) => <NoteView key={n.id} note={n} />)}
    </div>
  );
}
