import { useEffect, useState, useId } from "react";
import { motion, animate } from "motion/react";
import {
  Area,
  ComposedChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
  ReferenceDot,
} from "recharts";
import {
  Droplets,
  ArrowUpRight,
  RefreshCw,
  AlertTriangle,
  Waves,
  ArrowDown,
  ArrowUp,
} from "lucide-react";

export const fmt = (n, digits = 0) =>
  Number(n || 0).toLocaleString("en-US", { maximumFractionDigits: digits });
export const clock = (t) =>
  `${String(Math.floor(Math.round(t) / 60)).padStart(2, "0")}:${String(Math.round(t) % 60).padStart(2, "0")}`;
export const Panel = ({ children, className = "", ...props }) => (
  <motion.section
    initial={{ opacity: 0, y: 12 }}
    whileInView={{ opacity: 1, y: 0 }}
    viewport={{ once: true }}
    transition={{ duration: 0.45 }}
    className={`panel ${className}`}
    {...props}
  >
    {children}
  </motion.section>
);
export const Chip = ({ children, tone = "blue", className = "" }) => (
  <span className={`chip ${tone} ${className}`}>{children}</span>
);
export function Count({ value, decimals = 0 }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    const c = animate(0, Number(value) || 0, { duration: 1.4, onUpdate: setN });
    return () => c.stop();
  }, [value]);
  return <>{fmt(n, decimals)}</>;
}
export function Loading() {
  return (
    <div className="loading-grid" aria-label="Loading data">
      {[1, 2, 3, 4].map((n) => (
        <div className="skeleton" key={n} />
      ))}
    </div>
  );
}
export function ErrorCard({ retry }) {
  return (
    <div className="error-card">
      <AlertTriangle />
      <div>
        <h3>Couldn’t connect to the data source</h3>
        <p>Check your backend connection, then try again.</p>
      </div>
      <button className="btn secondary" onClick={retry}>
        <RefreshCw size={15} />
        Retry
      </button>
    </div>
  );
}
export function SectionTitle({ eyebrow, title, description, children }) {
  return (
    <div className="page-heading">
      <div>
        <div className="eyebrow">
          <span />
          {eyebrow || "Aab Nigheban · WORKSPACE"}
        </div>
        <h1>{title}</h1>
        <p>{description}</p>
      </div>
      <div className="heading-actions">{children}</div>
    </div>
  );
}
export function PanelTitle({ icon: Icon = Waves, title, sub, children }) {
  return (
    <div className="panel-heading">
      <div className="panel-label">
        <span className="icon-box">
          <Icon size={17} />
        </span>
        <div>
          <h3>{title}</h3>
          {sub && <p>{sub}</p>}
        </div>
      </div>
      {children}
    </div>
  );
}
export function Tank({
  percent = 62,
  level = 620,
  capacity = 1000,
  inflow = 25,
  outflow = 1.1,
  unit = "L",
  hero = false,
  status,
}) {
  const uid = useId().replace(/:/g, ""),
    p = Math.max(0, Math.min(100, percent)),
    y = 303 - p * 2.22;
  const danger = status === "overflow" || status === "empty";
  return (
    <div className={`tank-visual ${hero ? "hero-tank" : ""} ${danger ? "tank-danger" : ""}`}>
      <div className="tank-halo" />
      <svg
        viewBox="0 0 500 380"
        className="tank-svg"
        role="img"
        aria-label={`Tank ${fmt(p)} percent full, ${fmt(level)} ${unit}`}
      >
        <defs>
          <linearGradient id={`water${uid}`} x1="0" y1="0" x2="1" y2="1">
            <stop
              offset="0"
              stopColor="var(--tank-water-top)"
              stopOpacity="var(--tank-water-opacity)"
            />
            <stop
              offset=".5"
              stopColor="var(--tank-water-mid)"
              stopOpacity="var(--tank-water-opacity)"
            />
            <stop
              offset="1"
              stopColor="var(--tank-water-bottom)"
              stopOpacity="var(--tank-water-opacity)"
            />
          </linearGradient>
          <linearGradient id={`glass${uid}`}>
            <stop stopColor="#abcbd8" stopOpacity=".09" />
            <stop offset=".45" stopColor="#b8eeff" stopOpacity=".015" />
            <stop offset="1" stopColor="#a9e7ff" stopOpacity=".09" />
          </linearGradient>
          <clipPath id={`clip${uid}`}>
            <path d="M145 83 Q250 99 355 83 L355 297 Q250 327 145 297Z" />
          </clipPath>
          <pattern id={`grid${uid}`} width="20" height="20" patternUnits="userSpaceOnUse">
            <path d="M20 0H0V20" fill="none" stroke="#66d6ff" strokeOpacity=".06" />
          </pattern>
        </defs>
        <ellipse cx="252" cy="342" rx="160" ry="18" fill="var(--tank-shadow)" opacity=".4" />
        <path
          d="M89 57H206V77"
          fill="none"
          stroke="var(--tank-pipe)"
          strokeWidth="14"
          strokeLinejoin="round"
        />
        <path d="M89 53H206V77" fill="none" stroke="#6d9bad" strokeOpacity=".45" strokeWidth="3" />
        {inflow > 0 && (
          <g
            className="inlet-drops"
            stroke="var(--tank-stream)"
            strokeWidth="2"
            strokeDasharray="4 9"
          >
            <path d={`M202 80V${Math.max(87, y + 6)}`} />
            <path d={`M210 80V${Math.max(87, y + 8)}`} opacity=".5" />
          </g>
        )}
        <path
          d="M145 83V297Q250 330 355 297V83"
          fill={`url(#glass${uid})`}
          stroke="var(--tank-outline)"
          strokeOpacity="var(--tank-outline-opacity)"
          strokeWidth="1.7"
        />
        <g clipPath={`url(#clip${uid})`}>
          <motion.rect
            x="143"
            width="215"
            height="250"
            animate={{ y }}
            transition={{ duration: 0.8 }}
            fill={`url(#water${uid})`}
          />
          <motion.g animate={{ y }} transition={{ duration: 0.8 }}>
            <path
              className="wave wave-back"
              d="M40 3Q70 -8 100 3T160 3T220 3T280 3T340 3T400 3T460 3T520 3V24H40Z"
              fill="#49ccf7"
              opacity=".24"
            />
            <path
              className="wave wave-front"
              d="M40 0Q70 -9 100 0T160 0T220 0T280 0T340 0T400 0T460 0T520 0"
              fill="none"
              stroke="#7ee9ff"
              strokeWidth="2"
            />
          </motion.g>
          <rect x="145" y="81" width="210" height="250" fill={`url(#grid${uid})`} />
          <path d="M155 90V294" stroke="white" strokeOpacity=".07" strokeWidth="9" />
          {[0, 1, 2, 3, 4].map((i) => (
            <circle
              key={i}
              className="bubble"
              cx={177 + i * 34}
              cy={290 - i * 19}
              r={1.5 + (i % 3)}
              fill="#a1efff"
              style={{ animationDelay: `${i * 0.8}s` }}
            />
          ))}
        </g>
        <ellipse
          cx="250"
          cy="83"
          rx="105"
          ry="16"
          fill="var(--tank-rim)"
          stroke="var(--tank-outline)"
          strokeOpacity="var(--tank-outline-opacity)"
          strokeWidth="1.7"
        />
        <ellipse
          cx="250"
          cy="81"
          rx="93"
          ry="10"
          fill="var(--tank-inner)"
          stroke="var(--tank-outline)"
          strokeWidth="1"
        />
        <path
          d="M145 297Q250 329 355 297"
          fill="none"
          stroke="var(--tank-outline)"
          strokeOpacity="var(--tank-outline-opacity)"
          strokeWidth="2"
        />
        <path d="M175 309V326M325 309V326" stroke="var(--tank-pipe)" strokeWidth="9" />
        {[100, 75, 50, 25, 0].map((n, i) => (
          <g key={n}>
            <path d={`M365 ${85 + i * 55}h10`} stroke="var(--chart-axis)" />
            <text
              x="386"
              y={89 + i * 55}
              fill="var(--chart-text)"
              fontSize="10"
              fontFamily="Inter,sans-serif"
            >
              {n}%
            </text>
          </g>
        ))}
        <path
          d="M356 280H393V296H416"
          stroke="var(--tank-pipe)"
          strokeWidth="12"
          fill="none"
          strokeLinejoin="round"
        />
        <path
          d="M356 277H393V293H416"
          stroke="#88bbcd"
          strokeOpacity=".35"
          strokeWidth="2"
          fill="none"
        />
        <path
          d="M385 269V259M375 258H396"
          stroke="var(--tank-stream)"
          strokeWidth="3"
          strokeLinecap="round"
        />
        {outflow > 0 && (
          <path
            d="M417 299V329"
            stroke="var(--blue)"
            strokeWidth="3"
            strokeDasharray="4 5"
            className="inlet-drops"
          />
        )}
        {p > 15 && (
          <>
            <text
              x="250"
              y={Math.max(y + 50, 187)}
              fill="#effbff"
              fontSize="39"
              fontWeight="650"
              textAnchor="middle"
              letterSpacing="-2"
            >
              {fmt(p)}
              <tspan fontSize="23" letterSpacing="0">
                %
              </tspan>
            </text>
            <text
              x="250"
              y={Math.max(y + 71, 210)}
              fill="#a3daef"
              fontSize="11"
              textAnchor="middle"
              letterSpacing="1.8"
            >
              CURRENT LEVEL
            </text>
          </>
        )}
        {danger && p >= 99 && (
          <path
            d="M143 91Q128 115 134 155M356 92Q374 119 367 167"
            fill="none"
            stroke="var(--red)"
            strokeWidth="3"
            className="inlet-drops"
          />
        )}
      </svg>
      <div className="flow-pill flow-in">
        <span className="mini-icon green">
          <ArrowDown size={13} />
        </span>
        <div>
          <small>INFLOW</small>
          <strong>
            {fmt(inflow, 1)} <em>{unit}/min</em>
          </strong>
        </div>
        <span className="status-dot green-dot" />
      </div>
      <div className="flow-pill flow-out">
        <span className="mini-icon amber">
          <ArrowUp size={13} />
        </span>
        <div>
          <small>OUTFLOW</small>
          <strong>
            {fmt(outflow, 1)} <em>{unit}/min</em>
          </strong>
        </div>
      </div>
      {hero && (
        <div className="tank-caption">
          <span className="status-dot" />
          <span>SIMULATED TANK</span>
          <b>
            {fmt(level)} / {fmt(capacity)} {unit}
          </b>
        </div>
      )}
    </div>
  );
}
const tipStyle = {
  background: "var(--tooltip-bg)",
  border: "1px solid var(--line)",
  borderRadius: 10,
  color: "var(--text)",
  fontSize: 12,
};
export function FlowChart({
  data,
  capacity = 1000,
  events = [],
  height = 240,
  showFlows = true,
  cursor,
}) {
  const rows =
    data?.time.map((t, i) => ({
      time: t,
      level: data.level_exact[i],
      inflow: data.inflow[i],
      outflow: data.outflow[i],
    })) || [];
  return (
    <div style={{ height, width: "100%" }}>
      <ResponsiveContainer width="100%" height="100%">
        <ComposedChart data={rows} margin={{ top: 15, right: 8, left: -20, bottom: 0 }}>
          <defs>
            <linearGradient id="chartWater" x1="0" y1="0" x2="0" y2="1">
              <stop stopColor="var(--blue)" stopOpacity=".27" />
              <stop offset="1" stopColor="var(--blue)" stopOpacity=".01" />
            </linearGradient>
          </defs>
          <CartesianGrid vertical={false} stroke="var(--chart-grid)" strokeDasharray="3 5" />
          <XAxis
            dataKey="time"
            type="number"
            domain={[0, 1440]}
            ticks={[0, 240, 480, 720, 960, 1200, 1440]}
            tickFormatter={clock}
            stroke="transparent"
            tick={{ fill: "var(--chart-text)", fontSize: 10 }}
            tickMargin={12}
          />
          <YAxis
            yAxisId="level"
            domain={[0, capacity * 1.13]}
            ticks={[0, capacity * 0.25, capacity * 0.5, capacity * 0.75, capacity]}
            stroke="transparent"
            tick={{ fill: "var(--chart-text)", fontSize: 10 }}
          />
          <YAxis yAxisId="flow" orientation="right" hide domain={[0, 60]} />
          <Tooltip
            contentStyle={tipStyle}
            labelFormatter={(v) => clock(Number(v))}
            formatter={(v, name) => [
              `${fmt(v, 2)} ${name === "Water level" ? "L" : "L/min"}`,
              name,
            ]}
          />
          <ReferenceLine
            yAxisId="level"
            y={capacity}
            stroke="var(--chart-axis)"
            strokeDasharray="4 5"
            label={{
              value: `CAPACITY · ${capacity} L`,
              fill: "var(--chart-text)",
              position: "insideTopRight",
              fontSize: 9,
            }}
          />
          <Area
            yAxisId="level"
            dataKey="level"
            name="Water level"
            type="monotone"
            stroke="var(--blue)"
            strokeWidth={2.5}
            fill="url(#chartWater)"
            animationDuration={1200}
          />
          {showFlows && (
            <>
              <Line
                yAxisId="flow"
                type="stepAfter"
                dataKey="inflow"
                name="Inflow"
                stroke="var(--green)"
                strokeWidth={1.5}
                dot={false}
              />
              <Line
                yAxisId="flow"
                type="monotone"
                dataKey="outflow"
                name="Outflow"
                stroke="var(--amber)"
                strokeWidth={1.5}
                dot={false}
              />
            </>
          )}
          {events.map((e, i) => (
            <ReferenceDot
              key={i}
              yAxisId="level"
              x={e.time_min}
              y={e.type === "overflow" ? capacity : 0}
              r={4}
              fill="var(--red)"
              stroke="var(--panel)"
              strokeWidth={2}
              label={{
                value: `${e.type.toUpperCase()} ${e.clock}`,
                position: e.type === "overflow" ? "top" : "insideBottomRight",
                fontSize: 8,
                fill: "var(--red)",
              }}
            />
          ))}
          {cursor != null && (
            <ReferenceLine
              yAxisId="level"
              x={cursor}
              stroke="var(--chart-cursor)"
              strokeDasharray="3 4"
            />
          )}
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
export function Legend() {
  return (
    <div className="chart-legend">
      <span>
        <i style={{ background: "var(--blue)" }} />
        Water level
      </span>
      <span>
        <i style={{ background: "var(--green)" }} />
        Inflow
      </span>
      <span>
        <i style={{ background: "var(--amber)" }} />
        Outflow
      </span>
    </div>
  );
}
export function StatCard({
  icon: Icon = Droplets,
  label,
  value,
  suffix = "",
  note,
  tone = "blue",
  decimals = 0,
}) {
  return (
    <Panel className="stat-card">
      <div className="stat-top">
        <span>{label}</span>
        <Icon size={17} className={`text-${tone}`} />
      </div>
      <div className="stat-number">
        {typeof value === "number" ? <Count value={value} decimals={decimals} /> : value}
        <span>{suffix}</span>
      </div>
      <p>{note}</p>
    </Panel>
  );
}
export function EventCard({ event, compact = false }) {
  const overflow = event.type === "overflow";
  const [hours, minutes] = event.clock.split(":").map(Number),
    displayClock = `${String(hours % 12 || 12).padStart(2, "0")}:${String(minutes).padStart(2, "0")}`;
  return (
    <div
      className={`event-card ${overflow ? "red-event" : "amber-event"} ${compact ? "compact" : ""}`}
    >
      <div className="event-card-top">
        <span className="event-symbol">
          <AlertTriangle size={16} />
        </span>
        <span>{overflow ? "OVERFLOW PREDICTED" : "EMPTY TANK PREDICTED"}</span>
        <span className="pulse-dot" />
      </div>
      <strong>
        {displayClock}
        <small>{hours >= 12 ? "PM" : "AM"}</small>
      </strong>
      <p>
        {overflow
          ? `${fmt(event.spilled_L)} L wasted · until ${event.ends_clock}`
          : `${fmt(event.unmet_demand_L)} L demand not supplied`}
      </p>
      {!compact && (
        <div className="event-detail">
          IVT verified <span>·</span> Newton-Raphson: {event.newton_raphson.iterations} iterations
        </div>
      )}
    </div>
  );
}
export function LinkButton({ children, onClick, primary = false }) {
  return (
    <button className={`btn ${primary ? "primary" : "secondary"}`} onClick={onClick}>
      {children}
      <ArrowUpRight size={16} />
    </button>
  );
}
export { tipStyle };
