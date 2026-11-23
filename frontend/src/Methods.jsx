import { useState, useEffect } from "react";
import {
  FlaskConical,
  GitBranch,
  Activity,
  Play,
  Pause,
  SkipForward,
  RotateCcw,
  Flag,
  MousePointer2,
} from "lucide-react";
import {
  ComposedChart,
  Area,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  ReferenceLine,
  ReferenceDot,
} from "recharts";
import * as api from "./api";
import {
  Panel,
  PanelTitle,
  Chip,
  SectionTitle,
  Loading,
  ErrorCard,
  tipStyle,
  fmt,
} from "./components";
import { nearestIndex, dateClock } from "./Replay";
export default function Methods({ real, scenario }) {
  const [tab, setTab] = useState("Integration"),
    [data, setData] = useState(null),
    [error, setError] = useState(false),
    [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setError(false);
    Promise.all([
      api.getIntegration(),
      api.getScenarioErrors(),
      api.getRootSummary(),
      api.getInterpolationErrors(),
      api.postRoot({
        time: scenario.time,
        level: scenario.level_exact,
        target: 800,
        method: "both",
      }),
    ])
      .then(
        ([integration, errors, rootSummary, interpolation, root]) =>
          active && setData({ integration, errors, rootSummary, interpolation, root }),
      )
      .catch(() => active && setError(true));
    return () => {
      active = false;
    };
  }, [retry, scenario]);
  return (
    <>
      <SectionTitle
        eyebrow="UNDERSTAND THE MATHEMATICS"
        title="Methods Lab"
        description="Not just an answer. A front-row seat to how we get there."
      >
        <Chip tone="purple">
          <FlaskConical size={12} />
          INTERACTIVE LEARNING
        </Chip>
      </SectionTitle>
      <div className="tab-bar">
        {[
          [FlaskConical, "Integration"],
          [GitBranch, "Root Finding"],
          [Activity, "Interpolation"],
        ].map(([Icon, name]) => (
          <button className={name === tab ? "active" : ""} onClick={() => setTab(name)} key={name}>
            <Icon size={16} />
            {name}
            <span>{name === "Integration" ? "01" : name === "Root Finding" ? "02" : "03"}</span>
          </button>
        ))}
      </div>
      {error ? (
        <ErrorCard retry={() => setRetry((k) => k + 1)} />
      ) : !data ? (
        <Loading />
      ) : tab === "Integration" ? (
        <Integration data={data} scenario={scenario} />
      ) : tab === "Root Finding" ? (
        <Roots data={data} />
      ) : (
        <Interpolation data={data} real={real} />
      )}
    </>
  );
}
function Integration({ data, scenario }) {
  const [n, setN] = useState(24),
    [method, setMethod] = useState("Trapezoidal");
  const w = 850,
    h = 220,
    pad = 25,
    max = 26,
    samples = Array.from({ length: n + 1 }, (_, i) => {
      const t = (i * 1440) / n,
        j = Math.min(scenario.time.length - 1, Math.round(t / 5));
      return {
        x: pad + (t / 1440) * (w - pad * 2),
        y: h - pad - ((scenario.inflow[j] - scenario.outflow[j]) / max) * (h - 55),
        t,
        q: scenario.inflow[j] - scenario.outflow[j],
      };
    });
  const baseline = h - pad,
    path = samples.map((p, i) => `${i ? "L" : "M"}${p.x} ${p.y}`).join(" ");
  return (
    <>
      <div className="method-intro">
        <div>
          <h2>From flow rate to water volume.</h2>
          <p>
            The area under inflow − outflow tells us how much the tank changes. Smaller steps,
            better estimates.
          </p>
        </div>
        <div className="segmented">
          {["Trapezoidal", "Simpson’s ⅓"].map((m) => (
            <button key={m} className={method === m ? "active" : ""} onClick={() => setMethod(m)}>
              {m}
            </button>
          ))}
        </div>
      </div>
      <Panel className="method-canvas">
        <PanelTitle
          title="Integrate the net-flow curve"
          sub="Default scenario · rate in L/min · negative area is water leaving"
        >
          <Chip tone="blue">n = {n} intervals</Chip>
        </PanelTitle>
        <div className="integration-svg">
          <svg
            viewBox={`0 0 ${w} ${h + 35}`}
            role="img"
            aria-label={`${method} approximation with ${n} intervals`}
          >
            {[0, 1, 2, 3].map((i) => (
              <line
                key={i}
                x1={pad}
                y1={pad + i * 55}
                x2={w - pad}
                y2={pad + i * 55}
                stroke="var(--chart-grid)"
                strokeDasharray="3 5"
              />
            ))}
            {samples.slice(1).map((p, i) => {
              const a = samples[i],
                mid = (a.x + p.x) / 2;
              return (
                <path
                  key={`${n}${i}`}
                  className="integration-piece"
                  d={
                    method === "Trapezoidal"
                      ? `M${a.x} ${baseline}V${a.y}L${p.x} ${p.y}V${baseline}Z`
                      : `M${a.x} ${baseline}V${a.y}Q${mid} ${Math.min(a.y, p.y) - 8} ${p.x} ${p.y}V${baseline}Z`
                  }
                  fill={method === "Trapezoidal" ? "var(--blue)" : "var(--purple)"}
                  fillOpacity={i % 2 ? 0.12 : 0.23}
                  stroke={method === "Trapezoidal" ? "var(--blue)" : "var(--purple)"}
                  strokeOpacity=".5"
                  strokeWidth=".7"
                  style={{ animationDelay: `${i * 0.008}s` }}
                />
              );
            })}
            <path d={path} fill="none" stroke="var(--blue)" strokeWidth="2" />
            <line x1={pad} y1={baseline} x2={w - pad} y2={baseline} stroke="var(--chart-axis)" />
            {[0, 4, 8, 12, 16, 20, 24].map((t) => (
              <text
                key={t}
                x={pad + (t / 24) * (w - pad * 2)}
                y={h + 27}
                fill="var(--chart-text)"
                textAnchor="middle"
                fontSize="11"
              >
                {String(t).padStart(2, "0")}:00
              </text>
            ))}
          </svg>
        </div>
        <div className="method-control">
          <label>
            Number of intervals <strong>{n}</strong>
            <input
              type="range"
              min={6}
              max={96}
              step={2}
              value={n}
              onChange={(e) => setN(+e.target.value)}
            />
          </label>
          <div className="formula">
            {method === "Trapezoidal"
              ? "∫ f(t) dt ≈ h/2 [f₀ + 2Σfᵢ + fₙ]"
              : "∫ f(t) dt ≈ h/3 [f₀ + 4Σf₂ᵢ₋₁ + 2Σf₂ᵢ + fₙ]"}
          </div>
        </div>
        <p className="footnote">
          Shaded shapes illustrate the selected rule. Accuracy benchmarks below are from the
          supplied backend’s simulated tank.
        </p>
      </Panel>
      <div className="two-columns method-bottom">
        <Panel>
          <PanelTitle
            title="Accuracy that compounds"
            sub="Maximum level error vs step size · logarithmic scale"
          />
          <div style={{ height: 250 }}>
            <ResponsiveContainer>
              <ComposedChart data={data.errors} margin={{ left: 5, right: 25, top: 10 }}>
                <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 5" />
                <XAxis
                  dataKey="step_min"
                  tick={{ fontSize: 11, fill: "var(--chart-text)" }}
                  reversed
                />
                <YAxis
                  scale="log"
                  domain={[1e-8, 1000]}
                  tickFormatter={(v) => Number(v).toExponential(0)}
                  tick={{ fontSize: 10, fill: "var(--chart-text)" }}
                />
                <Tooltip contentStyle={tipStyle} />
                <Line
                  dataKey="trapezoidal_max_error_L"
                  name="Trapezoidal"
                  stroke="var(--blue)"
                  strokeWidth={2}
                />
                <Line
                  dataKey="simpson13_max_error_L"
                  name="Simpson’s ⅓"
                  stroke="var(--purple)"
                  strokeWidth={2}
                />
              </ComposedChart>
            </ResponsiveContainer>
          </div>
          <div className="chart-legend">
            <span>
              <i style={{ background: "var(--blue)" }} />
              Trapezoidal · O(h²)
            </span>
            <span>
              <i style={{ background: "var(--purple)" }} />
              Simpson · O(h⁴)
            </span>
          </div>
        </Panel>
        <Panel>
          <PanelTitle
            title="Simulated integration benchmark"
            sub="Exact volume change: 687.549 L"
          />
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>h (min)</th>
                  <th>n</th>
                  <th>Trap. error (L)</th>
                  <th>Simpson error (L)</th>
                </tr>
              </thead>
              <tbody>
                {data.integration.volume_change.map((r) => (
                  <tr key={r.h_min}>
                    <td>{r.h_min}</td>
                    <td>{r.n}</td>
                    <td>{r.trap_abs_error}</td>
                    <td className="text-purple">
                      {r.simp_abs_error === null ? "—" : r.simp_abs_error.toPrecision(3)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="insight-note">
            <FlaskConical size={17} />
            <p>
              Halving the step gives roughly 4× less error with Trapezoidal and 16× less with
              Simpson’s ⅓.
            </p>
          </div>
        </Panel>
      </div>
    </>
  );
}
function Roots({ data }) {
  const crossing = data.root.crossings[0],
    [step, setStep] = useState(1),
    [auto, setAuto] = useState(false),
    [race, setRace] = useState(false),
    [method, setMethod] = useState("Bisection");
  const bis = crossing?.bisection.history || [],
    nr = crossing?.newton_raphson.history || [],
    max = method === "Bisection" ? bis.length : nr.length,
    history = method === "Bisection" ? bis : nr,
    row = history[Math.min(step - 1, history.length - 1)];
  useEffect(() => {
    if (!auto) return;
    const id = setInterval(
      () =>
        setStep((s) => {
          if (s >= Math.max(max, race ? bis.length : 0)) {
            setAuto(false);
            return s;
          }
          return s + 1;
        }),
      700,
    );
    return () => clearInterval(id);
  }, [auto, max, race, bis.length]);
  if (!crossing) return <Panel className="padded">No 800 L crossing found in this scenario.</Panel>;
  const left = crossing.bracket[0],
    right = crossing.bracket[1],
    root = crossing.newton_raphson.root,
    points = Array.from({ length: 21 }, (_, i) => ({
      x: left + ((right - left) * i) / 20,
      f: (left + ((right - left) * i) / 20 - root) * 24.5,
    }));
  return (
    <>
      <div className="method-intro">
        <div>
          <h2>Find the moment. Not just the minute.</h2>
          <p>
            Locate the 800 L crossing using the Intermediate Value Theorem, then narrow it down.
          </p>
        </div>
        <button
          className={`btn ${race ? "primary" : "secondary"}`}
          onClick={() => {
            setRace(!race);
            setStep(1);
            setAuto(false);
          }}
        >
          <Flag size={14} />
          {race ? "Exit race" : "Race the methods"}
        </button>
      </div>
      <div className="ivt-check">
        <span className="check-circle">✓</span>
        <div>
          <strong>IVT check passed</strong>
          <p>
            f({left}) &lt; 0 and f({right}) &gt; 0. The continuous level crosses 800 L inside [
            {left}, {right}] min.
          </p>
        </div>
        <Chip tone="green">ROOT EXISTS</Chip>
      </div>
      {race && (
        <div className="race-grid">
          {[
            ["Bisection", bis.length, "blue"],
            ["Newton-Raphson", nr.length, "purple"],
          ].map(([label, length, tone]) => (
            <Panel className="race-card" key={label}>
              <div className="stat-top">
                {label}
                <Chip tone={step >= length ? "green" : tone}>
                  {step >= length ? "CONVERGED" : "SEARCHING"}
                </Chip>
              </div>
              <h2>
                {Math.min(step, length)}
                <small> / {length} iterations</small>
              </h2>
              <div className={`race-progress ${tone}`}>
                <span style={{ width: `${Math.min(100, (step / length) * 100)}%` }} />
              </div>
            </Panel>
          ))}
        </div>
      )}
      <Panel className="root-lab">
        <PanelTitle
          icon={GitBranch}
          title="Watch the search"
          sub="Root search on the sampled scenario (piecewise-linear interpolation)"
        >
          <div className="segmented">
            {["Bisection", "Newton-Raphson"].map((m) => (
              <button
                key={m}
                className={method === m ? "active" : ""}
                onClick={() => {
                  setMethod(m);
                  setStep(1);
                  setAuto(false);
                }}
              >
                {m}
              </button>
            ))}
          </div>
        </PanelTitle>
        <div style={{ height: 260 }}>
          <ResponsiveContainer>
            <ComposedChart data={points} margin={{ left: -10, right: 30, top: 10 }}>
              <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 5" />
              <XAxis
                type="number"
                dataKey="x"
                domain={[left, right]}
                tickFormatter={(v) => fmt(v, 2)}
                tick={{ fill: "var(--chart-text)", fontSize: 11 }}
              />
              <YAxis tick={{ fill: "var(--chart-text)", fontSize: 11 }} />
              <Tooltip contentStyle={tipStyle} />
              <ReferenceLine y={0} stroke="var(--chart-axis)" />
              <Line
                dataKey="f"
                name="V(t) − 800 L"
                stroke="var(--blue)"
                strokeWidth={2}
                dot={false}
              />
              {method === "Bisection" ? (
                <>
                  <ReferenceLine
                    x={row.a}
                    stroke="var(--green)"
                    label={{ value: "a", fill: "var(--green)" }}
                  />
                  <ReferenceLine
                    x={row.b}
                    stroke="var(--amber)"
                    label={{ value: "b", fill: "var(--amber)" }}
                  />
                  <ReferenceDot x={row.c} y={row.f_c} r={5} fill="var(--blue)" stroke="white" />
                </>
              ) : (
                <>
                  <ReferenceLine
                    segment={[
                      { x: left, y: row.f_x + row.df_x * (left - row.x) },
                      { x: right, y: row.f_x + row.df_x * (right - row.x) },
                    ]}
                    stroke="var(--purple)"
                    strokeWidth={2}
                    strokeDasharray="5 3"
                  />
                  <ReferenceDot x={row.x} y={row.f_x} r={5} fill="var(--purple)" stroke="white" />
                  <ReferenceLine
                    x={row.x_new}
                    stroke="var(--purple)"
                    label={{ value: "x new", fill: "var(--purple)" }}
                  />
                </>
              )}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        <div className="root-toolbar">
          <span>
            Iteration <strong>{Math.min(step, max)}</strong> of {max}
          </span>
          <div>
            <button
              className="btn secondary"
              onClick={() => {
                setStep(1);
                setAuto(false);
              }}
              aria-label="Reset iterations"
            >
              <RotateCcw size={14} />
            </button>
            <button
              className="btn secondary"
              onClick={() => setStep((s) => Math.min(max, s + 1))}
              disabled={step >= max}
            >
              <SkipForward size={14} />
              Next step
            </button>
            <button
              className="btn primary"
              onClick={() => {
                if (step >= max) setStep(1);
                setAuto(!auto);
              }}
            >
              {auto ? <Pause size={14} /> : <Play size={14} />} {auto ? "Pause" : "Auto play"}
            </button>
          </div>
        </div>
        <div className="table-scroll iteration-table">
          <table>
            <thead>
              <tr>
                {(method === "Bisection"
                  ? ["Iteration", "a", "b", "c", "f(c)"]
                  : ["Iteration", "x", "f(x)", "f′(x)", "x new"]
                ).map((x) => (
                  <th key={x}>{x}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {history.slice(0, step).map((r) => (
                <tr key={r.iter}>
                  {(method === "Bisection"
                    ? [r.iter, r.a, r.b, r.c, r.f_c]
                    : [r.iter, r.x, r.f_x, r.df_x, r.x_new]
                  ).map((v, i) => (
                    <td key={i}>{i === 0 ? v : Number(v).toFixed(7)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
      <Panel className="padded benchmark-panel">
        <h3>Backend nonlinear benchmark · exact crossing at 09:13</h3>
        <p>
          For the simulated 800 L tank, Bisection needs 26 iterations and Newton-Raphson just 4 at
          10⁻⁶ tolerance.
        </p>
        <div className="table-scroll">
          <table>
            <thead>
              <tr>
                <th>Tolerance</th>
                <th>Bisection iterations</th>
                <th>Newton iterations</th>
              </tr>
            </thead>
            <tbody>
              {data.rootSummary.tolerance_sweep.map((r) => (
                <tr key={r.tol}>
                  <td>{r.tol.toExponential()}</td>
                  <td>{r.bisection_iters}</td>
                  <td className="text-purple">{r.newton_iters}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Panel>
    </>
  );
}
function Interpolation({ data, real }) {
  const [n, setN] = useState(4),
    [at, setAt] = useState(12),
    [curve, setCurve] = useState(null),
    [levels, setLevels] = useState(null),
    [error, setError] = useState(false),
    [retry, setRetry] = useState(0);
  const dayMinute = (new Date("2018-03-24T00:00:00") - new Date(real.start)) / 60000;
  const xp = Array.from({ length: n }, (_, i) => (i * 24) / (n - 1)),
    yp = xp.map((x) => real.readings.level[nearestIndex(real.readings.time, dayMinute + x * 60)]);
  useEffect(() => {
    let active = true;
    setError(false);
    api
      .postInterpolate({
        x_points: xp,
        y_points: yp,
        x: Array.from({ length: 145 }, (_, i) => i / 6),
        method: "both",
      })
      .then((r) => active && setCurve(r))
      .catch(() => active && setError(true));
    return () => {
      active = false;
    };
  }, [n, retry]);
  useEffect(() => {
    let active = true;
    const id = setTimeout(() => {
      const stamp = dateClock(real.start, dayMinute + at * 60);
      Promise.all([
        api.getInterpolatedLevel(stamp, "newton_forward", n),
        api.getInterpolatedLevel(stamp, "lagrange", n),
      ])
        .then((r) => active && setLevels(r))
        .catch(() => active && setError(true));
    }, 250);
    return () => {
      active = false;
      clearTimeout(id);
    };
  }, [at, n, retry]);
  const rows =
    curve?.lagrange.map((v, i) => ({
      hour: i / 6,
      lagrange: v,
      newton: curve.newton_forward[i],
      observed: real.readings.level[nearestIndex(real.readings.time, dayMinute + i * 10)],
    })) || [];
  return (
    <>
      <div className="method-intro">
        <div>
          <h2>Between readings, there’s a story.</h2>
          <p>Use Newton’s Forward and Lagrange polynomials to estimate the level at any time.</p>
        </div>
        <Chip tone="purple">
          <MousePointer2 size={12} />
          CLICK THE CHART
        </Chip>
      </div>
      {error && <ErrorCard retry={() => setRetry((k) => k + 1)} />}
      <Panel className="method-canvas">
        <PanelTitle
          icon={Activity}
          title="Connect the dots"
          sub="Real tank levels · 24 March 2018"
        />
        <div style={{ height: 300 }}>
          <ResponsiveContainer>
            <ComposedChart
              data={rows}
              onClick={(s) => {
                if (s?.activeLabel !== undefined) setAt(+s.activeLabel);
              }}
              margin={{ left: -15, right: 25, top: 10 }}
            >
              <CartesianGrid stroke="var(--chart-grid)" strokeDasharray="3 5" />
              <XAxis
                dataKey="hour"
                type="number"
                domain={[0, 24]}
                tickFormatter={(h) => `${fmt(h)}:00`}
                tick={{ fontSize: 11, fill: "var(--chart-text)" }}
              />
              <YAxis domain={["auto", "auto"]} tick={{ fontSize: 11, fill: "var(--chart-text)" }} />
              <Tooltip contentStyle={tipStyle} />
              <Line dataKey="observed" name="Observed cm" stroke="var(--chart-axis)" dot={false} />
              <Line
                dataKey="lagrange"
                name="Lagrange cm"
                stroke="var(--blue)"
                strokeWidth={2}
                dot={false}
              />
              <Line
                dataKey="newton"
                name="Newton Forward cm"
                stroke="var(--purple)"
                strokeDasharray="5 5"
                dot={false}
              />
              <ReferenceLine x={at} stroke="var(--amber)" />
              {xp.map((x, i) => (
                <ReferenceDot
                  key={x}
                  x={x}
                  y={yp[i]}
                  r={4}
                  fill="var(--blue)"
                  stroke="var(--chart-cursor)"
                />
              ))}
            </ComposedChart>
          </ResponsiveContainer>
        </div>
        <div className="interpolation-controls">
          <label>
            Interpolation points <strong>{n}</strong>
            <input
              type="range"
              min="2"
              max="10"
              value={n}
              onChange={(e) => setN(+e.target.value)}
            />
          </label>
          <label>
            Estimate at <strong>{fmt(at, 1)}:00</strong>
            <input
              aria-label="Interpolation time"
              type="range"
              min="0"
              max="24"
              step=".1"
              value={at}
              onChange={(e) => setAt(+e.target.value)}
            />
          </label>
          {levels && (
            <div className="interpolation-readout">
              <span>Local estimate · {levels[0].at_clock.slice(11, 16)}</span>
              <strong>
                {fmt(levels[0].level_cm, 3)} <small>cm Newton</small>
              </strong>
              <strong>
                {fmt(levels[1].level_cm, 3)} <small>cm Lagrange</small>
              </strong>
            </div>
          )}
        </div>
        <div className="insight-note">
          <Activity size={18} />
          <p>
            More points aren’t always better. Higher-degree polynomials can oscillate between
            readings — watch for Runge’s phenomenon near the edges. Local estimates above use a
            smaller neighborhood.
          </p>
        </div>
      </Panel>
      <div className="two-columns method-bottom">
        <Panel>
          <PanelTitle
            title="Forward difference table"
            sub="Each column is the difference of its neighbors"
          />
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  {Array.from({ length: n }, (_, i) => (
                    <th key={i}>{i ? `Δ${i}y` : "y (cm)"}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {Array.from({ length: n }, (_, i) => (
                  <tr
                    className="difference-row"
                    style={{ animationDelay: `${i * 0.1}s` }}
                    key={`${n}${i}`}
                  >
                    {curve?.difference_table.map((col, j) => (
                      <td key={j}>{col[i] === undefined ? "—" : fmt(col[i], 4)}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
        <Panel>
          <PanelTitle
            title="Accuracy vs number of points"
            sub="Simulated data · mean absolute error (cm)"
          />
          <div className="table-scroll">
            <table>
              <thead>
                <tr>
                  <th>Points</th>
                  <th>Newton Forward</th>
                  <th>Lagrange</th>
                </tr>
              </thead>
              <tbody>
                {data.interpolation.simulator.map((r) => (
                  <tr key={r.n_points}>
                    <td>{r.n_points}</td>
                    <td>{r.newton_forward_mae.toPrecision(4)}</td>
                    <td className="text-blue">{r.lagrange_mae.toPrecision(4)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </>
  );
}
