import { Link } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { Card } from "../ui.jsx";

const MODULES = [
  { icon: "🚗", title: "Travel", desc: "Share rides to campus with students on your route.", links: [["Find a ride", "/carpool"], ["Offer a ride", "/carpool/offer"], ["My rides & requests", "/carpool/mine"]] },
  { icon: "🔒", title: "Student Voice", desc: "Report concerns and rate lectures - anonymously.", links: [["Submit a complaint", "/voice"], ["Track a complaint", "/voice/track"], ["Lecture feedback", "/voice/feedback"]] },
  { icon: "📚", title: "Study", desc: "Turn lecture PDFs into short notes and key points.", links: [["Upload a PDF", "/study"], ["My notes", "/study/notes"]] },
  { icon: "🧑‍🏫", title: "Mentoring", desc: "Stuck on something? Get matched with a mentor automatically.", links: [["Ask for help / view my requests", "/mentoring"]] },
  { icon: "📘", title: "Exams", desc: "Teachers share answer keys; students review their marks.", links: [["Open Exams", "/exams"]] },
  { icon: "📄", title: "Question Papers", desc: "A shared folder of past papers by program.", links: [["Browse / upload papers", "/papers"]] },
];

export default function Dashboard() {
  const { user } = useAuth();
  return (
    <>
      <h1 className="mb-4 text-2xl font-bold">Welcome, {user.name} 👋</h1>
      <div className="grid gap-4 md:grid-cols-3">
        {MODULES.map((m) => (
          <Card key={m.title}>
            <div className="text-3xl">{m.icon}</div>
            <h2 className="mt-1 text-lg font-semibold">{m.title}</h2>
            <p className="mb-3 text-sm text-slate-500">{m.desc}</p>
            <ul className="space-y-1 text-sm">{m.links.map(([t, to]) => <li key={to}><Link className="text-indigo-700 hover:underline" to={to}>→ {t}</Link></li>)}</ul>
          </Card>
        ))}
      </div>
    </>
  );
}
