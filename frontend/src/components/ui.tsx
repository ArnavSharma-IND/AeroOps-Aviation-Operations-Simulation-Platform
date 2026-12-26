import type { ButtonHTMLAttributes, ReactNode } from "react";
import { AlertTriangle, Loader2 } from "lucide-react";

export function TechnicalLabel({
  children,
  brackets = false,
  className = "",
}: {
  children: ReactNode;
  brackets?: boolean;
  className?: string;
}) {
  return (
    <span
      className={`font-mono-tech inline-flex items-center text-[11px] font-normal uppercase tracking-[0.22em] text-[var(--text-dim)] ${
        brackets ? "border border-[var(--line)] bg-[var(--fill-ghost)] px-3 py-1" : ""
      } ${className}`}
    >
      {brackets ? `[ ${children} ]` : children}
    </span>
  );
}

export function PageHeader({
  label,
  title,
  description,
  action,
}: {
  label?: string;
  title: string;
  description?: string;
  action?: ReactNode;
}) {
  return (
    <header className="flex flex-wrap items-end justify-between gap-4 border-b border-[var(--line)] pb-6">
      <div>
        {label && (
          <TechnicalLabel brackets className="mb-4">
            {label}
          </TechnicalLabel>
        )}
        <h1 className="font-display text-3xl font-extralight uppercase tracking-[0.14em] text-white sm:text-4xl">
          {title}
        </h1>
        {description && (
          <p className="mt-2.5 max-w-2xl text-sm font-light leading-relaxed text-[var(--text-dim)]">
            {description}
          </p>
        )}
      </div>
      {action && <div className="w-full min-w-0 sm:w-auto sm:shrink-0">{action}</div>}
    </header>
  );
}

export function SectionHeader({
  title,
  subtitle,
  action,
}: {
  title: string;
  subtitle?: string;
  action?: ReactNode;
}) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-2">
      <div>
        <h2 className="font-display text-base font-light uppercase tracking-[0.12em] text-white">
          {title}
        </h2>
        {subtitle && (
          <p className="font-mono-tech mt-0.5 text-[11px] font-light text-[var(--text-dimmer)]">
            {subtitle}
          </p>
        )}
      </div>
      {action}
    </div>
  );
}

export function ActionButton({
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      {...props}
      className={`font-mono-tech inline-flex items-center justify-center border border-[var(--line-strong)] bg-[var(--fill-solid)] px-5 py-2.5 text-[11px] font-normal uppercase tracking-[0.2em] text-white transition-colors duration-150 hover:border-white hover:bg-white hover:text-black disabled:cursor-not-allowed disabled:opacity-40 ${className}`}
    />
  );
}

export function GhostButton({
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      {...props}
      className={`font-mono-tech inline-flex items-center justify-center border border-[var(--line)] bg-[var(--fill-ghost)] px-4 py-2 text-[11px] font-normal uppercase tracking-[0.18em] text-[var(--text-dim)] transition-colors duration-150 hover:border-[var(--line-strong)] hover:bg-[var(--fill-solid)] hover:text-white disabled:cursor-not-allowed disabled:opacity-40 ${className}`}
    />
  );
}

export function DataPanel({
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
      className={`min-w-0 border border-[var(--line)] bg-[var(--surface)] ${className}`}
    >
      {(title || action) && (
        <header className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] px-5 py-3.5">
          <div>
            {title && (
              <h2 className="font-mono-tech text-[11px] font-normal uppercase tracking-[0.2em] text-white">
                {title}
              </h2>
            )}
            {subtitle && (
              <p className="font-mono-tech mt-1 text-[11px] font-light text-[var(--text-dimmer)]">
                {subtitle}
              </p>
            )}
          </div>
          {action}
        </header>
      )}
      <div className="p-5">{children}</div>
    </section>
  );
}

export const Panel = DataPanel;

export function MetricDisplay({
  label,
  value,
  unit,
  hint,
}: {
  label: string;
  value: string | number;
  unit?: string;
  hint?: string;
  accent?: string;
}) {
  return (
    <div className="border border-[var(--line)] bg-[var(--surface)] p-4">
      <div className="font-mono-tech text-[10px] font-normal uppercase tracking-[0.2em] text-[var(--text-dimmer)]">
        {label}
      </div>
      <div className="mt-2.5 flex items-baseline gap-1.5 font-display text-2xl font-extralight tabular-nums text-white sm:text-3xl">
        <span>{value}</span>
        {unit && (
          <span className="font-mono-tech text-[10px] font-light uppercase tracking-wider text-[var(--text-dim)]">
            {unit}
          </span>
        )}
      </div>
      {hint && (
        <div className="font-mono-tech mt-2 truncate text-[10px] font-light text-[var(--text-dimmer)]">
          {hint}
        </div>
      )}
    </div>
  );
}

export const StatCard = MetricDisplay;

export function ChartContainer({
  heightClass = "h-64",
  children,
}: {
  heightClass?: string;
  children: ReactNode;
}) {
  return <div className={`w-full ${heightClass}`}>{children}</div>;
}

export function DataTable({
  headers,
  children,
}: {
  headers: string[];
  children: ReactNode;
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead className="border-b border-[var(--line-strong)] font-mono-tech text-[10px] font-normal uppercase tracking-[0.18em] text-[var(--text-dimmer)]">
          <tr>
            {headers.map((h) => (
              <th key={h} className="whitespace-nowrap py-2.5 pr-4 font-normal">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-[var(--line)] font-mono-tech text-[11px] font-light">
          {children}
        </tbody>
      </table>
    </div>
  );
}

export function StatusBadge({ status }: { status: string }) {
  const up = status.toUpperCase();
  const isStrong = up === "COMPLETED" || up === "OK";
  const isActive = up === "RUNNING" || up === "QUEUED";
  const isFail = up === "FAILED";
  const cls = isStrong
    ? "border-[var(--line-strong)] bg-[var(--fill-solid)] text-white"
    : isActive
    ? "border-[var(--line)] bg-[var(--fill-ghost)] text-[var(--text-dim)]"
    : isFail
    ? "border-white/50 bg-white/15 text-white"
    : "border-[var(--line)] text-[var(--text-dimmer)]";

  return (
    <span
      className={`font-mono-tech inline-flex items-center border px-2 py-0.5 text-[10px] font-normal uppercase tracking-[0.16em] ${cls}`}
    >
      {status}
    </span>
  );
}

export function ProvenanceBadge({ tag }: { tag: string }) {
  return (
    <span className="font-mono-tech inline-flex items-center border border-[var(--line)] bg-[var(--fill-ghost)] px-2 py-0.5 text-[10px] font-light uppercase tracking-[0.14em] text-[var(--text-dim)]">
      {tag}
    </span>
  );
}

export function SimulationNotice({ children }: { children?: ReactNode }) {
  return (
    <div className="flex items-start gap-2.5 border border-[var(--line)] bg-[var(--fill-ghost)] px-4 py-2.5 font-mono-tech text-[11px] font-light leading-relaxed text-[var(--text-dim)]">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[var(--text-dim)]" />
      <span>
        {children ??
          "SIMULATED RESEARCH OUTPUTS ONLY (SYNTHETIC_INPUT / SIMULATION_OUTPUT). NOT LIVE ATC, SURVEILLANCE, OR CERTIFIED SAFETY DATA."}
      </span>
    </div>
  );
}

export function LoadingState({ label = "Loading data from API..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2.5 border border-[var(--line)] bg-[var(--surface)] py-14 font-mono-tech text-[11px] uppercase tracking-[0.18em] text-[var(--text-dim)]">
      <Loader2 className="h-3.5 w-3.5 animate-spin text-white" />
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
    <div className="flex flex-col items-center justify-center border border-dashed border-[var(--line)] bg-[var(--surface)] px-6 py-12 text-center">
      <h3 className="font-display text-sm font-light uppercase tracking-[0.14em] text-white">
        {title}
      </h3>
      <p className="mt-2 max-w-md text-xs font-light leading-relaxed text-[var(--text-dim)]">
        {description}
      </p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}

export function ErrorState({ message }: { message: string }) {
  return (
    <div className="flex items-start gap-3 border border-[var(--line-strong)] bg-[var(--surface-elevated)] px-4 py-3 font-mono-tech text-[11px] text-white">
      <AlertTriangle className="mt-0.5 h-3.5 w-3.5 shrink-0 text-white" />
      <div>
        <div className="uppercase tracking-[0.18em]">API Error</div>
        <div className="mt-1 font-light text-[var(--text-dim)]">{message}</div>
      </div>
    </div>
  );
}

export const ECHOID_CHART_TOOLTIP = {
  backgroundColor: "#08090b",
  border: "1px solid rgba(255,255,255,0.26)",
  borderRadius: "0px",
  color: "#ffffff",
  fontFamily: "JetBrains Mono, monospace",
  fontSize: "11px",
};
