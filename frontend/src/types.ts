export type Incident = {
  id: string;
  title: string;
  description: string;
  severity: string;
  status: string;
  affected_services: string[];
  resolution_notes: string | null;
  created_at: string;
  updated_at: string;
};

export type LogEntry = {
  id: string;
  timestamp: string;
  service: string;
  level: string;
  message: string;
  metadata: Record<string, unknown>;
};

export type Alert = {
  id: string;
  title: string;
  description: string;
  severity: string;
  status: string;
  service: string;
  evidence: string[];
  timestamp: string;
};

export type TimelineEntry = {
  id: string;
  incident_id: string;
  event_type: string;
  message: string;
  timestamp: string;
};

export type Correlation = {
  incident_id: string;
  alert_ids: string[];
  reason: string;
};

export type AgentFinding = {
  agent: string;
  status: string;
  summary: string;
  evidence: string[];
};

export type Hypothesis = {
  title: string;
  evidence_strength: string;
  explanation: string;
  supporting_evidence: string[];
  missing_evidence: string[];
};

export type Recommendation = {
  action: string;
  expected_impact: string;
  risk: string;
  verification: string;
  approval_required: boolean;
};

export type Investigation = {
  id: string;
  incident_id: string;
  status: string;
  mode: string;
  summary: string;
  agent_results: AgentFinding[];
  evidence: Array<{ source: string; fact: string; timestamp: string | null }>;
  hypotheses: Hypothesis[];
  recommendations: Recommendation[];
  historical_matches: Array<{
    id: string;
    title: string;
    resolution: string;
    lessons_learned: string;
    shared_terms: string[];
    shared_services: string[];
    disclaimer: string;
  }>;
};

export type HistoricalIncident = {
  id: string;
  title: string;
  description: string;
  symptoms: string[];
  affected_services: string[];
  related_logs: string[];
  root_cause_findings: string[];
  resolution: string;
  lessons_learned: string;
  resolved_at: string;
};

export type IntegrationStatus = {
  name: string;
  status: "not_configured" | "configured" | "healthy" | "unavailable";
  detail: string;
};

export type ServiceMetric = {
  service: string;
  status: string;
  request_volume: number;
  error_rate: number;
  response_latency_ms: number;
  simulated: boolean;
};

export type DemoScenario = {
  id: string;
  title: string;
  severity: string;
};
