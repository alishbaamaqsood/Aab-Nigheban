import { useEffect, useRef } from "react";

// Interactive water background for the Home hero.
// - Bubbles rise slowly and wobble.
// - Moving the mouse pushes nearby bubbles away and leaves soft ripples.
// - Clicking makes a splash (droplets + a bigger ripple).
// The canvas ignores pointer events itself; it listens on the parent section, so buttons stay clickable.
// With "reduce motion" switched on in the OS, it draws one still frame.
export default function WaterBackground() {
  const canvasRef = useRef(null);

  useEffect(() => {
    const canvas = canvasRef.current;
    const host = canvas?.parentElement;
    if (!canvas || !host) return;
    const ctx = canvas.getContext("2d");
    const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches;
    let w = 0,
      h = 0,
      raf = 0,
      lastRipple = 0;
    const mouse = { x: -9999, y: -9999, inside: false };
    const ripples = [];
    const drops = [];
    let bubbles = [];

    const rand = (a, b) => a + Math.random() * (b - a);
    const newBubble = (y) => ({
      x: rand(0, w),
      y: y ?? rand(0, h),
      r: rand(1, 4.2),
      speed: rand(0.15, 0.55),
      phase: rand(0, Math.PI * 2),
      alpha: rand(0.08, 0.28),
      vx: 0,
    });

    function resize() {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const rect = host.getBoundingClientRect();
      w = rect.width;
      h = rect.height;
      canvas.width = w * dpr;
      canvas.height = h * dpr;
      canvas.style.width = `${w}px`;
      canvas.style.height = `${h}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      // few, faint bubbles: background only, it should not pull attention from the content
      const count = Math.round(Math.min(40, (w * h) / 20000));
      bubbles = Array.from({ length: count }, () => newBubble());
    }

    function draw(t) {
      ctx.clearRect(0, 0, w, h);

      for (const b of bubbles) {
        if (!reduce) {
          b.y -= b.speed;
          b.x += Math.sin(t / 900 + b.phase) * 0.25 + b.vx;
          b.vx *= 0.94;
          const dx = b.x - mouse.x,
            dy = b.y - mouse.y,
            d = Math.hypot(dx, dy);
          if (mouse.inside && d < 110 && d > 0) {
            const push = (110 - d) / 110;
            b.vx += (dx / d) * push * 0.9;
            b.y += (dy / d) * push * 1.2;
          }
          if (b.y < -10) Object.assign(b, newBubble(h + 10));
          if (b.x < -10) b.x = w + 10;
          if (b.x > w + 10) b.x = -10;
        }
        ctx.beginPath();
        ctx.arc(b.x, b.y, b.r, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(118, 220, 252, ${b.alpha})`;
        ctx.lineWidth = 1;
        ctx.stroke();
        ctx.fillStyle = `rgba(56, 189, 248, ${b.alpha * 0.25})`;
        ctx.fill();
      }

      for (let i = ripples.length - 1; i >= 0; i--) {
        const rp = ripples[i];
        rp.r += rp.speed;
        rp.alpha *= 0.965;
        if (rp.alpha < 0.02) {
          ripples.splice(i, 1);
          continue;
        }
        ctx.beginPath();
        ctx.ellipse(rp.x, rp.y, rp.r, rp.r * 0.55, 0, 0, Math.PI * 2);
        ctx.strokeStyle = `rgba(56, 189, 248, ${rp.alpha})`;
        ctx.lineWidth = rp.width;
        ctx.stroke();
      }

      for (let i = drops.length - 1; i >= 0; i--) {
        const d = drops[i];
        d.x += d.vx;
        d.y += d.vy;
        d.vy += 0.18;
        d.life -= 1;
        if (d.life <= 0) {
          drops.splice(i, 1);
          continue;
        }
        ctx.beginPath();
        ctx.arc(d.x, d.y, d.r, 0, Math.PI * 2);
        ctx.fillStyle = `rgba(118, 220, 252, ${Math.min(1, d.life / 30)})`;
        ctx.fill();
      }

      if (!reduce) raf = requestAnimationFrame(draw);
    }

    const local = (e) => {
      const rect = host.getBoundingClientRect();
      return { x: e.clientX - rect.left, y: e.clientY - rect.top };
    };
    function onMove(e) {
      const p = local(e);
      mouse.x = p.x;
      mouse.y = p.y;
      mouse.inside = true;
      const now = performance.now();
      if (!reduce && now - lastRipple > 140) {
        ripples.push({ x: p.x, y: p.y, r: 4, speed: 1.4, alpha: 0.35, width: 1 });
        lastRipple = now;
      }
      host.style.setProperty("--mx", ((p.x / w) * 2 - 1).toFixed(3));
      host.style.setProperty("--my", ((p.y / h) * 2 - 1).toFixed(3));
    }
    function onLeave() {
      mouse.inside = false;
      mouse.x = mouse.y = -9999;
      host.style.setProperty("--mx", "0");
      host.style.setProperty("--my", "0");
    }
    function onClick(e) {
      if (reduce) return;
      const p = local(e);
      ripples.push({ x: p.x, y: p.y, r: 6, speed: 3, alpha: 0.6, width: 2 });
      ripples.push({ x: p.x, y: p.y, r: 2, speed: 1.8, alpha: 0.45, width: 1 });
      for (let i = 0; i < 16; i++) {
        const a = rand(-Math.PI * 0.95, -Math.PI * 0.05);
        const s = rand(2, 6);
        drops.push({ x: p.x, y: p.y, vx: Math.cos(a) * s, vy: Math.sin(a) * s, r: rand(1.2, 3), life: rand(30, 55) });
      }
    }

    resize();
    // resize on the next frame, and only when the size really changed (avoids a ResizeObserver loop)
    let pending = 0;
    const ro = new ResizeObserver(() => {
      cancelAnimationFrame(pending);
      pending = requestAnimationFrame(() => {
        const rect = host.getBoundingClientRect();
        if (Math.round(rect.width) !== Math.round(w) || Math.round(rect.height) !== Math.round(h)) resize();
      });
    });
    ro.observe(host);
    host.addEventListener("mousemove", onMove);
    host.addEventListener("mouseleave", onLeave);
    host.addEventListener("click", onClick);
    raf = requestAnimationFrame(draw);
    return () => {
      cancelAnimationFrame(raf);
      cancelAnimationFrame(pending);
      ro.disconnect();
      host.removeEventListener("mousemove", onMove);
      host.removeEventListener("mouseleave", onLeave);
      host.removeEventListener("click", onClick);
    };
  }, []);

  return <canvas ref={canvasRef} className="water-bg" aria-hidden="true" />;
}
