// Shared UI pieces. React escapes all text by default - we never use dangerouslySetInnerHTML.
import { useState } from "react";

export const Card = ({ title, children, className = "" }) => (
  <section className={`rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200 ${className}`}>
    {title && <h2 className="mb-3 text-lg font-semibold">{title}</h2>}
    {children}
  </section>
);

export const Field = ({ label, children }) => (
  <label className="mb-3 block text-sm font-medium text-slate-700">
    {label}
    <div className="mt-1 font-normal">{children}</div>
  </label>
);

export const inputCls = "w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-indigo-500 focus:outline-none focus:ring-1 focus:ring-indigo-500";

export const Button = ({ variant = "primary", className = "", ...p }) => {
  const styles = {
    primary: "bg-indigo-600 text-white hover:bg-indigo-700",
    ghost: "bg-slate-100 text-slate-700 hover:bg-slate-200",
    danger: "bg-rose-600 text-white hover:bg-rose-700",
  };
  return <button {...p} className={`rounded-lg px-4 py-2 text-sm font-medium disabled:opacity-50 ${styles[variant]} ${className}`} />;
};

export const Alert = ({ kind = "error", children }) =>
  children ? (
    <div className={`mb-3 rounded-lg px-3 py-2 text-sm ${kind === "error" ? "bg-rose-50 text-rose-700" : "bg-emerald-50 text-emerald-700"}`}>{children}</div>
  ) : null;

export const Badge = ({ children, tone = "slate" }) => {
  const tones = { slate: "bg-slate-100 text-slate-700", green: "bg-emerald-100 text-emerald-700", amber: "bg-amber-100 text-amber-700", red: "bg-rose-100 text-rose-700", blue: "bg-indigo-100 text-indigo-700" };
  return <span className={`rounded-full px-2 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
};

export const statusTone = (s) => ({ accepted: "green", open: "green", Resolved: "green", pending: "amber", Pending: "amber", "Under Review": "blue", full: "blue", rejected: "red", cancelled: "red", Rejected: "red" }[s] || "slate");

export const Stars = ({ value, onChange }) => (
  <div className="flex gap-1" role="radiogroup">
    {[1, 2, 3, 4, 5].map((n) => (
      <button type="button" key={n} onClick={() => onChange(n)} aria-label={`${n} star`} className={`text-2xl ${n <= value ? "text-amber-400" : "text-slate-300"}`}>★</button>
    ))}
  </div>
);

// small helper hook for async form actions
export function useAction() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [ok, setOk] = useState("");
  const run = async (fn) => {
    setBusy(true); setError(""); setOk("");
    try { return await fn(); } catch (e) { setError(e.message); } finally { setBusy(false); }
  };
  return { busy, error, ok, setOk, run };
}
