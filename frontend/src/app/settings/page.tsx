"use client";

import { useEffect, useState } from "react";
import { CheckCircle2, LogOut, Settings, Shield } from "lucide-react";
import { api } from "@/lib/api";
import type { AuthUser, HealthStatus } from "@/lib/types";

export default function SettingsPage() {
  const [user, setUser] = useState<AuthUser | null>(null);
  const [health, setHealth] = useState<HealthStatus | null>(null);
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("dispatcher@fieldpulse.ai");
  const [password, setPassword] = useState("FieldPulse2026!");
  const [fullName, setFullName] = useState("");
  const [organization, setOrganization] = useState("FieldPulse Metro Service Fleet");
  const [message, setMessage] = useState<string | null>(null);

  useEffect(() => {
    api.health().then(setHealth).catch(() => null);
    if (typeof window !== "undefined" && window.localStorage.getItem("fieldpulse_token")) {
      api.me().then(setUser).catch(() => setUser(null));
    }
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setMessage(null);
    try {
      const res =
        mode === "login"
          ? await api.login(email, password)
          : await api.register({ email, full_name: fullName, password, organization });
      window.localStorage.setItem("fieldpulse_token", res.access_token);
      setUser(res.user);
      setMessage("Authenticated successfully.");
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Authentication failed.");
    }
  };

  const logout = () => {
    window.localStorage.removeItem("fieldpulse_token");
    setUser(null);
  };

  return (
    <div className="p-6 lg:p-8 max-w-4xl mx-auto space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Settings className="w-5 h-5 text-amber-400" />
          <span>Account Authentication &amp; System Diagnostics</span>
        </h1>
        <p className="text-xs text-slate-400">
          JWT session authentication (Argon2id hashed) and live backend provider telemetry.
        </p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
        {/* Auth Card */}
        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-white">
            <Shield className="w-4 h-4 text-amber-400" />
            <span>Fleet Dispatcher Session</span>
          </div>

          {user ? (
            <div className="space-y-3 text-xs">
              <div className="rounded-lg bg-[#0b0e14] border border-emerald-500/30 p-3 space-y-1">
                <div className="text-emerald-400 font-semibold flex items-center gap-1.5">
                  <CheckCircle2 className="w-4 h-4" /> Signed in as {user.full_name}
                </div>
                <div className="text-slate-400 font-mono">{user.email}</div>
                <div className="text-slate-500">{user.organization} · Role: {user.role}</div>
              </div>
              <button
                onClick={logout}
                className="px-3.5 py-2 rounded-lg bg-[#0b0e14] border border-[#222b3d] text-xs text-slate-300 hover:text-red-400 inline-flex items-center gap-1.5"
              >
                <LogOut className="w-3.5 h-3.5" /> Sign Out
              </button>
            </div>
          ) : (
            <form onSubmit={handleSubmit} className="space-y-3">
              <div className="flex gap-2 text-xs">
                <button
                  type="button"
                  onClick={() => setMode("login")}
                  className={`px-3 py-1.5 rounded-lg ${
                    mode === "login" ? "bg-amber-500 text-slate-950 font-semibold" : "bg-[#0b0e14] text-slate-400"
                  }`}
                >
                  Sign In
                </button>
                <button
                  type="button"
                  onClick={() => setMode("register")}
                  className={`px-3 py-1.5 rounded-lg ${
                    mode === "register" ? "bg-amber-500 text-slate-950 font-semibold" : "bg-[#0b0e14] text-slate-400"
                  }`}
                >
                  Register
                </button>
              </div>

              {mode === "register" && (
                <>
                  <input
                    type="text"
                    required
                    value={fullName}
                    onChange={(e) => setFullName(e.target.value)}
                    placeholder="Full Name"
                    className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
                  />
                  <input
                    type="text"
                    value={organization}
                    onChange={(e) => setOrganization(e.target.value)}
                    placeholder="Organization"
                    className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
                  />
                </>
              )}

              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="Email"
                className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
              />
              <input
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Password"
                className="w-full bg-[#0b0e14] border border-[#222b3d] rounded-lg px-3 py-2 text-xs text-white"
              />
              <button
                type="submit"
                className="w-full py-2.5 rounded-lg bg-amber-500 hover:bg-amber-400 text-slate-950 font-semibold text-xs"
              >
                {mode === "login" ? "Sign In (Demo pre-filled)" : "Create Dispatcher Account"}
              </button>
              {message && <div className="text-xs text-amber-300">{message}</div>}
            </form>
          )}
        </div>

        {/* System Health */}
        <div className="rounded-xl border border-[#1b2230] bg-[#11151d] p-5 space-y-3 text-xs">
          <div className="text-sm font-bold text-white">Runtime Telemetry</div>
          {health ? (
            <div className="space-y-2 font-mono">
              <div className="flex justify-between border-b border-[#1b2230] pb-1.5">
                <span className="text-slate-400">Status</span>
                <span className="text-emerald-400 uppercase">{health.status}</span>
              </div>
              <div className="flex justify-between border-b border-[#1b2230] pb-1.5">
                <span className="text-slate-400">LLM Provider</span>
                <span className="text-amber-300">{health.llm_provider}</span>
              </div>
              <div className="flex justify-between border-b border-[#1b2230] pb-1.5">
                <span className="text-slate-400">Manuals / Clauses</span>
                <span className="text-white">
                  {health.manuals_indexed} / {health.chunks_indexed}
                </span>
              </div>
              <div className="flex justify-between">
                <span className="text-slate-400">Causal Graph</span>
                <span className="text-sky-300">
                  {health.graph_nodes} nodes · {health.graph_edges} edges
                </span>
              </div>
            </div>
          ) : (
            <div className="text-slate-500">Backend offline or unreachable.</div>
          )}
        </div>
      </div>
    </div>
  );
}
