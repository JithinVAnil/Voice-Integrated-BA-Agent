"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project, Stakeholder } from "@/lib/api";
import { ErrorState, LoadingState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";

export default function ProjectDetailPage() {
  const { id } = useParams<{ id: string }>();
  const { token } = useAuth();
  const [project, setProject] = useState<Project | null>(null);
  const [stakeholders, setStakeholders] = useState<Stakeholder[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [shName, setShName] = useState("");
  const [shTitle, setShTitle] = useState("");

  const loadData = async () => {
    if (!token || !id) return;
    setLoading(true);
    try {
      const [proj, shList] = await Promise.all([
        apiRequest<Project>(`/projects/${id}`, {}, token),
        apiRequest<Stakeholder[]>(`/projects/${id}/stakeholders`, {}, token),
      ]);
      setProject(proj);
      setStakeholders(shList);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load project");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [token, id]);

  const handleAddStakeholder = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !id) return;
    try {
      await apiRequest(
        `/projects/${id}/stakeholders`,
        {
          method: "POST",
          body: JSON.stringify({ display_name: shName, job_title: shTitle || null }),
        },
        token
      );
      setShName("");
      setShTitle("");
      loadData();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to add stakeholder");
    }
  };

  const handleArchive = async () => {
    if (!token || !id) return;
    try {
      const updated = await apiRequest<Project>(
        `/projects/${id}/archive`,
        { method: "POST" },
        token
      );
      setProject(updated);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to archive project");
    }
  };

  return (
    <AppShell>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} />
      ) : !project ? (
        <ErrorState message="Project not found." />
      ) : (
        <div className="space-y-6">
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 bg-white p-6 rounded-xl border border-slate-200">
            <div>
              <div className="flex items-center gap-3">
                <h1 className="text-2xl font-semibold text-slate-900">{project.name}</h1>
                <StatusBadge status={project.status} />
              </div>
              <p className="text-sm text-slate-500 mt-1">
                {project.description || "No description"}
              </p>
            </div>
            {project.status !== "ARCHIVED" && (
              <button
                onClick={handleArchive}
                className="rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
              >
                Archive Project
              </button>
            )}
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
            <h2 className="text-base font-semibold text-slate-900">
              Stakeholders &amp; Conversational Roles
            </h2>
            <form onSubmit={handleAddStakeholder} className="grid grid-cols-1 md:grid-cols-3 gap-3">
              <input
                required
                value={shName}
                onChange={(e) => setShName(e.target.value)}
                placeholder="Stakeholder name"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <input
                value={shTitle}
                onChange={(e) => setShTitle(e.target.value)}
                placeholder="Job title (informational only)"
                className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
              />
              <button
                type="submit"
                className="rounded-lg bg-blue-600 text-white px-4 py-2 text-sm font-medium hover:bg-blue-700"
              >
                Add Stakeholder
              </button>
            </form>

            <div className="divide-y divide-slate-100">
              {stakeholders.map((s) => (
                <div key={s.id} className="py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                  <div>
                    <p className="text-sm font-medium text-slate-900">{s.display_name}</p>
                    <p className="text-xs text-slate-500">{s.job_title || "No title"}</p>
                  </div>
                  <div className="flex flex-wrap gap-1.5">
                    {s.roles.length === 0 ? (
                      <span className="text-xs text-slate-400">No roles confirmed yet</span>
                    ) : (
                      s.roles.map((r) => (
                        <StatusBadge key={r.id} status={r.role} />
                      ))
                    )}
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
