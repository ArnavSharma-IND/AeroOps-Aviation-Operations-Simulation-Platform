import type { ReactNode } from "react";
import { AlertTriangle, Loader2, Inbox } from "lucide-react";

export function Panel({
  title,
  subtitle,
  action,
  children,
  className = "",
}: {
  title?: string;
  subtitle?: string;
  action?: ReactNode;
  children: ReactNode;
  className?: string;
}) {
  return (
    <section
      className={`rounded-xl border border-slate-800/80 bg-[#0b1426]/85 backdrop-blur-sm ${className}`}
    >
      {(title || action) && (
        <header className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-800/70 px-5 py-3.5">
          <div>
            {title && <h2 className="text-sm font-semibold tracking-wide text-slate-100">{title}</h2>}
            {subtitle && <p className="mt-0.5 text-xs text-slate-400">{subtitle}</p>}
          </div>
          {action}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

export function StatCard({
  label,
  value,
  unit,
  hint,
  accent = "cyan",
}: {
  label: string;
  value: string | number;
  unit?: string;
  hint?: string;
  accent?: "cyan" | "amber" | "emerald" | "slate";
}) {
  const accentColor = {
    cyan: "text-cyan-300",
    amber: "text-amber-300",
    emerald: "text-emerald-300",
    slate: "text-slate-100",
  }[accent];

  return (
    <div className="rounded-xl border border-slate-800/80 bg-[#0b1426]/85 p-4">
      <div className="text-[11px] font-medium uppercase tracking-wider text-slate-400">
        {label}
      </div>
      <div className={`mt-2 flex items-baseline gap-1.5 text-2xl font-semibold tabular-nums ${accentColor}`}>
        <span>{value}</span>
        {unit && <span className="text-xs font-normal text-slate-400">{unit}</span>}
      </div>
      {hint && <div className="mt-1.5 text-[11px] text-slate-500">{hint}</div>}
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const map: Record<string, string> = {
    COMPLETED: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
    RUNNING: "border-cyan-500/30 bg-cyan-500/10 text-cyan-300",
    QUEUED: "border-amber-500/30 bg-amber-500/10 text-amber-300",
    FAILED: "border-rose-500/30 bg-rose-500/10 text-rose-300",
    OK: "border-emerald-500/30 bg-emerald-500/10 text-emerald-300",
  };
  const cls = map[status.toUpperCase()] ?? "border-slate-700 bg-slate-800 text-slate-300";
  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${cls}`}>
      {status}
    </span>
  );
}

export function ProvenanceBadge({ tag }: { tag: string }) {
  const isReal = tag === "REAL_WORLD_DATA" || tag === "VALIDATED_CONCLUSION";
  const cls = isReal
    ? "border-emerald-500/30 bg-emerald-500/10 text-emerald-300"
    : "border-cyan-500/25 bg-cyan-500/10 text-cyan-200";
  return (
    <span className={`inline-flex items-center rounded border px-1.5 py-0.5 font-mono text-[10px] ${cls}`}>
      {tag}
    </span>
  );
}

export function SimulationNotice({ children }: { children?: ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-amber-500/25 bg-amber-500/5 px-3.5 py-2.5 text-xs text-amber-200/90">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
      <span>
        {children ??
          "Simulated research outputs only (SYNTHETIC_INPUT / SIMULATION_OUTPUT). Not live ATC, surveillance, or certified safety data."}
      </span>
    </div>
  );
}

export function LoadingState({ label = "Loading data from API..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2.5 py-12 text-sm text-slate-400">
      <Loader2 className="h-4 w-4 animate-spin text-cyan-400" />
      <span>{label}</span>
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
  action?: ReactNode;
}) {
  return (
    <div className="flex flex-col items-center justify-center rounded-lg border border-dashed border-slate-700/80 bg-[#091120] px-6 py-10 text-center">
      <Inbox className="h-7 w-7 text-slate-500" />
      <h3 className="mt-3 text-sm font-medium text-slate-200">{title}</h3>
      <p className="mt-1 max-w-md text-xs text-slate-400">{description}</p>
      {action && <div className="mt-4">{action}</div>}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-2.5 rounded-lg border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-xs text-rose-200">
      <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-rose-400" />
      <div>
        <div className="font-semibold">API Error</div>
        <div className="mt-0.5 text-rose-200/85">{message}</div>
      </div>
    </div>
  );
}
