"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, DiscussionItem, Project } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";

export default function DiscussionsPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [selectedProject, setSelectedProject] = useState<string>("");
  const [discussions, setDiscussions] = useState<DiscussionItem[]>([]);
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
    apiRequest<DiscussionItem[]>(`/projects/${selectedProject}/discussions`, {}, token)
      .then(setDiscussions)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load Discussions"));
  }, [token, selectedProject]);

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-semibold text-slate-900">Discussions</h1>
            <p className="text-sm text-slate-500 mt-1">
              Start a new voice or text Discussion or review your private Discussion history.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <select
              aria-label="Select project"
              value={selectedProject}
              onChange={(e) => setSelectedProject(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <Link
              href="/discussions/new"
              className="rounded-lg bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700"
            >
              Start New Discussion
            </Link>
          </div>
        </div>

        {error && <ErrorState message={error} />}

        {loading ? (
          <LoadingState />
        ) : discussions.length === 0 ? (
          <EmptyState
            title="No Discussions yet"
            description="Discussions require explicit consent before recording or transcript persistence."
          />
        ) : (
          <div className="bg-white rounded-xl border border-slate-200 divide-y divide-slate-100">
            {discussions.map((d) => (
              <Link
                key={d.id}
                href={`/discussions/${d.id}?projectId=${d.project_id}`}
                className="p-4 flex items-center justify-between hover:bg-slate-50"
              >
                <div>
                  <p className="text-sm font-medium text-slate-900">
                    {d.mode} Discussion
                  </p>
                  <p className="text-xs text-slate-500">
                    Created {new Date(d.created_at).toLocaleString()}
                  </p>
                </div>
                <StatusBadge status={d.status} />
              </Link>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
