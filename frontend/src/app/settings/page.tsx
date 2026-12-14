"use client";

import React from "react";
import { AppShell } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";

export default function SettingsPage() {
  const { user } = useAuth();

  return (
    <AppShell>
      <div className="space-y-6 max-w-2xl">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Settings &amp; Profile</h1>
          <p className="text-sm text-slate-500 mt-1">
            Manage your account details and review platform governance settings.
          </p>
        </div>

        <div className="bg-white p-6 rounded-xl border border-slate-200 space-y-4">
          <div>
            <p className="text-xs font-medium text-slate-500 uppercase">Full Name</p>
            <p className="text-sm font-medium text-slate-900 mt-1">
              {user?.full_name || "—"}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500 uppercase">Email</p>
            <p className="text-sm font-medium text-slate-900 mt-1">
              {user?.email || "—"}
            </p>
          </div>
          <div>
            <p className="text-xs font-medium text-slate-500 uppercase">Authentication Provider</p>
            <p className="text-sm font-medium text-slate-900 mt-1">
              {user?.auth_provider || "LOCAL"}
            </p>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
