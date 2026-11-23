import { useState, useEffect } from "react";
import {
  Download,
  ChartNoAxesCombined,
  Users,
  ExternalLink,
  Database,
  FlaskConical,
  ShieldCheck,
  Droplets,
} from "lucide-react";
import * as api from "./api";
import {
  Panel,
  PanelTitle,
  SectionTitle,
  Chip,
  StatCard,
  Loading,
  ErrorCard,
  fmt,
} from "./components";
function download(name, rows) {
  if (!rows.length) return;
  const keys = Object.keys(rows[0]),
    csv = [
      keys,
      ...rows.map((r) => keys.map((k) => (typeof r[k] === "object" ? JSON.stringify(r[k]) : r[k]))),
    ]
      .map((row) => row.map((v) => `"${String(v ?? "").replaceAll('"', '""')}"`).join(","))
      .join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8;" })),
    a = document.createElement("a");
  a.href = url;
  a.download = `آب-نگہبان-${name}.csv`;
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
export default function Results({ data, real, models }) {
  const [tab, setTab] = useState("Scenario events"),
    [extra, setExtra] = useState(null),
    [error, setError] = useState(false),
    [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    Promise.all([api.getScenarioErrors(), api.getIntegration(), api.getRootSummary()])
      .then(([errors, integration, root]) => {
        if (active) {
          setExtra({ errors, integration, root });
          setError(false);
        }
      })
      .catch(() => active && setError(true));
    return () => {
      active = false;
    };
  }, [retry]);
  const realEvents = [
    ...real.fill_events.map((e) => ({ ...e, type: "Full" })),
    ...real.low_events.map((e) => ({ ...e, type: "Low" })),
    ...real.overflow_events.map((e) => ({ ...e, type: "Overflow" })),
    ...real.empty_events.map((e) => ({ ...e, type: "Empty" })),
  ].sort((a, b) => a.bisection.time_min - b.bisection.time_min);
  const datasets = {
    "Scenario events": data.events.map((e) => ({
      event: e.type,
      clock: e.clock,
      time_min: e.time_min,
      ends_clock: e.ends_clock,
      water_L: e.spilled_L ?? e.unmet_demand_L,
      bisection_iterations: e.bisection.iterations,
      newton_iterations: e.newton_raphson.iterations,
    })),
    "Real-data events": realEvents.map((e) => ({
      event: e.type,
      clock: e.actual_clock,
      bisection_iterations: e.bisection.iterations,
      newton_iterations: e.newton_raphson.iterations,
      difference_min: e.bisection.diff_from_reading_min,
    })),
    "Error analysis": extra?.errors || [],
    "Model comparison": models.results.map((r) => ({
      model: r.model,
      valid_mae: r.valid_mae,
      test_mae: r.test.mean_mae,
      within_2cm_pct: r.test.within_2cm_pct,
    })),
    "Daily flows": real.daily_flows,
  };
  const rows = datasets[tab];
  return (
    <>
      <SectionTitle
        eyebrow="THE NUMBERS TELL THE STORY"
        title="Results & insights"
        description="Every event, every error, every improvement — ready for your presentation."
      >
        <button
          className="btn primary"
          onClick={() => download(tab.toLowerCase().replaceAll(" ", "-"), rows)}
        >
          <Download size={15} />
          Download CSV
        </button>
      </SectionTitle>
      <div className="stats-grid">
        <StatCard
          icon={Droplets}
          label="PREVENTABLE WATER LOSS"
          value={data.events.reduce((s, e) => s + (e.spilled_L || 0), 0)}
          suffix="L"
          note={`First overflow at ${data.summary.first_overflow?.clock || "—"}`}
          tone="amber"
        />
        <StatCard
          icon={Database}
          label="REAL READINGS ANALYZED"
          value={real.readings.time.length}
          note="Real tank dataset · 49 days"
        />
        <StatCard
          icon={FlaskConical}
          label="SIMPSON MAX ERROR"
          value={data.summary.max_error_simpson13_L.toExponential(2)}
          suffix="L"
          note="Default scenario · 5-minute step"
          tone="purple"
        />
        <StatCard
          icon={ShieldCheck}
          label="EMPTY TANK AT"
          value={data.summary.first_empty?.clock || "None"}
          note="Predictable with IVT + root finding"
          tone="green"
        />
      </div>
      <Panel className="results-panel">
        <PanelTitle icon={ChartNoAxesCombined} title="Explore the evidence">
          <Chip tone="muted">{rows.length} RECORDS</Chip>
        </PanelTitle>
        <div className="results-tabs">
          {Object.keys(datasets).map((t) => (
            <button className={t === tab ? "active" : ""} onClick={() => setTab(t)} key={t}>
              {t}
            </button>
          ))}
        </div>
        {error ? (
          <ErrorCard retry={() => setRetry((k) => k + 1)} />
        ) : tab === "Error analysis" && !extra ? (
          <Loading />
        ) : (
          <div className="table-scroll results-table">
            <table>
              <thead>
                <tr>
                  {Object.keys(rows[0] || {}).map((k) => (
                    <th key={k}>{k.replaceAll("_", " ")}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((r, i) => (
                  <tr key={i}>
                    {Object.entries(r).map(([k, v], j) => (
                      <td key={k}>
                        {k === "event" ? (
                          <Chip
                            tone={
                              v === "overflow" || v === "Overflow" || v === "Empty" || v === "empty"
                                ? "red"
                                : v === "Low"
                                  ? "amber"
                                  : "blue"
                            }
                          >
                            {v}
                          </Chip>
                        ) : typeof v === "number" ? (
                          Math.abs(v) < 0.001 && v !== 0 ? (
                            v.toExponential(3)
                          ) : (
                            fmt(v, 4)
                          )
                        ) : typeof v === "boolean" ? (
                          v ? (
                            "Yes"
                          ) : (
                            "No"
                          )
                        ) : (
                          v
                        )}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
        <div className="table-footer">
          <span>
            Data source:{" "}
            {tab === "Scenario events"
              ? "browser-computed default scenario"
              : tab === "Daily flows"
                ? "imported real tank readings"
                : "supplied backend sample results"}
          </span>
          <button className="text-button" onClick={() => download(tab, rows)}>
            <Download size={13} />
            Export this table
          </button>
        </div>
      </Panel>
      <div className="two-columns results-bottom">
        <Panel className="team-panel">
          <PanelTitle
            icon={Users}
            title="Meet the team"
            sub="Built with curiosity. Backed by mathematics."
          />
          <div className="team-list">
            {[
              ["FK", "Fiza Khan", "Team lead · Numerical computing"],
              ["AA", "Alishba Maqsood Alam", "Numerical computing"],
              ["MA", "M. Abubakar Afzal", "Numerical computing"],
            ].map(([initials, name, role], i) => (
              <div className="team-member" key={name}>
                <span className={`team-avatar avatar-${i}`}>{initials}</span>
                <div>
                  <strong>{name}</strong>
                  <p>{role}</p>
                </div>
                {i === 0 && <Chip tone="blue">TEAM LEAD</Chip>}
              </div>
            ))}
          </div>
        </Panel>
        <Panel className="dataset-panel">
          <PanelTitle icon={Database} title="Real data. Real responsibility." />
          <p>
            Our replay uses the cleaned water-tank dataset included in the attached project,
            covering 14 February to 3 April 2018. Model benchmarks and reference error tables come
            from the supplied backend.
          </p>
          <div className="dataset-stats">
            <div>
              <strong>
                49<small>days</small>
              </strong>
              <span>of real tank activity</span>
            </div>
            <div>
              <strong>
                0–69<small>cm</small>
              </strong>
              <span>observed level range</span>
            </div>
          </div>
          <a
            className="btn secondary"
            href="https://data.mendeley.com/datasets/s6tt6j22p9/2"
            target="_blank"
            rel="noreferrer"
          >
            View on Mendeley Data
            <ExternalLink size={14} />
          </a>
          <p className="footnote">
            Sample forecasts illustrate the API contract; they are not live model inference.
          </p>
        </Panel>
      </div>
    </>
  );
}
