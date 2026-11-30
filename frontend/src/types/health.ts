export interface HealthStatus {
  status: "ok" | "degraded";
  service: string;
  version: string;
  database: string;
  database_connected: boolean;
  ai_provider: string;
}
