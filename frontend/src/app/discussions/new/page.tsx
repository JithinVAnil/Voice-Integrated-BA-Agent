"use client";

import React, { Suspense, useEffect, useState } from "react";
import { useSearchParams } from "next/navigation";
import { ChevronDown, ChevronUp, Mic, MicOff, Square, Volume2 } from "lucide-react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiRequest, Project } from "@/lib/api";
import { ErrorState, LoadingState } from "@/components/StateViews";
import { StatusBadge } from "@/components/StatusBadge";

type VoiceStep = "SELECT_PROJECT" | "CONSENT" | "ACTIVE_VOICE" | "SUMMARY";
type AgentState =
  | "Initialising"
  | "Listening"
  | "Processing"
  | "Speaking"
  | "Waiting for response";

function VoiceDiscussionContent() {
  const { token, user } = useAuth();
  const searchParams = useSearchParams();
  const initialProjectId = searchParams.get("projectId") || "";

  const [step, setStep] = useState<VoiceStep>("SELECT_PROJECT");
  const [projects, setProjects] = useState<Project[]>([]);
  const [projectId, setProjectId] = useState(initialProjectId);
  const [discussionId, setDiscussionId] = useState("");
  const [sessionStatus, setSessionStatus] = useState("PENDING_CONSENT");
  const [agentState, setAgentState] = useState<AgentState>("Initialising");

  const [notice, setNotice] = useState<{
    notice_version: string;
    title: string;
    body: string;
  } | null>(null);
  const [shareApproved, setShareApproved] = useState(false);

  const [micStatus, setMicStatus] = useState<"idle" | "granted" | "denied">("idle");
  const [muted, setMuted] = useState(false);
  const [showTranscript, setShowTranscript] = useState(false);
  const [turns, setTurns] = useState<{ speaker: string; content: string }[]>([]);
  const [summaryText, setSummaryText] = useState("");

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!token) return;
    apiRequest<Project[]>("/projects", {}, token)
      .then((list) => {
        setProjects(list);
        if (!projectId && list.length > 0) setProjectId(list[0].id);
      })
      .catch((e) => setError(e instanceof Error ? e.message : "Failed to load projects"))
      .finally(() => setLoading(false));
  }, [token]);

  const handlePrepareVoice = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!token || !projectId) return;
    setError(null);
    try {
      const sh = await apiRequest<{ id: string }>(
        `/projects/${projectId}/stakeholders`,
        {
          method: "POST",
          body: JSON.stringify({
            display_name: user?.full_name || "Participant",
            user_id: user?.id || null,
            identified_autonomously: true,
          }),
        },
        token
      );
      const disc = await apiRequest<{ id: string; status: string }>(
        `/projects/${projectId}/discussions`,
        {
          method: "POST",
          body: JSON.stringify({ stakeholder_id: sh.id, mode: "VOICE" }),
        },
        token
      );
      setDiscussionId(disc.id);
      setSessionStatus(disc.status);

      const n = await apiRequest<{ notice_version: string; title: string; body: string }>(
        `/projects/${projectId}/discussions/${disc.id}/consent/notice`,
        {},
        token
      );
      setNotice(n);
      setStep("CONSENT");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not initialize Voice Discussion");
    }
  };

  const handleConsentDecision = async (consentGiven: boolean) => {
    if (!token || !notice) return;
    setError(null);
    try {
      await apiRequest(
        `/projects/${projectId}/discussions/${discussionId}/consent`,
        {
          method: "POST",
          body: JSON.stringify({
            consent_given: consentGiven,
            notice_version: notice.notice_version,
            share_across_project_approved: shareApproved,
          }),
        },
        token
      );
      if (!consentGiven) {
        setSessionStatus("ABORTED");
        setError("Consent was declined. Recorded Voice Discussion cannot start.");
        return;
      }

      const started = await apiRequest<{ status: string }>(
        `/projects/${projectId}/discussions/${discussionId}/start`,
        { method: "POST" },
        token
      );
      setSessionStatus(started.status);
      setAgentState("Listening");

      if (typeof navigator !== "undefined" && navigator.mediaDevices) {
        try {
          const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
          stream.getTracks().forEach((t) => t.stop());
          setMicStatus("granted");
        } catch {
          setMicStatus("denied");
        }
      }

      setTurns([
        {
          speaker: "AI_AGENT",
          content:
            "Hello! I am your autonomous Business Analyst Voice Agent. To begin, could you share your name, designation, and how you are involved in this project?",
        },
      ]);
      setStep("ACTIVE_VOICE");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Consent verification failed");
    }
  };

  const handleEndDiscussion = async () => {
    if (!token) return;
    setError(null);
    try {
      const ended = await apiRequest<{ status: string }>(
        `/projects/${projectId}/discussions/${discussionId}/end`,
        { method: "POST" },
        token
      );
      setSessionStatus(ended.status);
      const generatedSummary = `Voice Discussion completed with ${
        user?.full_name || "Participant"
      }. Session ended cleanly.`;
      await apiRequest(
        `/projects/${projectId}/discussions/${discussionId}/summary`,
        { method: "POST", body: JSON.stringify({ summary_text: generatedSummary }) },
        token
      );
      setSummaryText(generatedSummary);
      setStep("SUMMARY");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to end Voice Discussion");
    }
  };

  const selectedProjectName =
    projects.find((p) => p.id === projectId)?.name || "Selected Project";

  return (
    <div className="max-w-4xl mx-auto space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-[#0F172A]">Voice Discussion</h1>
          <p className="text-sm text-[#64748B] mt-1">
            Voice-first autonomous Business Analyst session with backend consent enforcement.
          </p>
        </div>
        {discussionId && <StatusBadge status={sessionStatus} />}
      </div>

      {error && <ErrorState message={error} />}

      {loading ? (
        <LoadingState />
      ) : step === "SELECT_PROJECT" ? (
        <form
          onSubmit={handlePrepareVoice}
          className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-5"
        >
          <div>
            <label htmlFor="projSelect" className="block text-sm font-semibold text-[#0F172A]">
              Select Project
            </label>
            <select
              id="projSelect"
              value={projectId}
              onChange={(e) => setProjectId(e.target.value)}
              className="mt-2 w-full rounded-xl border border-slate-300 px-3.5 py-2.5 text-sm"
            >
              {projects.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
          </div>
          <button
            type="submit"
            disabled={!projectId}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-[#2563EB] to-[#06B6D4] text-white px-6 py-3 text-sm font-semibold hover:opacity-95 disabled:opacity-50 shadow-sm"
          >
            <Mic className="w-4 h-4" />
            Prepare Voice Discussion
          </button>
        </form>
      ) : step === "CONSENT" && notice ? (
        <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-5">
          <div className="flex items-center justify-between">
            <h2 className="text-lg font-bold text-[#0F172A]">{notice.title}</h2>
            <span className="text-xs font-mono text-[#64748B]">{notice.notice_version}</span>
          </div>
          <div className="p-4 rounded-xl bg-[#F4F7FB] border border-slate-200 text-sm text-[#0F172A] leading-relaxed">
            {notice.body}
          </div>
          <label className="flex items-center gap-2.5 text-sm text-[#0F172A] cursor-pointer">
            <input
              type="checkbox"
              checked={shareApproved}
              onChange={(e) => setShareApproved(e.target.checked)}
              className="rounded border-slate-300 text-[#2563EB]"
            />
            I also allow confirmed outputs from this Discussion to be shared with authorised project members.
          </label>
          <div className="flex flex-wrap gap-3 pt-2">
            <button
              type="button"
              onClick={() => handleConsentDecision(true)}
              className="rounded-xl bg-[#14B8A6] text-[#0B1730] px-6 py-2.5 text-sm font-semibold hover:bg-teal-400"
            >
              I Give Explicit Consent &amp; Start Voice Discussion
            </button>
            <button
              type="button"
              onClick={() => handleConsentDecision(false)}
              className="rounded-xl border border-rose-300 text-rose-700 px-5 py-2.5 text-sm font-medium hover:bg-rose-50"
            >
              Decline Recording
            </button>
          </div>
        </div>
      ) : step === "ACTIVE_VOICE" ? (
        <div className="bg-[#0B1730] text-white rounded-2xl p-8 shadow-lg space-y-8">
          <div className="flex flex-wrap items-center justify-between gap-4 border-b border-white/10 pb-4">
            <div>
              <p className="text-xs text-[#06B6D4] font-semibold uppercase">{selectedProjectName}</p>
              <p className="text-sm text-slate-300">
                Participant: {user?.full_name || "Authenticated User"}
              </p>
            </div>
            <div className="flex items-center gap-3">
              <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full bg-white/10 text-xs font-medium text-[#14B8A6]">
                <Volume2 className="w-3.5 h-3.5" />
                {micStatus === "granted"
                  ? "Microphone Ready (Foundry Voice Ready)"
                  : "Microphone Permission Required"}
              </span>
            </div>
          </div>

          {/* Central Animated AI Voice Orb */}
          <div className="flex flex-col items-center justify-center py-6 space-y-5">
            <div className="w-40 h-40 rounded-full bg-gradient-to-tr from-[#2563EB] via-[#06B6D4] to-[#14B8A6] flex items-center justify-center animate-orb">
              <div className="w-32 h-32 rounded-full bg-[#0B1730]/85 flex items-center justify-center border border-white/20">
                {muted ? (
                  <MicOff className="w-12 h-12 text-rose-400" />
                ) : (
                  <Mic className="w-12 h-12 text-[#06B6D4]" />
                )}
              </div>
            </div>
            <div className="text-center">
              <p className="text-sm font-semibold text-[#14B8A6]">{agentState}</p>
              <p className="text-xs text-slate-400 mt-1">
                AI will identify your role and ask requirements naturally through voice.
              </p>
            </div>
          </div>

          {/* Voice Controls */}
          <div className="flex items-center justify-center gap-4">
            <button
              type="button"
              onClick={() => setMuted(!muted)}
              className={`inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-medium border transition-colors ${
                muted
                  ? "bg-rose-500/20 border-rose-400 text-rose-200"
                  : "bg-white/10 border-white/20 text-white hover:bg-white/20"
              }`}
            >
              {muted ? <MicOff className="w-4 h-4" /> : <Mic className="w-4 h-4" />}
              {muted ? "Unmute Microphone" : "Mute Microphone"}
            </button>
            <button
              type="button"
              onClick={handleEndDiscussion}
              className="inline-flex items-center gap-2 rounded-xl bg-rose-600 hover:bg-rose-700 text-white px-6 py-2.5 text-sm font-semibold shadow-sm"
            >
              <Square className="w-4 h-4" />
              End Discussion
            </button>
          </div>

          {/* Collapsible Read-Only Live Transcript */}
          <div className="border-t border-white/10 pt-4">
            <button
              type="button"
              onClick={() => setShowTranscript(!showTranscript)}
              className="flex items-center gap-2 text-xs font-medium text-slate-300 hover:text-white"
            >
              {showTranscript ? <ChevronUp className="w-4 h-4" /> : <ChevronDown className="w-4 h-4" />}
              {showTranscript ? "Hide Read-Only Transcript" : "Show Read-Only Transcript"}
            </button>
            {showTranscript && (
              <div className="mt-3 space-y-2 max-h-48 overflow-y-auto bg-black/20 rounded-xl p-4">
                {turns.map((t, i) => (
                  <div key={i} className="text-xs">
                    <span className="font-semibold text-[#06B6D4]">{t.speaker}: </span>
                    <span className="text-slate-200">{t.content}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      ) : (
        <div className="bg-white p-8 rounded-2xl border border-slate-200 shadow-sm space-y-3">
          <h2 className="text-lg font-bold text-[#0F172A]">Voice Discussion Summary</h2>
          <p className="text-sm text-[#64748B]">{summaryText}</p>
          <StatusBadge status={sessionStatus} />
        </div>
      )}
    </div>
  );
}

export default function NewDiscussionPage() {
  return (
    <AppShell>
      <Suspense fallback={<LoadingState />}>
        <VoiceDiscussionContent />
      </Suspense>
    </AppShell>
  );
}
