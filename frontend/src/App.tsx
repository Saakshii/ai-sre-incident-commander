import { useEffect, useState } from "react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { correlateAlerts, getAlerts, getDemoScenarios, getHistoricalIncidents, getIncidents, getIntegrationStatuses, getLogs, getServiceMetrics, getTimeline, investigateIncident, triggerDemo } from "./api";
import type { Alert, Correlation, DemoScenario, HistoricalIncident, Incident, IntegrationStatus, Investigation, LogEntry, ServiceMetric, TimelineEntry } from "./types";

const trend = [
  { time: "00:00", errors: 12 },
  { time: "04:00", errors: 18 },
  { time: "08:00", errors: 15 },
  { time: "12:00", errors: 28 },
  { time: "16:00", errors: 22 },
  { time: "20:00", errors: 34 },
  { time: "Now", errors: 21 },
];

function App() {
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [alerts, setAlerts] = useState<Alert[]>([]);
  const [correlations, setCorrelations] = useState<Correlation[]>([]);
  const [timeline, setTimeline] = useState<TimelineEntry[]>([]);
  const [investigation, setInvestigation] = useState<Investigation | null>(null);
  const [historicalIncidents, setHistoricalIncidents] = useState<HistoricalIncident[]>([]);
  const [integrations, setIntegrations] = useState<IntegrationStatus[]>([]);
  const [serviceMetrics, setServiceMetrics] = useState<ServiceMetric[]>([]);
  const [demoScenarios, setDemoScenarios] = useState<DemoScenario[]>([]);
  const [lastDemoIncident, setLastDemoIncident] = useState("");
  const [error, setError] = useState("");

  useEffect(() => {
    Promise.all([
      getIncidents(),
      getLogs(),
      getAlerts(),
      getHistoricalIncidents(),
      getIntegrationStatuses(),
      getServiceMetrics(),
      getDemoScenarios(),
    ])
      .then(([incidentData, logData, alertData, historyData, integrationData, metricData, demoData]) => {
        setIncidents(incidentData);
        setLogs(logData);
        setAlerts(alertData);
        setHistoricalIncidents(historyData);
        setIntegrations(integrationData);
        setServiceMetrics(metricData);
        setDemoScenarios(demoData);
      })
      .catch((reason) => setError(reason.message));
  }, []);

  const openCount = incidents.filter(
    (incident) => !["Resolved", "Closed"].includes(incident.status),
  ).length;

  async function runCorrelation() {
    try {
      const result = await correlateAlerts();
      setCorrelations(result);
      if (result.length > 0) {
        setTimeline(await getTimeline(result[0].incident_id));
      }
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Correlation failed");
    }
  }

  async function runInvestigation() {
    if (correlations.length === 0) {
      setError("Create a correlated incident before starting investigation.");
      return;
    }
    try {
      const result = await investigateIncident(correlations[0].incident_id);
      setInvestigation(result);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Investigation failed");
    }
  }

  async function runDemo(scenario: string) {
    try {
      const result = await triggerDemo(scenario);
      setLastDemoIncident(result.incident_id);
      setError("");
      const incidentData = await getIncidents();
      setIncidents(incidentData);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Demo trigger failed");
    }
  }

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand"><span className="brand-mark">IC</span><span>Incident Commander</span></div>
        <nav>
          <button className="nav-item active">Overview</button>
          <button className="nav-item">Incidents</button>
          <button className="nav-item">Logs</button>
          <button className="nav-item">Services</button>
          <button className="nav-item">AI Investigation</button>
          <button className="nav-item">Demo Centre</button>
          <button className="nav-item">Settings</button>
        </nav>
        <div className="environment"><span className="status-dot" /> Local environment</div>
      </aside>

      <main>
        <header className="topbar">
          <div><p className="eyebrow">OPERATIONS</p><h1>System overview</h1></div>
          <div className="top-actions"><span className="demo-badge">SIMULATED DATA</span><button>Run demo</button></div>
        </header>

        {error && <div className="error-banner">{error}. Start the backend on port 8000.</div>}

        <section className="metrics">
          <article><p>Total incidents</p><strong>{incidents.length}</strong><span>Demo workspace</span></article>
          <article><p>Open incidents</p><strong>{openCount}</strong><span>Require attention</span></article>
          <article><p>Critical incidents</p><strong>{incidents.filter((item) => item.severity === "Critical").length}</strong><span>Highest severity</span></article>
          <article><p>Resolved incidents</p><strong>{incidents.filter((item) => item.status === "Resolved").length}</strong><span>Last 24 hours</span></article>
        </section>

        <section className="grid">
          <article className="panel trend-panel">
            <div className="panel-header"><div><p className="eyebrow">OBSERVABILITY</p><h2>Error trend</h2></div><span>Last 24h</span></div>
            <div className="chart"><ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend}>
                <defs><linearGradient id="errorFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#7c6cf5" stopOpacity={0.35}/><stop offset="95%" stopColor="#7c6cf5" stopOpacity={0}/></linearGradient></defs>
                <CartesianGrid stroke="#202c3d" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="#7f8ba3" fontSize={12}/>
                <YAxis stroke="#7f8ba3" fontSize={12}/>
                <Tooltip contentStyle={{ background: "#111c2d", border: "1px solid #29374a" }}/>
                <Area type="monotone" dataKey="errors" stroke="#9185ff" fill="url(#errorFill)" strokeWidth={2}/>
              </AreaChart>
            </ResponsiveContainer></div>
          </article>

          <article className="panel services-panel">
            <div className="panel-header"><div><p className="eyebrow">INFRASTRUCTURE</p><h2>Service health</h2></div></div>
            {["API Gateway", "Payment", "Order", "User"].map((service, index) => (
              <div className="service-row" key={service}>
                <span className={`service-status ${index === 1 ? "warning" : ""}`} />
                <span>{service}</span><strong>{index === 1 ? "Degraded" : "Healthy"}</strong>
              </div>
            ))}
          </article>
        </section>

        <section className="panel incidents-panel">
          <div className="panel-header"><div><p className="eyebrow">ACTIVE WORK</p><h2>Recent incidents</h2></div><button className="text-button">View all</button></div>
          <div className="incident-table">
            {incidents.map((incident) => (
              <div className="incident-row" key={incident.id}>
                <span className={`severity ${incident.severity.toLowerCase()}`}>{incident.severity}</span>
                <div><strong>{incident.title}</strong><p>{incident.affected_services.join(", ")}</p></div>
                <span className="status">{incident.status}</span>
              </div>
            ))}
          </div>
        </section>

        <section className="grid phase-two-grid">
          <article className="panel log-panel">
            <div className="panel-header">
              <div><p className="eyebrow">LOG EXPLORER</p><h2>Recent log entries</h2></div>
              <span>{logs.length} shown</span>
            </div>
            <div className="log-table">
              {logs.slice(0, 6).map((log) => (
                <div className="log-row" key={log.id}>
                  <span className={`log-level ${log.level.toLowerCase()}`}>{log.level}</span>
                  <div><strong>{log.service}</strong><p>{log.message}</p></div>
                  <time>{new Date(log.timestamp).toLocaleTimeString()}</time>
                </div>
              ))}
              {logs.length === 0 && <p className="empty-state">No log entries available.</p>}
            </div>
          </article>

          <article className="panel alert-panel">
            <div className="panel-header">
              <div><p className="eyebrow">DETECTION ENGINE</p><h2>Active alerts</h2></div>
              <span>{alerts.filter((alert) => alert.status === "Open").length} open</span>
            </div>
            <div className="alert-list">
              {alerts.map((alert) => (
                <div className="alert-row" key={alert.id}>
                  <span className={`severity ${alert.severity.toLowerCase()}`}>{alert.severity}</span>
                  <div><strong>{alert.title}</strong><p>{alert.service}</p></div>
                </div>
              ))}
              {alerts.length === 0 && <p className="empty-state">No alerts detected. Run detection after ingesting logs.</p>}
            </div>
          </article>
        </section>

        <section className="panel correlation-panel">
          <div className="panel-header">
            <div><p className="eyebrow">CORRELATION ENGINE</p><h2>Related alert groups</h2></div>
            <button className="text-button" onClick={runCorrelation}>Correlate alerts</button>
          </div>
          {correlations.map((correlation) => (
            <div className="correlation-row" key={correlation.incident_id}>
              <strong>{correlation.alert_ids.length} alerts grouped</strong>
              <p>{correlation.reason}</p>
            </div>
          ))}
          {correlations.length === 0 && (
            <p className="empty-state">Run correlation to group potentially related alerts. Results are hypotheses, not proven causes.</p>
          )}
          {timeline.length > 0 && (
            <div className="timeline">
              <p className="eyebrow">INCIDENT TIMELINE</p>
              {timeline.map((entry) => (
                <div className="timeline-row" key={entry.id}>
                  <time>{new Date(entry.timestamp).toLocaleString()}</time>
                  <div><strong>{entry.event_type}</strong><p>{entry.message}</p></div>
                </div>
              ))}
            </div>
          )}
        </section>

        <section className="panel investigation-panel">
          <div className="panel-header">
            <div><p className="eyebrow">AI INVESTIGATION</p><h2>Evidence-based analysis</h2></div>
            <button className="text-button" onClick={runInvestigation}>Run investigation</button>
          </div>
          {investigation ? (
            <>
              <div className="investigation-summary">
                <span className="mode-badge">{investigation.mode}</span>
                <p>{investigation.summary}</p>
              </div>
              <div className="agent-grid">
                {investigation.agent_results.map((agent) => (
                  <article className="agent-card" key={agent.agent}>
                    <strong>{agent.agent}</strong>
                    <p>{agent.summary}</p>
                    <span>{agent.status}</span>
                  </article>
                ))}
              </div>
              <div className="hypothesis-list">
                {investigation.hypotheses.map((hypothesis) => (
                  <article key={hypothesis.title}>
                    <div><strong>{hypothesis.title}</strong><span>{hypothesis.evidence_strength} evidence</span></div>
                    <p>{hypothesis.explanation}</p>
                  </article>
                ))}
              </div>
              <div className="recommendation-list">
                {investigation.recommendations.map((recommendation) => (
                  <article key={recommendation.action}>
                    <strong>{recommendation.action}</strong>
                    <p>{recommendation.expected_impact}</p>
                    <span>Risk: {recommendation.risk} · Human approval required</span>
                  </article>
                ))}
              </div>
              {investigation.historical_matches.length > 0 && (
                <div className="historical-matches">
                  <p className="eyebrow">HISTORICAL INCIDENT MATCHES</p>
                  {investigation.historical_matches.map((match) => (
                    <article key={match.id}>
                      <strong>{match.title}</strong>
                      <p>{match.resolution}</p>
                      <span>{match.shared_services.join(", ") || "No shared service identified"}</span>
                      <small>{match.disclaimer}</small>
                    </article>
                  ))}
                </div>
              )}
            </>
          ) : (
            <p className="empty-state">No investigation run yet. Rule-based analysis works without an LLM or API key.</p>
          )}
        </section>

        <section className="panel history-panel">
          <div className="panel-header">
            <div><p className="eyebrow">KNOWLEDGE BASE</p><h2>Historical incidents</h2></div>
            <span>{historicalIncidents.length} records</span>
          </div>
          <div className="history-list">
            {historicalIncidents.map((record) => (
              <article key={record.id}>
                <strong>{record.title}</strong>
                <p>{record.description}</p>
                <span>{record.affected_services.join(", ")}</span>
              </article>
            ))}
          </div>
        </section>

        <section className="grid phase-six-grid">
          <article className="panel monitoring-panel">
            <div className="panel-header">
              <div><p className="eyebrow">SERVICE MONITORING</p><h2>Simulated service health</h2></div>
              <span>Phase 6 demo</span>
            </div>
            <div className="monitoring-table">
              {serviceMetrics.map((metric) => (
                <div className="monitoring-row" key={metric.service}>
                  <div><strong>{metric.service}</strong><p>{metric.status}</p></div>
                  <span>{metric.request_volume} req/min</span>
                  <span>{metric.error_rate}% errors</span>
                  <span>{metric.response_latency_ms} ms</span>
                </div>
              ))}
            </div>
          </article>

          <article className="panel integration-panel">
            <div className="panel-header">
              <div><p className="eyebrow">INTEGRATIONS</p><h2>Connection status</h2></div>
              <span>{integrations.filter((item) => item.status === "healthy").length} healthy</span>
            </div>
            <div className="integration-list">
              {integrations.map((integration) => (
                <div className="integration-row" key={integration.name}>
                  <span className={`integration-status ${integration.status}`} />
                  <div><strong>{integration.name}</strong><p>{integration.detail}</p></div>
                </div>
              ))}
            </div>
          </article>
        </section>

        <section className="panel demo-panel">
          <div className="panel-header">
            <div><p className="eyebrow">DEMO CENTRE</p><h2>Controlled incident scenarios</h2></div>
            <span>SIMULATED ONLY</span>
          </div>
          <div className="demo-grid">
            {demoScenarios.map((scenario) => (
              <article key={scenario.id}>
                <span className={`severity ${scenario.severity.toLowerCase()}`}>{scenario.severity}</span>
                <strong>{scenario.title}</strong>
                <button onClick={() => runDemo(scenario.id)}>Trigger scenario</button>
              </article>
            ))}
          </div>
          {lastDemoIncident && (
            <div className="demo-result">
              Synthetic incident created: <strong>{lastDemoIncident}</strong>
              <span className="report-actions">
                <a href={`${import.meta.env.VITE_API_URL ?? "http://localhost:8000/api"}/incidents/${lastDemoIncident}/report/markdown`} target="_blank" rel="noreferrer">Markdown</a>
                <a href={`${import.meta.env.VITE_API_URL ?? "http://localhost:8000/api"}/incidents/${lastDemoIncident}/report/pdf`} target="_blank" rel="noreferrer">PDF</a>
              </span>
            </div>
          )}
        </section>
      </main>
    </div>
  );
}

export default App;
