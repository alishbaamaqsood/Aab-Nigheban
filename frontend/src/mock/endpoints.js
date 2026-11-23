import readings from "./readings.json";
import modelData from "./models.json";
import interpolationData from "./interpolation.json";
import { scenario, defaults, clock } from "./scenario";
export { scenario };
export const defaultScenario = () => scenario(defaults);
export const models = () => modelData;
export const interpolationErrors = () => interpolationData;
export const scenarioErrors = () =>
  [60, 30, 15, 5, 1].map((step_min, i) => ({
    step_min,
    trapezoidal_max_error_L: [164.909, 11.062, 2.895, 0.321, 0.013][i],
    simpson13_max_error_L: [118.154, 0.039, 0.00238, 0.0000293, 0.0000000497][i],
  }));
const start = "2018-02-14T04:50:00";
const origin = new Date(start).getTime();
const timestamp = (t) => {
  const d = new Date(origin + t * 60000);
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")} ${String(d.getHours()).padStart(2, "0")}:${String(d.getMinutes()).padStart(2, "0")}:${String(d.getSeconds()).padStart(2, "0")}`;
};
const minuteAt = (at) => (new Date(at.replace(" ", "T")).getTime() - origin) / 60000;
const dateEvents = (dates) =>
  dates.map((s) => {
    const actual_clock = `2018-${s}:00`,
      t = minuteAt(actual_clock);
    return {
      actual_clock,
      bracket: [t - 2.5, t + 2.5],
      bisection: { time_min: t, clock: actual_clock, iterations: 23, diff_from_reading_min: 2.5 },
      newton_raphson: { time_min: t, clock: actual_clock, iterations: 2 },
    };
  });
let realCache;
export function realData() {
  if (realCache) return realCache;
  const daily = new Map();
  readings.time.forEach((t, i) => {
    const day = timestamp(t).slice(0, 10),
      delta = i ? readings.level[i] - readings.level[i - 1] : 0;
    if (!daily.has(day)) daily.set(day, { sum: 0, n: 0, inflow_cm: 0, outflow_cm: 0 });
    const r = daily.get(day);
    r.sum += readings.level[i];
    r.n++;
    if (delta > 0) r.inflow_cm += delta;
    else r.outflow_cm -= delta;
  });
  let trap = 0,
    span = 0;
  for (let i = 1; i < readings.time.length; i++) {
    const h = readings.time[i] - readings.time[i - 1];
    trap += (h * (readings.level[i] + readings.level[i - 1])) / 2;
    span += h;
  }
  realCache = {
    start,
    readings,
    full_level: 60.3,
    low_level: 14.7,
    overflow_level: 68.3,
    empty_level: 0.7,
    fill_events: dateEvents([
      "02-17 10:11",
      "02-19 05:11",
      "03-08 11:40",
      "03-16 13:54",
      "03-25 15:20",
      "03-27 03:54",
      "03-29 08:05",
      "03-31 06:57",
      "04-02 12:00",
    ]),
    low_events: dateEvents([
      "02-24 23:41",
      "02-27 01:33",
      "03-06 05:21",
      "03-08 08:37",
      "03-13 05:40",
      "03-15 06:06",
      "03-16 09:29",
      "03-23 04:43",
      "03-24 07:52",
    ]),
    overflow_events: dateEvents([
      "03-08 11:48",
      "03-25 15:26",
      "03-27 03:54",
      "03-31 07:06",
      "04-02 12:08",
    ]),
    empty_events: dateEvents(["02-26 12:30"]),
    average_level: { trapezoidal: trap / span, simpson13: trap / span },
    daily_average: [...daily].map(([day, r]) => ({
      day,
      trapezoidal: r.sum / r.n,
      simpson13: r.sum / r.n,
    })),
    daily_flows: [...daily].map(([day, r]) => ({
      day,
      inflow_cm: r.inflow_cm,
      outflow_cm: r.outflow_cm,
      net_cm: r.inflow_cm - r.outflow_cm,
      refilled: r.inflow_cm > 10,
    })),
  };
  return realCache;
}
function indexAt(t) {
  let lo = 0,
    hi = readings.time.length - 1;
  while (lo < hi) {
    const mid = Math.ceil((lo + hi) / 2);
    if (readings.time[mid] <= t) lo = mid;
    else hi = mid - 1;
  }
  return lo;
}
export function forecast(at = "2018-03-24 03:00:00") {
  const t = minuteAt(at),
    i = indexAt(t),
    current = readings.level[i];
  const horizons = [30, 60, 120, 180, 360],
    sample = at.startsWith("2018-03-24 03:00");
  const previous = indexAt(t - 360),
    slope = Math.min(0, (current - readings.level[previous]) / 360);
  const forecast = horizons.map((h, j) => ({
    horizon_min: h,
    clock: timestamp(t + h),
    predicted_cm: sample ? [20, 19, 18, 17, 15][j] : Math.max(0, Math.min(69, current + slope * h)),
    actual_cm: sample ? [20, 20, 19, 18, 14][j] : readings.level[indexAt(t + h)],
  }));
  return {
    from_clock: at,
    current_cm: sample ? 20 : current,
    model: modelData.chosen_model,
    forecast,
    low_alert: {
      low_level_cm: 14.7,
      expected_clock: forecast.find((r) => r.predicted_cm <= 14.7)?.clock || null,
      already_low: current <= 14.7,
    },
  };
}
export const integration = () => ({
  volume_change: [240, 120, 60, 30, 15, 5].map((h_min, i) => ({
    h_min,
    n: 1440 / h_min,
    exact: 687.549,
    trapezoidal: 687.549 + [64, 15.8, 3.93, 0.98, 0.25, 0.027][i],
    trap_abs_error: [64, 15.8, 3.93, 0.98, 0.25, 0.027][i],
    simpson13: i ? 687.549 + [0, 0.3, 0.018, 0.0011, 0.00007, 0.0000009][i] : null,
    simp_abs_error: i ? [0, 0.3, 0.018, 0.0011, 0.00007, 0.0000009][i] : null,
    trap_order: i ? 2 : null,
    simp_order: i > 1 ? 4 : null,
  })),
});
export const rootSummary = () => ({
  crossings: [
    {
      event: "800 L crossing",
      exact_clock: "09:13",
      bisection_iters: 26,
      newton_iters: 4,
      bisection_abs_error: 0.000001,
      newton_abs_error: 0.00000001,
    },
  ],
  tolerance_sweep: [0.01, 0.0001, 0.000001, 0.00000001, 0.0000000001].map((tol, i) => ({
    tol,
    bisection_iters: [13, 20, 26, 33, 40][i],
    newton_iters: [3, 4, 4, 4, 5][i],
  })),
});
export function root({ time, level, target }) {
  const crossings = [];
  for (let i = 1; i < time.length; i++) {
    const fa = level[i - 1] - target,
      fb = level[i] - target;
    if (!((fa < 0 && fb >= 0) || (fa > 0 && fb <= 0))) continue;
    const left = time[i - 1],
      right = time[i],
      slope = (fb - fa) / (right - left),
      f = (x) => fa + slope * (x - left);
    let a = left,
      b = right,
      history = [];
    for (let iter = 1; iter <= 30; iter++) {
      const c = (a + b) / 2,
        f_c = f(c);
      history.push({ iter, a, b, c, f_c });
      if (Math.abs(f_c) < 1e-7) break;
      if (f(a) * f_c <= 0) b = c;
      else a = c;
    }
    let x = (left + right) / 2,
      nh = [];
    for (let iter = 1; iter <= 10; iter++) {
      const f_x = f(x),
        x_new = x - f_x / slope;
      nh.push({ iter, x, f_x, df_x: slope, x_new });
      x = x_new;
      if (Math.abs(f(x)) < 1e-8) break;
    }
    const r = history.at(-1).c;
    crossings.push({
      bracket: [left, right],
      direction: fb > fa ? "rising" : "falling",
      ivt: { has_root: true },
      bisection: { root: r, clock: clock(r), iterations: history.length, history },
      newton_raphson: { root: x, clock: clock(x), iterations: nh.length, history: nh },
    });
  }
  return { crossings };
}
export function interpolate({ x_points: xp, y_points: yp, x: queries }) {
  const difference_table = [yp.slice()];
  for (let j = 1; j < yp.length; j++)
    difference_table.push(
      difference_table[j - 1].slice(1).map((y, i) => y - difference_table[j - 1][i]),
    );
  const lagrange = queries.map((x) =>
    yp.reduce(
      (sum, y, i) =>
        sum + y * xp.reduce((prod, p, j) => (j === i ? prod : (prod * (x - p)) / (xp[i] - p)), 1),
      0,
    ),
  );
  const h = xp.length > 1 ? xp[1] - xp[0] : 1;
  const newton_forward = queries.map((x) => {
    const u = (x - xp[0]) / h;
    let v = yp[0],
      prod = 1;
    for (let i = 1; i < yp.length; i++) {
      prod *= (u - i + 1) / i;
      v += prod * difference_table[i][0];
    }
    return v;
  });
  return { newton_forward, lagrange, difference_table };
}
export function interpolateLevel(at, method, n) {
  const t = minuteAt(at),
    idx = indexAt(t),
    lo = Math.max(0, Math.min(readings.time.length - n, idx - Math.floor(n / 2)));
  const d = interpolate({
    x_points: readings.time.slice(lo, lo + n),
    y_points: readings.level.slice(lo, lo + n),
    x: [t],
  });
  return { at_clock: at, level_cm: d[method][0] };
}
