import { useCallback, useEffect, useState } from "react";
import { Target, Eye, RefreshCw, Trophy } from "lucide-react";
import {
  ComposedChart,
  Line,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  ReferenceLine,
  ReferenceDot,
} from "recharts";
import * as api from "./api";
import { Panel, PanelTitle, Chip, tipStyle, fmt } from "./components";
import { nearestIndex, dateClock } from "./Replay";

// "Beat the AI": a random real moment, only the last 6 hours are shown (exactly what the AI sees).
// The player guesses the level 6 hours later, then Reveal shows the AI forecast and what really happened.
const HISTORY_MIN = 360;
const AHEAD_MIN = 360;
const TIE_CM = 0.25;

function randomIndex(times) {
  const lo = times.findIndex((t) => t >= times[0] + HISTORY_MIN + 10);
  const hi = nearestIndex(times, times.at(-1) - AHEAD_MIN);
  return lo + Math.floor(Math.random() * Math.max(1, hi - lo));
}

export default function BeatTheAI({ real }) {
  const [round, setRound] = useState(null),
    [guess, setGuess] = useState(30),
    [revealed, setRevealed] = useState(false),
    [loading, setLoading] = useState(false),
    [error, setError] = useState(false),
    [score, setScore] = useState({ you: 0, ai: 0, tie: 0 }),
    [history, setHistory] = useState([]);

  const newRound = useCallback(async () => {
    setLoading(true);
    setError(false);
    setRevealed(false);
    const times = real.readings.time,
      levels = real.readings.level;
    for (let tries = 0; tries < 12; tries++) {
      const i = randomIndex(times),
        t = times[i];
      try {
        // +1 min so the request time is just after this reading (times sit at hh:m2:30)
        const fc = await api.getForecast(dateClock(real.start, t + 1));
        const last = fc.forecast.at(-1);
        if (last.actual_cm == null) continue;
        // prefer moments where the level really moves, so the round is not trivial
        if (Math.abs(last.actual_cm - fc.current_cm) < 1.5 && tries < 8) continue;
        const past = [];
        for (let j = nearestIndex(times, t - HISTORY_MIN); j <= i; j++)
          past.push({ x: (times[j] - t) / 60, level: levels[j] });
        const future = [];
        for (let j = i; j < times.length && times[j] <= t + AHEAD_MIN + 1; j++)
          future.push({ x: (times[j] - t) / 60, actual: levels[j] });
        setRound({
          from: fc.from_clock,
          end: last.clock,
          current: fc.current_cm,
          ai: last.predicted_cm,
          actual: last.actual_cm,
          past,
          future,
          aiPoints: [{ x: 0, ai: fc.current_cm }, ...fc.forecast.map((f) => ({ x: f.horizon_min / 60, ai: f.predicted_cm }))],
        });
        setGuess(fc.current_cm);
        setLoading(false);
        return;
      } catch {
        // 404 right after a data gap: try another moment
      }
    }
    setLoading(false);
    setError(true);
  }, [real]);

  useEffect(() => {
    newRound();
  }, [newRound]);

  function reveal() {
    if (!round || revealed) return;
    const you = Math.abs(guess - round.actual),
      ai = Math.abs(round.ai - round.actual);
    const winner = Math.abs(you - ai) < TIE_CM ? "tie" : you < ai ? "you" : "ai";
    setScore((s) => ({ ...s, [winner]: s[winner] + 1 }));
    setHistory((h) => [{ from: round.from, you, ai, winner }, ...h].slice(0, 5));
    setRevealed(true);
  }

  const rows = round
    ? [
        ...round.past,
        { x: 0, you: round.current },
        { x: 6, you: guess },
        ...(revealed ? [...round.future, ...round.aiPoints] : []),
      ].sort((a, b) => a.x - b.x)
    : [];
  // Zoom the y-axis around the data so a 1-2 cm change is visible. Before Reveal it uses only the
  // past 6 hours and the guess (never the future, which would give the answer away).
  let yDomain = [0, 70];
  if (round) {
    const vals = [...round.past.map((p) => p.level), round.current, guess];
    if (revealed) vals.push(round.ai, round.actual, ...round.future.map((f) => f.actual));
    const lo = Math.min(...vals, round.current - 10),
      hi = Math.max(...vals, round.current + 10);
    yDomain = [Math.max(0, Math.floor(lo - 2)), Math.min(70, Math.ceil(hi + 2))];
  }
  const step = !round ? 0 : revealed ? 3 : guess !== round.current ? 2 : 1;
  const youErr = round ? Math.abs(guess - round.actual) : 0,
    aiErr = round ? Math.abs(round.ai - round.actual) : 0,
    winner = !revealed ? null : Math.abs(youErr - aiErr) < TIE_CM ? "tie" : youErr < aiErr ? "you" : "ai";

  return (
    <Panel className="beat-ai">
      <PanelTitle
        icon={Target}
        title="Beat the AI"
        sub="You see only the last 6 hours - the same data the AI sees. Guess the level 6 hours later."
      >
        <Chip tone="purple">
          <Trophy size={12} />
          You {score.you} - AI {score.ai}
          {score.tie ? ` - Ties ${score.tie}` : ""}
        </Chip>
      </PanelTitle>

      {error ? (
        <p className="footnote">Could not load a round. Check the backend, then press Next round.</p>
      ) : !round ? (
        <p className="footnote">Picking a moment from the real tank data...</p>
      ) : (
        <>
          <div style={{ display: "flex", gap: 8, flexWrap: "wrap", margin: "4px 0 10px" }}>
            {[
              "Look at how the level moved in the last 6 hours",
              `Drag the slider to guess the level at ${round.end.slice(11, 16)}`,
              "Press Reveal and see who was closer",
            ].map((text, i) => (
              <div
                key={text}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: 8,
                  padding: "8px 12px",
                  borderRadius: 10,
                  border: `1px solid ${step === i + 1 ? "var(--amber)" : "var(--chart-grid)"}`,
                  opacity: step === i + 1 || step === 0 ? 1 : 0.55,
                  fontSize: 13,
                }}
              >
                <span
                  style={{
                    width: 22,
                    height: 22,
                    borderRadius: "50%",
                    display: "grid",
                    placeItems: "center",
                    fontWeight: 700,
                    fontSize: 12,
                    background: step > i + 1 ? "var(--green)" : step === i + 1 ? "var(--amber)" : "var(--chart-grid)",
                    color: "#0B1220",
                  }}
                >
                  {i + 1}
                </span>
                {text}
              </div>
            ))}
          </div>
          <p className="footnote">
            Moment: <strong>{round.from.slice(0, 16)}</strong> · level now{" "}
            <strong>{fmt(round.current, 1)} cm</strong> · guess the level at{" "}
            <strong>{round.end.slice(11, 16)}</strong>
          </p>
          <div style={{ height: 260 }}>
            <ResponsiveContainer>
              <ComposedChart data={rows} margin={{ left: -20, right: 20, top: 10, bottom: 0 }}>
                <CartesianGrid stroke="var(--chart-grid)" vertical={false} strokeDasharray="3 5" />
                <XAxis
                  type="number"
                  dataKey="x"
                  domain={[-6, 6]}
                  ticks={[-6, -4, -2, 0, 2, 4, 6]}
                  tickFormatter={(x) => (x === 0 ? "now" : `${x > 0 ? "+" : ""}${x} h`)}
                  tick={{ fontSize: 10, fill: "var(--chart-text)" }}
                  stroke="transparent"
                />
                <YAxis
                  domain={yDomain}
                  allowDataOverflow
                  tick={{ fontSize: 10, fill: "var(--chart-text)" }}
                  tickFormatter={(v) => `${v} cm`}
                  stroke="transparent"
                />
                <Tooltip
                  contentStyle={tipStyle}
                  labelFormatter={(x) => (x === 0 ? "now" : `${x > 0 ? "+" : ""}${fmt(x, 1)} h`)}
                  formatter={(v, name) => [`${fmt(v, 1)} cm`, name]}
                />
                <ReferenceLine x={0} stroke="var(--chart-cursor)" strokeDasharray="3 4" />
                <Area type="monotone" dataKey="level" name="Last 6 hours" stroke="var(--blue)" fill="var(--blue)" fillOpacity={0.12} connectNulls />
                <Line type="linear" dataKey="you" name="Your guess" stroke="var(--amber)" strokeWidth={2} strokeDasharray="6 4" dot={false} connectNulls />
                {revealed && (
                  <Line type="monotone" dataKey="ai" name="AI forecast" stroke="var(--purple)" strokeWidth={2} strokeDasharray="5 5" dot={{ r: 3 }} connectNulls />
                )}
                {revealed && (
                  <Line type="monotone" dataKey="actual" name="What really happened" stroke="var(--green)" strokeWidth={2} dot={false} connectNulls />
                )}
                <ReferenceDot x={6} y={guess} r={7} fill="var(--amber)" stroke="white" />
                {revealed && <ReferenceDot x={6} y={round.ai} r={6} fill="var(--purple)" stroke="white" />}
                {revealed && <ReferenceDot x={6} y={round.actual} r={6} fill="var(--green)" stroke="white" />}
              </ComposedChart>
            </ResponsiveContainer>
          </div>

          <label className="footnote" style={{ display: "block", marginTop: 8 }}>
            Your guess for {round.end.slice(11, 16)}: <strong style={{ color: "var(--amber)" }}>{fmt(guess, 1)} cm</strong>
            <input
              type="range"
              min={0}
              max={69}
              step={0.5}
              value={guess}
              disabled={revealed}
              onChange={(e) => setGuess(+e.target.value)}
              aria-label="Your guess in cm"
              style={{ width: "100%", accentColor: "var(--amber)" }}
            />
          </label>

          <div style={{ display: "flex", gap: 10, flexWrap: "wrap", marginTop: 8 }}>
            <button className="btn primary" onClick={reveal} disabled={revealed || loading}>
              <Eye size={15} />
              Reveal
            </button>
            <button className="btn secondary" onClick={newRound} disabled={loading}>
              <RefreshCw size={15} />
              {loading ? "Loading..." : "Next round"}
            </button>
          </div>

          {revealed && (
            <div
              role="status"
              style={{
                marginTop: 16,
                padding: "18px 20px",
                borderRadius: 14,
                textAlign: "center",
                border: `1px solid ${winner === "you" ? "var(--green)" : winner === "ai" ? "var(--purple)" : "var(--amber)"}`,
                background:
                  winner === "you"
                    ? "rgba(34, 197, 94, 0.12)"
                    : winner === "ai"
                      ? "rgba(168, 85, 247, 0.14)"
                      : "rgba(245, 158, 11, 0.12)",
              }}
            >
              <div
                style={{
                  fontSize: 30,
                  fontWeight: 800,
                  color: winner === "you" ? "var(--green)" : winner === "ai" ? "var(--purple)" : "var(--amber)",
                }}
              >
                {winner === "you" ? "You win!" : winner === "ai" ? "AI wins!" : "It's a tie!"}
              </div>
              <div style={{ marginTop: 4, fontSize: 14 }}>
                Real level at {round.end.slice(11, 16)}: <strong>{fmt(round.actual, 1)} cm</strong> · you were{" "}
                <strong>{fmt(youErr, 1)} cm</strong> off · the AI was <strong>{fmt(aiErr, 1)} cm</strong> off
              </div>
            </div>
          )}

          {revealed && (
            <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))", gap: 10, marginTop: 14 }}>
              {[
                ["Your guess", guess, youErr, "var(--amber)"],
                ["AI (k-NN)", round.ai, aiErr, "var(--purple)"],
                ["What really happened", round.actual, null, "var(--green)"],
              ].map(([name, v, err, color]) => (
                <div key={name} className="mini-metric" style={{ borderLeft: `3px solid ${color}`, paddingLeft: 10 }}>
                  <span>{name}</span>
                  <strong>
                    {fmt(v, 1)} cm{err != null ? ` (${fmt(err, 1)} cm off)` : ""}
                  </strong>
                </div>
              ))}
              <div className="mini-metric" style={{ gridColumn: "1 / -1" }}>
                <span>
                  The AI compared these 6 hours with thousands of similar past moments and took the median of what
                  happened next.
                </span>
              </div>
            </div>
          )}

          {history.length > 1 && (
            <p className="footnote" style={{ marginTop: 10 }}>
              Recent rounds:{" "}
              {history
                .map((h) => `${h.from.slice(5, 16)} ${h.winner === "tie" ? "tie" : h.winner === "you" ? "you" : "AI"}`)
                .join(" · ")}
            </p>
          )}
        </>
      )}
    </Panel>
  );
}
