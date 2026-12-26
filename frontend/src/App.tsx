import { BrowserRouter, Route, Routes } from "react-router-dom";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Layout } from "./components/Layout";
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
    <Layout>
      <Routes>
        <Route path="/" element={<OverviewPage />} />
        <Route path="/operations" element={<AirportOpsPage />} />
        <Route path="/simulations" element={<SimulationsPage />} />
        <Route path="/experiments" element={<ExperimentsPage />} />
        <Route path="/comparison" element={<PolicyComparisonPage />} />
        <Route path="/disruptions" element={<DisruptionsPage />} />
        <Route path="/delays" element={<DelayAnalysisPage />} />
        <Route path="/resilience" element={<ResiliencePage />} />
        <Route path="/archive" element={<ResultsArchivePage />} />
        <Route path="/settings" element={<SettingsPage />} />
      </Routes>
    </Layout>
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
