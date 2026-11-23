import { useEffect, useState } from "react";
import {
  Sparkles,
  Trophy,
  ShieldCheck,
  AlertTriangle,
  TrendingDown,
  Clock3,
  ArrowRight,
} from "lucide-react";
import {
  Area,
  Line,
  ComposedChart,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  ReferenceLine,
} from "recharts";
import * as api from "./api";
import { USE_MOCK } from "./config";
import {
  Panel,
  PanelTitle,
  Chip,
  SectionTitle,
  StatCard,
  Loading,
  ErrorCard,
  tipStyle,
  fmt,
} from "./components";
import { nearestIndex, dateClock } from "./Replay";
import BeatTheAI from "./BeatTheAI";

// "Shrunk k-NN (k=320, median), lambda=0/1/1/1/1" -> "k-NN (k = 320, median)"
export function prettyModel(name = "") {
  const m = name.match(/k-NN \(k=(\d+), (\w+)\)/);
  return m ? `k-NN (k = ${m[1]}, ${m[2]})` : name;
}
// The backend compares 34 versions; group them into the 6 methods for the leaderboard.
function family(name) {
  if (name.includes("k-NN")) return "k-NN";
  if (name.startsWith("Naive")) return "Naive forecast";
  if (name.startsWith("Linear trend")) return "Linear trend";
  if (name.startsWith("Ridge")) return "Ridge regression";
  return name;
}
function bestPerMethod(results) {
  const best = new Map();
  for (const r of results) {
    const f = family(r.model);
    if (!best.has(f) || r.valid_mae < best.get(f).valid_mae) best.set(f, r);
  }
  return [...best.values()].sort((a, b) => a.valid_mae - b.valid_mae);
}

// One-line summary of how this particular forecast did against what really happened.
function verdict(forecast) {
  const rows = forecast.filter((f) => f.actual_cm != null);
  if (!rows.length) return "No later readings to compare with (end of the dataset or a data gap).";
  const errs = rows.map((f) => ({ f, e: Math.abs(f.predicted_cm - f.actual_cm) }));
  const mean = errs.reduce((s, x) => s + x.e, 0) / errs.length;
  const close = errs.filter((x) => x.e <= 1).length;
  const worst = errs.reduce((a, b) => (b.e > a.e ? b : a));
  const ahead = (m) => (m < 60 ? `${m} min` : `${m / 60} h`);
  let text = `${close} of ${errs.length} forecasts within 1 cm of reality; average error ${fmt(mean, 2)} cm here.`;
  if (worst.e > 5) {
    const why = worst.f.actual_cm > worst.f.predicted_cm ? "the tank was refilled" : "water use jumped";
    text += ` Big miss at ${ahead(worst.f.horizon_min)} (${fmt(worst.e, 1)} cm): ${why} - a sudden change the past 6 hours could not show.`;
  } else if (worst.e > 0) {
    text += ` Largest difference: ${fmt(worst.e, 1)} cm at ${ahead(worst.f.horizon_min)}.`;
  }
  return text;
}
export default function Forecast({ models, real }) {
  const [at, setAt] = useState("2018-03-24T03:00"),
    [data, setData] = useState(null),
    [pending, setPending] = useState(true),
    [error, setError] = useState(false),
    [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setPending(true);
    const id = setTimeout(() => {
      api
        .getForecast(at.replace("T", " ") + ":00")
        .then((d) => {
          if (active) {
            setData(d);
            setError(false);
          }
        })
        .catch(() => active && setError(true))
        .finally(() => active && setPending(false));
    }, 300);
    return () => {
      active = false;
      clearTimeout(id);
    };
  }, [at, retry]);
  const current = (new Date(at) - new Date(real.start)) / 60000,
    idx = nearestIndex(real.readings.time, current);
  const rows = real.readings.time
    .slice(Math.max(0, idx - 72), idx + 1)
    .map((t, i) => ({ time: t, observed: real.readings.level[Math.max(0, idx - 72) + i] }));
  if (data && rows.length) {
    rows.at(-1).observed = data.current_cm;
    rows.at(-1).predicted = data.current_cm;
    rows.at(-1).band = [Math.max(0, data.current_cm - 2), Math.min(69, data.current_cm + 2)];
    data.forecast.forEach((f) =>
      rows.push({
        time: (new Date(f.clock.replace(" ", "T")) - new Date(real.start)) / 60000,
        predicted: f.predicted_cm,
        actual: f.actual_cm,
        band: [Math.max(0, f.predicted_cm - 2), Math.min(69, f.predicted_cm + 2)],
      }),
    );
  }
  // backend name: "Naive forecast (baseline)"; sample data: "Naive forecast"
  const chosen = models.results.find((r) => r.model === models.chosen_model),
    naive = models.results.find((r) => r.model.startsWith("Naive forecast")),
    improvement = naive && chosen ? (1 - chosen.valid_mae / naive.valid_mae) * 100 : 0;
  return (
    <>
      <SectionTitle
        eyebrow="A LITTLE INTELLIGENCE. A LOT OF FORESIGHT."
        title="AI Forecast"
        description="Learn from the past six hours. See the next six before they happen."
      >
        <Chip tone="purple">
          <Sparkles size={12} />
          k-NN POWERED
        </Chip>
      </SectionTitle>
      <Panel className="forecast-picker">
        <div>
          <Clock3 size={20} />
          <div>
            <h3>Where should we look ahead?</h3>
            <p>Select a moment from the real tank dataset.</p>
          </div>
        </div>
        <label>
          FORECAST FROM
          <input
            type="datetime-local"
            min="2018-02-14T11:00"
            max="2018-04-03T00:00"
            value={at}
            onChange={(e) => e.target.value && setAt(e.target.value)}
          />
        </label>
        <Chip tone={pending ? "amber" : "green"}>
          <span className={`status-dot ${pending ? "amber-dot" : "green-dot"}`} />
          {pending ? "Generating…" : "Forecast ready"}
        </Chip>
      </Panel>
      {error ? (
        <ErrorCard retry={() => setRetry((k) => k + 1)} />
      ) : !data ? (
        <Loading />
      ) : (
        <>
          <div className="stats-grid forecast-stats">
            <StatCard
              icon={Sparkles}
              label="CURRENT WATER LEVEL"
              value={data.current_cm}
              suffix="cm"
              note={`Forecast from last reading: ${data.from_clock.slice(11, 16)} · ${fmt((data.current_cm / 69) * 100, 1)}% of tank`}
              decimals={1}
            />
            <StatCard
              icon={TrendingDown}
              label="AI FORECAST IN 6 HOURS"
              value={data.forecast.at(-1).predicted_cm}
              suffix="cm"
              note={
                data.forecast.at(-1).actual_cm == null
                  ? `At ${data.forecast.at(-1).clock.slice(11, 16)} · ${USE_MOCK ? "sample forecast" : "k-NN forecast"}`
                  : `At ${data.forecast.at(-1).clock.slice(11, 16)} · actual: ${fmt(data.forecast.at(-1).actual_cm, 1)} cm (${fmt(Math.abs(data.forecast.at(-1).predicted_cm - data.forecast.at(-1).actual_cm), 1)} cm off)`
              }
              decimals={1}
              tone="purple"
            />
            <StatCard
              icon={Trophy}
              label="VALIDATION MAE"
              value={chosen.valid_mae}
              suffix="cm"
              note="Lower is better · selected k-NN model"
              decimals={3}
              tone="green"
            />
            <StatCard
              icon={ShieldCheck}
              label="IMPROVEMENT VS NAIVE"
              value={improvement}
              suffix="%"
              decimals={1}
              note="Measured on the validation dataset"
              tone="green"
            />
          </div>
          <div className="forecast-grid">
            <Panel className="forecast-chart">
              <PanelTitle
                icon={Sparkles}
                title="The next chapter of your tank"
                sub="Past 6 hours → Next 6 hours"
              >
                <Chip tone="muted">{prettyModel(data.model)}</Chip>
              </PanelTitle>
              <div style={{ height: 320 }}>
                <ResponsiveContainer>
                  <ComposedChart data={rows} margin={{ left: -20, right: 20, top: 20 }}>
                    <CartesianGrid
                      stroke="var(--chart-grid)"
                      strokeDasharray="3 5"
                      vertical={false}
                    />
                    <XAxis
                      type="number"
                      dataKey="time"
                      domain={["dataMin", "dataMax"]}
                      tickFormatter={(t) => dateClock(real.start, t).slice(11, 16)}
                      tick={{ fill: "var(--chart-text)", fontSize: 11 }}
                      stroke="transparent"
                    />
                    <YAxis
                      domain={[0, "auto"]}
                      tick={{ fill: "var(--chart-text)", fontSize: 11 }}
                      stroke="transparent"
                    />
                    <Tooltip
                      contentStyle={tipStyle}
                      labelFormatter={(t) => dateClock(real.start, t)}
                    />
                    <ReferenceLine
                      x={current}
                      stroke="var(--chart-text)"
                      strokeDasharray="3 3"
                      label={{
                        value: "NOW",
                        fill: "var(--chart-text)",
                        position: "insideTopRight",
                        fontSize: 10,
                      }}
                    />
                    <ReferenceLine
                      y={data.low_alert.low_level_cm}
                      stroke="var(--amber)"
                      strokeDasharray="4 4"
                      label={{
                        value: "LOW · 14.7 cm",
                        fill: "var(--amber)",
                        position: "insideBottomLeft",
                        fontSize: 10,
                      }}
                    />
                    <Area
                      dataKey="band"
                      name="±2 cm visual guide"
                      fill="var(--purple)"
                      fillOpacity={0.12}
                      stroke="none"
                    />
                    <Line
                      dataKey="observed"
                      name="Observed (cm)"
                      type="monotone"
                      stroke="var(--blue)"
                      strokeWidth={2.5}
                      dot={false}
                    />
                    <Line
                      dataKey="predicted"
                      name="Predicted (cm)"
                      type="monotone"
                      stroke="var(--purple)"
                      strokeWidth={2.5}
                      strokeDasharray="5 5"
                      dot={{ r: 3 }}
                    />
                    <Line
                      dataKey="actual"
                      name="Actual future (cm)"
                      type="monotone"
                      stroke="var(--green)"
                      strokeWidth={1.5}
                      dot={{ r: 3 }}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
              <div className="chart-legend">
                <span>
                  <i style={{ background: "var(--blue)" }} />
                  Past readings
                </span>
                <span>
                  <i style={{ background: "var(--purple)" }} />
                  AI forecast
                </span>
                <span>
                  <i style={{ background: "var(--green)" }} />
                  Actual
                </span>
              </div>
              <p className="footnote">
                Shading is a ±2 cm visual guide, not a calibrated confidence interval.{" "}
                {USE_MOCK
                  ? "Sample forecasts are illustrative; the leaderboard uses the supplied trained-model results."
                  : "Forecasts come from the trained k-NN model; each starts at the last 5-minute reading before the chosen time."}
              </p>
            </Panel>
            <div className="forecast-side">
              {(() => {
                const low = data.low_alert;
                // the model's average error is about 1 cm, so a forecast within 1 cm of the line is a near miss
                const lowest = data.forecast.reduce((a, b) => (b.predicted_cm < a.predicted_cm ? b : a));
                const nearLow =
                  !low.already_low && !low.expected_clock && lowest.predicted_cm <= low.low_level_cm + 1;
                const warn = low.already_low || low.expected_clock || nearLow;
                return (
                  <Panel className={`forecast-alert ${warn ? "warning" : ""}`}>
                    <div className="forecast-alert-icon">
                      {warn ? <AlertTriangle size={25} /> : <ShieldCheck size={25} />}
                    </div>
                    <Chip tone={warn ? "amber" : "green"}>LOW-LEVEL WATCH · AI</Chip>
                    <h2>
                      {low.already_low
                        ? "Already below the line"
                        : low.expected_clock
                          ? "Time to plan a refill"
                          : nearLow
                            ? "Close to low - keep watching"
                            : "You have time to act"}
                    </h2>
                    <p>
                      {low.expected_clock
                        ? `Expected to reach ${low.low_level_cm} cm at ${low.expected_clock}.`
                        : low.already_low
                          ? "The current tank level is below the low-water threshold."
                          : nearLow
                            ? `Lowest forecast ${fmt(lowest.predicted_cm, 1)} cm at ${lowest.clock.slice(11, 16)}, within 1 cm of the ${low.low_level_cm} cm line. The model's typical error is about 1 cm, so it may still go low.`
                            : "No predicted low-threshold crossing in the next 6 hours. Keep an eye on the downward trend."}
                    </p>
                    <div className="mini-metric">
                      <span>Low threshold</span>
                      <strong>{low.low_level_cm} cm</strong>
                    </div>
                  </Panel>
                );
              })()}
              <Panel className="forecast-how">
                <Sparkles size={19} />
                <h3>Why k-nearest neighbors?</h3>
                <p>
                  The model finds similar historical tank patterns and uses their median future
                  levels to look ahead.
                </p>
                <span>Patterns, not guesswork.</span>
              </Panel>
            </div>
          </div>
          <BeatTheAI real={real} />
          <div className="two-columns forecast-bottom">
            <Panel>
              <PanelTitle
                icon={Trophy}
                title="The model leaderboard"
                sub="Validation mean absolute error · lower is better"
              />
              <div className="leaderboard">
                {bestPerMethod(models.results)
                  .map((r, i) => (
                    <div
                      className={`leader-row ${r.model === models.chosen_model ? "chosen" : ""}`}
                      key={r.model}
                    >
                      <span className="rank">{String(i + 1).padStart(2, "0")}</span>
                      <div className="leader-model">
                        <span>
                          {prettyModel(r.model)}
                          {r.model === models.chosen_model && <Chip tone="green">SELECTED</Chip>}
                        </span>
                        <div className="leader-bar">
                          <span
                            style={{
                              width: `${(r.valid_mae / 2.5) * 100}%`,
                              animationDelay: `${i * 0.1}s`,
                            }}
                          />
                        </div>
                      </div>
                      <strong>
                        {r.valid_mae.toFixed(3)}
                        <small> cm</small>
                      </strong>
                    </div>
                  ))}
              </div>
            </Panel>
            <Panel>
              <PanelTitle
                title="Prediction vs reality"
                sub={`${data.from_clock} · horizons up to 6 hours`}
              />
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th>Horizon</th>
                      <th>Forecast</th>
                      <th>Actual</th>
                      <th>Abs. error</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.forecast.map((f) => (
                      <tr key={f.horizon_min}>
                        <td>
                          {f.horizon_min < 60
                            ? `${f.horizon_min} min`
                            : `${f.horizon_min / 60} ${f.horizon_min === 60 ? "hour" : "hours"}`}
                        </td>
                        <td className="text-purple">{fmt(f.predicted_cm, 2)} cm</td>
                        <td>{f.actual_cm == null ? "—" : `${fmt(f.actual_cm, 2)} cm`}</td>
                        <td>
                          {f.actual_cm == null
                            ? "—"
                            : `${fmt(Math.abs(f.predicted_cm - f.actual_cm), 2)} cm`}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <div className="insight-note">
                <ShieldCheck size={17} />
                <p>{verdict(data.forecast)}</p>
              </div>
            </Panel>
          </div>
        </>
      )}
    </>
  );
}
