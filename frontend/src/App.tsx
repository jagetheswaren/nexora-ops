import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AppShell } from "./components/layout/AppShell";
import { Overview } from "./pages/Overview";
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
            <Route path="/" element={<Overview />} />
            <Route
              path="/command"
              element={
                <PlaceholderPage
                  title="Command Center"
                  milestone="Milestone 6"
                  description="Natural-language directive parsing and agent assignment"
                />
              }
            />
            <Route
              path="/agents"
              element={
                <PlaceholderPage
                  title="Agent Workforce"
                  milestone="Milestone 4"
                  description="8 specialist agents, schemas, and tool permissions"
                />
              }
            />
            <Route
              path="/studio"
              element={
                <PlaceholderPage
                  title="Workflow Studio"
                  milestone="Milestone 10"
                  description="Visual DAG editor powered by React Flow"
                />
              }
            />
            <Route
              path="/executions"
              element={
                <PlaceholderPage
                  title="Live Executions"
                  milestone="Milestone 7"
                  description="WebSocket live agent stream and run diagnostics"
                />
              }
            />
            <Route
              path="/approvals"
              element={
                <PlaceholderPage
                  title="Approval Center"
                  milestone="Milestone 8"
                  description="Human-in-the-loop review queue and policy checks"
                />
              }
            />
            <Route
              path="/integrations"
              element={
                <PlaceholderPage
                  title="Integrations"
                  milestone="Milestone 9"
                  description="Slack, Gmail, Google Sheets, and GitHub adapters"
                />
              }
            />
            <Route
              path="/analytics"
              element={
                <PlaceholderPage
                  title="Analytics"
                  milestone="Milestone 11"
                  description="Operational throughput, cost impact, and risk metrics"
                />
              }
            />
            <Route
              path="/reports"
              element={
                <PlaceholderPage
                  title="Reports"
                  milestone="Milestone 11"
                  description="Exportable executive summaries and CSV/PDF bundles"
                />
              }
            />
            <Route
              path="/audit"
              element={
                <PlaceholderPage
                  title="Audit Logs"
                  milestone="Milestone 11"
                  description="Immutable ledger of agent and user actions"
                />
              }
            />
            <Route
              path="/settings"
              element={
                <PlaceholderPage
                  title="Settings"
                  milestone="Milestone 3"
                  description="Organization configuration, RBAC, and AI provider mode"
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
