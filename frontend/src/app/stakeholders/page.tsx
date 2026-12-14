"use client";

import React, { useEffect, useState } from "react";
import { Users } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project, Stakeholder } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";

export default function StakeholdersPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState("");
  const [stakeholders, setStakeholders] = useState<Stakeholder[]>([]);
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
    apiRequest<Stakeholder[]>(`/projects/${selectedProject}/stakeholders`, {}, token)
      .then(setStakeholders)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load stakeholders"))
      .finally(() => setLoading(false));
  }, [token, selectedProject]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-[#0F172A]">Stakeholder Management</h1>
            <p className="text-sm text-[#64748B] mt-1">
              Project-specific participants and their conversationally confirmed roles.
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
        ) : stakeholders.length === 0 ? (
          <EmptyState
            title="No stakeholders identified yet"
            description="Stakeholders are identified autonomously during Discussions or added from Project Details."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {stakeholders.map((s) => (
              <div
                key={s.id}
                className="bg-white p-5 rounded-2xl border border-slate-200 shadow-sm space-y-3"
              >
                <div className="flex items-start justify-between">
                  <div className="flex items-center gap-3">
                    <div className="w-10 h-10 rounded-full bg-[#0B1F3A] text-white flex items-center justify-center">
                      <Users className="w-5 h-5 text-[#14B8A6]" />
                    </div>
                    <div>
                      <h2 className="text-sm font-semibold text-[#0F172A]">{s.display_name}</h2>
                      <p className="text-xs text-[#64748B]">{s.job_title || "No designation"}</p>
                    </div>
                  </div>
                  {s.identified_autonomously && (
                    <span className="text-[11px] font-medium px-2 py-0.5 rounded-full bg-teal-50 text-teal-700 border border-teal-200">
                      AI Identified
                    </span>
                  )}
                </div>
                <div className="flex flex-wrap gap-1.5 pt-1">
                  {s.roles.length === 0 ? (
                    <span className="text-xs text-[#64748B]">Awaiting role confirmation</span>
                  ) : (
                    s.roles.map((r) => (
                      <StatusBadge key={r.id} status={r.role} />
                    ))
                  )}
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
