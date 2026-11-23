// Port of the supplied backend/scenario.py: Gaussian use peaks and split pump windows.
export const defaults = {
  capacity: 1000,
  initial: 400,
  pumps: [
    { start: 330, end: 390, rate: 25 },
    { start: 1080, end: 1110, rate: 12 },
  ],
  base_use: 0.3,
  peaks: [
    { center: 450, height: 6, width: 45 },
    { center: 1230, height: 4, width: 60 },
  ],
};
export function clock(t) {
  const m = Math.round(t);
  return `${String(Math.floor(m / 60)).padStart(2, "0")}:${String(m % 60).padStart(2, "0")}`;
}
export function scenario(body = defaults) {
  const { capacity, initial, pumps, base_use, peaks } = body;
  const duration = body.duration || 1440,
    step = body.step || 5;
  const clamp = (v) => Math.max(0, Math.min(capacity, v));
  const input = (t) => pumps.reduce((v, p) => v + (t >= p.start && t < p.end ? p.rate : 0), 0);
  const output = (t) =>
    peaks.reduce(
      (v, p) => v + p.height * Math.exp(-0.5 * ((t - p.center) / p.width) ** 2),
      base_use,
    );
  const net = (t) => input(t) - output(t);
  const integrate = (a, b, rule = "simpson") => {
    const points = [
      a,
      ...pumps.flatMap((p) => [p.start, p.end]).filter((t) => t > a && t < b),
      b,
    ].sort((x, y) => x - y);
    return points.slice(1).reduce((sum, y, i) => {
      const x = points[i],
        h = y - x,
        fa = net(x + 1e-8),
        fb = net(y - 1e-8);
      return (
        sum + (rule === "trap" ? (h * (fa + fb)) / 2 : (h * (fa + 4 * net((x + y) / 2) + fb)) / 6)
      );
    }, 0);
  };
  const time = [],
    inflow = [],
    outflow = [],
    level_exact = [],
    level_trapezoidal = [],
    level_simpson13 = [],
    percent = [],
    events = [];
  let v = initial,
    trap = initial,
    simp = initial,
    totalIn = 0,
    totalOut = 0,
    active = null;
  let errorT = 0,
    errorS = 0;
  // A fine Simpson reference provides stable event times independently of the display step.
  const dt = 0.25;
  for (let t = 0; t <= duration + 1e-8; t += dt) {
    if (Math.abs(t / step - Math.round(t / step)) < 1e-8) {
      if (t > 0) {
        trap = clamp(trap + integrate(t - step, t, "trap"));
        simp = clamp(simp + integrate(t - step, t));
      }
      time.push(t);
      inflow.push(input(t));
      outflow.push(output(t));
      level_exact.push(v);
      level_trapezoidal.push(trap);
      level_simpson13.push(simp);
      percent.push((v / capacity) * 100);
      errorT = Math.max(errorT, Math.abs(trap - v));
      errorS = Math.max(errorS, Math.abs(simp - v));
    }
    if (t >= duration) break;
    const next = v + integrate(t, t + dt);
    const type =
      next >= capacity && net(t + dt / 2) > 0
        ? "overflow"
        : next <= 0 && net(t + dt / 2) < 0
          ? "empty"
          : null;
    if (active && active.type !== type) {
      active.ends_clock = clock(t);
      active.duration_min = t - active.time_min;
      active = null;
    }
    if (type && !active) {
      const target = type === "overflow" ? capacity : 0;
      let a = t,
        b = t + dt;
      for (let i = 0; i < 30; i++) {
        const c = (a + b) / 2;
        if ((v + integrate(t, c) - target) * (type === "overflow" ? 1 : -1) >= 0) b = c;
        else a = c;
      }
      const root = v === target ? t : (a + b) / 2;
      const bracket = [Math.floor(root / step) * step, Math.ceil(root / step) * step];
      let x = (t + t + dt) / 2,
        iterations = 0,
        converged = false;
      for (; iterations < 20; iterations++) {
        const f = v + integrate(t, x) - target,
          d = net(x);
        if (Math.abs(f) < 1e-8) {
          converged = true;
          break;
        }
        if (Math.abs(d) < 1e-10) break;
        x = Math.max(t, Math.min(t + dt, x - f / d));
      }
      active = {
        type,
        time_min: root,
        clock: clock(root),
        ends_clock: clock(duration),
        duration_min: duration - root,
        ...(type === "overflow" ? { spilled_L: 0 } : { unmet_demand_L: 0 }),
        bracket,
        ivt: { has_root: true, reason: "Continuous level crosses the target inside this bracket." },
        bisection: { time_min: root, iterations: 30 },
        newton_raphson: { time_min: x, iterations: iterations + 1, converged },
      };
      events.push(active);
    }
    if (active) {
      if (type === "overflow") active.spilled_L += Math.max(0, next - capacity);
      else active.unmet_demand_L += Math.max(0, -next);
    }
    const ins = pumps.reduce(
      (sum, p) => sum + p.rate * Math.max(0, Math.min(t + dt, p.end) - Math.max(t, p.start)),
      0,
    );
    totalIn += ins;
    totalOut += ins - integrate(t, t + dt);
    v = clamp(next);
  }
  return {
    time,
    inflow,
    outflow,
    level_exact,
    level_trapezoidal,
    level_simpson13,
    percent,
    events,
    summary: {
      first_overflow: events.find((e) => e.type === "overflow")
        ? {
            time_min: events.find((e) => e.type === "overflow").time_min,
            clock: events.find((e) => e.type === "overflow").clock,
          }
        : null,
      first_empty: events.find((e) => e.type === "empty")
        ? {
            time_min: events.find((e) => e.type === "empty").time_min,
            clock: events.find((e) => e.type === "empty").clock,
          }
        : null,
      total_in_L: totalIn,
      total_out_L: totalOut,
      max_error_trapezoidal_L: errorT,
      max_error_simpson13_L: errorS,
    },
    scenario: { capacity, initial, pumps, base_use, peaks },
  };
}
