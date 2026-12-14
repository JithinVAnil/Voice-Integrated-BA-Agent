"use client";

import React from "react";
import { AlertCircle, Inbox, Loader2 } from "lucide-react";

export function LoadingState({ label = "Loading..." }: { label?: string }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-[#64748B]">
      <Loader2 className="w-6 h-6 animate-spin mb-2 text-[#2563EB]" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function CardSkeleton({ count = 3 }: { count?: number }) {
  return (
    <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm animate-pulse space-y-3"
        >
          <div className="h-4 bg-slate-200 rounded w-1/3" />
          <div className="h-7 bg-slate-200 rounded w-1/2" />
          <div className="h-3 bg-slate-100 rounded w-2/3" />
        </div>
      ))}
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center py-12 px-4 text-center border border-dashed border-slate-300 rounded-xl bg-white shadow-sm">
      <div className="w-12 h-12 rounded-full bg-slate-100 flex items-center justify-center mb-3">
        <Inbox className="w-6 h-6 text-[#64748B]" />
      </div>
      <h3 className="text-sm font-semibold text-[#0F172A]">{title}</h3>
      <p className="text-sm text-[#64748B] mt-1 max-w-md">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-start gap-3 p-4 rounded-xl border border-rose-200 bg-rose-50 text-rose-800 text-sm shadow-sm"
    >
      <AlertCircle className="w-5 h-5 shrink-0 mt-0.5 text-rose-600" />
      <span>{message}</span>
    </div>
  );
}
