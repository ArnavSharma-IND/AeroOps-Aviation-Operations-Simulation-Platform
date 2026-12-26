import { useEffect, useState, type ReactNode } from "react";
import { Link, NavLink, useLocation } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { Menu, X } from "lucide-react";
import { aeroopsApi } from "../api/client";

const PRIMARY_NAV = [
  { to: "/overview", label: "OVERVIEW" },
  { to: "/operations", label: "OPERATIONS" },
  { to: "/simulations", label: "SIMULATIONS" },
  { to: "/experiments", label: "EXPERIMENTS" },
  { to: "/comparison", label: "RESEARCH" },
  { to: "/archive", label: "DOCUMENTATION" },
];

const RESEARCH_TABS = [
  { to: "/comparison", label: "POLICY COMPARISON" },
  { to: "/disruptions", label: "DISRUPTIONS" },
  { to: "/delays", label: "DELAY ANALYSIS" },
  { to: "/resilience", label: "RESILIENCE" },
];

const DOCS_TABS = [
  { to: "/archive", label: "RESULTS ARCHIVE" },
  { to: "/settings", label: "SETTINGS" },
];

export function AppNavigation({
  isConnected,
  mobileOpen,
  onOpenMobile,
}: {
  isConnected: boolean;
  mobileOpen: boolean;
  onOpenMobile: () => void;
}) {
  const location = useLocation();
  const inResearch = RESEARCH_TABS.some((t) => location.pathname === t.to);
  const inDocs = DOCS_TABS.some((t) => location.pathname === t.to);

  return (
    <header className="sticky top-0 z-40 border-b border-[var(--line)] bg-black/90 backdrop-blur-sm">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-4 px-5 lg:px-8">
        <Link
          to="/"
          className="font-display text-sm font-light uppercase tracking-[0.38em] text-white transition-opacity hover:opacity-80"
        >
          AEROOPS
        </Link>

        <nav
          className="hidden items-center gap-6 lg:flex"
          aria-label="Global navigation"
        >
          {PRIMARY_NAV.map((item) => {
            const active =
              (item.label === "RESEARCH" && inResearch) ||
              (item.label === "DOCUMENTATION" && inDocs) ||
              location.pathname === item.to;
            return (
              <Link
                key={item.label}
                to={item.to}
                className={`font-mono-tech text-[11px] font-normal uppercase tracking-[0.2em] transition-colors ${
                  active ? "text-white" : "text-[var(--text-dimmer)] hover:text-white"
                }`}
              >
                {item.label}
              </Link>
            );
          })}
          <Link
            to="/settings"
            className="font-mono-tech inline-flex items-center gap-2 border border-[var(--line-strong)] bg-[var(--fill-ghost)] px-3.5 py-1.5 text-[10px] font-normal uppercase tracking-[0.2em] text-white transition-colors hover:border-white hover:bg-white hover:text-black"
          >
            <span
              className={`h-1.5 w-1.5 rounded-full ${
                isConnected ? "bg-white" : "bg-white/30"
              }`}
            />
            {isConnected ? "API ONLINE" : "API OFFLINE"}
          </Link>
        </nav>

        <button
          type="button"
          onClick={onOpenMobile}
          aria-label="Open navigation"
          aria-expanded={mobileOpen}
          className="border border-[var(--line)] p-2 text-white transition-colors hover:border-[var(--line-strong)] lg:hidden"
        >
          <Menu className="h-4 w-4" />
        </button>
      </div>

      {/* Contextual secondary bar keeping all 10 routes one click away */}
      {(inResearch || inDocs) && (
        <div className="border-t border-[var(--line)] bg-[var(--surface)]">
          <div className="mx-auto flex max-w-7xl items-center gap-5 overflow-x-auto px-5 py-2 lg:px-8">
            {(inResearch ? RESEARCH_TABS : DOCS_TABS).map((tab) => (
              <NavLink
                key={tab.to}
                to={tab.to}
                className={({ isActive }) =>
                  `font-mono-tech whitespace-nowrap text-[10px] uppercase tracking-[0.2em] transition-colors ${
                    isActive
                      ? "border-b border-white pb-0.5 text-white"
                      : "pb-0.5 text-[var(--text-dimmer)] hover:text-white"
                  }`
                }
              >
                {tab.label}
              </NavLink>
            ))}
          </div>
        </div>
      )}
    </header>
  );
}

export function MobileNavigation({
  open,
  onClose,
  isConnected,
}: {
  open: boolean;
  onClose: () => void;
  isConnected: boolean;
}) {
  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  const allLinks = [
    { to: "/", label: "HOME" },
    { to: "/overview", label: "OVERVIEW" },
    { to: "/operations", label: "OPERATIONS" },
    { to: "/simulations", label: "SIMULATIONS" },
    { to: "/experiments", label: "EXPERIMENTS" },
    { to: "/comparison", label: "POLICY COMPARISON" },
    { to: "/disruptions", label: "DISRUPTIONS" },
    { to: "/delays", label: "DELAY ANALYSIS" },
    { to: "/resilience", label: "RESILIENCE" },
    { to: "/archive", label: "RESULTS ARCHIVE" },
    { to: "/settings", label: "SETTINGS" },
  ];

  return (
    <div
      className="mobile-drawer-open fixed inset-0 z-50 flex flex-col bg-black px-6 py-5 lg:hidden"
      style={{
        paddingTop: "max(1.25rem, env(safe-area-inset-top))",
        paddingBottom: "max(1.25rem, env(safe-area-inset-bottom))",
      }}
    >
      <div className="flex items-center justify-between border-b border-[var(--line)] pb-4">
        <span className="font-display text-sm font-light uppercase tracking-[0.38em] text-white">
          AEROOPS
        </span>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close navigation"
          className="border border-[var(--line)] p-2 text-white"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      <nav className="mt-6 flex flex-1 flex-col gap-3 overflow-y-auto" aria-label="Mobile navigation">
        {allLinks.map((item, idx) => (
          <NavLink
            key={item.to}
            to={item.to}
            end={item.to === "/"}
            onClick={onClose}
            style={{ animationDelay: `${idx * 35}ms` }}
            className={({ isActive }) =>
              `mobile-nav-item font-mono-tech border-b border-[var(--line)] py-2.5 text-xs uppercase tracking-[0.22em] ${
                isActive ? "text-white" : "text-[var(--text-dim)]"
              }`
            }
          >
            {item.label}
          </NavLink>
        ))}
      </nav>

      <div className="font-mono-tech pt-4 text-[10px] uppercase tracking-[0.2em] text-[var(--text-dimmer)]">
        {isConnected ? "API ONLINE · SIMULATED DATA" : "API OFFLINE · SIMULATED DATA"}
      </div>
    </div>
  );
}

export function AppShell({ children }: { children: ReactNode }) {
  const [mobileOpen, setMobileOpen] = useState(false);

  const healthQuery = useQuery({
    queryKey: ["health"],
    queryFn: aeroopsApi.health,
    refetchInterval: 15_000,
    retry: 1,
  });

  const isConnected = healthQuery.isSuccess && healthQuery.data?.status === "ok";

  return (
    <div className="flex min-h-screen flex-col bg-black text-white">
      <AppNavigation
        isConnected={isConnected}
        mobileOpen={mobileOpen}
        onOpenMobile={() => setMobileOpen(true)}
      />
      <MobileNavigation
        open={mobileOpen}
        onClose={() => setMobileOpen(false)}
        isConnected={isConnected}
      />
      <main className="page-enter mx-auto w-full max-w-7xl flex-1 space-y-6 px-5 py-8 lg:px-8 lg:py-10">
        {children}
      </main>
      <footer className="border-t border-[var(--line)] py-5">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-2 px-5 font-mono-tech text-[10px] font-light uppercase tracking-[0.2em] text-[var(--text-dimmer)] lg:px-8">
          <span>AEROOPS · DES RESEARCH PLATFORM</span>
          <span>SIMULATED OUTPUTS ONLY · NOT LIVE ATC</span>
        </div>
      </footer>
    </div>
  );
}

export const Layout = AppShell;
