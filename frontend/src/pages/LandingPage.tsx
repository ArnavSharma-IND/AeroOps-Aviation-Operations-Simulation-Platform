import { useState } from "react";
import { Link } from "react-router-dom";
import { Menu } from "lucide-react";
import { MobileNavigation } from "../components/Layout";

const HERO_VIDEO_URL =
  "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260806_133255_956f653f-5d80-4b06-abd5-0f46c98b60fa.mp4";

const HERO_POSTER_URL =
  "https://d8j0ntlcm91z4.cloudfront.net/user_38xzZboKViGWJOttwIXH07lWA1P/hf_20260806_132328_5f9029c8-218f-4489-82b6-29ff2849920e.png";

const LANDING_NAV = [
  { to: "/overview", label: "OVERVIEW" },
  { to: "/operations", label: "OPERATIONS" },
  { to: "/simulations", label: "SIMULATIONS" },
  { to: "/experiments", label: "EXPERIMENTS" },
  { to: "/comparison", label: "RESEARCH" },
  { to: "/archive", label: "DOCUMENTATION" },
];

export function LandingPage() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="relative min-h-screen w-full overflow-hidden bg-black text-white">
      {/* Full-bleed background video with exact supplied poster fallback */}
      <video
        className="pointer-events-none fixed inset-0 h-full w-full object-cover"
        src={HERO_VIDEO_URL}
        poster={HERO_POSTER_URL}
        autoPlay
        muted
        loop
        playsInline
        preload="auto"
        aria-hidden="true"
      />

      {/* Dual desktop scrim / responsive mobile scrim */}
      <div className="hero-scrim-desktop pointer-events-none fixed inset-0" aria-hidden="true" />

      <div className="relative z-10 flex min-h-screen flex-col justify-between">
        {/* Minimal ECHOID top bar */}
        <header
          className="flex items-center justify-between px-6 py-6 lg:px-12"
          style={{ paddingTop: "max(1.5rem, env(safe-area-inset-top))" }}
        >
          <Link
            to="/"
            className="font-display text-sm font-light uppercase tracking-[0.42em] text-white transition-opacity hover:opacity-80"
          >
            AEROOPS
          </Link>

          <nav className="hidden items-center gap-7 lg:flex" aria-label="Landing navigation">
            {LANDING_NAV.map((item) => (
              <Link
                key={item.to}
                to={item.to}
                className="font-mono-tech text-[11px] font-normal uppercase tracking-[0.22em] text-[var(--text-dim)] transition-colors hover:text-white"
              >
                {item.label}
              </Link>
            ))}
            <Link
              to="/overview"
              className="font-mono-tech border border-[var(--line-strong)] bg-[var(--fill-ghost)] px-5 py-2 text-[11px] font-normal uppercase tracking-[0.22em] text-white transition-colors hover:border-white hover:bg-white hover:text-black"
            >
              ENTER
            </Link>
          </nav>

          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
            className="border border-[var(--line)] bg-black/40 p-2 text-white lg:hidden"
          >
            <Menu className="h-4 w-4" />
          </button>
        </header>

        <MobileNavigation
          open={mobileOpen}
          onClose={() => setMobileOpen(false)}
          isConnected={true}
        />

        {/* Right-aligned ECHOID hero panel */}
        <main className="mx-auto flex w-full max-w-7xl flex-1 items-center justify-end px-6 py-12 lg:px-12">
          <div className="w-full max-w-md space-y-7 text-left">
            <div>
              <span className="font-mono-tech inline-block border border-[var(--line)] bg-[var(--fill-ghost)] px-3 py-1.5 text-[11px] font-normal uppercase tracking-[0.24em] text-[var(--text-dim)]">
                [ SIMULATION ENTRY ]
              </span>
            </div>

            <div className="space-y-4">
              <h1 className="font-display text-5xl font-extralight uppercase leading-none tracking-[0.18em] text-white sm:text-6xl lg:text-7xl">
                AEROOPS
              </h1>
              <p className="font-mono-tech text-[11px] font-light uppercase leading-relaxed tracking-[0.2em] text-[var(--text-dim)]">
                Discrete-event airport resource allocation, delay propagation &amp; operational
                resilience.
              </p>
            </div>

            <div className="h-px w-full bg-[var(--line)]" />

            <div className="flex flex-col gap-3">
              <Link
                to="/overview"
                className="font-mono-tech flex w-full items-center justify-center border border-[var(--line-strong)] bg-[var(--fill-solid)] px-6 py-3.5 text-[11px] font-normal uppercase tracking-[0.22em] text-white transition-colors hover:border-white hover:bg-white hover:text-black"
              >
                Launch Platform
              </Link>
              <Link
                to="/comparison"
                className="font-mono-tech flex w-full items-center justify-center border border-[var(--line)] bg-[var(--fill-ghost)] px-6 py-3.5 text-[11px] font-normal uppercase tracking-[0.22em] text-[var(--text-dim)] transition-colors hover:border-[var(--line-strong)] hover:text-white"
              >
                Explore Research
              </Link>
            </div>
          </div>
        </main>

        {/* Minimal footer */}
        <footer
          className="flex flex-wrap items-center justify-between gap-2 px-6 py-6 font-mono-tech text-[10px] font-light uppercase tracking-[0.22em] text-[var(--text-dimmer)] lg:px-12"
          style={{ paddingBottom: "max(1.5rem, env(safe-area-inset-bottom))" }}
        >
          <span>AEROOPS · DES BENCHMARK</span>
          <span>SIMULATED RESEARCH OUTPUTS ONLY</span>
        </footer>
      </div>
    </div>
  );
}
