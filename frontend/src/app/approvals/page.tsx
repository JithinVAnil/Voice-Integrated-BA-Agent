"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { EmptyState } from "@/components/StateViews";

export default function ApprovalsPage() {
  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Approval Workflow</h1>
          <p className="text-sm text-slate-500 mt-1">
            Formal sign-off by confirmed Decision Maker / Approver stakeholders.
          </p>
        </div>
        <EmptyState
          title="No pending approvals"
          description="Requirements confirmed by stakeholders will appear here for authorised Decision Maker approval."
        />
      </div>
    </AppShell>
  );
}
