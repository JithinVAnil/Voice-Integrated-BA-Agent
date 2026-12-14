"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import {
  ArrowRight,
  CheckCircle2,
  Database,
  FolderKanban,
  Mic,
  Plus,
  RotateCcw,
  ShieldCheck,
} from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project } from "@/lib/api";
import { CardSkeleton, EmptyState, ErrorState } from "@/components/StateViews";
import { DemoBadge, StatusBadge } from "@/components/StatusBadge";

interface ProjectOverview {
  stakeholders: number;
  discussions: number;
  requirements_total: number;
  approved: number;
  confirmed: number;
  unconfirmed: number;
  conflicting: number;
}

export default function DashboardPage() {
  const { token, user } = useAuth();
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProjectId, setSelectedProjectId] = useState("");
  const [overview, setOverview] = useState<ProjectOverview | null>(null);
  const [loading, setLoading] = useState(true);
  const [seeding, setSeeding] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const loadDashboard = async () => {
    if (!token) return;
    setLoading(true);
    setError(null);
    try {
      const list = await apiRequest<Project[]>("/projects", {}, token);
      setProjects(list);
      if (list.length > 0) {
        const targetId = selectedProjectId || list[0].id;
        setSelectedProjectId(targetId);
        const ov = await apiRequest<ProjectOverview>(`/projects/${targetId}/overview`, {}, token);
        setOverview(ov);
      } else {
        setOverview(null);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, [token]);

  const handleSeedDemo = async () => {
    if (!token) return;
    setSeeding(true);
    try {
      await apiRequest("/demo/seed", { method: "POST" }, token);
      await loadDashboard();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load demo data");
    } finally {
      setSeeding(false);
    }
  };

  const handleResetDemo = async () => {
    if (!token) return;
    setSeeding(true);
    try {
      await apiRequest("/demo/reset", { method: "POST" }, token);
      setSelectedProjectId("");
      await loadDashboard();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to reset demo data");
    } finally {
      setSeeding(false);
    }
  };

  const activeCount = projects.filter((p) => p.status === "ACTIVE").length;

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Voice-First AI Hero Section */}
        <div className="relative overflow-hidden bg-gradient-to-br from-[#0B1730] via-[#102447] to-[#132E59] text-white rounded-2xl p-6 md:p-8 shadow-md">
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-center">
            <div className="lg:col-span-8 space-y-4">
              <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-white/10 border border-white/15 text-xs font-medium text-[#06B6D4]">
                Autonomous AI Voice Business Analyst
              </div>
              <h1 className="text-2xl md:text-3xl font-bold tracking-tight">
                Welcome back{user ? `, ${user.full_name}` : ""}
              </h1>
              <p className="text-sm text-slate-300 max-w-2xl">
                <span className="font-semibold text-white">Voice-Integrated_BA-Agent</span>{" "}
                — Transforming Business Conversations into Actionable Requirements.
              </p>

              {/* Project Selection + Start Voice Discussion */}
              <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-3 pt-2">
                {projects.length > 0 && (
                  <select
                    aria-label="Select project for Voice Discussion"
                    value={selectedProjectId}
                    onChange={(e) => setSelectedProjectId(e.target.value)}
                    className="rounded-xl bg-white/10 border border-white/20 text-white px-3.5 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-[#06B6D4]"
                  >
                    {projects.map((p) => (
                      <option key={p.id} value={p.id} className="text-[#0F172A]">
                        {p.name}
                      </option>
                    ))}
                  </select>
                )}
                <button
                  type="button"
                  onClick={() =>
                    router.push(
                      selectedProjectId
                        ? `/discussions/new?projectId=${selectedProjectId}`
                        : "/discussions/new"
                    )
                  }
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-[#2563EB] to-[#06B6D4] hover:opacity-95 px-5 py-2.5 text-sm font-semibold shadow-lg transition-all"
                >
                  <Mic className="w-4 h-4" />
                  Start Voice Discussion
                </button>
                <button
                  type="button"
                  onClick={handleSeedDemo}
                  disabled={seeding}
                  className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#14B8A6] hover:bg-teal-400 text-[#0B1730] px-4 py-2.5 text-sm font-semibold transition-colors disabled:opacity-50"
                >
                  <Database className="w-4 h-4" />
                  {seeding ? "Working..." : "Load Demo Data (EMS)"}
                </button>
                <button
                  type="button"
                  onClick={handleResetDemo}
                  disabled={seeding}
                  className="inline-flex items-center justify-center gap-1.5 rounded-xl bg-white/10 hover:bg-white/20 px-3.5 py-2.5 text-sm font-medium transition-colors"
                >
                  <RotateCcw className="w-4 h-4" />
                  Reset Demo
                </button>
              </div>
            </div>

            {/* Animated AI Voice Orb */}
            <div className="lg:col-span-4 flex flex-col items-center justify-center py-4">
              <div className="w-32 h-32 rounded-full bg-gradient-to-tr from-[#2563EB] via-[#06B6D4] to-[#14B8A6] flex items-center justify-center animate-orb">
                <div className="w-24 h-24 rounded-full bg-[#0B1730]/80 backdrop-blur-sm flex items-center justify-center border border-white/20">
                  <Mic className="w-9 h-9 text-[#06B6D4]" />
                </div>
              </div>
              <span className="mt-3 text-xs font-medium text-[#14B8A6]">
                Voice Agent Ready
              </span>
            </div>
          </div>
        </div>

        {/* Real Backend Statistics */}
        {loading ? (
          <CardSkeleton count={4} />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold text-[#64748B] uppercase">Total Projects</p>
                <FolderKanban className="w-5 h-5 text-[#2563EB]" />
              </div>
              <p className="text-3xl font-bold text-[#0F172A] mt-2">{projects.length}</p>
              <p className="text-xs text-[#64748B] mt-1">{activeCount} active</p>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold text-[#64748B] uppercase">Stakeholders</p>
                <CheckCircle2 className="w-5 h-5 text-[#14B8A6]" />
              </div>
              <p className="text-3xl font-bold text-[#0F172A] mt-2">
                {overview?.stakeholders ?? 0}
              </p>
              <p className="text-xs text-[#64748B] mt-1">
                {overview?.discussions ?? 0} Voice Discussions
              </p>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold text-[#64748B] uppercase">Requirements</p>
                <Plus className="w-5 h-5 text-[#2563EB]" />
              </div>
              <p className="text-3xl font-bold text-[#0F172A] mt-2">
                {overview?.requirements_total ?? 0}
              </p>
              <p className="text-xs text-[#64748B] mt-1">
                {overview?.approved ?? 0} approved &bull; {overview?.unconfirmed ?? 0} pending
              </p>
            </div>

            <div className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
              <div className="flex items-center justify-between">
                <p className="text-xs font-semibold text-[#64748B] uppercase">Governance</p>
                <ShieldCheck className="w-5 h-5 text-[#14B8A6]" />
              </div>
              <p className="text-base font-semibold text-emerald-700 mt-3">
                Consent &amp; RBAC Active
              </p>
              <p className="text-xs text-[#64748B] mt-1">
                {overview?.conflicting ?? 0} conflicting items
              </p>
            </div>
          </div>
        )}

        {/* Recent Projects */}
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-semibold text-[#0F172A]">Recent Projects</h2>
            <Link
              href="/projects"
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#2563EB] hover:underline"
            >
              View all <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {error ? (
            <ErrorState message={error} />
          ) : projects.length === 0 ? (
            <EmptyState
              title="No projects yet"
              description="Click 'Load Demo Data (EMS)' above or create a new project."
            />
          ) : (
            <div className="divide-y divide-slate-100">
              {projects.slice(0, 5).map((p) => (
                <Link
                  key={p.id}
                  href={`/projects/${p.id}`}
                  className="py-3.5 flex items-center justify-between hover:bg-slate-50 px-2 rounded-xl transition-colors"
                >
                  <div>
                    <div className="flex items-center gap-2">
                      <p className="text-sm font-semibold text-[#0F172A]">{p.name}</p>
                      {p.name.includes("[DEMO]") && <DemoBadge />}
                    </div>
                    <p className="text-xs text-[#64748B] mt-0.5">
                      {p.description || "No description provided"}
                    </p>
                  </div>
                  <StatusBadge status={p.status} />
                </Link>
              ))}
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
