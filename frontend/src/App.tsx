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
import { correlateAlerts, getAlerts, getDemoScenarios, getHistoricalIncidents, getIncidents, getIntegrationStatuses, getKubernetesOverview, getLogs, getServiceMetrics, getTimeline, importOpenSearchLogs, investigateIncident, queryPrometheus, testIntegration, triggerDemo } from "./api";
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

const tabs = [
  "Overview",
  "Incidents",
  "Logs",
  "Services",
  "AI Investigation",
  "Demo Centre",
  "Settings",
] as const;

type DashboardTab = (typeof tabs)[number];
type IncidentFilter = "all" | "open" | "Critical" | "High" | "Medium" | "Low" | "resolved";
type PaletteCommand = {
  id: string;
  label: string;
  description: string;
  group: "Navigate" | "Quick actions";
  action: () => void;
};

function NavigationIcon({ tab }: { tab: DashboardTab }) {
  const common = {
    className: "nav-icon",
    viewBox: "0 0 20 20",
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.6,
    strokeLinecap: "round" as const,
    strokeLinejoin: "round" as const,
    "aria-hidden": true as const,
  };

  switch (tab) {
    case "Overview":
      return <svg {...common}><rect x="3" y="3" width="5.5" height="5.5" rx="1" /><rect x="11.5" y="3" width="5.5" height="5.5" rx="1" /><rect x="3" y="11.5" width="5.5" height="5.5" rx="1" /><rect x="11.5" y="11.5" width="5.5" height="5.5" rx="1" /></svg>;
    case "Incidents":
      return <svg {...common}><path d="M10 3 2.8 16h14.4L10 3Z" /><path d="M10 7.5v4.2M10 14.2h.01" /></svg>;
    case "Logs":
      return <svg {...common}><path d="M4 5h12M4 10h12M4 15h8" /><circle cx="2.5" cy="5" r=".35" fill="currentColor" /><circle cx="2.5" cy="10" r=".35" fill="currentColor" /><circle cx="2.5" cy="15" r=".35" fill="currentColor" /></svg>;
    case "Services":
      return <svg {...common}><rect x="3" y="3" width="5" height="5" rx="1" /><rect x="12" y="3" width="5" height="5" rx="1" /><rect x="7.5" y="12" width="5" height="5" rx="1" /><path d="M5.5 8v2h9V8m-4.5 2v2" /></svg>;
    case "AI Investigation":
      return <svg {...common}><circle cx="8.5" cy="8.5" r="5" /><path d="m12.2 12.2 4.3 4.3M7 8.5h3M8.5 7v3" /></svg>;
    case "Demo Centre":
      return <svg {...common}><rect x="3" y="3" width="14" height="14" rx="3" /><path d="m8 6.8 5.2 3.2L8 13.2V6.8Z" /></svg>;
    case "Settings":
      return <svg {...common}><path d="M4 5h12M4 10h12M4 15h12" /><circle cx="8" cy="5" r="1.5" fill="#111a28" /><circle cx="13" cy="10" r="1.5" fill="#111a28" /><circle cx="7" cy="15" r="1.5" fill="#111a28" /></svg>;
  }
}

const topologyNodes = [
  { id: "users", label: "Users", detail: "Entry point", x: 20, y: 163, kind: "external" },
  { id: "gateway", label: "API Gateway", detail: "", x: 225, y: 163, kind: "service" },
  { id: "orders", label: "Order Service", detail: "", x: 465, y: 62, kind: "service" },
  { id: "payments", label: "Payment Service", detail: "", x: 465, y: 181, kind: "service" },
  { id: "inventory", label: "Inventory Service", detail: "", x: 695, y: 62, kind: "service" },
  { id: "notifications", label: "Notification Service", detail: "", x: 695, y: 181, kind: "service" },
  { id: "database", label: "Postgres", detail: "Data store", x: 465, y: 300, kind: "database" },
] as const;

const topologyEdges = [
  "M 160 197 H 225",
  "M 385 180 L 465 112",
  "M 385 197 L 465 215",
  "M 625 96 H 695",
  "M 545 130 V 181",
  "M 625 111 L 695 201",
  "M 545 249 V 300",
];

function ServiceTopology({ metrics }: { metrics: ServiceMetric[] }) {
  const metricByService = new Map(metrics.map((metric) => [metric.service, metric]));

  return (
    <section className="panel topology-panel">
      <div className="panel-header">
        <div><p className="eyebrow">SERVICE TOPOLOGY</p><h2>Service dependencies</h2></div>
        <span>Illustrative demo map</span>
      </div>
      <div className="topology-scroll">
        <svg
          className="topology-graph"
          viewBox="0 0 880 390"
          role="img"
          aria-label="Illustrative service dependency graph. Users connect to the API Gateway, which connects to Order and Payment Services. Order Service connects to Payment, Inventory, and Notification Services. Payment Service connects to Postgres."
        >
          <defs>
            <marker id="topology-arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
              <path d="M 0 0 L 10 5 L 0 10 z" className="topology-arrowhead" />
            </marker>
          </defs>
          {topologyEdges.map((edge) => (
            <path key={edge} d={edge} className="topology-edge" markerEnd="url(#topology-arrow)" />
          ))}
          {topologyNodes.map((node) => {
            const metric = node.kind === "service" ? metricByService.get(node.label) : undefined;
            const status = metric?.status ?? node.detail;
            const statusClass = metric
              ? metric.status.toLowerCase() === "healthy" ? "healthy" : "degraded"
              : node.kind;

            return (
              <g key={node.id} className={`topology-node ${statusClass}`} transform={`translate(${node.x} ${node.y})`}>
                <rect width="160" height="68" rx="10" />
                <circle cx="18" cy="21" r="5" className="topology-status-dot" />
                <text x="31" y="25" className="topology-name">{node.label}</text>
                <text x="18" y="49" className="topology-status">{status || "Status unavailable"}</text>
              </g>
            );
          })}
        </svg>
      </div>
      <div className="topology-legend">
        <span><i className="topology-legend-dot healthy" />Healthy</span>
        <span><i className="topology-legend-dot degraded" />Degraded</span>
        <span>Arrows show dependency direction</span>
      </div>
      <p className="topology-note">Demo topology only; connections are illustrative and are not discovered from live infrastructure.</p>
    </section>
  );
}

function App() {
  const [activeTab, setActiveTab] = useState<DashboardTab>("Overview");
  const [incidentFilter, setIncidentFilter] = useState<IncidentFilter>("all");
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
  const [demoMessage, setDemoMessage] = useState("");
  const [integrationMessage, setIntegrationMessage] = useState("");
  const [error, setError] = useState("");
  const [commandOpen, setCommandOpen] = useState(false);
  const [commandQuery, setCommandQuery] = useState("");
  const [selectedCommand, setSelectedCommand] = useState(0);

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

  useEffect(() => {
    function handleShortcut(event: KeyboardEvent) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        setCommandOpen((open) => !open);
        setCommandQuery("");
        setSelectedCommand(0);
      } else if (event.key === "Escape") {
        setCommandOpen(false);
      }
    }

    window.addEventListener("keydown", handleShortcut);
    return () => window.removeEventListener("keydown", handleShortcut);
  }, []);

  const openCount = incidents.filter(
    (incident) => !["Resolved", "Closed"].includes(incident.status),
  ).length;
  const criticalCount = incidents.filter((incident) => incident.severity === "Critical").length;
  const resolvedCount = incidents.filter((incident) => incident.status === "Resolved").length;
  const filteredIncidents = incidents.filter((incident) => {
    if (incidentFilter === "open") return !["Resolved", "Closed"].includes(incident.status);
    if (incidentFilter === "resolved") return incident.status === "Resolved";
    return incidentFilter === "all" || incident.severity === incidentFilter;
  });
  const severityCounts = (["Critical", "High", "Medium", "Low"] as const).map((severity) => ({
    severity,
    count: incidents.filter((incident) => incident.severity === severity).length,
  }));
  const incidentListTitle = incidentFilter === "all"
    ? "Recent incidents"
    : incidentFilter === "open"
      ? "Open incidents"
      : incidentFilter === "resolved"
        ? "Resolved incidents"
        : `${incidentFilter} incidents`;

  function selectIncidentFilter(filter: IncidentFilter) {
    setIncidentFilter(filter);
    setActiveTab("Incidents");
  }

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
      setDemoMessage(result.message);
      setError("");
      const [incidentData, logData, alertData] = await Promise.all([
        getIncidents(),
        getLogs(),
        getAlerts(),
      ]);
      setIncidents(incidentData);
      setLogs(logData);
      setAlerts(alertData);
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Demo trigger failed");
    }
  }

  async function runIntegrationTest(name: string) {
    try {
      const result = await testIntegration(name);
      setIntegrations((current) =>
        current.map((integration) =>
          integration.name === result.name ? result : integration,
        ),
      );
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : "Integration test failed");
    }
  }

  async function runIntegrationAction(name: string) {
    try {
      if (name === "Prometheus") {
        const result = await queryPrometheus();
        setIntegrationMessage(`Prometheus returned ${result.results.length} time series.`);
      } else if (name === "OpenSearch") {
        const result = await importOpenSearchLogs();
        setLogs(await getLogs());
        setIntegrationMessage(
          `OpenSearch fetched ${result.fetched} logs; imported ${result.imported}, skipped ${result.duplicates_or_invalid}.`,
        );
      } else if (name === "Kubernetes") {
        const result = await getKubernetesOverview();
        setIntegrationMessage(
          `Kubernetes: ${result.pods.running}/${result.pods.total} pods running; ${result.nodes.ready}/${result.nodes.total} nodes ready.`,
        );
      }
      setError("");
    } catch (reason) {
      setError(reason instanceof Error ? reason.message : `${name} integration action failed`);
    }
  }

  const pageTitles: Record<DashboardTab, string> = {
    Overview: "System overview",
    Incidents: "Incident explorer",
    Logs: "Log explorer",
    Services: "Service monitoring",
    "AI Investigation": "AI investigation",
    "Demo Centre": "Demo centre",
    Settings: "Settings and integrations",
  };
  const commands: PaletteCommand[] = [
    ...tabs.map((tab) => ({
      id: `page-${tab.toLowerCase().replace(/ /g, "-")}`,
      label: `Go to ${tab}`,
      description: pageTitles[tab],
      group: "Navigate" as const,
      action: () => setActiveTab(tab),
    })),
    {
      id: "correlate-alerts",
      label: "Correlate open alerts",
      description: "Group related alerts and inspect the timeline",
      group: "Quick actions",
      action: () => {
        setActiveTab("AI Investigation");
        void runCorrelation();
      },
    },
    {
      id: "query-prometheus",
      label: "Query Prometheus",
      description: "Run the configured instant query",
      group: "Quick actions",
      action: () => {
        setActiveTab("Settings");
        void runIntegrationAction("Prometheus");
      },
    },
    {
      id: "trigger-demo",
      label: "Trigger demo incident",
      description: "Create a synthetic database-failure scenario",
      group: "Quick actions",
      action: () => {
        if (demoScenarios[0]) {
          setActiveTab("Demo Centre");
          void runDemo(demoScenarios[0].id);
        }
      },
    },
  ];
  const normalizedQuery = commandQuery.trim().toLowerCase();
  const filteredCommands = commands.filter((command) =>
    `${command.label} ${command.description} ${command.group}`
      .toLowerCase()
      .includes(normalizedQuery),
  );
  const activeCommandIndex = Math.min(selectedCommand, Math.max(filteredCommands.length - 1, 0));
  const activeCommand = filteredCommands[activeCommandIndex];

  function executeCommand(command: PaletteCommand) {
    setCommandOpen(false);
    setCommandQuery("");
    setSelectedCommand(0);
    command.action();
  }

  const showOverview = activeTab === "Overview";

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <div className="brand">
          <span className="brand-mark">IC</span>
          <span className="brand-name">Incident Commander<small>OPERATIONS CONSOLE</small></span>
        </div>
        <p className="nav-label">WORKSPACE</p>
        <nav aria-label="Main navigation">
          {tabs.map((tab) => (
            <button
              className={`nav-item ${activeTab === tab ? "active" : ""}`}
              key={tab}
              onClick={() => setActiveTab(tab)}
              aria-current={activeTab === tab ? "page" : undefined}
            >
              <NavigationIcon tab={tab} />
              <span>{tab}</span>
              {tab === "Incidents" && openCount > 0 && <span className="nav-count">{openCount}</span>}
            </button>
          ))}
        </nav>
        <div className="sidebar-footer">
          <div className="environment"><span className="status-dot" /> Local workspace</div>
          <span className="sidebar-version">Incident response · v0.1</span>
        </div>
      </aside>

      <main>
        <header className="topbar">
          <div className="page-heading">
            <p className="breadcrumb"><span>WORKSPACE</span><span className="breadcrumb-divider">/</span>{pageTitles[activeTab]}</p>
            <h1>{pageTitles[activeTab]}</h1>
          </div>
          <div className="top-actions">
            <button
              className="command-trigger"
              onClick={() => {
                setCommandOpen(true);
                setCommandQuery("");
                setSelectedCommand(0);
              }}
              aria-haspopup="dialog"
              aria-keyshortcuts="Control+K"
            >
              <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" /><path d="m12.5 12.5 4 4" /></svg>
              <span>Quick actions</span>
              <kbd>Ctrl K</kbd>
            </button>
            <span className="demo-badge"><span className="status-dot" /> DEMO WORKSPACE</span>
            <button
              className="primary-button"
              onClick={() => demoScenarios[0] && runDemo(demoScenarios[0].id)}
              disabled={demoScenarios.length === 0}
              title="Trigger a synthetic database-failure scenario"
            >
              Run demo
            </button>
          </div>
        </header>

        {error && <div className="error-banner">{error}</div>}
        {demoMessage && <div className="demo-success">{demoMessage}</div>}

        {showOverview && <section className="metrics" aria-label="Incident summary">
          <button type="button" className={`metric-card ${incidentFilter === "all" ? "selected" : ""}`} onClick={() => selectIncidentFilter("all")}>
            <span className="metric-label">Total incidents</span><strong>{incidents.length}</strong><span className="metric-hint">Across this workspace</span>
          </button>
          <button type="button" className={`metric-card ${incidentFilter === "open" ? "selected" : ""}`} onClick={() => selectIncidentFilter("open")}>
            <span className="metric-label">Open incidents</span><strong>{openCount}</strong><span className="metric-hint">Require attention</span>
          </button>
          <button type="button" className={`metric-card ${incidentFilter === "Critical" ? "selected" : ""}`} onClick={() => selectIncidentFilter("Critical")}>
            <span className="metric-label">Critical incidents</span><strong>{criticalCount}</strong><span className="metric-hint">Highest severity</span>
          </button>
          <button type="button" className={`metric-card ${incidentFilter === "resolved" ? "selected" : ""}`} onClick={() => selectIncidentFilter("resolved")}>
            <span className="metric-label">Resolved incidents</span><strong>{resolvedCount}</strong><span className="metric-hint">Currently resolved</span>
          </button>
        </section>}

        {showOverview && <section className="incident-pulse" aria-label="Incident severity distribution">
          <div className="incident-pulse-heading">
            <span className="incident-pulse-live"><i /> INCIDENT PULSE</span>
            <strong>{incidents.length} total · {openCount} open</strong>
          </div>
          <div className="severity-stack" aria-hidden="true">
            {severityCounts.map(({ severity, count }) => (
              <span key={severity} className={`severity-segment ${severity.toLowerCase()}`} style={{ flexGrow: count }} />
            ))}
          </div>
          <div className="severity-legend" role="group" aria-label="Filter incidents by severity">
            {severityCounts.map(({ severity, count }) => (
              <button
                type="button"
                key={severity}
                className={`severity-filter ${severity.toLowerCase()} ${incidentFilter === severity ? "selected" : ""}`}
                onClick={() => selectIncidentFilter(severity)}
                disabled={count === 0}
                aria-pressed={incidentFilter === severity}
              >
                <i />{severity}<strong>{count}</strong>
              </button>
            ))}
          </div>
        </section>}

        {showOverview && <section className="grid">
          <article className="panel trend-panel">
            <div className="panel-header"><div><p className="eyebrow">OBSERVABILITY</p><h2>Error trend</h2></div><span className="panel-meta">Sample · 24h</span></div>
            <div className="chart"><ResponsiveContainer width="100%" height="100%">
              <AreaChart data={trend}>
                <defs><linearGradient id="errorFill" x1="0" y1="0" x2="0" y2="1"><stop offset="5%" stopColor="#176b63" stopOpacity={0.24}/><stop offset="95%" stopColor="#176b63" stopOpacity={0}/></linearGradient></defs>
                <CartesianGrid stroke="#e2dfd5" strokeDasharray="3 3" />
                <XAxis dataKey="time" stroke="#747d75" fontSize={11}/>
                <YAxis stroke="#747d75" fontSize={11}/>
                <Tooltip contentStyle={{ background: "#fffefa", border: "1px solid #ddd9ce", borderRadius: 7, color: "#242923", fontSize: 11 }}/>
                <Area type="monotone" dataKey="errors" stroke="#176b63" fill="url(#errorFill)" strokeWidth={2}/>
              </AreaChart>
            </ResponsiveContainer></div>
          </article>

          <article className="panel services-panel">
            <div className="panel-header"><div><p className="eyebrow">INFRASTRUCTURE</p><h2>Service health</h2></div></div>
            {serviceMetrics.slice(0, 4).map((metric) => (
              <div className="service-row" key={metric.service}>
                <span className={`service-status ${metric.status.toLowerCase() === "healthy" ? "" : "warning"}`} />
                <span>{metric.service}</span><strong>{metric.status}</strong>
              </div>
            ))}
            {serviceMetrics.length === 0 && <p className="empty-state">Service telemetry is unavailable.</p>}
          </article>
        </section>}

        {activeTab === "Services" && <ServiceTopology metrics={serviceMetrics} />}

        {(showOverview || activeTab === "Incidents") && <section className="panel incidents-panel">
          <div className="panel-header"><div><p className="eyebrow">ACTIVE WORK</p><h2>{incidentListTitle}</h2></div><button className="text-button" onClick={() => incidentFilter === "all" ? setActiveTab("Incidents") : setIncidentFilter("all")}>{incidentFilter === "all" ? "View all" : "Clear filter"}</button></div>
          <div className="incident-table">
            {filteredIncidents.map((incident) => (
              <div className="incident-row" key={incident.id}>
                <span className={`severity ${incident.severity.toLowerCase()}`}>{incident.severity}</span>
                <div><strong>{incident.title}</strong><p>{incident.affected_services.join(", ")}</p></div>
                <span className="status">{incident.status}</span>
              </div>
            ))}
            {filteredIncidents.length === 0 && <p className="empty-state">No incidents match this view.</p>}
          </div>
        </section>}

        {(showOverview || activeTab === "Logs") && <section className="grid phase-two-grid">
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
        </section>}

        {activeTab === "AI Investigation" && <section className="panel correlation-panel">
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
        </section>}

        {activeTab === "AI Investigation" && <section className="panel investigation-panel">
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
        </section>}

        {activeTab === "AI Investigation" && <section className="panel history-panel">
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
        </section>}

        {(activeTab === "Services" || activeTab === "Settings") && <section className="grid phase-six-grid">
          <article className="panel monitoring-panel">
            <div className="panel-header">
              <div><p className="eyebrow">SERVICE MONITORING</p><h2>Sample service metrics</h2></div>
              <span>Illustrative telemetry</span>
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
                  {(integration.name === "Slack" || integration.name === "Microsoft Teams") &&
                    integration.status !== "not_configured" && (
                      <button
                        className="integration-test-button"
                        onClick={() => runIntegrationTest(integration.name)}
                      >
                        Test
                      </button>
                    )}
                  {["Prometheus", "OpenSearch", "Kubernetes"].includes(integration.name) &&
                    integration.status !== "not_configured" && (
                      <button
                        className="integration-test-button"
                        onClick={() => runIntegrationAction(integration.name)}
                      >
                        {integration.name === "OpenSearch" ? "Import logs" : integration.name === "Kubernetes" ? "Inspect" : "Query"}
                      </button>
                    )}
                </div>
              ))}
            </div>
            {integrationMessage && <p className="integration-action-message">{integrationMessage}</p>}
          </article>
        </section>}

        {activeTab === "Demo Centre" && <section className="panel demo-panel">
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
        </section>}
      </main>
      {commandOpen && (
        <div
          className="command-backdrop"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setCommandOpen(false);
          }}
        >
          <section className="command-dialog" role="dialog" aria-modal="true" aria-labelledby="command-title">
            <div className="command-heading">
              <div><p className="eyebrow">INCIDENT COMMANDER</p><h2 id="command-title">Quick actions</h2></div>
              <button className="command-close" onClick={() => setCommandOpen(false)} aria-label="Close quick actions">Esc</button>
            </div>
            <div className="command-search">
              <svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="5.5" /><path d="m12.5 12.5 4 4" /></svg>
              <input
                autoFocus
                type="search"
                placeholder="Search pages and actions..."
                value={commandQuery}
                aria-label="Search pages and actions"
                aria-controls="command-options"
                aria-activedescendant={activeCommand ? `command-${activeCommand.id}` : undefined}
                onChange={(event) => {
                  setCommandQuery(event.target.value);
                  setSelectedCommand(0);
                }}
                onKeyDown={(event) => {
                  if (event.key === "ArrowDown" && filteredCommands.length > 0) {
                    event.preventDefault();
                    setSelectedCommand((index) => (index + 1) % filteredCommands.length);
                  } else if (event.key === "ArrowUp" && filteredCommands.length > 0) {
                    event.preventDefault();
                    setSelectedCommand((index) => (index - 1 + filteredCommands.length) % filteredCommands.length);
                  } else if (event.key === "Enter" && activeCommand) {
                    event.preventDefault();
                    executeCommand(activeCommand);
                  }
                }}
              />
              <kbd>CTRL K</kbd>
            </div>
            <div className="command-list" id="command-options" role="listbox" aria-label="Available commands">
              {(["Navigate", "Quick actions"] as const).map((group) => {
                const groupCommands = filteredCommands.filter((command) => command.group === group);
                if (groupCommands.length === 0) return null;
                return (
                  <div className="command-group" key={group}>
                    <p>{group}</p>
                    {groupCommands.map((command) => {
                      const index = filteredCommands.indexOf(command);
                      return (
                        <button
                          className={`command-option ${index === activeCommandIndex ? "selected" : ""}`}
                          id={`command-${command.id}`}
                          key={command.id}
                          role="option"
                          aria-selected={index === activeCommandIndex}
                          onMouseEnter={() => setSelectedCommand(index)}
                          onClick={() => executeCommand(command)}
                        >
                          <span className="command-option-mark">{group === "Navigate" ? ">" : "+"}</span>
                          <span className="command-option-copy"><strong>{command.label}</strong><small>{command.description}</small></span>
                          <span className="command-option-type">{group === "Navigate" ? "PAGE" : "RUN"}</span>
                        </button>
                      );
                    })}
                  </div>
                );
              })}
              {filteredCommands.length === 0 && <p className="command-empty">No matching commands.</p>}
            </div>
            <footer className="command-footer"><span>Search runs locally · no model tokens used</span><span><kbd>↑</kbd><kbd>↓</kbd> move <kbd>↵</kbd> select</span></footer>
          </section>
        </div>
      )}
    </div>
  );
}

export default App;
