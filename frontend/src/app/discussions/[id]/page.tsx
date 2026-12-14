"use client";

import React, { useEffect, useState } from "react";
import { useParams, useSearchParams } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest } from "@/lib/api";
import { ErrorState, LoadingState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";

interface HistoryResponse {
  discussion_id: string;
  status: string;
  turns: { turn_index: number; speaker: string; content: string }[];
}

export default function DiscussionDetailPage() {
  const { id } = useParams<{ id: string }>();
  const searchParams = useSearchParams();
  const projectId = searchParams.get("projectId") || "";
  const { token } = useAuth();
  const [history, setHistory] = useState<HistoryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token || !projectId || !id) {
      setLoading(false);
      return;
    }
    apiRequest<HistoryResponse>(`/projects/${projectId}/discussions/${id}/history`, {}, token)
      .then(setHistory)
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load Discussion"))
      .finally(() => setLoading(false));
  }, [token, projectId, id]);

  return (
    <AppShell>
      {loading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={error} />
      ) : !history ? (
        <ErrorState message="Discussion not found." />
      ) : (
        <div className="space-y-6">
          <div className="flex items-center justify-between bg-white p-6 rounded-xl border border-slate-200">
            <div>
              <h1 className="text-xl font-semibold text-slate-900">Discussion Details</h1>
              <p className="text-xs text-slate-500 mt-1">Private Discussion Transcript</p>
            </div>
            <StatusBadge status={history.status} />
          </div>

          <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
            {history.turns.length === 0 ? (
              <p className="text-sm text-slate-500">No turns recorded yet.</p>
            ) : (
              history.turns.map((t) => (
                <div key={t.turn_index} className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                  <p className="text-xs font-semibold text-slate-600">{t.speaker}</p>
                  <p className="text-sm text-slate-900 mt-1">{t.content}</p>
                </div>
              ))
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
