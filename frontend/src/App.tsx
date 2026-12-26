import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { AppShell } from "./components/Layout";
import { LandingPage } from "./pages/LandingPage";
import { OverviewPage } from "./pages/OverviewPage";
import { AirportOpsPage } from "./pages/AirportOpsPage";
import { SimulationsPage } from "./pages/SimulationsPage";
import { ExperimentsPage } from "./pages/ExperimentsPage";
import { PolicyComparisonPage } from "./pages/PolicyComparisonPage";
import { DisruptionsPage } from "./pages/DisruptionsPage";
import { DelayAnalysisPage } from "./pages/DelayAnalysisPage";
import { ResiliencePage } from "./pages/ResiliencePage";
import { ResultsArchivePage } from "./pages/ResultsArchivePage";
import { SettingsPage } from "./pages/SettingsPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 10_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
});

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<LandingPage />} />
      <Route
        path="/overview"
        element={
          <AppShell>
            <OverviewPage />
          </AppShell>
        }
      />
      <Route
        path="/operations"
        element={
          <AppShell>
            <AirportOpsPage />
          </AppShell>
        }
      />
      <Route
        path="/simulations"
        element={
          <AppShell>
            <SimulationsPage />
          </AppShell>
        }
      />
      <Route
        path="/experiments"
        element={
          <AppShell>
            <ExperimentsPage />
          </AppShell>
        }
      />
      <Route
        path="/comparison"
        element={
          <AppShell>
            <PolicyComparisonPage />
          </AppShell>
        }
      />
      <Route
        path="/disruptions"
        element={
          <AppShell>
            <DisruptionsPage />
          </AppShell>
        }
      />
      <Route
        path="/delays"
        element={
          <AppShell>
            <DelayAnalysisPage />
          </AppShell>
        }
      />
      <Route
        path="/resilience"
        element={
          <AppShell>
            <ResiliencePage />
          </AppShell>
        }
      />
      <Route
        path="/archive"
        element={
          <AppShell>
            <ResultsArchivePage />
          </AppShell>
        }
      />
      <Route
        path="/settings"
        element={
          <AppShell>
            <SettingsPage />
          </AppShell>
        }
      />
    </Routes>
  );
}

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </QueryClientProvider>
  );
}
