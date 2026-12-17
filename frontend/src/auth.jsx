import { createContext, useContext, useEffect, useState } from "react";
import { api, tokenStore } from "./api.js";

const Ctx = createContext(null);
export const useAuth = () => useContext(Ctx);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(!!tokenStore.get());

  useEffect(() => {
    if (!tokenStore.get()) return;
    api("/api/auth/me").then(setUser).catch(() => tokenStore.clear()).finally(() => setLoading(false));
  }, []);

  const start = ({ token, user }) => { tokenStore.set(token); setUser(user); };
  const login = async (email, password) => start(await api("/api/auth/login", { method: "POST", json: { email, password } }));
  const register = async (name, email, password) => start(await api("/api/auth/register", { method: "POST", json: { name, email, password } }));
  const logout = () => { tokenStore.clear(); setUser(null); };

  return <Ctx.Provider value={{ user, loading, login, register, logout }}>{children}</Ctx.Provider>;
}
