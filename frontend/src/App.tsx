import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { MissionCanvas } from "./features/canvas/MissionCanvas";
import { PlaceholderPage } from "./pages/PlaceholderPage";

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      refetchOnWindowFocus: false,
    },
  },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <AppShell>
          <Routes>
            <Route path="/" element={<MissionCanvas />} />
            <Route
              path="/boardroom"
              element={
                <PlaceholderPage
                  title="Boardroom"
                  milestone="Milestone 5 (next)"
                  description="Streaming multi-agent debate and disagreement spectrum"
                />
              }
            />
            <Route
              path="/twin"
              element={
                <PlaceholderPage
                  title="Twin Lab"
                  milestone="Milestone 4 / 5"
                  description="Monte Carlo simulation charts and live what-if sliders"
                />
              }
            />
            <Route
              path="/roster"
              element={
                <PlaceholderPage
                  title="Agent Roster"
                  milestone="Milestone 2 / 5"
                  description="Autonomy levels (L0-L4), spending limits, and trust score history"
                />
              }
            />
            <Route
              path="/approvals"
              element={
                <PlaceholderPage
                  title="Approvals & Executive Brief"
                  milestone="Milestone 5 / 8"
                  description="Escalated authority gate decisions and one-click executive brief export"
                />
              }
            />
            <Route
              path="/audit"
              element={
                <PlaceholderPage
                  title="Audit Log"
                  milestone="Milestone 2 / 4"
                  description="Immutable ledger of promotions, demotions, overrides, and executions"
                />
              }
            />
            <Route
              path="/integrations"
              element={
                <PlaceholderPage
                  title="Integrations"
                  milestone="Milestone 7"
                  description="Slack, Google Sheets, and Gmail adapters with mock mode"
                />
              }
            />
            <Route
              path="/settings"
              element={
                <PlaceholderPage
                  title="Settings"
                  milestone="Milestone 2 / 3"
                  description="Organization policies, limits, and AI provider selection"
                />
              }
            />
            <Route path="*" element={<Navigate to="/" replace />} />
          </Routes>
        </AppShell>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
