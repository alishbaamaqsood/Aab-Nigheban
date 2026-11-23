"""
Inflow / outflow tank model  (Back End II - Alishba)

The project problem, in one line:
    "Estimate the changing water level from inflow and outflow rates, then
     identify when a tank may overflow or become empty."

1. ESTIMATE THE LEVEL (Integration)
       V(t) = V0 + integral of [inflow(t) - outflow(t)] dt
   computed step by step with the Trapezoidal rule or Simpson's 1/3 rule,
   and compared with the exact answer (both flows have exact integrals here).

2. WHEN WILL IT OVERFLOW / BECOME EMPTY? (IVT + Root Finding)
       overflow:  V(t) - capacity = 0        empty:  V(t) = 0
   A scan finds a step where the sign changes (IVT: a root must be inside),
   then Bisection and Newton-Raphson (derivative = inflow - outflow) find the
   exact time.

A real tank cannot go above its capacity (extra water spills out) or below 0
(taps run dry). So after an overflow the level stays at capacity until the
outflow is larger than the inflow again; after running empty it stays at 0
until the inflow is larger again. Those end times are found with Bisection too.

Rates are in litres/minute, time in minutes from midnight.
  inflow  = pump: on during set time windows, constant rate (every day)
  outflow = household use: small base use + smooth peaks (morning, evening)
"""

import math
from dataclasses import dataclass, field, asdict

import numpy as np

from .root_finding import ivt_check, bisection, newton_raphson, format_time

DAY = 1440.0


# ---------------------------------------------------------------- flows
@dataclass
class PumpWindow:
    start: float            # minutes from midnight
    end: float
    rate: float             # L/min while the pump is on


@dataclass
class UsagePeak:
    center: float           # minutes from midnight (e.g. 450 = 07:30)
    height: float           # extra L/min at the peak
    width: float            # spread (standard deviation, minutes)


@dataclass
class Scenario:
    capacity: float = 1000.0
    initial: float = 400.0
    pumps: list = field(default_factory=lambda: [PumpWindow(330, 390, 25.0), PumpWindow(1080, 1110, 12.0)])
    base_use: float = 0.3
    peaks: list = field(default_factory=lambda: [UsagePeak(450, 6.0, 45), UsagePeak(1230, 4.0, 60)])

    def __post_init__(self):
        self.pumps = [p if isinstance(p, PumpWindow) else PumpWindow(**p) for p in self.pumps]
        self.peaks = [p if isinstance(p, UsagePeak) else UsagePeak(**p) for p in self.peaks]
        if self.capacity <= 0:
            raise ValueError("capacity must be positive")
        if not 0 <= self.initial <= self.capacity:
            raise ValueError("initial volume must be between 0 and the capacity")
        for p in self.pumps:
            if not 0 <= p.start < p.end <= DAY or p.rate < 0:
                raise ValueError("pump window must have 0 <= start < end <= 1440 and rate >= 0")
        for k in self.peaks:
            if k.width <= 0 or k.height < 0:
                raise ValueError("usage peak needs width > 0 and height >= 0")
        if self.base_use < 0:
            raise ValueError("base use must be >= 0")

    # ---- rates (L/min)
    def inflow(self, t):
        tau = np.mod(np.asarray(t, dtype=float), DAY)
        out = np.zeros_like(tau)
        for p in self.pumps:
            out = out + np.where((tau >= p.start) & (tau < p.end), p.rate, 0.0)
        return out if out.ndim else float(out)

    def outflow(self, t):
        tau = np.mod(np.asarray(t, dtype=float), DAY)
        out = np.full_like(tau, self.base_use)
        for k in self.peaks:
            out = out + k.height * np.exp(-0.5 * ((tau - k.center) / k.width) ** 2)
        return out if out.ndim else float(out)

    def net(self, t):
        return self.inflow(t) - self.outflow(t)

    # ---- exact integrals from 0 to t (litres)
    def total_in(self, t: float) -> float:
        days, tau = divmod(float(t), DAY)
        per_day = sum(p.rate * (p.end - p.start) for p in self.pumps)
        part = sum(p.rate * min(max(tau - p.start, 0.0), p.end - p.start) for p in self.pumps)
        return days * per_day + part

    def total_out(self, t: float) -> float:
        days, tau = divmod(float(t), DAY)
        s2 = math.sqrt(2.0)

        def one_day(x):            # integral of the usage over [0, x] within one day
            v = self.base_use * x
            for k in self.peaks:
                c = k.height * k.width * math.sqrt(math.pi / 2)
                v += c * (math.erf((x - k.center) / (k.width * s2)) - math.erf(-k.center / (k.width * s2)))
            return v

        return days * one_day(DAY) + one_day(tau)

    def total_net(self, t: float) -> float:
        return self.total_in(t) - self.total_out(t)


# ---------------------------------------------------------------- 1. level by integration
def pump_switch_times(sc: Scenario, a: float, b: float) -> list[float]:
    """Times strictly inside (a, b) where a pump switches on or off."""
    out = []
    for day in range(int(a // DAY), int(b // DAY) + 1):
        for p in sc.pumps:
            for x in (day * DAY + p.start, day * DAY + p.end):
                if a < x < b:
                    out.append(x)
    return sorted(set(out))


def _rule(sc: Scenario, a: float, b: float, method: str) -> float:
    eps = 1e-9           # values just inside [a, b], so a pump switching exactly at a or b is handled
    fa, fb, h = sc.net(a + eps), sc.net(b - eps), b - a
    if method == "trapezoidal":
        return h / 2 * (fa + fb)
    if method == "simpson13":          # Simpson's 1/3 on the piece, using its midpoint
        return h / 6 * (fa + 4 * sc.net((a + b) / 2) + fb)
    raise ValueError("method must be 'trapezoidal' or 'simpson13'")


def step_integral(sc: Scenario, a: float, b: float, method: str) -> float:
    """
    Water added over one step [a, b] from the rates. The pump flow jumps when it
    switches on/off, so the step is split at those times: both rules assume a
    smooth rate and give a large error across a jump.
    """
    pts = [a] + pump_switch_times(sc, a, b) + [b]
    return sum(_rule(sc, x, y, method) for x, y in zip(pts[:-1], pts[1:]))


def estimate_level(sc: Scenario, duration: float = DAY, step: float = 5.0, method: str = "simpson13") -> np.ndarray:
    """Level at every step: V(t+h) = V(t) + water added in the step, kept between 0 and capacity."""
    n = int(round(duration / step))
    t = np.linspace(0.0, n * step, n + 1)
    v = np.empty(n + 1)
    v[0] = sc.initial
    for i in range(n):
        v[i + 1] = min(max(v[i] + step_integral(sc, t[i], t[i + 1], method), 0.0), sc.capacity)
    return v


# ---------------------------------------------------------------- 2. overflow / empty times
def _first_root_time(g, t_from: float, t_to: float, scan: float, tol: float, dg=None, newton: bool = True,
                     direction: str = "rising"):
    """
    Scan [t_from, t_to] for the first time g crosses 0 in the given direction
    (rising: - to +, falling: + to -), then IVT + Bisection (+ Newton-Raphson).
    """
    a, ga = t_from, g(t_from)
    while a < t_to - 1e-12:
        b = min(a + scan, t_to)
        gb = g(b)
        if (direction == "rising" and ga < 0 <= gb) or (direction == "falling" and ga > 0 >= gb):
            ivt = ivt_check(g, a, b)
            bis = bisection(g, a, b, tol=tol)
            nr = newton_raphson(g, (a + b) / 2, df=dg, tol=tol, bounds=(a, b)) if newton else None
            return bis.root, {"bracket": [a, b], "ivt": ivt,
                              "bisection": {"time_min": bis.root, "iterations": bis.iterations},
                              "newton_raphson": None if nr is None else
                              {"time_min": nr.root, "iterations": nr.iterations, "converged": nr.converged}}
        a, ga = b, gb
    return None, None


def find_events(sc: Scenario, duration: float = DAY, scan: float = 5.0, tol: float = 1e-6) -> dict:
    """
    Exact level history: when the tank overflows, how long it spills, when it runs empty,
    how long it stays dry. Returns events and the pieces of the exact level curve.
    """
    events, pieces = [], []
    t_s, v_s, mode = 0.0, float(sc.initial), "normal"
    if v_s >= sc.capacity and sc.net(0.0) > 0:
        mode = "overflowing"
    elif v_s <= 0 and sc.net(0.0) < 0:
        mode = "empty"

    while t_s < duration - 1e-9:
        if mode == "normal":
            n_s = sc.total_net(t_s)
            free = lambda t, v=v_s, n=n_s: v + sc.total_net(t) - n
            t_over, info_over = _first_root_time(lambda t: free(t) - sc.capacity, t_s, duration, scan, tol,
                                                 sc.net, direction="rising")
            t_empty, info_empty = _first_root_time(lambda t: free(t), t_s, duration, scan, tol,
                                                   sc.net, direction="falling")
            nxt = min([x for x in (t_over, t_empty) if x is not None], default=None)
            end = duration if nxt is None else nxt
            pieces.append({"from": t_s, "to": end, "kind": "free", "v_start": v_s, "n_start": n_s})
            if nxt is None:
                break
            if nxt == t_over:
                events.append({"type": "overflow", "time_min": t_over, "clock": format_time(t_over), **info_over})
                t_s, v_s, mode = t_over, sc.capacity, "overflowing"
            else:
                events.append({"type": "empty", "time_min": t_empty, "clock": format_time(t_empty), **info_empty})
                t_s, v_s, mode = t_empty, 0.0, "empty"
        else:
            # stays full while inflow > outflow / stays empty while outflow > inflow;
            # it ends when that difference falls to 0 (Bisection only: the pump switching off is a jump,
            # where Newton-Raphson's derivative does not exist)
            g = (lambda t: sc.net(t)) if mode == "overflowing" else (lambda t: -sc.net(t))
            t_end, _ = _first_root_time(g, t_s + 1e-9, duration, scan, tol, newton=False, direction="falling")
            end = duration if t_end is None else t_end
            amount = abs(sc.total_net(end) - sc.total_net(t_s))
            pieces.append({"from": t_s, "to": end, "kind": "full" if mode == "overflowing" else "dry",
                           "v_start": v_s})
            ev = events[-1] if events else None
            if ev is not None and ev["type"] in ("overflow", "empty") and abs(ev["time_min"] - t_s) < 1e-9:
                ev["ends_min"] = None if t_end is None else end
                ev["ends_clock"] = None if t_end is None else format_time(end)
                ev["duration_min"] = end - t_s
                ev["spilled_L" if mode == "overflowing" else "unmet_demand_L"] = amount
            if t_end is None:
                break
            t_s, mode = end, "normal"
    return {"events": events, "pieces": pieces}


def exact_level(sc: Scenario, pieces: list, t) -> np.ndarray:
    """Exact (physically limited) level at times t, from the pieces returned by find_events."""
    t = np.atleast_1d(np.asarray(t, dtype=float))
    out = np.empty_like(t)
    for i, x in enumerate(t):
        p = next((p for p in pieces if p["from"] - 1e-9 <= x <= p["to"] + 1e-9), pieces[-1])
        if p["kind"] == "free":
            out[i] = p["v_start"] + sc.total_net(x) - p["n_start"]
        else:
            out[i] = p["v_start"]
    return np.clip(out, 0.0, sc.capacity)


# ---------------------------------------------------------------- everything for the API
def run(sc: Scenario, duration: float = DAY, step: float = 5.0, tol: float = 1e-6) -> dict:
    if not 0 < duration <= 7 * DAY:
        raise ValueError("duration must be between 0 and 7 days (10080 min)")
    if not 0 < step <= 60:
        raise ValueError("step must be between 0 and 60 minutes")
    ev = find_events(sc, duration, scan=min(step, 5.0), tol=tol)
    n = int(round(duration / step))
    t = np.linspace(0.0, n * step, n + 1)
    exact = exact_level(sc, ev["pieces"], t)
    trap = estimate_level(sc, duration, step, "trapezoidal")
    simp = estimate_level(sc, duration, step, "simpson13")
    first = lambda kind: next((e for e in ev["events"] if e["type"] == kind), None)
    fo, fe = first("overflow"), first("empty")
    return {
        "scenario": asdict(sc),
        "time": t.tolist(),
        "inflow": np.asarray(sc.inflow(t)).tolist(),
        "outflow": np.asarray(sc.outflow(t)).tolist(),
        "level_exact": exact.tolist(),
        "level_trapezoidal": trap.tolist(),
        "level_simpson13": simp.tolist(),
        "percent": (100 * exact / sc.capacity).tolist(),
        "events": ev["events"],
        "summary": {
            "first_overflow": None if fo is None else {"time_min": fo["time_min"], "clock": fo["clock"]},
            "first_empty": None if fe is None else {"time_min": fe["time_min"], "clock": fe["clock"]},
            "total_in_L": sc.total_in(duration),
            "total_out_L": sc.total_out(duration),
            "max_error_trapezoidal_L": float(np.max(np.abs(trap - exact))),
            "max_error_simpson13_L": float(np.max(np.abs(simp - exact))),
        },
    }


# ---------------------------------------------------------------- report
STEPS = (60, 30, 15, 5, 1)


def error_table(sc: Scenario | None = None, steps=STEPS, duration: float = DAY) -> list[dict]:
    """Largest level error over the day for each step size (exact answer known)."""
    sc = sc or Scenario()
    rows = []
    for st in steps:
        s = run(sc, duration, st)["summary"]
        rows.append({"step_min": st, "trapezoidal_max_error_L": s["max_error_trapezoidal_L"],
                     "simpson13_max_error_L": s["max_error_simpson13_L"]})
    return rows


def markdown_report(sc: Scenario | None = None) -> str:
    from .report_format import Report, table, num
    sc = sc or Scenario()
    r5 = run(sc, step=5.0)
    errs = error_table(sc)
    s = r5["summary"]
    pumps = ", ".join(f"{format_time(p.start)}-{format_time(p.end)} at {p.rate:g} L/min" for p in sc.pumps)
    peaks = ", ".join(f"{format_time(k.center)} (+{k.height:g} L/min)" for k in sc.peaks)
    ov = [e for e in r5["events"] if e["type"] == "overflow"]
    em = [e for e in r5["events"] if e["type"] == "empty"]
    e5 = next(e for e in errs if e["step_min"] == 5)

    rep = Report("Inflow & Outflow - When Will the Tank Overflow or Run Empty?", f"""
This answers the project problem directly: **"Estimate the changing water level from inflow and outflow rates,
then identify when a tank may overflow or become empty."**

- **Tank:** capacity {sc.capacity:g} L, starts with {sc.initial:g} L at 00:00.
- **Inflow (pump):** {pumps}.
- **Outflow (household use):** {sc.base_use:g} L/min all day plus peaks at {peaks}.
- **Level:** V(t) = V0 + ∫(inflow − outflow) dt, by **Trapezoidal** and **Simpson's 1/3**, step by step.
  The pump switches on/off suddenly, so each step is split at those moments.
- **Overflow / empty time:** V(t) − capacity = 0 and V(t) = 0. A 5-min scan finds the sign change
  (**IVT**: a root must be inside), then **Bisection** and **Newton-Raphson** (derivative = inflow − outflow)
  find the exact time. A real tank cannot go above capacity (water spills) or below 0 (taps run dry).
""")
    bullets = []
    for e in ov:
        bullets.append(f"**Overflow at {e['clock']}**, spilling until {e.get('ends_clock') or 'the end of the day'} "
                       f"(**{e.get('spilled_L', 0):.0f} L wasted**).")
    for e in em:
        bullets.append(f"**Tank empty at {e['clock']}**, dry until {e.get('ends_clock') or 'the end of the day'} "
                       f"({e.get('unmet_demand_L', 0):.0f} L of demand not met).")
    bullets.append(f"**Simpson's 1/3 is far more accurate:** with 5-min steps the largest level error is "
                   f"{num(e5['simpson13_max_error_L'])} L vs {num(e5['trapezoidal_max_error_L'])} L for Trapezoidal.")
    if ov or em:
        e0 = (ov + em)[0]
        bullets.append(f"**Root finding:** Bisection needed {e0['bisection']['iterations']} iterations, "
                       f"Newton-Raphson {e0['newton_raphson']['iterations']}, for the same time.")
    rep.summary(bullets)

    rep.section("Table S1 - Overflow and empty events",
                "Each event: the bracket from the scan, the IVT check, and the time from both methods.",
                table(["Event", "Bracket (min)", "IVT: root inside?", "Bisection time", "Bis. iters",
                       "Newton-Raphson time", "NR iters", "Ends at", "Water"],
                      [[e["type"].title(), f"{e['bracket'][0]:.0f}-{e['bracket'][1]:.0f}",
                        "yes" if e["ivt"]["has_root"] else "no",
                        f"{format_time(e['bisection']['time_min'])} ({e['bisection']['time_min']:.4f} min)",
                        e["bisection"]["iterations"],
                        "-" if not e["newton_raphson"] or e["newton_raphson"]["time_min"] is None else
                        f"{format_time(e['newton_raphson']['time_min'])} ({e['newton_raphson']['time_min']:.4f} min)",
                        "-" if not e["newton_raphson"] else e["newton_raphson"]["iterations"],
                        e.get("ends_clock") or "end of day",
                        f"{e['spilled_L']:.0f} L spilled" if "spilled_L" in e else
                        f"{e.get('unmet_demand_L', 0):.0f} L not supplied"] for e in r5["events"]],
                      "llllrlrll"),
                "Both methods agree to a fraction of a second. Newton-Raphson uses the flow rate as the slope of "
                "the level curve, so it needs far fewer steps.")

    rep.section("Table S2 - Level error vs step size",
                "Largest difference over the day between the estimated level and the exact level (litres).",
                table(["Step (min)", "Trapezoidal max error (L)", "Simpson 1/3 max error (L)"],
                      [[x["step_min"], num(x["trapezoidal_max_error_L"]), num(x["simpson13_max_error_L"])]
                       for x in errs]),
                "Smaller steps give smaller errors, much faster for Simpson's 1/3. With 60-min steps both are "
                "poor because an overflow or empty moment falls in the middle of a long step.")

    hours = list(range(0, 25, 2))
    t_idx = [int(h * 60 / 5) for h in hours]
    rep.section("Table S3 - The day hour by hour",
                "Inflow, outflow and the level (exact and Simpson's 1/3 estimate) every 2 hours.",
                table(["Time", "Inflow (L/min)", "Outflow (L/min)", "Level exact (L)", "Level Simpson (L)", "Full (%)"],
                      [[format_time(h * 60) if h < 24 else "24:00", f"{r5['inflow'][i]:.1f}", f"{r5['outflow'][i]:.2f}",
                        f"{r5['level_exact'][i]:.1f}", f"{r5['level_simpson13'][i]:.1f}", f"{r5['percent'][i]:.0f}%"]
                       for h, i in zip(hours, t_idx)]),
                "The morning pump overfills the tank; the evening pump is too short for the evening use, "
                "so the tank runs dry at night.")
    rep.text("*Generated by `python -m backend.scenario --out docs/scenario_results.md`*")
    return rep.render()


def main(argv=None):
    import argparse
    from .report_format import save, show
    ap = argparse.ArgumentParser(description="Inflow/outflow tank: level, overflow and empty times")
    ap.add_argument("--out", help="save the Markdown report here")
    args = ap.parse_args(argv)
    text = markdown_report()
    save(text, args.out)
    show(text)


if __name__ == "__main__":
    main()
