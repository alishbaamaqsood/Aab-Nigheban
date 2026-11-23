import { useState, useEffect } from "react";
import { AnimatePresence, motion } from "motion/react";
import {
  Droplets,
  LayoutDashboard,
  SlidersHorizontal,
  Radio,
  FlaskConical,
  Sparkles,
  ChartNoAxesCombined,
  ArrowRight,
  ArrowUpRight,
  Waves,
  Database,
  Activity,
  ShieldCheck,
  GitBranch,
  CircleHelp,
  Menu,
  X,
  Cpu,
  Bell,
  Clock3,
  Sun,
  Moon,
} from "lucide-react";
import * as api from "./api";
import { USE_MOCK } from "./config";
import { readTheme, saveTheme, applyTheme, THEME_STORAGE_KEY } from "./theme";
import {
  Panel,
  Chip,
  Count,
  Tank,
  FlowChart,
  Legend,
  StatCard,
  EventCard,
  Loading,
  ErrorCard,
  PanelTitle,
  LinkButton,
} from "./components";
import Simulator from "./Simulator";
import Replay from "./Replay";
import Methods from "./Methods";
import Forecast from "./Forecast";
import Results from "./Results";
import WaterBackground from "./WaterBackground";

const pages = [
  ["Home", LayoutDashboard],
  ["Tank Simulator", SlidersHorizontal],
  ["Live Replay", Radio],
  ["Methods Lab", FlaskConical],
  ["AI Forecast", Sparkles],
  ["Results", ChartNoAxesCombined],
];
const slug = (name) => name.toLowerCase().replaceAll(" ", "-");
function Home({ data, real, models, navigate }) {
  // backend name: "Naive forecast (baseline)"; sample data: "Naive forecast"
  const naive = models.results.find((r) => r.model.startsWith("Naive forecast")),
    chosen = models.results.find((r) => r.model === models.chosen_model),
    improvement = naive && chosen ? (1 - chosen.valid_mae / naive.valid_mae) * 100 : 0;
  const snapshot = 69;
  const pipeline = [
    {
      icon: Waves,
      label: "Inflow & outflow",
      sub: "The inputs",
      to: "Tank Simulator",
      color: "blue",
    },
    {
      icon: FlaskConical,
      label: "Integration",
      sub: "Estimate water level",
      to: "Methods Lab",
      color: "purple",
    },
    {
      icon: GitBranch,
      label: "Root finding",
      sub: "Find the exact moment",
      to: "Methods Lab",
      color: "teal",
    },
    {
      icon: Activity,
      label: "Interpolation",
      sub: "Connect the readings",
      to: "Methods Lab",
      color: "amber",
    },
    {
      icon: Sparkles,
      label: "AI forecast",
      sub: "See what’s next",
      to: "AI Forecast",
      color: "blue",
    },
    {
      icon: Bell,
      label: "Smart alerts",
      sub: "Act before it happens",
      to: "Live Replay",
      color: "green",
    },
  ];
  return (
    <>
      <section className="hero">
        <WaterBackground />
        <div className="hero-copy">
          <motion.div
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            className="project-tag"
          >
            <span className="status-dot" />
            NUMERICAL COMPUTING, REAL-WORLD IMPACT
            <span className="tag-line" />
          </motion.div>
          <motion.h1
            className="project-name hero-ur-title"
            lang="ur"
            dir="rtl"
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.1 }}
          >
            آب نگہبان
          </motion.h1>
          <motion.h2
            initial={{ opacity: 0, y: 15 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2 }}
          >
            Every drop. Under control.
          </motion.h2>
          <p className="hero-description">
            Predicting water-tank level and preventing overflow
            <br className="desktop-break" /> with numerical methods and AI. From changing flows
            <br className="desktop-break" /> to timely decisions — see the science in action.
          </p>
          <div className="hero-actions">
            <button className="btn primary" onClick={() => navigate("Tank Simulator")}>
              <SlidersHorizontal size={16} />
              Try the Tank Simulator
              <ArrowRight size={16} />
            </button>
            <button className="btn secondary" onClick={() => navigate("Live Replay")}>
              <Radio size={16} />
              Watch Live Replay
            </button>
          </div>
          <div className="hero-trust">
            <span>
              <ShieldCheck size={13} />
              Numerically verified
            </span>
            <span className="tiny-divider" />
            <span>
              <Database size={13} />
              Real-world dataset
            </span>
            <span className="tiny-divider" />
            <span>
              <Cpu size={13} />
              AI-powered
            </span>
          </div>
          <p className="hero-hint">Move your mouse over the water - click to make a splash</p>
        </div>
        <div className="hero-visual">
          <div className="visual-top">
            <span>
              <span className="status-dot green-dot" />
              SYSTEM OVERVIEW
            </span>
            <Chip tone="green">
              <ShieldCheck size={11} />
              Monitoring active
            </Chip>
          </div>
          <Tank
            hero
            percent={data.percent[snapshot]}
            level={data.level_exact[snapshot]}
            capacity={data.scenario.capacity}
            inflow={data.inflow[snapshot]}
            outflow={data.outflow[snapshot]}
          />
          <div className="prediction-floating">
            <div className="prediction-icon">
              <Sparkles size={16} />
            </div>
            <div>
              <strong>A little foresight. A lot less waste.</strong>
              <p>Predicting the next drop, not just measuring it.</p>
            </div>
          </div>
        </div>
      </section>
      <div className="problem-strip">
        <span className="problem-icon">
          <CircleHelp size={20} />
        </span>
        <div>
          <span>THE CHALLENGE</span>
          <p>
            “Estimate the changing water level from inflow and outflow rates, then identify when a
            tank may overflow or become empty.”
          </p>
        </div>
        <span className="problem-course">
          One tank.
          <br />
          <strong>Six ways to understand it.</strong>
        </span>
      </div>
      <div className="stats-grid home-stats">
        <StatCard
          icon={Database}
          label="REAL TANK READINGS"
          value={real.readings.time.length}
          note="14 Feb – 03 Apr 2018 · 49 days"
        />
        <StatCard
          icon={Activity}
          label="EVENTS IDENTIFIED"
          value={
            real.fill_events.length +
            real.low_events.length +
            real.overflow_events.length +
            real.empty_events.length
          }
          note={`${real.fill_events.length} full · ${real.low_events.length} low · ${real.overflow_events.length} overflow · ${real.empty_events.length} empty`}
          tone="purple"
        />
        <StatCard
          icon={Clock3}
          label="FIRST OVERFLOW"
          value={data.summary.first_overflow?.clock || "None"}
          suffix="AM"
          note="Default scenario · preventable water loss"
          tone="amber"
        />
        <StatCard
          icon={Sparkles}
          label="SMARTER THAN NAIVE"
          value={improvement}
          decimals={1}
          suffix="%"
          note="Lower forecast error with k-NN"
          tone="green"
        />
      </div>
      <div className="section-heading">
        <div>
          <span className="eyebrow plain">FROM FLOW TO FORESIGHT</span>
          <h2>The science behind every decision</h2>
        </div>
        <p>One connected pipeline. Six powerful ideas.</p>
      </div>
      <div className="pipeline">
        {pipeline.map((p, i) => (
          <div className="pipeline-item" key={p.label}>
            <button onClick={() => navigate(p.to)} className={`pipeline-card ${p.color}`}>
              <span className="pipeline-step">0{i + 1}</span>
              <p.icon size={22} />
              <strong>{p.label}</strong>
              <small>{p.sub}</small>
              <ArrowUpRight className="pipeline-link" size={13} />
            </button>
            {i < 5 && <ArrowRight className="pipeline-arrow" size={15} />}
          </div>
        ))}
      </div>
      <div className="overview-grid">
        <Panel className="overview-chart">
          <PanelTitle
            icon={ChartNoAxesCombined}
            title="A day in the life of your tank"
            sub="Default scenario · 1,000 L capacity"
          >
            <button className="text-button" onClick={() => navigate("Tank Simulator")}>
              Explore simulator
              <ArrowUpRight size={13} />
            </button>
          </PanelTitle>
          <div className="chart-meta">
            <span>
              WATER LEVEL <small>(LITRES)</small>
            </span>
            <Legend />
          </div>
          <FlowChart data={data} events={data.events} height={215} />
          <div className="chart-foot">
            <span className="status-dot" />
            Every inflow. Every outflow. Every turning point.
          </div>
        </Panel>
        <Panel className="upcoming-panel">
          <PanelTitle icon={Bell} title="Know before it happens">
            <Chip tone="muted">DEFAULT SCENARIO</Chip>
          </PanelTitle>
          <div className="home-events">
            {data.events.slice(0, 2).map((e, i) => (
              <EventCard key={i} event={e} compact />
            ))}
          </div>
          <button onClick={() => navigate("Tank Simulator")} className="event-cta">
            What if you could change this?
            <ArrowRight size={15} />
          </button>
        </Panel>
      </div>
      <div className="bottom-callout">
        <div className="callout-mark">
          <Droplets size={25} />
        </div>
        <div>
          <h3>Less guesswork. More water saved.</h3>
          <p>Move a slider, test a method, or explore 49 days of real tank data.</p>
        </div>
        <button className="btn secondary" onClick={() => navigate("Methods Lab")}>
          Step inside the Methods Lab
          <ArrowRight size={15} />
        </button>
      </div>
    </>
  );
}
export default function Dashboard() {
  const initial = pages.find(([p]) => `#${slug(p)}` === window.location.hash)?.[0] || "Home";
  const [theme, setTheme] = useState(readTheme);
  useEffect(() => {
    saveTheme(theme);
  }, [theme]);
  useEffect(() => {
    const syncTheme = (event) => {
      if (event.key === THEME_STORAGE_KEY || event.key === null) {
        const next = readTheme();
        applyTheme(next);
        setTheme(next);
      }
    };
    window.addEventListener("storage", syncTheme);
    return () => window.removeEventListener("storage", syncTheme);
  }, []);
  const [page, setPage] = useState(initial),
    [menu, setMenu] = useState(false),
    [data, setData] = useState(null),
    [real, setReal] = useState(null),
    [models, setModels] = useState(null),
    [error, setError] = useState(false),
    [loadKey, setLoadKey] = useState(0);
  useEffect(() => {
    let active = true;
    setError(false);
    Promise.all([api.getDefaultScenario(), api.getRealData(), api.getModels()])
      .then(([d, r, m]) => {
        if (active) {
          setData(d);
          setReal(r);
          setModels(m);
        }
      })
      .catch(() => active && setError(true));
    return () => {
      active = false;
    };
  }, [loadKey]);
  useEffect(() => {
    const update = () => {
      const found = pages.find(([p]) => `#${slug(p)}` === window.location.hash);
      if (found) setPage(found[0]);
    };
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  function navigate(p) {
    setPage(p);
    window.location.hash = slug(p);
    setMenu(false);
    window.scrollTo({ top: 0, behavior: "smooth" });
  }
  return (
    <div className="app-shell">
      <header className="navbar">
        <div className="nav-inner">
          <button className="brand" onClick={() => navigate("Home")} aria-label="آب نگہبان home">
            <span className="brand-mark">
              <Droplets size={23} fill="currentColor" strokeWidth={1.4} />
            </span>
            <span>
              <span className="project-name" lang="ur" dir="rtl">
                آب <span className="brand-guard">نگہبان</span>
              </span>
              <small>WATER INTELLIGENCE</small>
            </span>
          </button>
          <nav className={menu ? "nav-links open" : "nav-links"}>
            {pages.map(([p, Icon]) => (
              <button
                key={p}
                className={page === p ? "nav-link active" : "nav-link"}
                onClick={() => navigate(p)}
              >
                <Icon size={14} />
                {p}
              </button>
            ))}
          </nav>
          <div className="nav-end">
            <button
              className="theme-toggle"
              onClick={() => setTheme((current) => (current === "dark" ? "light" : "dark"))}
              aria-label={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
              title={`Switch to ${theme === "dark" ? "light" : "dark"} theme`}
            >
              {theme === "dark" ? <Sun size={17} /> : <Moon size={17} />}
            </button>
            {USE_MOCK ? (
              <Chip tone="amber">
                <span className="status-dot amber-dot" />
                Sample data
              </Chip>
            ) : (
              <Chip tone="green">
                <span className="status-dot green-dot" />
                API connected
              </Chip>
            )}
            <span className="nav-avatar project-name" lang="ur" dir="rtl">
              آب
            </span>
            <button
              className="mobile-menu"
              onClick={() => setMenu(!menu)}
              aria-label="Toggle navigation"
            >
              {menu ? <X /> : <Menu />}
            </button>
          </div>
        </div>
      </header>
      <main className="main-wrap">
        {error ? (
          <ErrorCard retry={() => setLoadKey((k) => k + 1)} />
        ) : !data || !real || !models ? (
          <Loading />
        ) : (
          <AnimatePresence mode="wait">
            <motion.div
              key={page}
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              exit={{ opacity: 0 }}
              transition={{ duration: 0.15 }}
            >
              {page === "Home" && (
                <Home data={data} real={real} models={models} navigate={navigate} />
              )}
              {page === "Tank Simulator" && <Simulator initialData={data} />}
              {page === "Live Replay" && <Replay real={real} />}
              {page === "Methods Lab" && <Methods real={real} scenario={data} />}
              {page === "AI Forecast" && <Forecast models={models} real={real} />}
              {page === "Results" && <Results data={data} real={real} models={models} />}
              {page !== "Home" && (
                <div className="global-problem">
                  <Waves size={15} />
                  <span>
                    Default at 00:00 · Inflow {data.inflow[0]} L/min · Outflow{" "}
                    {data.outflow[0].toFixed(1)} L/min · Level {data.level_exact[0]} L · Overflow{" "}
                    {data.summary.first_overflow?.clock || "none"} · Empty{" "}
                    {data.summary.first_empty?.clock || "none"}
                  </span>
                  <button onClick={() => navigate("Tank Simulator")}>
                    Test a scenario
                    <ArrowUpRight size={13} />
                  </button>
                </div>
              )}
            </motion.div>
          </AnimatePresence>
        )}
      </main>
      <footer className="footer">
        <div>
          <Droplets size={15} />
          <strong className="project-name" lang="ur" dir="rtl">
            آب نگہبان
          </strong>
          <span>Built on numbers. Designed to make a difference.</span>
        </div>
        <span>
          NUMERICAL COMPUTING PROJECT <span className="footer-dot">·</span> 2026
        </span>
        <a href="https://data.mendeley.com/datasets/s6tt6j22p9/2" target="_blank" rel="noreferrer">
          Explore the dataset
          <ArrowUpRight size={12} />
        </a>
      </footer>
    </div>
  );
}
