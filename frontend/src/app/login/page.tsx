"use client";

import React, { useState } from "react";
import { useRouter } from "next/navigation";
import {
  Bot,
  Eye,
  EyeOff,
  Loader2,
  MessageSquareText,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";
import { ErrorState } from "@/components/StateViews";

export default function LoginPage() {
  const { login, register } = useAuth();
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [email, setEmail] = useState("");
  const [fullName, setFullName] = useState("");
  const [password, setPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [rememberMe, setRememberMe] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      if (mode === "login") {
        await login(email, password);
      } else {
        await register(email, fullName, password);
      }
      router.push("/dashboard");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Authentication failed");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="min-h-screen grid grid-cols-1 lg:grid-cols-2 bg-[#F1F5F9]">
      {/* Left Section: Enterprise Branding & Illustration */}
      <div className="relative hidden lg:flex flex-col justify-between bg-[#0B1F3A] text-white p-12 overflow-hidden">
        <div className="absolute -top-24 -left-24 w-96 h-96 rounded-full bg-[#2563EB]/20 blur-3xl animate-pulse-slow" />
        <div className="absolute -bottom-24 -right-24 w-96 h-96 rounded-full bg-[#14B8A6]/20 blur-3xl animate-pulse-slow" />

        <div className="relative z-10 flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#2563EB] flex items-center justify-center shadow-lg">
            <Bot className="w-6 h-6 text-white" />
          </div>
          <div>
            <span className="font-bold text-lg tracking-tight block">
              Voice-Integrated_BA-Agent
            </span>
            <span className="text-xs text-[#14B8A6] font-medium">
              Powered by i-Connectresources
            </span>
          </div>
        </div>

        <div className="relative z-10 max-w-lg space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-[#14B8A6]">
            <Sparkles className="w-3.5 h-3.5" />
            Autonomous Business Analysis Platform
          </div>
          <h1 className="text-3xl font-bold leading-tight tracking-tight">
            Transforming Business Conversations into Actionable Requirements.
          </h1>
          <p className="text-sm text-slate-300 leading-relaxed">
            Conduct structured voice and text Discussions with stakeholders,
            autonomously classify roles, detect gaps and conflicts, and generate
            traceable Business Requirements Documents with strict consent governance.
          </p>

          {/* Abstract AI Conversation Illustration */}
          <div className="bg-white/5 border border-white/10 rounded-2xl p-5 space-y-3 backdrop-blur-sm">
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#2563EB]/30 flex items-center justify-center">
                <MessageSquareText className="w-4 h-4 text-[#14B8A6]" />
              </div>
              <div className="text-xs">
                <p className="font-semibold text-white">Autonomous Discussion Engine</p>
                <p className="text-slate-400">Role-aware questioning &amp; real-time extraction</p>
              </div>
            </div>
            <div className="flex items-center gap-3">
              <div className="w-8 h-8 rounded-lg bg-[#14B8A6]/20 flex items-center justify-center">
                <ShieldCheck className="w-4 h-4 text-[#14B8A6]" />
              </div>
              <div className="text-xs">
                <p className="font-semibold text-white">Consent &amp; Project Isolation</p>
                <p className="text-slate-400">Private Discussion history separated from shared knowledge</p>
              </div>
            </div>
          </div>
        </div>

        <div className="relative z-10 text-xs text-slate-400">
          Powered by i-Connectresources &bull; Enterprise AI Governance
        </div>
      </div>

      {/* Right Section: Login / Registration Card */}
      <div className="flex flex-col items-center justify-center p-6 sm:p-12">
        <div className="w-full max-w-md bg-white rounded-2xl shadow-sm border border-slate-200 p-8">
          <div className="lg:hidden mb-6 flex items-center gap-2.5">
            <div className="w-9 h-9 rounded-xl bg-[#0B1F3A] flex items-center justify-center">
              <Bot className="w-5 h-5 text-[#14B8A6]" />
            </div>
            <div>
              <p className="font-bold text-sm text-[#0F172A]">Voice-Integrated_BA-Agent</p>
              <p className="text-xs text-[#64748B]">Powered by i-Connectresources</p>
            </div>
          </div>

          <h2 className="text-2xl font-bold text-[#0F172A]">
            {mode === "login" ? "Sign in to your workspace" : "Create your account"}
          </h2>
          <p className="text-sm text-[#64748B] mt-1">
            {mode === "login"
              ? "Enter your work credentials to continue."
              : "Register to start managing projects and Discussions."}
          </p>

          {error && (
            <div className="mt-4">
              <ErrorState message={error} />
            </div>
          )}

          <form onSubmit={handleSubmit} className="mt-6 space-y-4">
            {mode === "register" && (
              <div>
                <label htmlFor="fullName" className="block text-sm font-medium text-[#0F172A]">
                  Full name
                </label>
                <input
                  id="fullName"
                  type="text"
                  required
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  placeholder="Jane Doe"
                  className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                />
              </div>
            )}

            <div>
              <label htmlFor="email" className="block text-sm font-medium text-[#0F172A]">
                Work email
              </label>
              <input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@company.com"
                className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
              />
            </div>

            <div>
              <label htmlFor="password" className="block text-sm font-medium text-[#0F172A]">
                Password
              </label>
              <div className="relative mt-1.5">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  required
                  minLength={8}
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="••••••••"
                  className="w-full rounded-xl border border-slate-300 px-3.5 py-2.5 pr-10 text-sm text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
                />
                <button
                  type="button"
                  onClick={() => setShowPassword(!showPassword)}
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  className="absolute right-3 top-1/2 -translate-y-1/2 text-[#64748B] hover:text-[#0F172A]"
                >
                  {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                </button>
              </div>
            </div>

            {mode === "login" && (
              <div className="flex items-center justify-between text-xs">
                <label className="flex items-center gap-2 text-[#64748B] cursor-pointer">
                  <input
                    type="checkbox"
                    checked={rememberMe}
                    onChange={(e) => setRememberMe(e.target.checked)}
                    className="rounded border-slate-300 text-[#2563EB]"
                  />
                  Remember me
                </label>
              </div>
            )}

            <button
              type="submit"
              disabled={submitting}
              className="w-full flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] text-white py-2.5 text-sm font-semibold hover:bg-blue-700 transition-colors disabled:opacity-50 shadow-sm"
            >
              {submitting && <Loader2 className="w-4 h-4 animate-spin" />}
              {submitting
                ? "Please wait..."
                : mode === "login"
                ? "Sign in"
                : "Create account"}
            </button>
          </form>

          <div className="mt-6 text-center text-sm text-[#64748B]">
            {mode === "login" ? (
              <>
                Need an account?{" "}
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setMode("register");
                  }}
                  className="text-[#2563EB] font-semibold hover:underline"
                >
                  Register
                </button>
              </>
            ) : (
              <>
                Already have an account?{" "}
                <button
                  type="button"
                  onClick={() => {
                    setError(null);
                    setMode("login");
                  }}
                  className="text-[#2563EB] font-semibold hover:underline"
                >
                  Sign in
                </button>
              </>
            )}
          </div>
        </div>
        <p className="mt-6 text-xs text-[#64748B]">
          Powered by i-Connectresources
        </p>
      </div>
    </div>
  );
}
