import type { Alert, Correlation, DemoScenario, HistoricalIncident, Incident, IntegrationStatus, Investigation, LogEntry, ServiceMetric, TimelineEntry } from "./types";

const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000/api";

export async function getIncidents(): Promise<Incident[]> {
  const response = await fetch(`${API_URL}/incidents`);
  if (!response.ok) throw new Error("Unable to load incidents");
  return response.json();
}

export async function getLogs(): Promise<LogEntry[]> {
  const response = await fetch(`${API_URL}/logs?limit=20`);
  if (!response.ok) throw new Error("Unable to load logs");
  return response.json();
}

export async function getAlerts(): Promise<Alert[]> {
  const response = await fetch(`${API_URL}/alerts`);
  if (!response.ok) throw new Error("Unable to load alerts");
  return response.json();
}

export async function correlateAlerts(): Promise<Correlation[]> {
  const response = await fetch(`${API_URL}/incidents/correlate`, { method: "POST" });
  if (!response.ok) throw new Error("Unable to correlate alerts");
  return response.json();
}

export async function getTimeline(incidentId: string): Promise<TimelineEntry[]> {
  const response = await fetch(`${API_URL}/incidents/${incidentId}/timeline`);
  if (!response.ok) throw new Error("Unable to load incident timeline");
  return response.json();
}

export async function investigateIncident(incidentId: string): Promise<Investigation> {
  const response = await fetch(`${API_URL}/incidents/${incidentId}/investigate`, { method: "POST" });
  if (!response.ok) throw new Error("Unable to run investigation");
  return response.json();
}

export async function getInvestigation(incidentId: string): Promise<Investigation> {
  const response = await fetch(`${API_URL}/incidents/${incidentId}/investigation`);
  if (!response.ok) throw new Error("Investigation not available");
  return response.json();
}

export async function getHistoricalIncidents(): Promise<HistoricalIncident[]> {
  const response = await fetch(`${API_URL}/historical-incidents`);
  if (!response.ok) throw new Error("Unable to load historical incidents");
  return response.json();
}

export async function getIntegrationStatuses(): Promise<IntegrationStatus[]> {
  const response = await fetch(`${API_URL}/integrations/status`);
  if (!response.ok) throw new Error("Unable to load integration statuses");
  const payload = await response.json();
  return payload.integrations;
}

export async function testIntegration(name: string): Promise<IntegrationStatus> {
  const slug = name.toLowerCase().replace(/ /g, "-");
  const response = await fetch(`${API_URL}/integrations/test/${slug}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      message: "AI SRE Incident Commander integration test notification.",
    }),
  });
  if (!response.ok) {
    throw new Error(`Unable to test ${name}`);
  }
  return response.json();
}

export async function queryPrometheus(): Promise<{ results: unknown[] }> {
  const response = await fetch(`${API_URL}/integrations/prometheus/query`);
  if (!response.ok) throw new Error("Prometheus query failed; check its connection and configured query.");
  return response.json();
}

export async function importOpenSearchLogs(): Promise<{ fetched: number; imported: number; duplicates_or_invalid: number }> {
  const response = await fetch(`${API_URL}/integrations/opensearch/import-logs`, { method: "POST" });
  if (!response.ok) throw new Error("OpenSearch log import failed; check its connection and credentials.");
  return response.json();
}

export async function getKubernetesOverview(): Promise<{
  pods: { total: number; running: number };
  nodes: { total: number; ready: number };
}> {
  const response = await fetch(`${API_URL}/integrations/kubernetes/overview`);
  if (!response.ok) throw new Error("Kubernetes query failed; check its connection and credentials.");
  return response.json();
}

export async function getServiceMetrics(): Promise<ServiceMetric[]> {
  const response = await fetch(`${API_URL}/monitoring/services`);
  if (!response.ok) throw new Error("Unable to load service metrics");
  const payload = await response.json();
  return payload.services;
}

export async function getDemoScenarios(): Promise<DemoScenario[]> {
  const response = await fetch(`${API_URL}/demo/scenarios`);
  if (!response.ok) throw new Error("Unable to load demo scenarios");
  const payload = await response.json();
  return payload.scenarios;
}

export async function triggerDemo(scenario: string): Promise<{ incident_id: string; message: string }> {
  const response = await fetch(`${API_URL}/demo/trigger`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scenario }),
  });
  if (!response.ok) throw new Error("Unable to trigger demo scenario");
  return response.json();
}
