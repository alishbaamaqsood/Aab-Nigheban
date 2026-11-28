import { useEffect, useMemo, useRef, useState } from "react";
import { Play, Pause, Radio, Bell, Volume2, Clock3, Waves, Activity, SkipBack } from "lucide-react";
import {
  Area,
  Line,
  ComposedChart,
  BarChart,
  Bar,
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
  Tank,
  fmt,
  tipStyle,
  ErrorCard,
} from "./components";
export function nearestIndex(times, t) {
  let a = 0,
    b = times.length - 1;
  while (a < b) {
    let m = Math.ceil((a + b) / 2);
    if (times[m] <= t) a = m;
    else b = m - 1;
  }
  return a;
}
export function dateClock(start, t) {
  const d = new Date(new Date(start).getTime() + t * 60000);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:00`;
}
// The AI forecast looks at the last 6 hours (73 readings), so the replay starts 6 hours into the data.
// +10 min margin: readings sit at hh:m2:30 and the request time is sent without seconds.
const FORECAST_HISTORY_MIN = 370;
export default function Replay({ real }) {
  const startTime = real.readings.time[0] + FORECAST_HISTORY_MIN;
  const [time, setTime] = useState(startTime),
    [forecastWait, setForecastWait] = useState(false),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState(600),
    [sound, setSound] = useState(false),
    [log, setLog] = useState([]),
    [toast, setToast] = useState(null),
    [forecast, setForecast] = useState(null),
    [forecastError, setForecastError] = useState(false),
    [retry, setRetry] = useState(0);
  const audio = useRef(null),
    previous = useRef(time),
    last = real.readings.time.at(-1);
  const events = useMemo(
    () =>
      [
        ...real.fill_events.map((e) => ({ ...e, type: "FULL", tone: "blue" })),
        ...real.low_events.map((e) => ({ ...e, type: "LOW", tone: "amber" })),
        ...real.overflow_events.map((e) => ({ ...e, type: "OVERFLOW", tone: "red" })),
        ...real.empty_events.map((e) => ({ ...e, type: "EMPTY", tone: "red" })),
      ].sort((a, b) => a.bisection.time_min - b.bisection.time_min),
    [real],
  );
  const idx = nearestIndex(real.readings.time, time),
    level = real.readings.level[idx],
    currentClock = dateClock(real.start, time);
  const status =
    level >= real.overflow_level
      ? "OVERFLOW"
      : level <= real.empty_level
        ? "EMPTY"
        : level >= real.full_level
          ? "FULL"
          : level <= real.low_level
            ? "LOW"
            : "NORMAL";
  const next = events.find((e) => e.bisection.time_min > time),
    delta = idx
      ? (level - real.readings.level[idx - 1]) /
        (real.readings.time[idx] - real.readings.time[idx - 1])
      : 0;
  useEffect(() => {
    if (!playing) return;
    const id = setInterval(
      () =>
        setTime((t) => {
          if (t >= last) {
            setPlaying(false);
            return last;
          }
          return Math.min(last, t + speed / 60);
        }),
      1000,
    );
    return () => clearInterval(id);
  }, [playing, speed, last]);
  useEffect(() => {
    let active = true;
    const waiting = () => {
      setForecast(null);
      setForecastWait(true);
      setForecastError(false);
    };
    // not enough history yet: no request, just the message
    if (real.readings.time[idx] - real.readings.time[0] < FORECAST_HISTORY_MIN) {
      waiting();
      return;
    }
    api
      .getForecast(dateClock(real.start, real.readings.time[idx]))
      .then((d) => {
        if (active) {
          setForecast(d);
          setForecastWait(false);
          setForecastError(false);
        }
      })
      .catch((err) => {
        if (!active) return;
        // 404 = fewer than 6 hours of gap-free readings before this moment (e.g. right after a data gap)
        if (err?.response?.status === 404) waiting();
        else setForecastError(true);
      });
    return () => {
      active = false;
    };
  }, [idx, real, retry]);
  useEffect(() => {
    const crossed = events.filter(
      (e) => e.bisection.time_min > previous.current && e.bisection.time_min <= time,
    );
    if (crossed.length) {
      const e = crossed.at(-1);
      setLog((l) => [...crossed.reverse(), ...l].slice(0, 30));
      setToast(e);
      if (sound && audio.current) {
        const osc = audio.current.createOscillator(),
          gain = audio.current.createGain();
        gain.gain.value = 0.08;
        osc.connect(gain);
        gain.connect(audio.current.destination);
        osc.frequency.value = 660;
        osc.start();
        osc.stop(audio.current.currentTime + 0.2);
      }
      if (sound && "Notification" in window && Notification.permission === "granted")
        new Notification(`Aab Nigheban · ${e.type}`, { body: `Tank event at ${e.actual_clock}` });
    }
    previous.current = time;
  }, [time, events, sound]);
  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 6000);
      return () => clearTimeout(t);
    }
  }, [toast]);
  async function enableSound() {
    if (sound) {
      setSound(false);
      return;
    }
    try {
      audio.current = new (window.AudioContext || window.webkitAudioContext)();
      await audio.current.resume();
      setSound(true);
      if ("Notification" in window && Notification.permission === "default")
        Notification.requestPermission();
    } catch {
      setSound(false);
    }
  }
  const rows = real.readings.time
    .slice(Math.max(0, idx - 72), idx + 1)
    .map((t, i) => ({ time: t, level: real.readings.level[Math.max(0, idx - 72) + i] }));
  if (rows.length) rows.at(-1).predicted = level;
  forecast?.forecast.forEach((f) =>
    rows.push({
      time: (new Date(f.clock.replace(" ", "T")) - new Date(real.start)) / 60000,
      predicted: f.predicted_cm,
    }),
  );
  const countdown = next ? next.bisection.time_min - time : null;
  // Only complete days (90%+ of the day recorded) have totals; the first is 19 Feb.
  // Before the replay reaches it, show the first 7 days instead of an empty chart.
  const pastFlows = real.daily_flows.filter((d) => d.day <= currentClock.slice(0, 10)),
    flowsAhead = pastFlows.length === 0,
    flows = flowsAhead ? real.daily_flows.slice(0, 7) : pastFlows.slice(-7);
  return (
    <>
      <SectionTitle
        eyebrow="REAL DATA. REPLAYED LIVE."
        title="Live Replay"
        description="A digital twin of 49 days of real tank activity. Press play to travel through the data."
      >
        <Chip tone="green">
          <Radio size={12} />
          REAL DATASET
        </Chip>
        <button className={`btn ${sound ? "primary" : "secondary"}`} onClick={enableSound}>
          <Volume2 size={15} />
          {sound ? "Sound enabled" : "Enable sound"}
        </button>
      </SectionTitle>
      {toast && (
        <div className={`alert-banner ${toast.tone}`} role="alert">
          <Bell size={17} />
          <strong>{toast.type} event detected</strong>
          <span>{toast.actual_clock}</span>
          <button onClick={() => setToast(null)} aria-label="Dismiss alert">
            ×
          </button>
        </div>
      )}
      <div className="replay-grid">
        <Panel className="replay-tank">
          <PanelTitle icon={Radio} title="Tank 01 · Digital twin">
            <Chip
              tone={
                status === "NORMAL"
                  ? "green"
                  : status === "LOW"
                    ? "amber"
                    : status === "FULL"
                      ? "blue"
                      : "red"
              }
            >
              {status}
            </Chip>
          </PanelTitle>
          <div className="replay-date">
            {currentClock.slice(0, 10)}
            <strong>{currentClock.slice(11, 16)}</strong>
          </div>
          <Tank
            percent={(level / 69) * 100}
            level={level}
            capacity={69}
            unit="cm"
            inflow={Math.max(0, delta)}
            outflow={Math.max(0, -delta)}
            status={status.toLowerCase()}
          />
          <div className="replay-reading">
            <strong>
              {fmt(level, 1)} <small>cm</small>
            </strong>
            <span>{fmt((level / 69) * 100, 1)}% of 69 cm</span>
          </div>
          <p className="footnote centered">Flow rates estimated from consecutive level readings.</p>
        </Panel>
        <div className="replay-right">
          <div className="two-columns">
            <Panel className="countdown-card">
              <span className="eyebrow plain">
                <Clock3 size={13} />
                NEXT EVENT IN RECORDED DATA
              </span>
              <small className="footnote">Found by Root Finding (Bisection / Newton-Raphson)</small>
              <h2>
                {countdown === null
                  ? "All events replayed"
                  : `${Math.floor(countdown / 60)}h ${Math.floor(countdown % 60)}m`}
              </h2>
              <p>
                {next
                  ? `${next.type} · ${next.actual_clock}`
                  : "You’ve reached the end of the dataset."}
              </p>
              {next && (
                <button className="text-button" onClick={() => setTime(next.bisection.time_min)}>
                  Jump to event <span>→</span>
                </button>
              )}
            </Panel>
            <Panel className="threshold-card">
              <span className="eyebrow plain">KNOW THE BOUNDARIES</span>
              {[
                ["Overflow", real.overflow_level, "red"],
                ["Full", real.full_level, "blue"],
                ["Low", real.low_level, "amber"],
                ["Empty", real.empty_level, "red"],
              ].map(([name, v, tone]) => (
                <div key={name}>
                  <span>
                    <i className={`status-dot ${tone}-dot`} />
                    {name}
                  </span>
                  <strong>{v} cm</strong>
                </div>
              ))}
            </Panel>
          </div>
          <Panel className="replay-chart">
            <PanelTitle
              icon={Activity}
              title="The last 6 hours. The next 6 hours."
              sub={USE_MOCK ? "Observed levels and sample AI forecast" : "Observed levels and k-NN AI forecast"}
            />
            {forecastWait && !forecastError && (
              <p className="footnote centered">
                <Clock3 size={12} /> AI forecast starts after 6 hours of data
              </p>
            )}
            {forecastError ? (
              <ErrorCard retry={() => setRetry((k) => k + 1)} />
            ) : (
              <div style={{ height: 240 }}>
                <ResponsiveContainer>
                  <ComposedChart data={rows} margin={{ left: -25, right: 15, bottom: 0, top: 10 }}>
                    <CartesianGrid
                      stroke="var(--chart-grid)"
                      vertical={false}
                      strokeDasharray="3 5"
                    />
                    <XAxis
                      type="number"
                      dataKey="time"
                      domain={["dataMin", "dataMax"]}
                      tickFormatter={(t) => dateClock(real.start, t).slice(11, 16)}
                      tick={{ fontSize: 10, fill: "var(--chart-text)" }}
                      stroke="transparent"
                    />
                    <YAxis
                      domain={[0, 70]}
                      tick={{ fontSize: 10, fill: "var(--chart-text)" }}
                      stroke="transparent"
                    />
                    <Tooltip
                      contentStyle={tipStyle}
                      labelFormatter={(t) => dateClock(real.start, t)}
                      formatter={(v) => `${fmt(v, 1)} cm`}
                    />
                    <ReferenceLine y={14.7} stroke="var(--amber)" strokeDasharray="4 5" />
                    <Area
                      type="monotone"
                      dataKey="level"
                      stroke="var(--blue)"
                      fill="var(--blue)"
                      fillOpacity={0.1}
                      name="Observed"
                    />
                    <Line
                      type="monotone"
                      dataKey="predicted"
                      stroke="var(--purple)"
                      strokeDasharray="5 5"
                      dot={false}
                      name="AI forecast"
                    />
                    <ReferenceLine x={time} stroke="var(--chart-cursor)" strokeDasharray="3 4" />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            )}
            <div className="chart-legend">
              <span>
                <i style={{ background: "var(--blue)" }} />
                Observed
              </span>
              <span>
                <i style={{ background: "var(--purple)" }} />
                {USE_MOCK ? "AI forecast · sample" : "AI forecast · k-NN"}
              </span>
              <span>
                <i style={{ background: "var(--amber)" }} />
                Low threshold
              </span>
            </div>
            {forecast && !forecastWait && (
              <p className="footnote" style={{ color: "var(--purple)" }}>
                <strong>AI prediction (k-NN):</strong>{" "}
                {forecast.low_alert.already_low
                  ? "the tank is already below the low line."
                  : forecast.low_alert.expected_clock
                    ? `tank low at ${forecast.low_alert.expected_clock.slice(11, 16)} (${forecast.low_alert.expected_clock.slice(0, 10)}).`
                    : "no low level expected in the next 6 hours."}
              </p>
            )}
          </Panel>
        </div>
      </div>
      <Panel className="timeline-panel">
        <div className="timeline-heading">
          <div className="panel-label">
            <button
              className="play-button"
              onClick={() => {
                if (time >= last) setTime(startTime);
                setPlaying(!playing);
              }}
              aria-label={playing ? "Pause replay" : "Play replay"}
            >
              {playing ? <Pause size={16} /> : <Play size={16} />}
            </button>
            <div>
              <h3>{playing ? "Replaying real readings" : "Your time machine is ready"}</h3>
              <p>14 February – 3 April 2018</p>
            </div>
          </div>
          <div className="inline-controls">
            <button
              className="icon-button"
              onClick={() => {
                setTime(startTime);
                setPlaying(false);
                setLog([]);
              }}
              aria-label="Restart replay"
            >
              <SkipBack size={16} />
            </button>
            <select
              aria-label="Replay speed"
              value={speed}
              onChange={(e) => setSpeed(+e.target.value)}
            >
              {[1, 60, 600].map((s) => (
                <option key={s} value={s}>
                  {s}× speed
                </option>
              ))}
            </select>
          </div>
        </div>
        <div className="timeline-track">
          <input
            aria-label="Replay timeline"
            type="range"
            min={real.readings.time[0]}
            max={last}
            value={time}
            onChange={(e) => setTime(+e.target.value)}
          />
          <div className="event-markers">
            {events.map((e, i) => (
              <button
                className={`marker ${e.tone}`}
                key={i}
                style={{ left: `${(e.bisection.time_min / last) * 100}%` }}
                onClick={() => setTime(e.bisection.time_min)}
                title={`${e.type}: ${e.actual_clock}`}
                aria-label={`Jump to ${e.type} at ${e.actual_clock}`}
              />
            ))}
          </div>
        </div>
        <div className="range-ends">
          <span>14 FEB</span>
          <span>24 FEB</span>
          <span>06 MAR</span>
          <span>16 MAR</span>
          <span>26 MAR</span>
          <span>03 APR</span>
        </div>
      </Panel>
      <div className="two-columns replay-bottom">
        <Panel>
          <PanelTitle
            icon={Waves}
            title="Daily inflow vs outflow"
            sub={
              flowsAhead
                ? `Level changes in cm · first 7 complete days (replay reaches ${real.daily_flows[0]?.day.slice(5)} soon)`
                : "Level changes in cm · most recent 7 days"
            }
          />
          <div style={{ height: 200 }}>
            <ResponsiveContainer>
              <BarChart data={flows} margin={{ left: -20, right: 15 }}>
                <CartesianGrid vertical={false} stroke="var(--chart-grid)" />
                <XAxis
                  dataKey="day"
                  tickFormatter={(s) => s.slice(5)}
                  tick={{ fontSize: 10, fill: "var(--chart-text)" }}
                  stroke="transparent"
                />
                <YAxis tick={{ fontSize: 10, fill: "var(--chart-text)" }} stroke="transparent" />
                <Tooltip contentStyle={tipStyle} />
                <Bar
                  dataKey="inflow_cm"
                  name="Inflow (cm)"
                  fill="var(--green)"
                  radius={[3, 3, 0, 0]}
                />
                <Bar
                  dataKey="outflow_cm"
                  name="Outflow (cm)"
                  fill="var(--amber)"
                  radius={[3, 3, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>
        <Panel>
          <PanelTitle icon={Bell} title="Event log">
            <Chip tone="muted">{log.length} EVENTS</Chip>
          </PanelTitle>
          <div className="event-log">
            {log.length ? (
              log.map((e, i) => (
                <div className="log-row" key={`${e.actual_clock}${i}`}>
                  <Chip tone={e.tone}>{e.type}</Chip>
                  <span>{e.actual_clock}</span>
                  <small>IVT verified</small>
                </div>
              ))
            ) : (
              <div className="empty-log">
                <Bell size={25} />
                <p>No events crossed yet.</p>
                <small>Play the replay or click a timeline marker to explore.</small>
              </div>
            )}
          </div>
        </Panel>
      </div>
    </>
  );
}
