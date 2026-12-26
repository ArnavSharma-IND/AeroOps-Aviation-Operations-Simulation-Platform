import { useState, type ReactNode } from "react";
import { NavLink } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import {
  Activity,
  Archive,
  BarChart3,
  Clock,
  FlaskConical,
  LayoutDashboard,
  Menu,
  Plane,
  Settings,
  ShieldCheck,
  TriangleAlert,
  X,
} from "lucide-react";
import { aeroopsApi } from "../api/client";

const NAV_ITEMS = [
  { to: "/", label: "Overview", icon: LayoutDashboard },
  { to: "/operations", label: "Airport Operations", icon: Plane },
  { to: "/simulations", label: "Simulations", icon: Activity },
  { to: "/experiments", label: "Experiments", icon: FlaskConical },
  { to: "/comparison", label: "Policy Comparison", icon: BarChart3 },
  { to: "/disruptions", label: "Disruptions", icon: TriangleAlert },
  { to: "/delays", label: "Delay Analysis", icon: Clock },
  { to: "/resilience", label: "Resilience Analysis", icon: ShieldCheck },
  { to: "/archive", label: "Results Archive", icon: Archive },
  { to: "/settings", label: "Settings", icon: Settings },
];

export function Layout({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: aeroopsApi.health,
    refetchInterval: 15_000,
    retry: 1,
  });

  const isConnected = healthQuery.isSuccess && healthQuery.data?.status === "ok";

  const sidebarContent = (
    <div className="flex h-full flex-col bg-[#060c18] border-r border-slate-800/80">
      <div className="flex items-center justify-between border-b border-slate-800/80 px-5 py-4">
        <div className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-cyan-500/30 bg-cyan-500/10 text-cyan-300">
            <Plane className="h-4 w-4" />
          </div>
          <div>
            <div className="text-sm font-semibold tracking-wide text-slate-100">AeroOps</div>
            <div className="text-[10px] uppercase tracking-widest text-slate-500">
              DES Research Platform
            </div>
          </div>
        </div>
        <button
          type="button"
          className="rounded p-1 text-slate-400 hover:bg-slate-800 lg:hidden"
          onClick={() => setMobileOpen(false)}
          aria-label="Close navigation"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="flex-1 space-y-0.5 overflow-y-auto px-3 py-3" aria-label="Main navigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            end={to === "/"}
            onClick={() => setMobileOpen(false)}
            className={({ isActive }) =>
              `flex items-center gap-2.5 rounded-lg px-3 py-2 text-xs font-medium transition-colors ${
                isActive
                  ? "border border-cyan-500/25 bg-cyan-500/10 text-cyan-200"
                  : "border border-transparent text-slate-400 hover:bg-slate-800/60 hover:text-slate-200"
              }`
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="border-t border-slate-800/80 p-3.5 text-[11px] text-slate-500">
        <div className="font-medium text-slate-400">Research Boundary</div>
        <p className="mt-1 leading-relaxed">
          Controlled simulation outputs only. Not live ATC or surveillance.
        </p>
      </div>
    </div>
  );

  return (
    <div className="flex min-h-screen bg-[#070d1a] text-slate-100">
      {/* Desktop sidebar */}
      <aside className="hidden w-60 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile sidebar drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="w-64">{sidebarContent}</div>
          <button
            type="button"
            className="flex-1 bg-black/60"
            onClick={() => setMobileOpen(false)}
            aria-label="Close backdrop"
          />
        </div>
      )}

      {/* Main area */}
      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-30 flex items-center justify-between gap-3 border-b border-slate-800/80 bg-[#070d1a]/90 px-4 py-3 backdrop-blur-md lg:px-6">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg border border-slate-800 p-1.5 text-slate-300 hover:bg-slate-800 lg:hidden"
              onClick={() => setMobileOpen(true)}
              aria-label="Open navigation"
            >
              <Menu className="h-4 w-4" />
            </button>
            <div className="hidden text-xs text-slate-400 sm:block">
              Workspace: <span className="font-medium text-slate-200">Generic Single-Hub Archetype</span>
            </div>
          </div>

          <div className="flex items-center gap-2.5">
            <span className="hidden rounded-full border border-amber-500/25 bg-amber-500/10 px-2.5 py-1 text-[10px] font-semibold uppercase tracking-wider text-amber-300 md:inline-flex">
              Simulated Data
            </span>
            <span
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-medium ${
                isConnected
                  ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
                  : "border-rose-500/30 bg-rose-500/10 text-rose-300"
              }`}
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  isConnected ? "bg-emerald-400" : "bg-rose-400"
                }`}
              />
              {isConnected ? "API Connected" : "API Offline"}
            </span>
          </div>
        </header>

        <main className="mx-auto w-full max-w-7xl flex-1 space-y-5 p-4 lg:p-6">{children}</main>
      </div>
    </div>
  );
}
