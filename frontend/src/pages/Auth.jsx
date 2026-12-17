import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../auth.jsx";
import { Alert, Button, Card, Field, inputCls, useAction } from "../ui.jsx";

export function Login() {
  const { login } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ email: "", password: "" });
  const { busy, error, run } = useAction();
  const submit = (e) => { e.preventDefault(); run(async () => { await login(f.email, f.password); nav("/"); }); };
  return (
    <Card title="Log in" className="mx-auto max-w-md">
      <Alert>{error}</Alert>
      <form onSubmit={submit}>
        <Field label="Email"><input className={inputCls} type="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></Field>
        <Field label="Password"><input className={inputCls} type="password" required value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>
        <Button disabled={busy} className="w-full">{busy ? "Signing in…" : "Log in"}</Button>
      </form>
      <p className="mt-3 text-sm text-slate-500">New here? <Link className="text-indigo-700 underline" to="/register">Create an account</Link></p>
    </Card>
  );
}

export function Register() {
  const { register } = useAuth();
  const nav = useNavigate();
  const [f, setF] = useState({ name: "", email: "", password: "" });
  const { busy, error, run } = useAction();
  const submit = (e) => { e.preventDefault(); run(async () => { await register(f.name, f.email, f.password); nav("/"); }); };
  return (
    <Card title="Create your student account" className="mx-auto max-w-md">
      <Alert>{error}</Alert>
      <form onSubmit={submit}>
        <Field label="Full name"><input className={inputCls} required maxLength={80} value={f.name} onChange={(e) => setF({ ...f, name: e.target.value })} /></Field>
        <Field label="Email"><input className={inputCls} type="email" required value={f.email} onChange={(e) => setF({ ...f, email: e.target.value })} /></Field>
        <Field label="Password (8+ characters, letters and digits)"><input className={inputCls} type="password" required minLength={8} maxLength={72} value={f.password} onChange={(e) => setF({ ...f, password: e.target.value })} /></Field>
        <Button disabled={busy} className="w-full">{busy ? "Creating…" : "Register"}</Button>
      </form>
      <p className="mt-3 text-sm text-slate-500">Already registered? <Link className="text-indigo-700 underline" to="/login">Log in</Link></p>
    </Card>
  );
}
