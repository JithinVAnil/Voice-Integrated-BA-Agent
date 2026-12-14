"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { DemoBadge, StatusBadge } from "@/components/StatusBadge";

interface GapItem {
  id: string;
  issue_code: string;
  category: string;
  description: string;
  severity: string;
  clarification_question: string;
  status: string;
}

export default function GapsPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState("");
  const [gaps, setGaps] = useState<GapItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    apiRequest<Project[]>("/projects", {}, token)
      .then((list) => {
        setProjects(list);
        if (list.length > 0) setSelectedProject(list[0].id);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load projects"))
      .finally(() => setLoading(false));
  }, [token]);

  useEffect(() => {
    if (!token || !selectedProject) return;
    setLoading(true);
    apiRequest<GapItem[]>(`/projects/${selectedProject}/gaps`, {}, token)
      .then(setGaps)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load gaps"))
      .finally(() => setLoading(false));
  }, [token, selectedProject]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#0F172A]">Gaps &amp; Conflicts</h1>
            <p className="text-sm text-[#64748B] mt-1">
              Neutral tracking of missing details, ambiguities, and contradictory statements.
            </p>
          </div>
          {projects.length > 0 && (
            <select
              aria-label="Select project"
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
              className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>{p.name}</option>
              ))}
            </select>
          )}
        </div>

        {error && <ErrorState message={error} />}
        {loading ? (
          <LoadingState />
        ) : gaps.length === 0 ? (
          <EmptyState
            title="No open gaps or conflicts"
            description="Detected ambiguities and conflicting stakeholder statements will appear here."
          />
        ) : (
          <div className="space-y-3">
            {gaps.map((g) => (
              <div key={g.id} className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-2">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs font-semibold text-[#2563EB]">
                      {g.issue_code}
                    </span>
                    <span className="text-xs font-medium text-[#64748B]">
                      {g.category.replace(/_/g, " ")}
                    </span>
                    {g.description.includes("[DEMO]") && <DemoBadge />}
                  </div>
                  <StatusBadge status={g.status} />
                </div>
                <p className="text-sm font-medium text-[#0F172A]">{g.description}</p>
                <p className="text-xs text-[#64748B] bg-slate-50 p-2.5 rounded-lg border border-slate-100">
                  Clarification: {g.clarification_question}
                </p>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
