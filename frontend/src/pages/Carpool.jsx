import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api.js";
import { Alert, Badge, Button, Card, Field, inputCls, statusTone, useAction } from "../ui.jsx";

const today = () => new Date().toISOString().slice(0, 10);
const RideLine = ({ r }) => (
  <div>
    <div className="font-medium">{r.source} → {r.destination}</div>
    <div className="text-sm text-slate-500">{r.ride_date} · {r.ride_time.slice(0, 5)} · driver {r.driver_name} · {r.available_seats} seat(s) left</div>
  </div>
);

export function OfferRide() {
  const [f, setF] = useState({ source: "", destination: "", ride_date: today(), ride_time: "08:15", seats: 2 });
  const { busy, error, ok, setOk, run } = useAction();
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const submit = (e) => { e.preventDefault(); run(async () => { await api("/api/carpool/rides", { method: "POST", json: { ...f, seats: Number(f.seats) } }); setOk("Ride published! Students on your route can now request a seat."); }); };
  return (
    <Card title="🚗 Offer a ride" className="mx-auto max-w-lg">
      <Alert>{error}</Alert><Alert kind="ok">{ok}</Alert>
      <form onSubmit={submit}>
        <Field label="From"><input className={inputCls} required minLength={2} maxLength={100} value={f.source} onChange={set("source")} placeholder="Panaji" /></Field>
        <Field label="To"><input className={inputCls} required minLength={2} maxLength={100} value={f.destination} onChange={set("destination")} placeholder="Goa University" /></Field>
        <div className="grid grid-cols-3 gap-3">
          <Field label="Date"><input className={inputCls} type="date" min={today()} required value={f.ride_date} onChange={set("ride_date")} /></Field>
          <Field label="Time"><input className={inputCls} type="time" required value={f.ride_time} onChange={set("ride_time")} /></Field>
          <Field label="Seats"><input className={inputCls} type="number" min={1} max={8} required value={f.seats} onChange={set("seats")} /></Field>
        </div>
        <Button disabled={busy}>{busy ? "Publishing…" : "Publish ride"}</Button>
      </form>
    </Card>
  );
}

export function FindRide() {
  const [f, setF] = useState({ source: "", destination: "", ride_date: today(), ride_time: "08:00", seats: 1 });
  const [results, setResults] = useState(null);
  const search = useAction();
  const book = useAction();
  const set = (k) => (e) => setF({ ...f, [k]: e.target.value });
  const submit = (e) => { e.preventDefault(); search.run(async () => setResults(await api("/api/carpool/search", { params: f }))); };
  const request = (id) => book.run(async () => { await api(`/api/carpool/rides/${id}/request`, { method: "POST", json: { seats: Number(f.seats) } }); book.setOk("Request sent! Track it under “My rides & requests”."); });
  return (
    <div className="space-y-4">
      <Card title="🚗 Find a ride">
        <Alert>{search.error}</Alert>
        <form onSubmit={submit} className="grid gap-3 md:grid-cols-5">
          <Field label="From"><input className={inputCls} required minLength={2} value={f.source} onChange={set("source")} placeholder="Panaji" /></Field>
          <Field label="To"><input className={inputCls} required minLength={2} value={f.destination} onChange={set("destination")} placeholder="Goa University" /></Field>
          <Field label="Date"><input className={inputCls} type="date" min={today()} required value={f.ride_date} onChange={set("ride_date")} /></Field>
          <Field label="Preferred time"><input className={inputCls} type="time" required value={f.ride_time} onChange={set("ride_time")} /></Field>
          <Field label="Seats"><input className={inputCls} type="number" min={1} max={8} value={f.seats} onChange={set("seats")} /></Field>
          <div className="md:col-span-5"><Button disabled={search.busy}>{search.busy ? "Searching…" : "Find matches"}</Button> <Link className="ml-3 text-sm text-indigo-700 underline" to="/carpool/offer">or offer a ride</Link></div>
        </form>
      </Card>
      <Alert>{book.error}</Alert><Alert kind="ok">{book.ok}</Alert>
      {results && results.length === 0 && <Card>No compatible rides yet. Try a wider time or offer your own ride.</Card>}
      {results?.map(({ ride, score, breakdown }) => (
        <Card key={ride.id}>
          <div className="flex flex-wrap items-center justify-between gap-3">
            <RideLine r={ride} />
            <div className="flex items-center gap-3">
              <Badge tone={score >= 85 ? "green" : "amber"}>{score}% compatible</Badge>
              <Button onClick={() => request(ride.id)} disabled={book.busy}>Request seat</Button>
            </div>
          </div>
          <p className="mt-2 text-xs text-slate-500">Route {breakdown.route}/50 · Time {breakdown.time}/30 · Date {breakdown.date}/10 · Seats {breakdown.seats}/10</p>
        </Card>
      ))}
    </div>
  );
}

export function MyRides() {
  const [rides, setRides] = useState([]);
  const [reqs, setReqs] = useState([]);
  const a = useAction();
  const load = () => a.run(async () => { setRides(await api("/api/carpool/rides/mine")); setReqs(await api("/api/carpool/requests/mine")); });
  useEffect(() => { load(); }, []);
  const act = (path, json) => a.run(async () => { await api(path, { method: "POST", json }); await load(); });
  return (
    <div className="space-y-4">
      <Alert>{a.error}</Alert>
      <Card title="Rides I'm offering">
        {rides.length === 0 && <p className="text-sm text-slate-500">You haven't offered any rides.</p>}
        {rides.map((r) => (
          <div key={r.id} className="mb-4 border-b pb-3 last:border-0">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <RideLine r={r} /><div className="flex items-center gap-2"><Badge tone={statusTone(r.status)}>{r.status}</Badge>
                {r.status !== "cancelled" && <Button variant="ghost" onClick={() => act(`/api/carpool/rides/${r.id}/cancel`)}>Cancel ride</Button>}</div>
            </div>
            {r.requests.map((q) => (
              <div key={q.id} className="mt-2 flex flex-wrap items-center justify-between gap-2 rounded-lg bg-slate-50 px-3 py-2 text-sm">
                <span>{q.passenger_name} wants {q.seats} seat(s) <Badge tone={statusTone(q.status)}>{q.status}</Badge></span>
                {q.status === "pending" && <span className="flex gap-2"><Button onClick={() => act(`/api/carpool/requests/${q.id}/decision`, { accept: true })}>Accept</Button><Button variant="danger" onClick={() => act(`/api/carpool/requests/${q.id}/decision`, { accept: false })}>Reject</Button></span>}
                {q.status === "accepted" && <RateButton rideId={r.id} toUserId={q.passenger_id} />}
              </div>
            ))}
          </div>
        ))}
      </Card>
      <Card title="My seat requests">
        {reqs.length === 0 && <p className="text-sm text-slate-500">No requests yet.</p>}
        {reqs.map((q) => (
          <div key={q.id} className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b pb-3 last:border-0">
            <RideLine r={q.ride} />
            <div className="flex items-center gap-2"><Badge tone={statusTone(q.status)}>{q.status}</Badge>
              {["pending", "accepted"].includes(q.status) && <Button variant="ghost" onClick={() => act(`/api/carpool/requests/${q.id}/cancel`)}>Cancel</Button>}
              {q.status === "accepted" && <RateButton rideId={q.ride.id} toUserId={q.ride.driver_id} />}</div>
          </div>
        ))}
      </Card>
    </div>
  );
}

function RateButton({ rideId, toUserId }) {
  const [done, setDone] = useState(false);
  const a = useAction();
  if (done) return <span className="text-xs text-emerald-700">Thanks for rating!</span>;
  const rate = (n) => a.run(async () => { await api("/api/carpool/ratings", { method: "POST", json: { ride_id: rideId, to_user_id: toUserId, rating: n, review: "" } }); setDone(true); });
  return <span className="text-xs text-slate-500" title={a.error}>Rate: {[1, 2, 3, 4, 5].map((n) => <button key={n} className="text-amber-500" onClick={() => rate(n)}>★</button>)}</span>;
}
