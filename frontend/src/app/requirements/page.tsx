"use client";

import React, { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { DemoBadge, StatusBadge } from "@/components/StatusBadge";

interface ReqItem {
  id: string;
  req_code: string;
  info_type: string;
  epistemic_status: string;
  title: string;
  description: string;
  priority: string | null;
}

export default function RequirementsPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState("");
  const [reqs, setReqs] = useState<ReqItem[]>([]);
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
    apiRequest<ReqItem[]>(`/projects/${selectedProject}/requirements`, {}, token)
      .then(setReqs)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load requirements"))
      .finally(() => setLoading(false));
  }, [token, selectedProject]);

  const currentProject = projects.find((p) => p.id === selectedProject);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <h1 className="text-2xl font-bold text-[#0F172A]">Requirements Dashboard</h1>
              {currentProject?.name.includes("[DEMO]") && <DemoBadge />}
            </div>
            <p className="text-sm text-[#64748B] mt-1">
              Extracted functional/non-functional requirements with epistemic status.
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
        ) : reqs.length === 0 ? (
          <EmptyState
            title="No requirements extracted yet"
            description="Load Demo Data from the Dashboard or complete a consented Discussion."
          />
        ) : (
          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-[#64748B]">
                <tr>
                  <th className="px-4 py-3">ID</th>
                  <th className="px-4 py-3">Title &amp; Description</th>
                  <th className="px-4 py-3">Category</th>
                  <th className="px-4 py-3">Priority</th>
                  <th className="px-4 py-3">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {reqs.map((r) => (
                  <tr key={r.id} className="hover:bg-slate-50">
                    <td className="px-4 py-3 font-mono text-xs font-semibold text-[#2563EB]">
                      {r.req_code}
                    </td>
                    <td className="px-4 py-3">
                      <p className="font-semibold text-[#0F172A]">{r.title}</p>
                      <p className="text-xs text-[#64748B] mt-0.5">{r.description}</p>
                    </td>
                    <td className="px-4 py-3 text-xs text-[#64748B]">
                      {r.info_type.replace(/_/g, " ")}
                    </td>
                    <td className="px-4 py-3 text-xs font-medium">{r.priority || "—"}</td>
                    <td className="px-4 py-3">
                      <StatusBadge status={r.epistemic_status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
