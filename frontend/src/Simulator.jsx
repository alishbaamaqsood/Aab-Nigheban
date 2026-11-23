import { useState, useEffect } from "react";
import {
  Play,
  Pause,
  RotateCcw,
  Plus,
  Trash2,
  SlidersHorizontal,
  Waves,
  Droplets,
  ArrowDown,
  ArrowUp,
  ChevronDown,
  FlaskConical,
  ShieldCheck,
  Clock3,
} from "lucide-react";
import * as api from "./api";
import {
  Panel,
  Chip,
  SectionTitle,
  PanelTitle,
  Tank,
  FlowChart,
  Legend,
  EventCard,
  ErrorCard,
  fmt,
  clock,
} from "./components";

function Range({ label, value, onChange, min = 0, max = 100, step = 1, unit = "" }) {
  return (
    <label className="range-field">
      <span>
        {label}
        <strong>
          {fmt(value, 2)} <small>{unit}</small>
        </strong>
      </span>
      <input
        type="range"
        min={min}
        max={max}
        step={step}
        value={value}
        onChange={(e) => onChange(+e.target.value)}
      />
      <div className="range-ends">
        <span>
          {min} {unit}
        </span>
        <span>
          {max} {unit}
        </span>
      </div>
    </label>
  );
}
export default function Simulator({ initialData }) {
  const [controls, setControls] = useState(initialData.scenario),
    [data, setData] = useState(initialData),
    [time, setTime] = useState(360),
    [playing, setPlaying] = useState(false),
    [speed, setSpeed] = useState(60),
    [pending, setPending] = useState(false),
    [error, setError] = useState(false),
    [retry, setRetry] = useState(0);
  useEffect(() => {
    let active = true;
    setPending(true);
    const id = setTimeout(() => {
      api
        .postScenario({ ...controls, duration: 1440, step: 5 })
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
  }, [controls, retry]);
  useEffect(() => {
    if (!playing) return;
    const id = setInterval(
      () =>
        setTime((t) => {
          if (t >= 1440) {
            setPlaying(false);
            return 1440;
          }
          return Math.min(1440, t + speed / 60);
        }),
      1000,
    );
    return () => clearInterval(id);
  }, [playing, speed]);
  const update = (k, v) => setControls((c) => ({ ...c, [k]: v }));
  const idx = Math.min(data.time.length - 1, Math.floor(time / 5)),
    level = data.level_exact[idx],
    percent = data.percent[idx];
  const status =
    percent >= 99.99 ? "overflow" : percent <= 0 ? "empty" : percent < 20 ? "low" : "normal";
  return (
    <>
      <SectionTitle
        eyebrow="THE WHAT-IF WORKSPACE"
        title="Tank Simulator"
        description="Change the flow. Watch the level. Know exactly when to act."
      >
        <Chip tone={pending ? "amber" : "green"}>
          <span className={`status-dot ${pending ? "amber-dot" : "green-dot"}`} />
          {pending ? "Recalculating…" : "Simulation ready"}
        </Chip>
        <button
          className="btn secondary"
          onClick={() => {
            setControls(initialData.scenario);
            setTime(360);
            setPlaying(false);
          }}
        >
          <RotateCcw size={14} />
          Reset scenario
        </button>
      </SectionTitle>
      <div className="sim-grid">
        <Panel className="controls-panel">
          <PanelTitle icon={SlidersHorizontal} title="Your scenario" />
          <div className="controls-content">
            <div className="control-section-title">
              <Droplets size={15} />
              TANK SETTINGS
            </div>
            <Range
              label="Tank capacity"
              value={controls.capacity}
              min={500}
              max={3000}
              step={50}
              unit="L"
              onChange={(v) =>
                setControls((c) => ({ ...c, capacity: v, initial: Math.min(v, c.initial) }))
              }
            />
            <Range
              label="Starting water"
              value={controls.initial}
              max={controls.capacity}
              step={10}
              unit="L"
              onChange={(v) => update("initial", v)}
            />
            <div className="control-section-title">
              <ArrowDown size={15} />
              PUMP WINDOWS <Chip tone="green">INFLOW</Chip>
            </div>
            {controls.pumps.map((p, i) => (
              <div className="pump-control" key={i}>
                <div className="control-row">
                  <strong>Pump {i + 1}</strong>
                  <button
                    className="icon-button"
                    aria-label={`Remove pump ${i + 1}`}
                    onClick={() =>
                      update(
                        "pumps",
                        controls.pumps.filter((_, j) => i !== j),
                      )
                    }
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
                <div className="input-grid">
                  <label>
                    Start
                    <input
                      type="time"
                      value={clock(p.start)}
                      onChange={(e) => {
                        const [h, m] = e.target.value.split(":").map(Number);
                        const start = Math.min(1439, h * 60 + m);
                        update(
                          "pumps",
                          controls.pumps.map((x, j) =>
                            i === j ? { ...x, start, end: Math.max(start + 1, x.end) } : x,
                          ),
                        );
                      }}
                    />
                  </label>
                  <label>
                    End
                    <input
                      type="time"
                      value={p.end === 1440 ? "23:59" : clock(p.end)}
                      onChange={(e) => {
                        const [h, m] = e.target.value.split(":").map(Number);
                        update(
                          "pumps",
                          controls.pumps.map((x, j) =>
                            i === j ? { ...x, end: Math.max(x.start + 1, h * 60 + m) } : x,
                          ),
                        );
                      }}
                    />
                  </label>
                  <label>
                    Rate · L/min
                    <input
                      type="number"
                      min="0"
                      max="100"
                      value={p.rate}
                      onChange={(e) =>
                        update(
                          "pumps",
                          controls.pumps.map((x, j) =>
                            i === j ? { ...x, rate: Math.max(0, +e.target.value) } : x,
                          ),
                        )
                      }
                    />
                  </label>
                </div>
              </div>
            ))}
            {controls.pumps.length < 3 && (
              <button
                className="add-button"
                onClick={() =>
                  update("pumps", [...controls.pumps, { start: 720, end: 780, rate: 10 }])
                }
              >
                <Plus size={13} />
                Add pump window
              </button>
            )}
            <div className="control-section-title">
              <ArrowUp size={15} />
              HOUSEHOLD USE <Chip tone="amber">OUTFLOW</Chip>
            </div>
            <Range
              label="Base water use"
              value={controls.base_use}
              max={5}
              step={0.1}
              unit="L/min"
              onChange={(v) => update("base_use", v)}
            />
            {controls.peaks.map((p, i) => (
              <div className="peak-control" key={i}>
                <div className="control-row">
                  <strong>Usage peak {i + 1}</strong>
                  <button
                    className="icon-button"
                    aria-label={`Remove peak ${i + 1}`}
                    onClick={() =>
                      update(
                        "peaks",
                        controls.peaks.filter((_, j) => i !== j),
                      )
                    }
                  >
                    <Trash2 size={13} />
                  </button>
                </div>
                <div className="input-grid">
                  <label>
                    Time
                    <input
                      type="time"
                      value={clock(p.center)}
                      onChange={(e) => {
                        const [h, m] = e.target.value.split(":").map(Number);
                        update(
                          "peaks",
                          controls.peaks.map((x, j) =>
                            i === j ? { ...x, center: h * 60 + m } : x,
                          ),
                        );
                      }}
                    />
                  </label>
                  <label>
                    Extra L/min
                    <input
                      type="number"
                      min="0"
                      value={p.height}
                      onChange={(e) =>
                        update(
                          "peaks",
                          controls.peaks.map((x, j) =>
                            i === j ? { ...x, height: Math.max(0, +e.target.value) } : x,
                          ),
                        )
                      }
                    />
                  </label>
                  <label>
                    Width · min
                    <input
                      type="number"
                      min="1"
                      value={p.width}
                      onChange={(e) =>
                        update(
                          "peaks",
                          controls.peaks.map((x, j) =>
                            i === j ? { ...x, width: Math.max(1, +e.target.value) } : x,
                          ),
                        )
                      }
                    />
                  </label>
                </div>
              </div>
            ))}
            <button
              className="add-button"
              onClick={() =>
                update("peaks", [...controls.peaks, { center: 900, height: 3, width: 30 }])
              }
            >
              <Plus size={13} />
              Add usage peak
            </button>
          </div>
        </Panel>
        <div className="sim-main">
          {error && <ErrorCard retry={() => setRetry((r) => r + 1)} />}
          <div className="sim-top">
            <Panel className="sim-tank-panel">
              <PanelTitle title="Your digital twin" sub="24-hour scenario">
                <Chip tone={status === "normal" ? "green" : status === "low" ? "amber" : "red"}>
                  <span className="status-dot" />
                  {status.toUpperCase()}
                </Chip>
              </PanelTitle>
              <Tank
                percent={percent}
                level={level}
                capacity={data.scenario.capacity}
                inflow={data.inflow[idx]}
                outflow={data.outflow[idx]}
                status={status}
              />
              <div className="tank-reading">
                <strong>
                  {fmt(level)}
                  <small> / {fmt(data.scenario.capacity)} L</small>
                </strong>
                <span>
                  {clock(time)} <small>SIMULATION TIME</small>
                </span>
              </div>
              <div className="playback">
                <button
                  className="play-button"
                  onClick={() => {
                    if (time >= 1440) setTime(0);
                    setPlaying(!playing);
                  }}
                  aria-label={playing ? "Pause" : "Play"}
                >
                  {playing ? <Pause size={16} /> : <Play size={16} />}
                </button>
                <input
                  type="range"
                  min="0"
                  max="1440"
                  value={time}
                  onChange={(e) => setTime(+e.target.value)}
                />
                <select
                  aria-label="Playback speed"
                  value={speed}
                  onChange={(e) => setSpeed(+e.target.value)}
                >
                  {[1, 30, 60, 120].map((s) => (
                    <option value={s} key={s}>
                      {s}×
                    </option>
                  ))}
                </select>
              </div>
            </Panel>
            <div className="sim-events">
              <div className="aside-label">
                <Clock3 size={14} />
                LOOKING AHEAD
              </div>
              {data.events.length ? (
                data.events.map((e, i) => <EventCard event={e} key={i} />)
              ) : (
                <Panel className="safe-card">
                  <ShieldCheck size={35} />
                  <h3>Safe all day</h3>
                  <p>No overflow or empty events in this scenario.</p>
                </Panel>
              )}
              <Panel className="flow-summary">
                <div>
                  <span>Total inflow</span>
                  <strong className="text-green">{fmt(data.summary.total_in_L)} L</strong>
                </div>
                <div>
                  <span>Total demand</span>
                  <strong className="text-amber">{fmt(data.summary.total_out_L)} L</strong>
                </div>
                <p>Small changes to pump schedules can make a big difference.</p>
              </Panel>
            </div>
          </div>
          <Panel className="sim-chart">
            <PanelTitle
              icon={Waves}
              title="The full picture"
              sub="Flow rates and water level · 00:00 – 24:00"
            >
              <Legend />
            </PanelTitle>
            <FlowChart
              data={data}
              capacity={data.scenario.capacity}
              events={data.events}
              cursor={time}
              height={250}
            />
          </Panel>
        </div>
      </div>
      <Panel className="calculation-panel">
        <PanelTitle
          icon={FlaskConical}
          title="How was this calculated?"
          sub="No black box. Just the mathematics behind your water."
        />
        {
          <div className="calculation-grid">
            <div>
              <span className="eyebrow plain">01 · INTEGRATION</span>
              <div className="formula">V(t) = V₀ + ∫ [Qᵢₙ − Qₒᵤₜ] dt</div>
              <p>
                The net flow is integrated in 5-minute steps. The level is bounded between 0 and
                capacity.
              </p>
              <div className="mini-metric">
                <span>Trapezoidal max error</span>
                <strong>{data.summary.max_error_trapezoidal_L.toPrecision(3)} L</strong>
              </div>
              <div className="mini-metric">
                <span>Simpson’s ⅓ max error</span>
                <strong className="text-blue">
                  {data.summary.max_error_simpson13_L.toPrecision(3)} L
                </strong>
              </div>
            </div>
            <div>
              <span className="eyebrow plain">02 · IVT + ROOT FINDING</span>
              {data.events.length ? (
                data.events.map((e, i) => (
                  <div className="root-result" key={i}>
                    <strong>
                      {e.type === "overflow" ? "Overflow" : "Empty"} · {e.clock}
                    </strong>
                    <p>
                      IVT bracket [{e.bracket.map((v) => fmt(v, 2)).join(", ")}] min ·{" "}
                      {e.ivt.has_root ? "root verified" : "no root"}
                    </p>
                    <div className="mini-metric">
                      <span>Bisection</span>
                      <span>
                        {clock(e.bisection.time_min)} · {e.bisection.iterations} iterations
                      </span>
                    </div>
                    <div className="mini-metric">
                      <span>Newton-Raphson</span>
                      <span>
                        {clock(e.newton_raphson.time_min)} · {e.newton_raphson.iterations}{" "}
                        iterations
                      </span>
                    </div>
                  </div>
                ))
              ) : (
                <p>The level never crosses a critical boundary.</p>
              )}
            </div>
          </div>
        }
      </Panel>
    </>
  );
}
