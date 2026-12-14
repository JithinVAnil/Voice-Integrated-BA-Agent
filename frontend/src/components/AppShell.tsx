"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import {
  Bot,
  CheckSquare,
  ChevronLeft,
  ChevronRight,
  FileText,
  FolderKanban,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  Mic,
  Search,
  Settings,
  Users,
  X,
} from "lucide-react";
import { useAuth } from "@/context/AuthContext";

const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/projects", label: "Projects", icon: FolderKanban },
  { href: "/stakeholders", label: "Stakeholders", icon: Users },
  { href: "/discussions/new", label: "Voice Discussions", icon: Mic },
  { href: "/discussions", label: "Discussion History", icon: History },
  { href: "/requirements", label: "Requirements", icon: CheckSquare },
  { href: "/brd", label: "BRD Documents", icon: FileText },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const { user, logout } = useAuth();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  const handleLogout = async () => {
    await logout();
    router.push("/login");
  };

  const handleSearch = (e: React.FormEvent) => {
    e.preventDefault();
    if (searchQuery.trim()) {
      router.push(`/projects?q=${encodeURIComponent(searchQuery.trim())}`);
    }
  };

  const segments = pathname.split("/").filter(Boolean);
  const pageTitle =
    NAV_ITEMS.find(
      (n) => pathname === n.href || (n.href !== "/discussions" && pathname.startsWith(n.href))
    )?.label || "Workspace";

  return (
    <div className="min-h-screen flex bg-[#F4F7FB] text-[#0F172A]">
      <aside
        className={`hidden md:flex flex-col bg-[#0B1730] text-slate-100 shrink-0 transition-all duration-200 ${
          collapsed ? "w-20" : "w-64"
        }`}
      >
        <div className="h-16 flex items-center justify-between px-4 border-b border-white/10">
          <Link href="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
            <div className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#2563EB] to-[#06B6D4] flex items-center justify-center shrink-0">
              <Bot className="w-5 h-5 text-white" />
            </div>
            {!collapsed && (
              <div className="truncate">
                <span className="font-bold text-sm tracking-tight block truncate">
                  Voice-Integrated_BA-Agent
                </span>
                <span className="text-[10px] text-[#14B8A6] block truncate">
                  Powered by i-Connectresources
                </span>
              </div>
            )}
          </Link>
          <button
            onClick={() => setCollapsed(!collapsed)}
            aria-label={collapsed ? "Expand sidebar" : "Collapse sidebar"}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-white/10"
          >
            {collapsed ? <ChevronRight className="w-4 h-4" /> : <ChevronLeft className="w-4 h-4" />}
          </button>
        </div>

        <nav className="flex-1 px-3 py-4 space-y-1">
          {NAV_ITEMS.map((item) => {
            const Icon = item.icon;
            const active =
              pathname === item.href ||
              (item.href !== "/discussions" && pathname.startsWith(item.href));
            return (
              <Link
                key={item.href}
                href={item.href}
                title={collapsed ? item.label : undefined}
                className={`flex items-center gap-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all ${
                  active
                    ? "bg-[#2563EB] text-white shadow-sm"
                    : "text-slate-300 hover:bg-white/10 hover:text-white"
                }`}
              >
                <Icon className={`w-4 h-4 shrink-0 ${active ? "text-[#06B6D4]" : ""}`} />
                {!collapsed && <span className="truncate">{item.label}</span>}
              </Link>
            );
          })}
        </nav>

        <div className="p-4 border-t border-white/10">
          {!collapsed && (
            <div className="mb-3 px-1">
              <p className="text-xs font-medium text-white truncate">
                {user?.full_name || "Authenticated User"}
              </p>
              <p className="text-[11px] text-slate-400 truncate">
                {user?.email || "Not signed in"}
              </p>
            </div>
          )}
          <button
            onClick={handleLogout}
            className="w-full flex items-center justify-center gap-2 px-3 py-2 rounded-xl text-sm text-slate-300 hover:bg-white/10 hover:text-white transition-colors"
          >
            <LogOut className="w-4 h-4 shrink-0" />
            {!collapsed && <span>Sign out</span>}
          </button>
        </div>
      </aside>

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 bg-white border-b border-slate-200 px-4 md:px-8 flex items-center justify-between gap-4 sticky top-0 z-20">
          <div className="flex items-center gap-3">
            <button
              onClick={() => setMobileOpen(!mobileOpen)}
              aria-label="Toggle navigation"
              className="md:hidden p-2 rounded-lg text-[#0F172A] hover:bg-slate-100"
            >
              {mobileOpen ? <X className="w-5 h-5" /> : <Menu className="w-5 h-5" />}
            </button>
            <div>
              <div className="flex items-center gap-1.5 text-xs text-[#64748B]">
                <span>Workspace</span>
                {segments.map((seg, i) => (
                  <React.Fragment key={i}>
                    <span>/</span>
                    <span className="capitalize">{seg.replace(/-/g, " ")}</span>
                  </React.Fragment>
                ))}
              </div>
              <h2 className="text-sm font-semibold text-[#0F172A]">{pageTitle}</h2>
            </div>
          </div>

          <div className="flex items-center gap-3">
            <form onSubmit={handleSearch} className="hidden sm:flex relative">
              <Search className="w-4 h-4 text-[#64748B] absolute left-3 top-1/2 -translate-y-1/2" />
              <input
                type="search"
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search projects..."
                aria-label="Search projects"
                className="pl-9 pr-3 py-1.5 rounded-xl border border-slate-200 bg-[#F4F7FB] text-sm text-[#0F172A] focus:outline-none focus:ring-2 focus:ring-[#2563EB] w-48 lg:w-64"
              />
            </form>
            <Link
              href="/settings"
              className="w-9 h-9 rounded-full bg-[#0B1730] text-white flex items-center justify-center text-xs font-semibold hover:bg-[#2563EB] transition-colors"
              title="Profile & Settings"
            >
              {(user?.full_name || "U").slice(0, 2).toUpperCase()}
            </Link>
          </div>
        </header>

        {mobileOpen && (
          <div className="md:hidden bg-[#0B1730] text-white px-4 py-3 space-y-1">
            {NAV_ITEMS.map((item) => {
              const Icon = item.icon;
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className="flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-slate-200 hover:bg-white/10"
                >
                  <Icon className="w-4 h-4" />
                  {item.label}
                </Link>
              );
            })}
            <button
              onClick={handleLogout}
              className="w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm text-rose-300 hover:bg-white/10"
            >
              <LogOut className="w-4 h-4" />
              Sign out
            </button>
          </div>
        )}

        <main className="flex-1 p-4 md:p-8 max-w-7xl w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
