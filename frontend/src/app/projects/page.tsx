"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { Plus, Search } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project } from "@/lib/api";
import { CardSkeleton, EmptyState, ErrorState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";

export default function ProjectsPage() {
  const { token } = useAuth();
  const [projects, setProjects] = useState<Project[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [creating, setCreating] = useState(false);
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState<string>("ALL");

  const loadProjects = () => {
    if (!token) return;
    setLoading(true);
    apiRequest<Project[]>("/projects", {}, token)
      .then(setProjects)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load projects"))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadProjects();
  }, [token]);

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token) return;
    setCreating(true);
    setError(null);
    try {
      await apiRequest<Project>(
        "/projects",
        {
          method: "POST",
          body: JSON.stringify({ name, description: description || null }),
        },
        token
      );
      setName("");
      setDescription("");
      loadProjects();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project");
    } finally {
      setCreating(false);
    }
  };

  const filtered = projects.filter((p) => {
    const matchesSearch =
      p.name.toLowerCase().includes(search.toLowerCase()) ||
      (p.description || "").toLowerCase().includes(search.toLowerCase());
    const matchesStatus = statusFilter === "ALL" || p.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-[#0F172A]">Project Management</h1>
          <p className="text-sm text-[#64748B] mt-1">
            Each project maintains strict data isolation, stakeholders, and Discussions.
          </p>
        </div>

        {error && <ErrorState message={error} />}

        <form
          onSubmit={handleCreate}
          className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm grid grid-cols-1 md:grid-cols-3 gap-4 items-end"
        >
          <div>
            <label htmlFor="projName" className="block text-xs font-semibold text-[#0F172A]">
              Project name
            </label>
            <input
              id="projName"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., HR Management System"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>
          <div>
            <label htmlFor="projDesc" className="block text-xs font-semibold text-[#0F172A]">
              Description
            </label>
            <input
              id="projDesc"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Optional scope summary"
              className="mt-1.5 w-full rounded-xl border border-slate-300 px-3.5 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>
          <button
            type="submit"
            disabled={creating}
            className="inline-flex items-center justify-center gap-2 rounded-xl bg-[#2563EB] text-white px-4 py-2 text-sm font-semibold hover:bg-blue-700 disabled:opacity-50 transition-colors"
          >
            <Plus className="w-4 h-4" />
            {creating ? "Creating..." : "Create Project"}
          </button>
        </form>

        {/* Search & Filter */}
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-[#64748B] absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Filter projects by name or description..."
              className="w-full pl-10 pr-4 py-2 rounded-xl border border-slate-200 bg-white text-sm focus:outline-none focus:ring-2 focus:ring-[#2563EB]"
            />
          </div>
          <select
            aria-label="Filter by status"
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-sm text-[#0F172A]"
          >
            <option value="ALL">All Statuses</option>
            <option value="ACTIVE">Active</option>
            <option value="ARCHIVED">Archived</option>
          </select>
        </div>

        {loading ? (
          <CardSkeleton count={4} />
        ) : filtered.length === 0 ? (
          <EmptyState
            title="No matching projects"
            description="Create a project above or adjust your search/filter criteria."
          />
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {filtered.map((p) => (
              <Link
                key={p.id}
                href={`/projects/${p.id}`}
                className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm hover:shadow-md hover:border-[#2563EB]/50 transition-all block"
              >
                <div className="flex items-start justify-between gap-2">
                  <h2 className="font-semibold text-[#0F172A]">{p.name}</h2>
                  <StatusBadge status={p.status} />
                </div>
                <p className="text-sm text-[#64748B] mt-2 line-clamp-2">
                  {p.description || "No description provided."}
                </p>
                <p className="text-xs text-slate-400 mt-4">
                  Updated {new Date(p.updated_at).toLocaleDateString()}
                </p>
              </Link>
            ))}
          </div>
        )}
      </div>
    </AppShell>
  );
}
