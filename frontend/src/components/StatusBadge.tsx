"use client";

import React from "react";

const STATUS_STYLES: Record<string, string> = {
  ACTIVE: "bg-emerald-50 text-emerald-700 border-emerald-200",
  IN_PROGRESS: "bg-blue-50 text-blue-700 border-blue-200",
  COMPLETED: "bg-slate-100 text-slate-700 border-slate-200",
  ARCHIVED: "bg-slate-100 text-slate-500 border-slate-200",
  PENDING_CONSENT: "bg-amber-50 text-amber-700 border-amber-200",
  ABORTED: "bg-rose-50 text-rose-700 border-rose-200",
  APPROVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  CONFIRMED: "bg-teal-50 text-teal-700 border-teal-200",
  UNCONFIRMED: "bg-amber-50 text-amber-700 border-amber-200",
  PENDING: "bg-amber-50 text-amber-700 border-amber-200",
  CONFLICTING: "bg-rose-50 text-rose-700 border-rose-200",
  INCOMPLETE: "bg-orange-50 text-orange-700 border-orange-200",
  OPEN: "bg-amber-50 text-amber-700 border-amber-200",
  RESOLVED: "bg-emerald-50 text-emerald-700 border-emerald-200",
  REJECTED: "bg-rose-50 text-rose-700 border-rose-200",
};

export function StatusBadge({ status }: { status: string }) {
  const style =
    STATUS_STYLES[status] || "bg-slate-100 text-slate-700 border-slate-200";
  return (
    <span
      className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border transition-colors ${style}`}
    >
      {status.replace(/_/g, " ")}
    </span>
  );
}

export function DemoBadge() {
  return (
    <span className="inline-flex items-center px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-teal-50 text-[#14B8A6] border border-teal-200">
      DEMO
    </span>
  );
}
