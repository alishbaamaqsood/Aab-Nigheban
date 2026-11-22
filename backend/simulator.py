"""
Tank simulator  (Back End II - Alishba)

Generates synthetic tank data from a closed-form formula, so the EXACT answer
is known and every numerical method's true error can be measured.

Model (time t in minutes)
-------------------------
Net flow (inflow - outflow), litres/minute:
    q(t) = A * sin(2*pi*t / P)

    -> first half of the day the tank fills, second half it drains.

Exact volume (integral of q from 0 to t, plus starting volume V0), litres:
    V(t) = V0 + K * (1 - cos(2*pi*t / P)),     K = A*P / (2*pi)

Exact time the tank reaches a target volume (closed form, used as the
"true" root for root-finding error):
    cos(2*pi*t / P) = 1 - (target - V0) / K
"""

from dataclasses import dataclass, asdict
import math

import numpy as np


@dataclass(frozen=True)
class TankModel:
    amp: float = 1.5            # A: peak net flow, litres/minute
    period: float = 1440.0      # P: one cycle = 24 hours (minutes)
    v0: float = 200.0           # starting volume, litres
    capacity: float = 1000.0    # tank size, litres
    full_level: float = 800.0   # "tank full" alert threshold, litres
    low_level: float = 300.0    # "tank low" alert threshold, litres

    @property
    def k(self) -> float:
        return self.amp * self.period / (2 * math.pi)

    # ---- exact functions -------------------------------------------------
    def net_flow(self, t):
        """q(t), litres/minute. Works on scalars and numpy arrays."""
        return self.amp * np.sin(2 * np.pi * np.asarray(t, dtype=float) / self.period)

    def volume(self, t):
        """Exact V(t), litres."""
        return self.v0 + self.k * (1 - np.cos(2 * np.pi * np.asarray(t, dtype=float) / self.period))

    def volume_rate(self, t):
        """dV/dt = q(t). Used as the exact derivative for Newton-Raphson."""
        return self.net_flow(t)

    def percent(self, t):
        """Volume as % of capacity (for the dashboard animation)."""
        return 100.0 * self.volume(t) / self.capacity

    def exact_volume_change(self, a: float, b: float) -> float:
        """Exact integral of q(t) from a to b."""
        return float(self.volume(b) - self.volume(a))

    def exact_average_volume(self, a: float, b: float) -> float:
        """Exact (1/(b-a)) * integral of V(t) from a to b."""
        w = 2 * math.pi / self.period
        integral = (self.v0 + self.k) * (b - a) - (self.k / w) * (math.sin(w * b) - math.sin(w * a))
        return integral / (b - a)

    def exact_crossing_times(self, target: float, duration: float = 1440.0) -> list[float]:
        """All exact times in [0, duration] where V(t) == target, sorted."""
        c = 1 - (target - self.v0) / self.k
        if c < -1 or c > 1:
            return []
        x1 = math.acos(c)                  # in [0, pi]
        base = [x1, 2 * math.pi - x1]      # rising crossing, falling crossing
        times = []
        cycles = int(duration // self.period) + 1
        for n in range(cycles + 1):
            for x in base:
                t = (x + 2 * math.pi * n) * self.period / (2 * math.pi)
                if 0 <= t <= duration:
                    times.append(t)
        return sorted(set(round(t, 12) for t in times))


DEFAULT_MODEL = TankModel()


def simulate(duration: float = 1440.0, step: float = 5.0, model: TankModel = DEFAULT_MODEL) -> dict:
    """
    Sampled readings, in the agreed team format:
        time   -> minutes
        level  -> litres (exact volume)
    plus net_flow and percent for the dashboard.
    """
    if step <= 0 or duration <= 0:
        raise ValueError("duration and step must be positive")
    n = int(round(duration / step))
    t = np.linspace(0.0, n * step, n + 1)
    return {
        "time": t.tolist(),
        "net_flow": model.net_flow(t).tolist(),
        "level": model.volume(t).tolist(),
        "percent": model.percent(t).tolist(),
        "model": asdict(model),
    }


if __name__ == "__main__":
    data = simulate(step=60)
    print(" t(min)   flow(L/min)   volume(L)   %full")
    for t, q, v, p in zip(data["time"], data["net_flow"], data["level"], data["percent"]):
        print(f"{t:7.0f}   {q:10.4f}   {v:9.2f}   {p:5.1f}")
    print("Exact 'full' times:", DEFAULT_MODEL.exact_crossing_times(DEFAULT_MODEL.full_level))
