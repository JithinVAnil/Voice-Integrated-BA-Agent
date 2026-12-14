"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { EmptyState } from "@/components/StateViews";

export default function BrdPage() {
  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">BRD Preview &amp; Export</h1>
          <p className="text-sm text-slate-500 mt-1">
            Generate and export formal Business Requirements Documents (.docx) from approved items.
          </p>
        </div>
        <EmptyState
          title="No BRD generated yet"
          description="Once requirements are confirmed and approved, you can preview and export the .docx BRD here."
        />
      </div>
    </AppShell>
  );
}
