"""OpenTerminal — Bloomberg-style trading platform backend."""
from __future__ import annotations

import os
import sys
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from config import HOST, PORT
from db.database import init_db

# Ensure backend dir is on path
sys.path.insert(0, os.path.dirname(__file__))


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize services on startup."""
    await init_db()
    # Seed default algo bot config
    try:
        from db.database import get_session
        from db.models import AlgoBotConfig
        from sqlalchemy import select
        async with get_session() as session:
            existing = await session.execute(select(AlgoBotConfig).limit(1))
            if not existing.scalar_one_or_none():
                session.add(AlgoBotConfig())
    except Exception:
        pass
    yield


app = FastAPI(
    title="OpenTerminal",
    description="Bloomberg-style trading platform powered by OpenBB",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# API routes
from commands.registry import router as commands_router  # noqa: E402
from ws.manager import router as ws_router  # noqa: E402

app.include_router(commands_router, prefix="/api")
app.include_router(ws_router, prefix="/ws")

from commands.trading import router as trading_router  # noqa: E402
app.include_router(trading_router, prefix="/api/trading")


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the Bloomberg-style terminal UI."""
    return FRONTEND_HTML


# ---------------------------------------------------------------------------
# Inline frontend — no Node.js build required
# Uses Plotly CDN for charts, vanilla JS for Bloomberg terminal UI
# ---------------------------------------------------------------------------

FRONTEND_HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>OpenTerminal</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&family=Plus+Jakarta+Sans:wght@400;500;600;700;800&family=Fira+Code:wght@400;500;600&display=swap" rel="stylesheet">
<script src="https://cdn.plot.ly/plotly-2.35.0.min.js"></script>
<style>
  *,*::before,*::after { margin:0; padding:0; box-sizing:border-box; }

  /* ── Classic Theme (Default) ── */
  :root {
    --bg:#0a0a0a; --surface:#111; --surface-hover:#1a1a1a; --elevated:#222;
    --border:#2a2a2a; --border-active:#ff8c00;
    --text:#e0e0e0; --text-sec:#999; --text-tri:#666;
    --accent:#ff8c00; --accent2:#ffb347;
    --green:#00c853; --red:#ff1744; --blue:#448aff; --cyan:#00e5ff; --yellow:#ffd600; --violet:#8b5cf6;
    --font-body:'Courier New',monospace; --font-mono:'Courier New',monospace;
    --radius-panel:2px; --radius-card:3px; --radius-btn:3px;
    --dur-fast:100ms; --dur-norm:200ms; --dur-slow:400ms;
    --ease-std:ease; --ease-spring:ease;
    --glass-blur:0px; --shadow-panel:none; --shadow-active:none;
    --gradient-accent:linear-gradient(135deg,#ff8c00,#ffb347);
  }

  /* ── Aurora Theme ── */
  body.theme-aurora {
    --bg:#0c0c14; --surface:rgba(255,255,255,0.03); --surface-hover:rgba(255,255,255,0.06); --elevated:rgba(255,255,255,0.07);
    --border:rgba(255,255,255,0.06); --border-active:rgba(217,119,6,0.5);
    --text:#f0ece4; --text-sec:#9ca3af; --text-tri:#6b7280;
    --accent:#d97706; --accent2:#ea580c;
    --green:#34d399; --red:#f87171; --blue:#60a5fa; --cyan:#22d3ee;
    --font-body:'Inter',system-ui,sans-serif; --font-mono:'JetBrains Mono',monospace;
    --radius-panel:12px; --radius-card:8px; --radius-btn:6px;
    --dur-fast:150ms; --dur-norm:300ms; --dur-slow:500ms;
    --ease-spring:cubic-bezier(0.16,1,0.3,1); --ease-std:cubic-bezier(0.4,0,0.2,1);
    --glass-blur:20px;
    --shadow-panel:0 1px 3px rgba(0,0,0,0.3); --shadow-active:0 0 0 1px rgba(217,119,6,0.3),0 0 20px rgba(217,119,6,0.05);
    --gradient-accent:linear-gradient(135deg,#d97706,#ea580c);
  }

  /* ── Obsidian Theme ── */
  body.theme-obsidian {
    --bg:#09090b; --surface:#18181b; --surface-hover:#1c1c1f; --elevated:#27272a;
    --border:#27272a; --border-active:#a1a1aa;
    --text:#fafafa; --text-sec:#a1a1aa; --text-tri:#71717a;
    --accent:#e4e4e7; --accent2:#3b82f6;
    --green:#22c55e; --red:#ef4444; --blue:#3b82f6; --cyan:#3b82f6;
    --font-body:'Inter',system-ui,sans-serif; --font-mono:'JetBrains Mono',monospace;
    --radius-panel:0px; --radius-card:0px; --radius-btn:2px;
    --dur-fast:100ms; --dur-norm:150ms; --dur-slow:150ms;
    --ease-spring:ease-out; --ease-std:ease-out;
    --glass-blur:0px;
    --shadow-panel:none; --shadow-active:none;
    --gradient-accent:linear-gradient(135deg,#e4e4e7,#a1a1aa);
  }

  /* ── Nebula Theme ── */
  body.theme-nebula {
    --bg:#0f0f17; --surface:rgba(139,92,246,0.04); --surface-hover:rgba(139,92,246,0.08); --elevated:rgba(139,92,246,0.06);
    --border:rgba(139,92,246,0.12); --border-active:rgba(139,92,246,0.5);
    --text:#e2e8f0; --text-sec:#94a3b8; --text-tri:#64748b;
    --accent:#8b5cf6; --accent2:#06b6d4;
    --green:#4ade80; --red:#fb7185; --blue:#3b82f6; --cyan:#06b6d4;
    --font-body:'Plus Jakarta Sans',system-ui,sans-serif; --font-mono:'Fira Code',monospace;
    --radius-panel:16px; --radius-card:12px; --radius-btn:8px;
    --dur-fast:200ms; --dur-norm:400ms; --dur-slow:600ms;
    --ease-spring:cubic-bezier(0.34,1.56,0.64,1); --ease-std:cubic-bezier(0.16,1,0.3,1);
    --glass-blur:16px;
    --shadow-panel:0 4px 12px rgba(139,92,246,0.05); --shadow-active:0 8px 24px rgba(139,92,246,0.1);
    --gradient-accent:linear-gradient(135deg,#8b5cf6,#06b6d4);
  }

  body { background:var(--bg); color:var(--text); font-family:var(--font-body); font-size:13px; height:100vh; overflow:hidden; display:flex; flex-direction:column; transition:background var(--dur-norm) var(--ease-std),color var(--dur-norm) var(--ease-std); }
  a { color:var(--cyan); }

  /* ── Theme-Specific Decorative ── */
  .theme-orb { display:none; position:fixed; border-radius:50%; filter:blur(120px); opacity:0.12; pointer-events:none; z-index:0; }
  body.theme-nebula .theme-orb { display:block; }
  .orb-1 { width:400px; height:400px; background:#8b5cf6; top:-100px; right:-100px; animation:float 20s ease-in-out infinite; }
  .orb-2 { width:300px; height:300px; background:#06b6d4; bottom:-50px; left:-50px; animation:float 25s ease-in-out infinite reverse; }

  body.theme-aurora .logo, body.theme-nebula .logo { background:var(--gradient-accent); -webkit-background-clip:text; -webkit-text-fill-color:transparent; }

  body.theme-nebula .panel.active { border-color:transparent; position:relative; }
  body.theme-nebula .panel.active::before { content:''; position:absolute; inset:-1px; border-radius:var(--radius-panel); padding:1px; background:var(--gradient-accent); -webkit-mask:linear-gradient(#fff 0 0) content-box,linear-gradient(#fff 0 0); -webkit-mask-composite:xor; mask-composite:exclude; pointer-events:none; z-index:1; }

  /* ── Top bar ── */
  #topbar { height:36px; background:var(--bg); border-bottom:1px solid var(--border); display:flex; align-items:center; padding:0 12px; gap:12px; font-size:11px; flex-shrink:0; z-index:10; backdrop-filter:blur(var(--glass-blur)); transition:all var(--dur-norm) var(--ease-std); }
  #topbar .logo { color:var(--accent); font-weight:700; letter-spacing:1px; font-size:12px; }
  #topbar .dot { width:8px; height:8px; border-radius:50%; background:var(--red); }
  #topbar .dot.on { background:var(--green); }
  .ticker-tape { flex:1; display:flex; gap:20px; overflow:hidden; }
  .ticker-item { display:flex; gap:6px; white-space:nowrap; font-family:var(--font-mono); font-size:11px; }
  .ticker-item .sym { color:var(--accent2); font-weight:600; }
  .pos { color:var(--green); } .neg { color:var(--red); }
  #themeSwitcher { display:flex; align-items:center; gap:4px; background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-btn); padding:3px 8px; color:var(--text-sec); font-family:var(--font-body); font-size:9px; font-weight:600; cursor:pointer; transition:all var(--dur-fast); letter-spacing:0.04em; text-transform:uppercase; }
  #themeSwitcher:hover { background:var(--surface-hover); color:var(--text); }
  #mergeAllBtn { display:flex; align-items:center; gap:4px; background:var(--gradient-accent); border:none; border-radius:var(--radius-btn); padding:3px 10px; color:#fff; font-family:var(--font-body); font-size:9px; font-weight:700; cursor:pointer; transition:all var(--dur-fast) var(--ease-spring); letter-spacing:0.02em; }
  #mergeAllBtn:hover { transform:translateY(-1px); filter:brightness(1.15); }

  /* ── Panel grid ── */
  #panels { flex:1; display:grid; grid-template-columns:1fr 1fr; grid-template-rows:1fr 1fr; gap:2px; padding:2px; overflow:hidden; transition:gap var(--dur-norm) var(--ease-std); }
  .panel { background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-panel); display:flex; flex-direction:column; overflow:hidden; min-height:0; backdrop-filter:blur(var(--glass-blur)); box-shadow:var(--shadow-panel); transition:all var(--dur-norm) var(--ease-std); }
  .panel.active { border-color:var(--border-active); box-shadow:var(--shadow-active); }
  .panel-hdr { background:var(--bg); border-bottom:1px solid var(--border); padding:3px 8px; display:flex; justify-content:space-between; align-items:center; font-size:10px; color:var(--accent); font-weight:600; text-transform:uppercase; flex-shrink:0; cursor:pointer; transition:all var(--dur-fast); }
  .panel-hdr-right { display:flex; align-items:center; gap:6px; }
  .panel-hdr .st { font-size:9px; }
  .panel-hdr .st.on { color:var(--green); }
  .panel-hdr .st.off { color:var(--text-tri); }
  .expand-btn { width:22px; height:22px; border:none; background:none; cursor:pointer; color:var(--text-tri); display:flex; align-items:center; justify-content:center; border-radius:var(--radius-btn); transition:all var(--dur-fast); opacity:0; }
  .panel:hover .expand-btn { opacity:0.7; }
  .expand-btn:hover { background:var(--surface-hover); color:var(--accent); opacity:1 !important; }
  .panel-body { flex:1; overflow:auto; padding:8px; font-size:12px; min-height:0; transition:opacity var(--dur-fast); }
  .panel-body.reloading { opacity:0.4; }

  /* ── Command bar ── */
  #cmdbar { height:40px; background:var(--bg); border-top:1px solid var(--border); display:flex; align-items:center; padding:0 12px; gap:10px; flex-shrink:0; transition:all var(--dur-norm) var(--ease-std); }
  #cmdbar .pnum { color:var(--green); font-weight:700; font-size:12px; font-family:var(--font-mono); }
  #cmdbar .ctx { background:var(--yellow); color:#000; font-weight:700; padding:1px 6px; border-radius:var(--radius-btn); font-size:10px; }
  #cmdinput { flex:1; background:transparent; border:none; color:var(--accent2); font-family:var(--font-mono); font-size:14px; font-weight:600; outline:none; text-transform:uppercase; }
  #cmdinput::placeholder { color:var(--text-tri); text-transform:none; font-weight:400; }
  #gobtn { background:var(--green); color:#000; font-weight:700; padding:4px 16px; border:none; border-radius:var(--radius-btn); font-size:12px; cursor:pointer; font-family:var(--font-body); }
  #gobtn:hover { filter:brightness(1.15); }
  #kbbtn { color:var(--text-tri); background:none; border:none; font-family:var(--font-body); font-size:11px; cursor:pointer; }
  #kbbtn:hover { color:var(--accent); }

  /* ── Tables ── */
  .bb-table { width:100%; border-collapse:collapse; font-size:11px; }
  .bb-table th { background:var(--bg); color:var(--accent); text-align:left; padding:3px 6px; border-bottom:1px solid var(--border); font-weight:600; text-transform:uppercase; font-size:9px; letter-spacing:.5px; }
  .bb-table td { padding:2px 6px; border-bottom:1px solid var(--border); }
  .bb-table tr:hover { background:rgba(255,140,0,.04); }

  /* ── Metric boxes ── */
  .metrics { display:grid; grid-template-columns:repeat(4,1fr); gap:6px; margin-bottom:12px; }
  .mbox { background:var(--bg); padding:6px 8px; border-radius:var(--radius-card); }
  .mbox .lbl { color:var(--text-tri); font-size:9px; text-transform:uppercase; }
  .mbox .val { color:var(--text); font-weight:600; font-size:13px; font-family:var(--font-mono); }

  /* ── Heatmap ── */
  .heatgrid { display:grid; grid-template-columns:repeat(3,1fr); gap:6px; }
  .heatcell { border-radius:var(--radius-card); padding:12px; text-align:center; cursor:pointer; transition:filter var(--dur-fast); }
  .heatcell:hover { filter:brightness(1.2); }
  .heatcell .name { font-weight:700; font-size:11px; }
  .heatcell .etf { color:var(--text-tri); font-size:9px; }
  .heatcell .chg { font-size:16px; font-weight:700; margin-top:4px; }

  /* ── Keyboard overlay ── */
  #kboverlay { display:none; position:fixed; inset:0; background:rgba(0,0,0,.85); z-index:200; align-items:flex-end; justify-content:center; padding:20px; }
  #kboverlay.show { display:flex; }
  #kbpanel { background:var(--surface); border:1px solid var(--border); border-radius:var(--radius-panel); padding:20px; max-width:800px; width:100%; }
  .keysection { margin-bottom:12px; }
  .keysection .title { color:var(--text-tri); font-size:9px; text-transform:uppercase; letter-spacing:1px; margin-bottom:6px; }
  .keyrow { display:flex; flex-wrap:wrap; gap:6px; }
  .key { padding:6px 14px; border-radius:var(--radius-btn); font-weight:700; font-size:11px; cursor:pointer; border:none; transition:filter .1s; font-family:var(--font-body); }
  .key:hover { filter:brightness(1.15); }
  .key-y { background:var(--yellow); color:#000; }
  .key-g { background:var(--green); color:#000; }
  .key-r { background:var(--red); color:#fff; }

  /* ── Loading ── */
  .loading { display:flex; align-items:center; justify-content:center; height:100%; color:var(--accent); }
  .loading span { animation:pulse 1.2s ease-in-out infinite; }

  /* ── Fullscreen Overlay ── */
  #fsOverlay { position:fixed; inset:0; background:rgba(0,0,0,0.7); backdrop-filter:blur(8px); z-index:100; opacity:0; pointer-events:none; transition:opacity var(--dur-norm) var(--ease-std); }
  #fsOverlay.show { opacity:1; pointer-events:all; }
  #fsPanel { position:fixed; z-index:101; background:var(--bg); border:1px solid var(--border); border-radius:var(--radius-panel); display:none; flex-direction:column; transition:all var(--dur-slow) var(--ease-spring); overflow:hidden; }
  .fs-hdr { height:44px; display:flex; align-items:center; justify-content:space-between; padding:0 16px; border-bottom:1px solid var(--border); background:var(--surface); flex-shrink:0; }
  .fs-title { font-family:var(--font-body); font-size:12px; font-weight:600; text-transform:uppercase; color:var(--accent); letter-spacing:0.04em; }
  .fs-close { display:flex; align-items:center; gap:6px; background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-btn); padding:4px 12px; color:var(--text-sec); font-family:var(--font-body); font-size:11px; cursor:pointer; transition:all var(--dur-fast); }
  .fs-close:hover { background:var(--surface-hover); color:var(--text); }
  .fs-close svg { width:14px; height:14px; }
  .fs-body { flex:1; overflow-y:auto; padding:24px 32px; }

  /* ── Fullscreen Enriched Styles ── */
  .fs-verdict-banner { text-align:center; padding:24px 0; margin-bottom:24px; border-bottom:2px solid var(--border); }
  .fs-verdict-label { font-size:11px; color:var(--text-tri); letter-spacing:0.06em; text-transform:uppercase; }
  .fs-verdict-text { font-size:48px; font-weight:800; letter-spacing:-0.02em; animation:scaleIn var(--dur-slow) var(--ease-spring); }
  .fs-verdict-sub { font-size:13px; color:var(--text-sec); margin-top:8px; }
  .fs-section-title { font-size:11px; font-weight:700; letter-spacing:0.06em; text-transform:uppercase; color:var(--accent); margin:24px 0 12px; }
  .fs-bento-grid { display:grid; grid-template-columns:repeat(3,1fr); gap:12px; margin-bottom:24px; }
  .fs-bento-card { background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); padding:14px 16px; animation:fadeSlideUp var(--dur-norm) var(--ease-spring) both; }
  .fs-bento-label { font-size:9px; color:var(--text-tri); text-transform:uppercase; letter-spacing:0.04em; margin-bottom:4px; }
  .fs-bento-value { font-size:17px; font-weight:700; color:var(--text); }
  .fs-bento-value.mono { font-family:var(--font-mono); }
  .fs-bento-value.green { color:var(--green); }
  .fs-bento-value.red { color:var(--red); }
  .fs-analysts-grid { display:grid; grid-template-columns:1fr 1fr; gap:16px; margin-bottom:24px; }
  .fs-analyst-card { background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); padding:16px; border-left:4px solid var(--cyan); }
  .fs-analyst-name { font-size:12px; font-weight:700; color:var(--cyan); margin-bottom:4px; }
  .fs-analyst-verdict { font-size:11px; color:var(--text-sec); margin-bottom:8px; }
  .fs-analyst-text { font-size:11px; color:var(--text); opacity:0.8; line-height:1.6; max-height:200px; overflow-y:auto; }
  .fs-scenarios-grid { display:grid; grid-template-columns:1fr 1fr 1fr; gap:12px; }
  .fs-scenario-card { background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); padding:18px; text-align:center; }
  .fs-scenario-label { font-size:10px; font-weight:700; text-transform:uppercase; letter-spacing:0.06em; margin-bottom:6px; }
  .fs-scenario-price { font-family:var(--font-mono); font-size:28px; font-weight:700; color:var(--text); }
  .fs-scenario-detail { font-size:11px; color:var(--text-sec); margin-top:4px; }
  .fs-layer-progress { display:flex; gap:3px; align-items:center; margin-bottom:24px; flex-wrap:wrap; justify-content:center; }
  .fs-layer-seg { width:calc((100% - 48px)/16); height:6px; background:var(--border); border-radius:2px; transition:background 300ms; }
  .fs-layer-seg.complete { background:var(--green); animation:layerPop 300ms var(--ease-spring) both; }
  .fs-layer-label { width:100%; text-align:center; font-size:10px; color:var(--text-tri); margin-top:4px; }
  .fs-conf-bar-track { height:8px; background:var(--border); border-radius:4px; overflow:hidden; }
  .fs-conf-bar-fill { height:100%; border-radius:4px; transition:width 1s var(--ease-spring); }
  .fs-timeline-item { display:flex; gap:12px; margin-bottom:12px; animation:fadeSlideUp var(--dur-norm) var(--ease-spring) both; }
  .fs-timeline-dot { width:10px; height:10px; border-radius:50%; flex-shrink:0; margin-top:4px; }
  .fs-timeline-date { font-size:10px; color:var(--text-tri); font-family:var(--font-mono); }
  .fs-timeline-name { font-size:12px; font-weight:600; color:var(--text); }
  .fs-timeline-detail { font-size:11px; font-family:var(--font-mono); margin-top:2px; }
  .fs-lb-row { display:flex; align-items:center; gap:12px; margin-bottom:8px; animation:fadeSlideUp var(--dur-norm) var(--ease-spring) both; }
  .fs-lb-rank { font-size:18px; font-weight:800; width:40px; text-align:center; }
  .fs-lb-ticker { font-size:14px; font-weight:700; color:var(--accent); width:60px; }
  .fs-lb-bar-track { flex:1; height:24px; background:var(--border); border-radius:var(--radius-card); overflow:hidden; }
  .fs-lb-bar-fill { height:100%; border-radius:var(--radius-card); transition:width 1s var(--ease-spring); }
  .fs-lb-score { font-family:var(--font-mono); font-size:14px; font-weight:700; width:40px; text-align:right; }
  .fs-charts-row { display:flex; gap:16px; margin-bottom:24px; }
  .fs-gauge { text-align:center; margin:16px auto; }
  .fs-gauge-value { font-family:var(--font-mono); font-size:28px; font-weight:700; color:var(--text); margin-top:-10px; }
  .fs-gauge-label { font-size:10px; color:var(--text-tri); text-transform:uppercase; }
  .fs-pattern-card { background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); padding:14px; margin-bottom:10px; }
  .fs-pattern-name { font-weight:700; color:var(--text); font-size:14px; }
  .fs-pattern-type { font-size:11px; font-weight:700; text-transform:uppercase; }
  .fs-sentiment-banner { text-align:center; padding:24px 0; margin-bottom:20px; }
  .fs-sentiment-icon { font-size:48px; }
  .fs-sentiment-label { font-size:24px; font-weight:800; }
  .fs-sentiment-score { font-size:14px; color:var(--text-sec); margin-top:4px; }

  /* ── Animations ── */
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.3} }
  @keyframes fadeSlideUp { from{opacity:0;transform:translateY(8px)} to{opacity:1;transform:translateY(0)} }
  @keyframes scaleIn { from{opacity:0;transform:scale(0.85)} to{opacity:1;transform:scale(1)} }
  @keyframes layerPop { from{transform:scaleY(0.3)} to{transform:scaleY(1)} }
  @keyframes float { 0%,100%{transform:translate(0,0)} 25%{transform:translate(20px,-30px)} 50%{transform:translate(-15px,20px)} 75%{transform:translate(25px,10px)} }

  /* ── Scrollbar ── */
  ::-webkit-scrollbar { width:5px; height:5px; }
  ::-webkit-scrollbar-track { background:var(--bg); }
  ::-webkit-scrollbar-thumb { background:var(--text-tri); border-radius:3px; }

  /* ── Nav Tabs ── */
  .nav-tabs { display:flex; gap:2px; margin:0 12px; }
  .nav-tab { background:none; border:none; color:var(--text-tri); font-family:var(--font-body);
    font-size:10px; font-weight:600; padding:4px 12px; cursor:pointer;
    border-bottom:2px solid transparent; text-transform:uppercase;
    letter-spacing:0.04em; transition:all var(--dur-fast); }
  .nav-tab:hover { color:var(--text-sec); }
  .nav-tab.active { color:var(--accent); border-bottom-color:var(--accent); }

  /* ── Deep View Sections ── */
  .deep-section-title { color:var(--accent2); font-size:10px; font-weight:700; margin:14px 0 6px; text-transform:uppercase; letter-spacing:0.04em; }
  .deep-trade-bar { margin-top:16px; padding:12px; background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); display:flex; gap:8px; justify-content:center; align-items:center; }
  .deep-trade-btn { border:none; padding:6px 16px; border-radius:var(--radius-btn); font-weight:700; cursor:pointer; font-family:var(--font-body); font-size:11px; transition:opacity var(--dur-fast); }
  .deep-trade-btn:hover { opacity:0.85; }

  /* ── Tier Toggle ── */
  .tier-toggle { display:inline-flex; gap:1px; background:var(--bg); border:1px solid var(--border); border-radius:var(--radius-btn); overflow:hidden; margin-left:6px; }
  .tier-btn { border:none; padding:2px 8px; font-size:8px; font-weight:700; font-family:var(--font-body); cursor:pointer; letter-spacing:.04em; transition:all var(--dur-fast); background:transparent; color:var(--text-tri); }
  .tier-btn:hover { color:var(--text-sec); background:var(--surface-hover); }
  .tier-btn.active { color:#000; }
  .tier-btn.active[data-tier="STANDARD"] { background:var(--text-sec); }
  .tier-btn.active[data-tier="PRO"] { background:var(--accent); }
  .tier-btn.active[data-tier="ULTRA"] { background:var(--gradient-accent); color:#fff; }

  /* ── Visualization Containers ── */
  .viz-section { margin:14px 0 8px; padding:12px; background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); animation:fadeSlideUp var(--dur-norm) var(--ease-spring) both; box-shadow:0 2px 12px rgba(0,0,0,0.3); }
  .viz-header { display:flex; justify-content:space-between; align-items:center; margin-bottom:10px; }
  .viz-title { font-size:10px; font-weight:700; color:var(--accent2); text-transform:uppercase; letter-spacing:.04em; }
  .viz-badge { font-size:7px; font-weight:700; padding:2px 6px; border-radius:10px; letter-spacing:.06em; }
  .viz-badge.pro { background:var(--accent); color:#000; }
  .viz-badge.ultra { background:var(--gradient-accent); color:#fff; }
  .viz-badge.standard { background:var(--text-tri); color:#000; }
  .viz-grid { display:grid; gap:8px; margin-bottom:8px; }
  .viz-grid-2 { grid-template-columns:1fr 1fr; }
  .viz-grid-3 { grid-template-columns:1fr 1fr 1fr; }
  .viz-grid-4 { grid-template-columns:1fr 1fr 1fr 1fr; }
  .viz-card { background:var(--bg); border:1px solid var(--border); border-radius:var(--radius-card); padding:10px; box-shadow:0 1px 6px rgba(0,0,0,0.2); }
  .viz-card-header { font-size:8px; color:var(--text-tri); text-transform:uppercase; letter-spacing:.04em; margin-bottom:4px; }
  .viz-card-value { font-family:var(--font-mono); font-size:16px; font-weight:700; color:var(--text); }
  .viz-card-sub { font-size:9px; color:var(--text-tri); margin-top:2px; }

  /* ── Heat Map Cells ── */
  .hm-cell { padding:8px; border-radius:var(--radius-card); text-align:center; transition:transform var(--dur-fast); }
  .hm-cell:hover { transform:scale(1.03); }
  .hm-cell .hm-name { font-size:9px; font-weight:700; color:rgba(255,255,255,.9); }
  .hm-cell .hm-val { font-family:var(--font-mono); font-size:14px; font-weight:700; color:#fff; margin-top:2px; }

  /* ── Mini Gauge (inline SVG) ── */
  .mini-gauge { text-align:center; }
  .mini-gauge-label { font-size:8px; color:var(--text-tri); text-transform:uppercase; margin-top:-4px; }
  .mini-gauge-value { font-family:var(--font-mono); font-size:15px; font-weight:700; margin-top:-6px; }

  /* ── Progress Ring ── */
  .progress-ring { display:inline-flex; flex-direction:column; align-items:center; }
  .progress-ring svg { transform:rotate(-90deg); }

  /* ── Signal Dot ── */
  .signal-dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:4px; }
  .signal-dot.bull { background:var(--green); box-shadow:0 0 6px var(--green); }
  .signal-dot.bear { background:var(--red); box-shadow:0 0 6px var(--red); }
  .signal-dot.neutral { background:var(--accent2); }

  /* ── Confluence Traffic Light ── */
  .traffic-light { display:flex; flex-direction:column; align-items:center; gap:6px; padding:10px; }
  .tl-lamp { width:32px; height:32px; border-radius:50%; border:2px solid var(--border); display:flex; align-items:center; justify-content:center; font-size:10px; font-weight:700; transition:all var(--dur-norm); }
  .tl-lamp.on { box-shadow:0 0 12px currentColor; }
  .tl-label { font-size:8px; color:var(--text-tri); text-transform:uppercase; letter-spacing:.04em; }

  /* ── Checklist ── */
  .checklist-item { display:flex; align-items:center; gap:8px; padding:6px 0; border-bottom:1px solid var(--border); font-size:11px; }
  .checklist-icon { width:18px; height:18px; border-radius:50%; display:flex; align-items:center; justify-content:center; font-size:10px; flex-shrink:0; }
  .checklist-icon.done { background:var(--green); color:#000; }
  .checklist-icon.todo { background:var(--border); color:var(--text-tri); }

  /* ── Trading Page ── */
  .trading-tab-bar { display:flex; gap:2px; margin-bottom:16px; border-bottom:1px solid var(--border); padding-bottom:8px; }
  .trading-tab { background:none; border:none; border-bottom:2px solid transparent; color:var(--text-tri); padding:8px 20px; font-family:var(--font-body); font-size:11px; font-weight:700; cursor:pointer; text-transform:uppercase; letter-spacing:0.04em; transition:all var(--dur-fast); }
  .trading-tab:hover { color:var(--text-sec); }
  .trading-tab.active { color:var(--accent); border-bottom-color:var(--accent); background:var(--elevated); }
  .algo-banner { display:flex; justify-content:space-between; align-items:center; padding:12px; background:var(--elevated); border:1px solid var(--border); border-radius:var(--radius-card); margin-bottom:16px; }
</style>
</head>
<body>

<!-- Nebula Orbs (only visible in nebula theme) -->
<div class="theme-orb orb-1"></div>
<div class="theme-orb orb-2"></div>

<!-- TOP BAR -->
<div id="topbar">
  <span class="logo">OPENTERMINAL</span>
  <div class="nav-tabs">
    <button class="nav-tab active" data-page="terminal" onclick="navigateTo('terminal')">TERMINAL</button>
    <button class="nav-tab" data-page="trading" onclick="navigateTo('trading')">TRADING</button>
  </div>
  <span class="dot" id="connDot"></span>
  <span id="assetCtx" style="display:none" class="ctx"></span>
  <div class="ticker-tape" id="tickerTape">
    <span style="color:var(--text-tri)">Connecting to market data...</span>
  </div>
  <span style="color:var(--text-tri)" id="clock"></span>
  <button id="themeSwitcher" onclick="cycleTheme()"><span id="themeIcon">&#9728;</span> <span id="themeName">CLASSIC</span></button>
  <div class="tier-toggle" id="mergeTierToggle"><button class="tier-btn active" data-tier="STANDARD" onclick="setMergeTier('STANDARD')">STANDARD</button><button class="tier-btn" data-tier="PRO" onclick="setMergeTier('PRO')">PRO</button><button class="tier-btn" data-tier="ULTRA" onclick="setMergeTier('ULTRA')">ULTRA</button></div>
  <button id="mergeAllBtn" onclick="mergeAll()">&#9889; MERGE ALL</button>
</div>

<!-- TERMINAL PAGE -->
<div id="page-terminal" style="display:flex;flex-direction:column;flex:1;overflow:hidden">
<!-- 4-PANEL GRID -->
<div id="panels">
  <div class="panel active" data-panel="0" onclick="setActive(0)">
    <div class="panel-hdr"><span id="hdr0">HELP</span><div class="panel-hdr-right"><div class="tier-toggle" onclick="event.stopPropagation()"><button class="tier-btn active" data-tier="STANDARD" onclick="setPanelTier(0,'STANDARD')">STANDARD</button><button class="tier-btn" data-tier="PRO" onclick="setPanelTier(0,'PRO')">PRO</button><button class="tier-btn" data-tier="ULTRA" onclick="setPanelTier(0,'ULTRA')">ULTRA</button></div><span class="st on">ACTIVE</span><button class="expand-btn" onclick="event.stopPropagation();toggleFullscreen(0)" title="Fullscreen"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M8 3H5a2 2 0 00-2 2v3m18 0V5a2 2 0 00-2-2h-3m0 18h3a2 2 0 002-2v-3M3 16v3a2 2 0 002 2h3"/></svg></button></div></div>
    <div class="panel-body" id="body0"></div>
  </div>
  <div class="panel" data-panel="1" onclick="setActive(1)">
    <div class="panel-hdr"><span id="hdr1">PANEL 2</span><div class="panel-hdr-right"><div class="tier-toggle" onclick="event.stopPropagation()"><button class="tier-btn active" data-tier="STANDARD" onclick="setPanelTier(1,'STANDARD')">STANDARD</button><button class="tier-btn" data-tier="PRO" onclick="setPanelTier(1,'PRO')">PRO</button><button class="tier-btn" data-tier="ULTRA" onclick="setPanelTier(1,'ULTRA')">ULTRA</button></div><span class="st off">PANEL 2</span><button class="expand-btn" onclick="event.stopPropagation();toggleFullscreen(1)" title="Fullscreen"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M8 3H5a2 2 0 00-2 2v3m18 0V5a2 2 0 00-2-2h-3m0 18h3a2 2 0 002-2v-3M3 16v3a2 2 0 002 2h3"/></svg></button></div></div>
    <div class="panel-body" id="body1"></div>
  </div>
  <div class="panel" data-panel="2" onclick="setActive(2)">
    <div class="panel-hdr"><span id="hdr2">PANEL 3</span><div class="panel-hdr-right"><div class="tier-toggle" onclick="event.stopPropagation()"><button class="tier-btn active" data-tier="STANDARD" onclick="setPanelTier(2,'STANDARD')">STANDARD</button><button class="tier-btn" data-tier="PRO" onclick="setPanelTier(2,'PRO')">PRO</button><button class="tier-btn" data-tier="ULTRA" onclick="setPanelTier(2,'ULTRA')">ULTRA</button></div><span class="st off">PANEL 3</span><button class="expand-btn" onclick="event.stopPropagation();toggleFullscreen(2)" title="Fullscreen"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M8 3H5a2 2 0 00-2 2v3m18 0V5a2 2 0 00-2-2h-3m0 18h3a2 2 0 002-2v-3M3 16v3a2 2 0 002 2h3"/></svg></button></div></div>
    <div class="panel-body" id="body2"></div>
  </div>
  <div class="panel" data-panel="3" onclick="setActive(3)">
    <div class="panel-hdr"><span id="hdr3">PANEL 4</span><div class="panel-hdr-right"><div class="tier-toggle" onclick="event.stopPropagation()"><button class="tier-btn active" data-tier="STANDARD" onclick="setPanelTier(3,'STANDARD')">STANDARD</button><button class="tier-btn" data-tier="PRO" onclick="setPanelTier(3,'PRO')">PRO</button><button class="tier-btn" data-tier="ULTRA" onclick="setPanelTier(3,'ULTRA')">ULTRA</button></div><span class="st off">PANEL 4</span><button class="expand-btn" onclick="event.stopPropagation();toggleFullscreen(3)" title="Fullscreen"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M8 3H5a2 2 0 00-2 2v3m18 0V5a2 2 0 00-2-2h-3m0 18h3a2 2 0 002 2h3"/></svg></button></div></div>
    <div class="panel-body" id="body3"></div>
  </div>
</div>

<!-- COMMAND BAR -->
<div id="cmdbar">
  <span class="pnum" id="pnumLabel">1</span>
  <input id="cmdinput" type="text" placeholder="Enter command... (e.g. AAPL DES)" spellcheck="false" autocomplete="off" autofocus>
  <button id="gobtn" onclick="go()">GO</button>
  <button id="kbbtn" onclick="toggleKB()">KB</button>
</div>
</div><!-- /page-terminal -->

<!-- TRADING PAGE -->
<div id="page-trading" style="display:none;flex:1;overflow:hidden;flex-direction:column">
  <div id="trading-content" style="flex:1;overflow:auto;padding:16px"></div>
</div>

<!-- TRADE MODAL -->
<div id="tradeModal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,.8);z-index:200;align-items:center;justify-content:center">
  <div style="background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-panel);padding:24px;width:400px;backdrop-filter:blur(20px)">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:16px">
      <span id="tradeModalTitle" style="color:var(--accent);font-weight:700;font-size:14px">PLACE TRADE</span>
      <button onclick="closeTradeModal()" style="background:none;border:none;color:var(--text-tri);cursor:pointer;font-size:16px">&times;</button>
    </div>
    <div id="tradeModalBody"></div>
  </div>
</div>

<!-- FULLSCREEN OVERLAY -->
<div id="fsOverlay" onclick="closeFullscreen()"></div>
<div id="fsPanel">
  <div class="fs-hdr">
    <span class="fs-title" id="fsTitle"></span>
    <button class="fs-close" onclick="closeFullscreen()"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" width="14" height="14"><path d="M18 6L6 18M6 6l12 12"/></svg> ESC</button>
  </div>
  <div class="fs-body" id="fsBody"></div>
</div>

<!-- KEYBOARD OVERLAY -->
<div id="kboverlay" onclick="if(event.target===this)toggleKB()">
  <div id="kbpanel">
    <div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:12px">
      <span style="color:var(--accent);font-weight:700;font-size:13px">KEYBOARD SHORTCUTS</span>
      <button onclick="toggleKB()" style="background:none;border:none;color:var(--text-tri);font-size:14px;cursor:pointer">ESC</button>
    </div>
    <div class="keysection">
      <div class="title">Sector Keys (Yellow) — F5-F10</div>
      <div class="keyrow">
        <button class="key key-y" onclick="setCtx('GOVT')">GOVT</button>
        <button class="key key-y" onclick="setCtx('CORP')">CORP</button>
        <button class="key key-y" onclick="setCtx('EQUITY')">EQUITY</button>
        <button class="key key-y" onclick="setCtx('CMDTY')">CMDTY</button>
        <button class="key key-y" onclick="setCtx('INDEX')">INDEX</button>
        <button class="key key-y" onclick="setCtx('CURNCY')">CURNCY</button>
        <button class="key key-y" onclick="setCtx('MTGE')">MTGE</button>
        <button class="key key-y" onclick="setCtx('MUNI')">MUNI</button>
        <button class="key key-y" onclick="setCtx('PFD')">PFD</button>
        <button class="key key-y" onclick="setCtx('M-MKT')">M-MKT</button>
      </div>
    </div>
    <div class="keysection">
      <div class="title">Action Keys (Green)</div>
      <div class="keyrow">
        <button class="key key-g" onclick="go()">GO</button>
        <button class="key key-g" onclick="execCmd('HELP')">MENU</button>
        <button class="key key-g" onclick="execCmd('HELP')">HELP</button>
        <button class="key key-g" onclick="mergeAll()">MERGE ALL</button>
      </div>
    </div>
    <div class="keysection">
      <div class="title">Control Keys (Red)</div>
      <div class="keyrow">
        <button class="key key-r" onclick="setCtx(null)">CANCEL</button>
      </div>
    </div>
    <div style="margin-top:12px;color:var(--text-tri);font-size:10px">F1=Keyboard | F2=Merge All | F5-F10=Sectors | Ctrl+1-4=Panels | Esc=Close</div>
  </div>
</div>

<script>
// ── State ──
let activePanel = 0;
let history = [];
let histIdx = -1;
let assetClass = null;
let fsOpen = false;
let fsPanelIdx = -1;
let panelState = [{view:null,data:null,ticker:null},{view:null,data:null,ticker:null},{view:null,data:null,ticker:null},{view:null,data:null,ticker:null}];
let panelTier = ['STANDARD','STANDARD','STANDARD','STANDARD'];
let mergeTier = 'STANDARD';

function setPanelTier(idx, tier) {
  panelTier[idx] = tier;
  // Update toggle buttons
  const panel = document.querySelectorAll('.panel')[idx];
  if(panel) {
    panel.querySelectorAll('.tier-btn').forEach(b => {
      b.classList.toggle('active', b.dataset.tier === tier);
    });
  }
  // Re-run command if panel has data (with smooth transition)
  const st = panelState[idx];
  if(st && st.ticker) {
    const body = document.getElementById('body'+idx);
    if(body) body.classList.add('reloading');
    const prevActive = activePanel;
    activePanel = idx;
    execCmd(st.ticker);
    activePanel = prevActive;
  }
}

function setMergeTier(tier) {
  mergeTier = tier;
  document.querySelectorAll('#mergeTierToggle .tier-btn').forEach(b => {
    b.classList.toggle('active', b.dataset.tier === tier);
  });
}

// ── Theme System ──
const THEMES = ['default','aurora','obsidian','nebula'];
const THEME_LABELS = {default:'CLASSIC',aurora:'AURORA',obsidian:'OBSIDIAN',nebula:'NEBULA'};
const THEME_ICONS = {default:'\u2600',aurora:'\u2728',obsidian:'\u25C6',nebula:'\u2B50'};
function setTheme(theme) {
  document.body.className = theme==='default'?'':'theme-'+theme;
  document.getElementById('themeName').textContent = THEME_LABELS[theme]||theme;
  document.getElementById('themeIcon').textContent = THEME_ICONS[theme]||'';
  localStorage.setItem('ot-theme',theme);
}
function cycleTheme() {
  const cur = localStorage.getItem('ot-theme')||'default';
  const idx = THEMES.indexOf(cur);
  setTheme(THEMES[(idx+1)%THEMES.length]);
}
(function(){const saved=localStorage.getItem('ot-theme')||'default';setTheme(saved);})();

// ── Panel management ──
function setActive(n) {
  document.querySelectorAll('.panel').forEach((p,i) => {
    p.classList.toggle('active', i===n);
    p.querySelector('.st').className = 'st '+(i===n?'on':'off');
    p.querySelector('.st').textContent = i===n?'ACTIVE':'PANEL '+(i+1);
  });
  activePanel = n;
  document.getElementById('pnumLabel').textContent = n+1;
  document.getElementById('cmdinput').focus();
}

// ── Asset class context ──
function setCtx(c) {
  assetClass = c;
  const el = document.getElementById('assetCtx');
  if(c) { el.textContent=c; el.style.display=''; }
  else { el.style.display='none'; }
  document.getElementById('kboverlay').classList.remove('show');
  document.getElementById('cmdinput').focus();
}

// ── Keyboard overlay ──
function toggleKB() {
  document.getElementById('kboverlay').classList.toggle('show');
}

// ── Execute command ──
async function go() {
  const input = document.getElementById('cmdinput');
  const raw = input.value.trim();
  if(!raw) return;
  input.value = '';
  history.unshift(raw); histIdx=-1;
  await execCmd(raw);
}

async function execCmd(raw) {
  const body = document.getElementById('body'+activePanel);
  const hdr = document.getElementById('hdr'+activePanel);
  const isHeavy = /^[A-Z\s]*\b(DEEP|ANALYZE)\b/i.test(raw) || /^\s*\w+\s*$/i.test(raw);
  body.innerHTML = '<div class="loading"><span>'+(isHeavy?'Running analysis...':'Loading...')+'</span></div>';
  hdr.textContent = raw.toUpperCase();

  const controller = new AbortController();
  const timeout = setTimeout(()=>controller.abort(), 90000);
  try {
    const tier = panelTier[activePanel] || 'STANDARD';
    const resp = await fetch('/api/command', {
      method:'POST', headers:{'Content-Type':'application/json'},
      body: JSON.stringify({input: raw, tier: tier}),
      signal: controller.signal
    });
    clearTimeout(timeout);
    const result = await resp.json();
    if(!resp.ok) throw new Error(result.detail || 'Command failed');
    if(result.error) throw new Error(result.error);
    hdr.textContent = (result.ticker||'')+' '+result.command;
    renderView(body, result.view, result.data, result.ticker);
  } catch(e) {
    clearTimeout(timeout);
    body.innerHTML = e.name==='AbortError'
      ?'<div style="color:var(--red);padding:12px"><b>TIMEOUT:</b> Analysis took too long. Try again or use a simpler command.</div>'
      :'<div style="color:var(--red);padding:12px"><b>ERROR:</b> '+esc(e.message)+'</div>';
  }
}

// ── Render views ──
function renderView(el, view, data, ticker) {
  // Track state for fullscreen
  const pid = parseInt(el.id.replace('body',''));
  if(!isNaN(pid)&&pid<4) panelState[pid]={view,data,ticker};

  const renderers = {
    CompanyOverview: renderDES,
    FinancialStatements: renderFA,
    RelativeValue: renderRV,
    EarningsEstimates: renderEE,
    AnalystRatings: renderANR,
    SupplyChain: renderSPLC,
    WACCCalculator: renderWACC,
    CreditRatings: renderCRPR,
    PriceChart: renderGP,
    VolSurface: renderOVDV,
    HeatMap: renderIMAP,
    GlobalMarket: renderGMM,
    SovereignDebt: renderSOVM,
    PredictionMarket: renderWSL,
    PortfolioView: renderPORT,
    EquityScreener: renderEQS,
    Backtester: renderBTST,
    Dine: renderDINE,
    Posh: renderPOSH,
    Help: renderHELP,
    FullAnalysis: renderANALYZE,
    Comparison: renderCOMPARE,
    InsiderTrading: renderINSIDER,
    PatternRecognition: renderPATTERN,
    DeepView: renderDEEP,
    error: (el,d)=>{ el.innerHTML='<div style="color:var(--red)">'+esc(JSON.stringify(d))+'</div>'; },
  };
  const fn = renderers[view];
  if(fn) fn(el, data, ticker);
  else el.innerHTML = '<div style="color:var(--text-tri)">Unknown view: '+esc(view)+'</div>';
}

function esc(s) { const d=document.createElement('div'); d.textContent=s||''; return d.innerHTML; }
function fmt(n,d=2) { return n==null?'—':Number(n).toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d}); }
function fmtC(n) { return n==null?'—':'$'+fmt(n); }
function fmtK(n) { if(n==null)return'—'; const a=Math.abs(n); if(a>=1e12)return(n/1e12).toFixed(2)+'T'; if(a>=1e9)return(n/1e9).toFixed(2)+'B'; if(a>=1e6)return(n/1e6).toFixed(2)+'M'; return fmt(n); }
function cc(n) { return n>0?'pos':n<0?'neg':''; }

function mbox(label,value) { return '<div class="mbox"><div class="lbl">'+esc(label)+'</div><div class="val">'+esc(String(value||'—'))+'</div></div>'; }

// ── Plotly Theme Helper ──
function hexToRgba(hex,alpha){
  hex=hex.replace('#','');
  if(hex.length===3)hex=hex[0]+hex[0]+hex[1]+hex[1]+hex[2]+hex[2];
  return 'rgba('+parseInt(hex.slice(0,2),16)+','+parseInt(hex.slice(2,4),16)+','+parseInt(hex.slice(4,6),16)+','+alpha+')';
}
function getPlotlyTheme() {
  const s=getComputedStyle(document.documentElement);
  return {
    paper_bgcolor:s.getPropertyValue('--surface').trim()||'#111',
    plot_bgcolor:s.getPropertyValue('--bg').trim()||'#0a0a0a',
    font:{family:s.getPropertyValue('--font-mono').trim()||'monospace',size:10,color:s.getPropertyValue('--text').trim()||'#e0e0e0'},
    gridcolor:s.getPropertyValue('--border').trim()||'#2a2a2a',
    green:s.getPropertyValue('--green').trim()||'#00c853',
    red:s.getPropertyValue('--red').trim()||'#ff1744',
    blue:s.getPropertyValue('--blue').trim()||'#448aff',
    cyan:s.getPropertyValue('--cyan').trim()||'#00e5ff',
    accent:s.getPropertyValue('--accent').trim()||'#ff8c00',
    accent2:s.getPropertyValue('--accent2').trim()||'#ffb347',
    text_sec:s.getPropertyValue('--text-sec').trim()||'#999',
    text_tri:s.getPropertyValue('--text-tri').trim()||'#666',
    violet:s.getPropertyValue('--violet').trim()||'#8b5cf6',
  };
}

function getChartLayout(pt,opts={}){
  const lo={paper_bgcolor:pt.paper_bgcolor,plot_bgcolor:pt.plot_bgcolor,font:{...pt.font,size:opts.fontSize||11},margin:opts.margin||{t:40,r:20,b:40,l:60},height:opts.height||280};
  if(opts.title)lo.title={text:opts.title,font:{size:12,color:pt.font.color,family:pt.font.family},x:0.01,xanchor:'left'};
  lo.xaxis={gridcolor:hexToRgba(pt.gridcolor,0.5),tickfont:{size:9},linecolor:pt.gridcolor,zeroline:false,...(opts.xaxis||{})};
  if(opts.xTitle)lo.xaxis.title={text:opts.xTitle,font:{size:10}};
  lo.yaxis={gridcolor:hexToRgba(pt.gridcolor,0.5),tickfont:{size:9},linecolor:pt.gridcolor,zeroline:false,...(opts.yaxis||{})};
  if(opts.yTitle)lo.yaxis.title={text:opts.yTitle,font:{size:10}};
  if(opts.extra)Object.assign(lo,opts.extra);
  return lo;
}

// ── DES ──
function renderDES(el,d,t) {
  const p=d.profile||{}, m=d.metrics||{};
  el.innerHTML = '<div style="margin-bottom:8px"><div style="color:var(--accent);font-size:16px;font-weight:700">'+(esc(p.name)||esc(t))+'</div>'
    +'<div style="color:var(--text-tri);font-size:11px">'+(esc(p.exchange)||'')+' | '+(esc(p.sector)||'')+' | '+(esc(p.industry)||'')+'</div></div>'
    +'<div class="metrics">'
    +mbox('Price',fmtC(p.price||m.price))+mbox('Market Cap',fmtK(p.market_cap||m.market_cap))+mbox('P/E',fmt(m.pe_ratio))+mbox('EPS',fmtC(m.eps))
    +mbox('Beta',fmt(m.beta))+mbox('52W High',fmtC(p.year_high||m.year_high))+mbox('52W Low',fmtC(p.year_low||m.year_low))+mbox('Div Yield',m.dividend_yield!=null?(m.dividend_yield*100).toFixed(2)+'%':'—')
    +'</div>'
    +(p.description?'<div style="color:var(--accent);font-size:10px;font-weight:700;margin-bottom:4px">DESCRIPTION</div><div style="color:var(--text);opacity:.8;font-size:11px;line-height:1.5">'+esc(p.description)+'</div>':'');
}

// ── FA ──
function renderFA(el,d,t) {
  let h = '<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(t)+' — Financial Analysis</div>';
  ['income_statement','balance_sheet','cash_flow','ratios'].forEach(key => {
    const rows=d[key]||[]; if(!rows.length)return;
    const skip=new Set(['index','symbol','cik','filing_date','accepted_date']);
    const cols=Object.keys(rows[0]).filter(k=>!skip.has(k)&&rows[0][k]!=null).slice(0,15);
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 4px;text-transform:uppercase">'+key.replace(/_/g,' ')+'</div>';
    h+='<div style="overflow-x:auto"><table class="bb-table"><thead><tr><th>Metric</th>';
    rows.forEach((r,i)=>{ h+='<th>'+(esc(r.period||r.fiscal_year)||('Y'+(i+1)))+'</th>'; });
    h+='</tr></thead><tbody>';
    cols.forEach(c=>{
      h+='<tr><td style="color:var(--text-tri);white-space:nowrap">'+esc(c.replace(/_/g,' '))+'</td>';
      rows.forEach(r=>{ h+='<td style="text-align:right;font-family:var(--font-mono)">'+(typeof r[c]==='number'?fmtK(r[c]):esc(String(r[c]||'')))+'</td>'; });
      h+='</tr>';
    });
    h+='</tbody></table></div>';
  });
  el.innerHTML=h;
}

// ── RV ──
function renderRV(el,d,t) {
  const peers=d.peers||[];
  const metrics=['pe_ratio','price_to_book','ev_to_ebitda','profit_margin','return_on_equity','market_cap'];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+(esc(d.target)||esc(t))+' — Relative Valuation</div>';
  h+='<table class="bb-table"><thead><tr><th>Symbol</th>';
  metrics.forEach(m=>h+='<th>'+esc(m.replace(/_/g,' '))+'</th>');
  h+='</tr></thead><tbody>';
  peers.forEach(p=>{
    const isTarget=p.symbol===d.target;
    h+='<tr style="'+(isTarget?'background:rgba(255,140,0,.1)':'')+'"><td style="color:var(--accent2);font-weight:700">'+esc(p.symbol||'')+'</td>';
    metrics.forEach(m=>h+='<td style="text-align:right;font-family:var(--font-mono)">'+(m==='market_cap'?fmtK(p[m]):fmt(p[m]))+'</td>');
    h+='</tr>';
  });
  h+='</tbody></table>';
  el.innerHTML=h;
}

// ── EE ──
function renderEE(el,d,t) {
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(t)+' — Earnings Estimates</div>';
  const con=d.consensus||[];
  if(con.length) {
    h+='<table class="bb-table"><thead><tr><th>Period</th><th>EPS Est</th><th>Analysts</th><th>High</th><th>Low</th></tr></thead><tbody>';
    con.forEach(c=>{ h+='<tr><td>'+esc(c.period||c.fiscal_period||'')+'</td><td style="font-family:var(--font-mono)">'+fmtC(c.estimated_eps||c.eps_consensus)+'</td><td style="color:var(--text-tri)">'+(c.number_of_analysts||'')+'</td><td class="pos" style="font-family:var(--font-mono)">'+fmtC(c.eps_high||c.high)+'</td><td class="neg" style="font-family:var(--font-mono)">'+fmtC(c.eps_low||c.low)+'</td></tr>'; });
    h+='</tbody></table>';
  }
  el.innerHTML=h||'<div style="color:var(--text-tri)">No estimates data available.</div>';
}

// ── ANR ──
function renderANR(el,d,t) {
  const recs=d.recommendations||[];
  let buy=0,hold=0,sell=0;
  recs.forEach(r=>{const rt=(r.rating||r.recommendation||'').toLowerCase();if(rt.includes('buy'))buy++;else if(rt.includes('sell'))sell++;else hold++;});
  const total=buy+hold+sell;
  const score=total>0?((buy*4.5+hold*3+sell*1.5)/total):0;
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(t)+' — Analyst Recommendations</div>';
  h+='<div style="display:flex;align-items:center;gap:24px;margin-bottom:12px"><div style="text-align:center"><div style="font-size:32px;font-weight:700;color:var(--accent2)">'+score.toFixed(1)+'</div><div style="color:var(--text-tri);font-size:10px">/ 5.0</div></div>';
  h+='<div style="flex:1">'+ratingBar('Buy',buy,total,'var(--green)')+ratingBar('Hold',hold,total,'var(--accent2)')+ratingBar('Sell',sell,total,'var(--red)')+'</div></div>';
  if(recs.length){
    h+='<table class="bb-table"><thead><tr><th>Firm</th><th>Rating</th><th>Target</th><th>Date</th></tr></thead><tbody>';
    recs.slice(0,25).forEach(r=>{
      const rat=(r.rating||r.recommendation||'');
      const col=rat.toLowerCase().includes('buy')?'var(--green)':rat.toLowerCase().includes('sell')?'var(--red)':'var(--accent2)';
      h+='<tr><td>'+esc(r.analyst_name||r.firm||'')+'</td><td style="color:'+col+'">'+esc(rat)+'</td><td style="font-family:var(--font-mono)">'+fmtC(r.price_target||r.target_price)+'</td><td style="color:var(--text-tri)">'+esc(r.date||r.published_date||'')+'</td></tr>';
    });
    h+='</tbody></table>';
  }
  el.innerHTML=h;
}
function ratingBar(label,count,total,color) {
  const pct=total>0?(count/total*100):0;
  return '<div style="display:flex;align-items:center;gap:8px;margin-bottom:4px"><span style="color:var(--text-tri);width:40px;font-size:10px">'+label+'</span><div style="flex:1;height:12px;background:var(--bg);border-radius:3px;overflow:hidden"><div style="height:100%;width:'+pct+'%;background:'+color+';border-radius:3px"></div></div><span style="width:20px;text-align:right;font-size:10px">'+count+'</span></div>';
}

// ── SPLC ──
function renderSPLC(el,d,t) {
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(d.ticker||t)+' — Supply Chain</div>';
  const geo=d.geographic_revenue||[], prod=d.product_segments||[];
  h+='<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px">';
  h+='<div><div style="color:var(--accent2);font-size:10px;font-weight:700;margin-bottom:4px">GEOGRAPHIC REVENUE</div>';
  if(geo.length){ h+='<table class="bb-table"><thead><tr><th>Region</th><th>Revenue</th></tr></thead><tbody>'; geo.forEach(g=>{h+='<tr><td>'+esc(g.region||g.geographic_segment||'')+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmtK(g.revenue||g.value)+'</td></tr>';}); h+='</tbody></table>'; }
  else h+='<div style="color:var(--text-tri)">No data</div>';
  h+='</div><div><div style="color:var(--accent2);font-size:10px;font-weight:700;margin-bottom:4px">PRODUCT SEGMENTS</div>';
  if(prod.length){ h+='<table class="bb-table"><thead><tr><th>Segment</th><th>Revenue</th></tr></thead><tbody>'; prod.forEach(p=>{h+='<tr><td>'+esc(p.segment||p.product_segment||'')+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmtK(p.revenue||p.value)+'</td></tr>';}); h+='</tbody></table>'; }
  else h+='<div style="color:var(--text-tri)">No data</div>';
  h+='</div></div>';
  el.innerHTML=h;
}

// ── WACC ──
function renderWACC(el,d) {
  el.innerHTML='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(d.ticker)+' — WACC</div>'
    +'<div style="text-align:center;margin:16px 0"><div style="font-size:42px;font-weight:700;color:var(--accent2)">'+d.wacc+'%</div><div style="color:var(--text-tri)">Weighted Average Cost of Capital</div></div>'
    +'<div class="metrics" style="grid-template-columns:repeat(3,1fr)">'
    +mbox('Cost of Equity',d.cost_of_equity+'%')+mbox('Cost of Debt',d.cost_of_debt+'%')+mbox('Tax Rate',d.tax_rate+'%')
    +mbox('Equity Weight',d.weight_equity+'%')+mbox('Debt Weight',d.weight_debt+'%')+mbox('Beta',fmt(d.beta))
    +'</div>';
}

// ── CRPR ──
function renderCRPR(el,d,t) {
  const cm=d.credit_metrics||{};
  el.innerHTML='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(d.ticker||t)+' — Credit Risk</div>'
    +'<div class="metrics" style="grid-template-columns:repeat(3,1fr)">'
    +mbox('Debt/Equity',fmt(cm.debt_to_equity))+mbox('Interest Coverage',fmt(cm.interest_coverage))+mbox('Current Ratio',fmt(cm.current_ratio))
    +mbox('Quick Ratio',fmt(cm.quick_ratio))+mbox('Debt/Assets',fmt(cm.debt_to_assets))
    +'</div>';
}

// ── GP (Price Chart) ──
function renderGP(el,d,t) {
  if(!d||!d.ohlcv||!d.ohlcv.length){el.innerHTML='<div style="color:var(--text-tri)">No price data</div>';return;}
  const pid=parseInt(el.id.replace('body',''))||activePanel;
  el.innerHTML='<div id="chart'+pid+'" style="width:100%;height:100%"></div>';
  const ohlcv=d.ohlcv;
  const pt=getPlotlyTheme();
  const traces=[{type:'candlestick',x:ohlcv.map(r=>r.date),open:ohlcv.map(r=>r.open),high:ohlcv.map(r=>r.high),low:ohlcv.map(r=>r.low),close:ohlcv.map(r=>r.close),increasing:{line:{color:pt.green}},decreasing:{line:{color:pt.red}},name:t||''}];
  const ind=d.indicators||{};
  if(ind.sma50) traces.push({type:'scatter',mode:'lines',x:ind.sma50.map(r=>r.date),y:ind.sma50.map(r=>r.sma_50||r.value),line:{color:pt.blue,width:1},name:'SMA50'});
  if(ind.sma200) traces.push({type:'scatter',mode:'lines',x:ind.sma200.map(r=>r.date),y:ind.sma200.map(r=>r.sma_200||r.value),line:{color:pt.accent,width:1},name:'SMA200'});
  const layout=getChartLayout(pt,{title:'Price Action — '+(t||''),height:300,margin:{t:40,r:10,b:30,l:50},xaxis:{rangeslider:{visible:false}},extra:{showlegend:true,legend:{x:0,y:1,bgcolor:'rgba(0,0,0,0)'}}});
  setTimeout(()=>Plotly.newPlot('chart'+pid,traces,layout,{responsive:true}),50);
}

// ── OVDV (Vol Surface) ──
function renderOVDV(el,d,t) {
  if(!d||!d.surface||!d.surface.length){el.innerHTML='<div style="color:var(--text-tri)">No options data for vol surface</div>';return;}
  const pid=parseInt(el.id.replace('body',''))||activePanel;
  el.innerHTML='<div id="vol'+pid+'" style="width:100%;height:100%"></div>';
  const s=d.surface;
  const exps=[...new Set(s.map(p=>p.expiration))].sort();
  const strikes=[...new Set(s.map(p=>p.strike))].sort((a,b)=>a-b);
  const z=exps.map(e=>strikes.map(k=>{const pt=s.find(p=>p.expiration===e&&p.strike===k);return pt?pt.implied_volatility*100:null;}));
  const pt=getPlotlyTheme();
  const trace={type:'surface',x:strikes,y:exps.map((_,i)=>i),z:z,colorscale:[[0,pt.plot_bgcolor],[.25,pt.blue],[.5,pt.green],[.75,pt.accent],[1,pt.red]],hovertemplate:'Strike: %{x}<br>IV: %{z:.1f}%<extra></extra>'};
  const layout={paper_bgcolor:pt.paper_bgcolor,font:{...pt.font,size:11},title:{text:'Implied Volatility Surface',font:{size:12,color:pt.font.color},x:0.01,xanchor:'left'},scene:{xaxis:{title:'Strike',gridcolor:pt.gridcolor},yaxis:{title:'Expiry',gridcolor:pt.gridcolor},zaxis:{title:'IV%',gridcolor:pt.gridcolor},bgcolor:pt.plot_bgcolor},margin:{t:40,r:0,b:0,l:0}};
  setTimeout(()=>Plotly.newPlot('vol'+pid,[trace],layout,{responsive:true}),50);
}

// ── IMAP (Sector Heat Map — Treemap) ──
function renderIMAP(el,d) {
  const sectors=d.sectors||[];
  if(!sectors.length){el.innerHTML='<div style="color:var(--text-tri)">No sector data</div>';return;}
  const pt=getPlotlyTheme();
  let h='<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:8px">';
  h+='<div style="color:var(--accent);font-weight:700">Intraday Market Map — S&P 500 Sectors</div>';
  h+='<div style="display:flex;gap:12px;align-items:center;font-size:10px">';
  h+='<span style="color:var(--text-tri)">Color = Performance</span>';
  h+='<span style="display:inline-flex;align-items:center;gap:3px"><span style="display:inline-block;width:10px;height:10px;background:'+pt.red+';border-radius:2px"></span><span style="color:var(--text-tri)">Down</span></span>';
  h+='<span style="display:inline-flex;align-items:center;gap:3px"><span style="display:inline-block;width:10px;height:10px;background:'+pt.green+';border-radius:2px"></span><span style="color:var(--text-tri)">Up</span></span>';
  h+='</div></div>';
  const pid=parseInt(el.id.replace('body',''))||activePanel;
  h+='<div id="imapTreemap'+pid+'" style="width:100%;height:calc(100% - 36px);min-height:320px"></div>';
  el.innerHTML=h;
  setTimeout(()=>{
    const labels=sectors.map(s=>s.sector);
    const parents=sectors.map(()=>'');
    const values=sectors.map(s=>s.weight||1);
    const text=sectors.map(s=>s.etf+'<br>'+(s.change_percent>0?'+':'')+s.change_percent.toFixed(2)+'%');
    const colors=sectors.map(s=>{
      const c=s.change_percent||0;
      const intensity=Math.min(Math.abs(c)/2.5,1);
      return c>=0?hexToRgba(pt.green,0.25+intensity*0.6):hexToRgba(pt.red,0.25+intensity*0.6);
    });
    const hoverText=sectors.map(s=>'<b>'+s.sector+'</b><br>ETF: '+s.etf+'<br>Weight: '+s.weight+'%<br>Change: '+(s.change_percent>0?'+':'')+s.change_percent.toFixed(2)+'%<br>Price: $'+s.price.toFixed(2)+(s.week_change!=null?'<br>Week: '+(s.week_change>0?'+':'')+s.week_change.toFixed(2)+'%':''));
    Plotly.newPlot('imapTreemap'+pid,[{type:'treemap',labels:labels,parents:parents,values:values,text:text,textinfo:'label+text',hovertext:hoverText,hoverinfo:'text',marker:{colors:colors,line:{width:2,color:pt.plot_bgcolor}},textfont:{family:pt.font.family,size:13,color:'#fff'},pathbar:{visible:false}}],{paper_bgcolor:pt.paper_bgcolor,font:pt.font,margin:{t:5,r:5,b:5,l:5}},{responsive:true});
  },50);
}

// ── GMM ──
function renderGMM(el,d) {
  const cats=[['equities','EQUITIES'],['currencies','CURRENCIES'],['commodities','COMMODITIES'],['bonds','BONDS'],['crypto','CRYPTO']];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">Global Market Monitor</div>';
  cats.forEach(([key,label])=>{
    const items=d[key]||[]; if(!items.length)return;
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 4px">'+label+'</div>';
    h+='<table class="bb-table"><thead><tr><th>Name</th><th>Symbol</th><th style="text-align:right">Price</th><th style="text-align:right">Chg%</th></tr></thead><tbody>';
    items.forEach(i=>{
      h+='<tr><td>'+esc(i.name)+'</td><td style="color:var(--cyan)">'+esc(i.symbol)+'</td><td style="text-align:right;font-family:var(--font-mono)">'+(i.price!=null?fmt(i.price):'—')+'</td><td style="text-align:right;font-family:var(--font-mono)" class="'+cc(i.change_percent)+'">'+(i.change_percent!=null?((i.change_percent>0?'+':'')+fmt(i.change_percent)+'%'):'—')+'</td></tr>';
    });
    h+='</tbody></table>';
  });
  el.innerHTML=h;
}

// ── SOVM ──
function renderSOVM(el,d) {
  const yc=d.yield_curve||{}, mats=d.maturities||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">Sovereign Debt Monitor — US</div>';
  h+='<div style="display:flex;gap:8px;margin-bottom:12px">';
  mats.forEach(m=>{ h+='<div class="mbox" style="min-width:60px;text-align:center"><div class="lbl">'+m+'</div><div class="val" style="color:var(--accent2)">'+(yc[m]!=null?fmt(yc[m])+'%':'—')+'</div></div>'; });
  h+='</div>';
  el.innerHTML=h;
}

// ── WSL PREDICT ──
function renderWSL(el,d) {
  const events=d.events||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">WSL PREDICT — Prediction Markets</div>';
  events.forEach(e=>{
    h+='<div style="background:var(--bg);padding:10px;border-radius:4px;border:1px solid var(--border);margin-bottom:6px"><div style="font-weight:600">'+esc(e.title)+'</div><div style="color:var(--text-tri);font-size:10px;margin-top:2px">'+esc(e.source)+' '+(e.category?'| '+esc(e.category):'')+'</div></div>';
  });
  el.innerHTML=h;
}

// ── PORT ──
function renderPORT(el,d) {
  const perf=d.performance||{}, v=d.var||{};
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">Portfolio Analytics</div>';
  h+='<div class="metrics" style="grid-template-columns:repeat(5,1fr)">';
  h+=mbox('Ann. Return',perf.annual_return+'%')+mbox('Volatility',perf.annual_volatility+'%')+mbox('Sharpe',perf.sharpe_ratio)+mbox('Sortino',perf.sortino_ratio)+mbox('Max DD',perf.max_drawdown+'%');
  h+='</div>';
  const holdings=d.holdings||{};
  h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 4px">HOLDINGS</div><table class="bb-table"><thead><tr><th>Ticker</th><th>Weight</th></tr></thead><tbody>';
  Object.values(holdings).forEach((ho)=>{ h+='<tr><td style="color:var(--cyan);font-weight:700">'+esc(ho.ticker)+'</td><td style="text-align:right;font-family:var(--font-mono)">'+(ho.weight*100).toFixed(1)+'%</td></tr>'; });
  h+='</tbody></table>';
  if(v.var){ h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 4px">VALUE AT RISK</div>'; Object.entries(v.var).forEach(([k,val])=>{ h+='<div style="display:flex;justify-content:space-between;padding:2px 0;border-bottom:1px solid var(--border)"><span style="color:var(--text-tri)">'+k+' VaR</span><span style="color:var(--red);font-family:var(--font-mono)">'+val.var+'%</span></div>'; }); }
  el.innerHTML=h;
}

// ── EQS ──
function renderEQS(el,d) {
  const results=d.results||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:4px">Equity Screener</div>';
  h+='<div style="color:var(--text-tri);font-size:10px;margin-bottom:8px">'+d.total_matches+' matches'+(d.query?' for: <span style="color:var(--accent2)">'+esc(d.query)+'</span>':'')+'</div>';
  if(results.length){
    h+='<table class="bb-table"><thead><tr><th>Symbol</th><th>P/E</th><th>ROE</th><th>Margin</th><th>Mkt Cap</th></tr></thead><tbody>';
    results.slice(0,50).forEach(r=>{h+='<tr><td style="color:var(--accent2);font-weight:700">'+esc(r.symbol||'')+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmt(r.pe_ratio)+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmt(r.return_on_equity)+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmt(r.profit_margin)+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmtK(r.market_cap)+'</td></tr>';});
    h+='</tbody></table>';
  } else { h+='<div style="color:var(--text-tri);text-align:center;padding:24px">Enter criteria: EQS PE &lt; 15 AND ROE &gt; 20 &lt;GO&gt;</div>'; }
  el.innerHTML=h;
}

// ── BTST ──
function renderBTST(el,d) {
  const perf=d.performance||{};
  el.innerHTML='<div style="color:var(--accent);font-weight:700;margin-bottom:4px">'+esc(d.ticker)+' — Backtest: '+esc(d.strategy)+'</div>'
    +'<div style="color:var(--text-tri);font-size:10px;margin-bottom:8px">Optimized: Fast='+d.optimized_params?.fast_period+' Slow='+d.optimized_params?.slow_period+'</div>'
    +'<div class="metrics">'+mbox('Total Return',perf.total_return+'%')+mbox('Sharpe',perf.sharpe_ratio)+mbox('Win Rate',perf.win_rate+'%')+mbox('Trades',perf.num_trades)+'</div>';
}

// ── DINE ──
function renderDINE(el,d) {
  const rests=d.restaurants||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">DINE — Restaurant Reviews</div>';
  rests.forEach(r=>{
    h+='<div style="background:var(--bg);padding:10px;border-radius:4px;border:1px solid var(--border);margin-bottom:6px"><div style="display:flex;justify-content:space-between"><div><div style="color:var(--accent2);font-weight:700">'+esc(r.name)+'</div><div style="color:var(--text-tri);font-size:10px">'+esc(r.city)+' | '+esc(r.cuisine)+' | '+esc(r.price_range)+'</div></div><div style="color:var(--yellow);font-size:18px;font-weight:700">'+r.rating+'</div></div>'+(r.review?'<div style="color:var(--text);opacity:.7;margin-top:6px;font-size:11px;font-style:italic">"'+esc(r.review)+'"</div>':'')+'</div>';
  });
  el.innerHTML=h;
}

// ── POSH ──
function renderPOSH(el,d) {
  const items=d.listings||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">POSH — Marketplace</div>';
  items.forEach(l=>{
    h+='<div style="background:var(--bg);padding:10px;border-radius:4px;border:1px solid var(--border);margin-bottom:6px;display:flex;justify-content:space-between"><div><div style="font-weight:700">'+esc(l.title)+'</div><div style="color:var(--text);opacity:.6;font-size:11px;margin-top:2px">'+esc(l.description)+'</div><div style="color:var(--text-tri);font-size:10px;margin-top:4px">'+esc(l.category)+' | '+esc(l.location)+'</div></div><div style="color:var(--green);font-weight:700;font-size:16px;margin-left:12px">'+fmtC(l.price)+'</div></div>';
  });
  el.innerHTML=h;
}

// ── HELP ──
function renderHELP(el,d) {
  if(!d){el.innerHTML=defaultHelp();return;}
  if(d.mode==='detail'&&d.command){
    const c=d.command;
    el.innerHTML='<div style="color:var(--accent);font-size:16px;font-weight:700;margin-bottom:8px">'+esc(c.name)+'</div><div style="margin-bottom:12px">'+esc(c.description)+'</div><div style="color:var(--text-tri)">Usage: <span style="color:var(--text);font-family:var(--font-mono)">'+esc(c.usage)+'</span></div>';
    return;
  }
  const cmds=d.commands||{};
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">OPENTERMINAL — HELP</div>';
  if(d.quick_start){h+='<div style="margin-bottom:12px">';d.quick_start.forEach(t=>{h+='<div style="color:var(--text);font-size:11px;margin-bottom:2px;padding-left:8px">'+esc(t)+'</div>';});h+='</div>';}
  h+='<table class="bb-table"><thead><tr><th>CMD</th><th>Name</th><th>Usage</th></tr></thead><tbody>';
  Object.entries(cmds).forEach(([k,c])=>{h+='<tr><td style="color:var(--accent2);font-weight:700">'+esc(k)+'</td><td>'+esc(c.name)+'</td><td style="color:var(--text-tri)">'+esc(c.usage)+'</td></tr>';});
  h+='</tbody></table>';
  el.innerHTML=h;
}
// ── ANALYZE (Full 16-Layer Analysis) ──
function renderANALYZE(el,d,t) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:12px">'+esc(d.error)+'</div>';return;}
  const lr=d.layer_results||{}, ai=d.ai_synthesis||{}, db=d.dashboard||lr.dashboard||{};
  const regime=lr.regime_detection||{}, ml=lr.ml_meta_model||{}, heston=lr.heston||{};
  const scenario=lr.scenario_triangle||{}, evt=lr.evt||{}, squeeze=lr.squeeze_sim||{};
  const reflexivity=lr.reflexivity||{}, drift=lr.model_drift||{}, stress=lr.stress_test||{};
  const sim=heston.simulation||{}, sc=scenario.scenarios||{};
  let h='';
  // Verdict banner
  const verdict=db.verdict||'HOLD';
  const vc=verdict.includes('BUY')?'var(--green)':verdict.includes('SELL')?'var(--red)':'var(--accent2)';
  h+='<div style="text-align:center;padding:12px 0;border-bottom:2px solid '+vc+';margin-bottom:12px">';
  h+='<div style="font-size:10px;color:var(--text-tri)">'+esc(t)+' — 16-LAYER QUANTITATIVE ANALYSIS</div>';
  h+='<div style="font-size:28px;font-weight:700;color:'+vc+'">'+esc(verdict)+'</div>';
  h+='<div style="color:var(--text-tri);font-size:11px">Confidence: '+(db.model_confidence!=null?Math.round(db.model_confidence*100):50)+'/100 | Blended Prob: '+Math.round((db.blended_probability||0.5)*100)+'%</div>';
  h+='</div>';

  // AI Analyst Section (3 analysts: Alpha, Beta, Gamma)
  if(ai.mode==='dual'||ai.mode==='single'||ai.mode==='synthetic'){
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin-bottom:6px">AI ANALYSTS</div>';
    if(ai.consensus){
      const cv=ai.consensus.verdict||'';
      const cvc=cv.includes('BUY')?'var(--green)':cv.includes('SELL')?'var(--red)':'var(--accent2)';
      const ag=ai.consensus.agreement||'N/A';
      const agc=ag.includes('STRONG')?'var(--green)':ag.includes('PARTIAL')?'var(--accent2)':'var(--red)';
      h+='<div style="background:var(--bg);padding:10px;border-radius:4px;margin-bottom:8px;border:1px solid '+cvc+';text-align:center">';
      h+='<div style="font-size:9px;color:var(--text-tri);text-transform:uppercase;letter-spacing:.06em">Final Verdict'+(ai.consensus.reviewed_by?' — '+esc(ai.consensus.reviewed_by):'')+'</div>';
      h+='<div style="color:'+cvc+';font-weight:700;font-size:14px;margin:4px 0">'+esc(cv)+'</div>';
      h+='<div style="font-size:10px"><span style="color:'+agc+'">'+esc(ag)+'</span> <span style="color:var(--text-tri)">| Confidence: '+(ai.consensus.confidence||0)+'%</span></div>';
      h+='</div>';
    }
    (ai.analysts||[]).forEach(a=>{
      if(a.error){h+='<div style="color:var(--text-tri);font-size:10px;margin-bottom:4px">'+esc(a.name)+': unavailable</div>';return;}
      const isGamma=a.name&&a.name.includes('Gamma');
      const borderCol=isGamma?'var(--violet)':'var(--cyan)';
      const avc=a.verdict&&a.verdict.includes('BUY')?'var(--green)':a.verdict&&a.verdict.includes('SELL')?'var(--red)':'var(--accent2)';
      h+='<div style="background:var(--bg);padding:10px;border-radius:4px;margin-bottom:6px;border-left:3px solid '+borderCol+'">';
      h+='<div style="display:flex;justify-content:space-between;margin-bottom:4px">';
      h+='<span style="color:'+borderCol+';font-weight:700;font-size:11px">'+esc(a.name)+'</span>';
      h+='<span style="color:'+avc+';font-weight:700">'+esc(a.verdict||'N/A')+' ('+a.confidence+'/100)</span>';
      h+='</div>';
      if(a.text){h+='<div style="color:var(--text);opacity:.8;font-size:10px;max-height:120px;overflow-y:auto;white-space:pre-wrap;line-height:1.5">'+esc(a.text.substring(0,600))+'</div>';}
      h+='</div>';
    });
  } else if(ai.template_text){
    h+='<div style="background:var(--bg);padding:8px;border-radius:4px;margin-bottom:12px;white-space:pre-wrap;font-size:10px;color:var(--text);opacity:.8">'+esc(ai.template_text)+'</div>';
  }

  // Metrics grid
  h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 6px">KEY METRICS</div>';
  h+='<div class="metrics">';
  h+=mbox('Regime',regime.composite_state||'N/A');
  h+=mbox('Hurst',regime.hurst_exponent||'N/A');
  h+=mbox('ML Signal',ml.signal||'N/A');
  h+=mbox('Blended Prob',ml.blended_probability!=null?Math.round(ml.blended_probability*100)+'%':'N/A');
  h+=mbox('30d Median','$'+fmt(sim.median_price||0));
  h+=mbox('5th Pct','$'+fmt(sim['5th_percentile']||0));
  h+=mbox('95th Pct','$'+fmt(sim['95th_percentile']||0));
  h+=mbox('Crisis VaR99',(evt.crisis_adjusted_var_99!=null?fmt(evt.crisis_adjusted_var_99*100):'N/A')+'%');
  h+=mbox('Squeeze Risk',(squeeze.squeeze_instability_index||0)+'/100');
  h+=mbox('Reflexivity',reflexivity.reflexivity_risk_level||'N/A');
  h+=mbox('Confidence',(drift.confidence_tier||'N/A'));
  h+=mbox('Compute',(db.compute_time_seconds||0)+'s');
  h+='</div>';

  // Scenario Triangle
  if(sc.best||sc.base||sc.worst){
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 6px">SCENARIO TRIANGLE</div>';
    h+='<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px">';
    ['best','base','worst'].forEach(k=>{
      const s=sc[k]||{};
      const col=k==='best'?'var(--green)':k==='worst'?'var(--red)':'var(--accent2)';
      h+='<div style="background:var(--bg);padding:8px;border-radius:4px;border-top:2px solid '+col+';text-align:center">';
      h+='<div style="color:'+col+';font-size:10px;font-weight:700;text-transform:uppercase">'+k+'</div>';
      h+='<div style="font-size:16px;font-weight:700;color:var(--text)">$'+fmt(s.price||0)+'</div>';
      h+='<div style="color:var(--text-tri);font-size:10px">'+(s.return_pct||0)+'% | prob: '+Math.round((s.probability||0)*100)+'%</div>';
      h+='</div>';
    });
    h+='</div>';
  }

  // Flags
  const flags=drift.flags||[];
  if(flags.length){
    h+='<div style="color:var(--red);font-size:10px;font-weight:700;margin:8px 0 4px">FLAGS ('+flags.length+')</div>';
    flags.forEach(f=>{h+='<div style="color:var(--red);font-size:10px;padding-left:8px">'+esc(f)+'</div>';});
  }
  h+='<div style="color:var(--text-tri);font-size:9px;margin-top:12px;text-align:center">Layers: '+(db.layers_complete||0)+'/16 complete | All outputs probabilistic, not predictive guarantees</div>';
  el.innerHTML=h;
}

// ── COMPARE ──
function renderCOMPARE(el,d) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:12px">'+esc(d.error)+'</div>';return;}
  const tickers=d.tickers||[], matrix=d.metrics_matrix||{}, rankings=d.rankings||[], alloc=d.allocation||{};
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">CROSS-PANEL COMPARISON</div>';

  // Most bullish banner
  if(d.most_bullish){
    h+='<div style="text-align:center;padding:8px;background:rgba(0,200,83,.1);border:1px solid var(--green);border-radius:4px;margin-bottom:12px">';
    h+='<div style="color:var(--green);font-weight:700;font-size:14px">MOST BULLISH: '+esc(d.most_bullish)+'</div>';
    h+='<div style="color:var(--text-tri);font-size:10px">Composite Score: '+(d.composite_scores||{})[d.most_bullish]+'</div></div>';
  }

  // Rankings
  h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin-bottom:4px">RANKINGS</div>';
  h+='<table class="bb-table"><thead><tr><th>#</th><th>Ticker</th><th>Score</th><th>Regime</th><th>Signal</th><th>Expected Return</th><th>Alloc</th></tr></thead><tbody>';
  rankings.forEach(r=>{
    const m=matrix[r.ticker]||{};
    const sc=r.composite_score;
    const col=sc>60?'var(--green)':sc>40?'var(--accent2)':'var(--red)';
    h+='<tr><td style="color:'+col+';font-weight:700">'+r.rank+'</td><td style="color:var(--cyan);font-weight:700">'+esc(r.ticker)+'</td><td style="font-family:var(--font-mono);color:'+col+'">'+sc+'</td><td>'+esc(m.regime||'')+'</td><td>'+esc(m.ml_signal||'')+'</td><td style="font-family:var(--font-mono)">'+fmt(m.expected_return)+'%</td><td style="font-family:var(--font-mono)">'+fmt(alloc[r.ticker]||0)+'%</td></tr>';
  });
  h+='</tbody></table>';

  // Detailed metrics comparison
  h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:12px 0 4px">DETAILED METRICS</div>';
  const metricLabels=[['blended_probability','Blended Prob%'],['risk_reward','Risk/Reward'],['squeeze_risk','Squeeze Risk'],['worst_case_loss','Worst Loss%'],['hurst','Hurst'],['model_confidence','Model Conf']];
  h+='<table class="bb-table"><thead><tr><th>Metric</th>';
  tickers.forEach(t=>{h+='<th>'+esc(t)+'</th>';});
  h+='</tr></thead><tbody>';
  metricLabels.forEach(([k,label])=>{
    h+='<tr><td style="color:var(--text-tri)">'+esc(label)+'</td>';
    tickers.forEach(t=>{
      const v=(matrix[t]||{})[k];
      h+='<td style="text-align:right;font-family:var(--font-mono)">'+(v!=null?fmt(v):'—')+'</td>';
    });
    h+='</tr>';
  });
  h+='</tbody></table>';

  // AI comparison (3 analysts: Alpha, Beta, Gamma)
  if(d.ai_comparison&&d.ai_comparison.analysts){
    const aic=d.ai_comparison;
    // Consensus banner
    if(aic.consensus){
      const cv=aic.consensus.verdict||'';
      const cvc=cv.includes('BUY')?'var(--green)':cv.includes('SELL')?'var(--red)':'var(--accent2)';
      h+='<div style="text-align:center;padding:10px;background:var(--bg);border:1px solid '+cvc+';border-radius:4px;margin:12px 0 8px">';
      h+='<div style="font-size:9px;color:var(--text-tri);text-transform:uppercase;letter-spacing:.06em">Final Verdict — reviewed by '+(esc(aic.consensus.reviewed_by)||'Consensus')+'</div>';
      h+='<div style="color:'+cvc+';font-weight:700;font-size:16px;margin-top:4px">'+esc(cv)+'</div>';
      if(aic.consensus.confidence)h+='<div style="color:var(--text-tri);font-size:10px">Confidence: '+aic.consensus.confidence+'%</div>';
      h+='</div>';
    }
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 4px">AI CROSS-TICKER ANALYSIS</div>';
    (aic.analysts||[]).forEach(a=>{
      if(a.error)return;
      const isGamma=a.name&&a.name.includes('Gamma');
      const borderCol=isGamma?'var(--violet)':'var(--cyan)';
      const avc=a.verdict&&a.verdict.includes('BUY')?'var(--green)':a.verdict&&a.verdict.includes('SELL')?'var(--red)':'var(--accent2)';
      h+='<div style="background:var(--bg);padding:10px;border-radius:4px;margin-bottom:6px;border-left:3px solid '+borderCol+'">';
      h+='<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:4px">';
      h+='<span style="color:'+borderCol+';font-weight:700;font-size:11px">'+esc(a.name)+'</span>';
      if(a.verdict)h+='<span style="color:'+avc+';font-weight:700;font-size:11px">'+esc(a.verdict)+' ('+a.confidence+'/100)</span>';
      h+='</div>';
      if(a.text){h+='<div style="color:var(--text);opacity:.8;font-size:10px;max-height:120px;overflow-y:auto;white-space:pre-wrap;line-height:1.5">'+esc(a.text.substring(0,600))+'</div>';}
      h+='</div>';
    });
  }
  el.innerHTML=h;
}

// ── INSIDER ──
function renderINSIDER(el,d,t) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:12px">'+esc(d.error)+'</div>';return;}
  const summary=d.summary||{}, txns=d.transactions||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(d.ticker||t)+' — Insider Trading ('+esc(d.period||'')+')</div>';

  // Data unavailable warning
  if(d.data_unavailable||(!txns.length&&(!d.sources||!d.sources.length))){
    h+='<div style="text-align:center;padding:24px 16px;color:var(--accent2)">';
    h+='<div style="font-size:28px;margin-bottom:8px">&#9888;</div>';
    h+='<div style="font-weight:700;font-size:12px;margin-bottom:4px">INSIDER DATA UNAVAILABLE</div>';
    h+='<div style="color:var(--text-tri);font-size:10px">'+(d.message||'No insider trading data available from SEC EDGAR, OpenInsider, or FMP for this ticker.')+'</div>';
    h+='</div>';
    el.innerHTML=h;return;
  }

  // Summary metrics
  const sentCol=summary.sentiment_score>60?'var(--green)':summary.sentiment_score>40?'var(--accent2)':'var(--red)';
  h+='<div class="metrics">';
  h+=mbox('Sentiment',summary.sentiment_label||'N/A');
  h+='<div class="mbox"><div class="lbl">Score</div><div class="val" style="color:'+sentCol+'">'+(summary.sentiment_score||0)+'/100</div></div>';
  h+=mbox('Net Buys',summary.total_buys||0);
  h+=mbox('Net Sells',summary.total_sells||0);
  h+=mbox('Buy Value','$'+fmtK(summary.total_buy_value||0));
  h+=mbox('Sell Value','$'+fmtK(summary.total_sell_value||0));
  h+=mbox('Net Value','$'+fmtK(summary.net_value||0));
  h+=mbox('Significant',summary.significant_transactions||0);
  h+='</div>';

  // Data source badge
  if(d.sources&&d.sources.length){
    h+='<div style="margin:4px 0 8px;display:flex;gap:4px;flex-wrap:wrap">';
    d.sources.forEach(s=>{h+='<span style="background:rgba(0,255,136,.15);color:var(--green);font-size:9px;padding:2px 6px;border-radius:3px;font-weight:700">LIVE: '+esc(s)+'</span>';});
    h+='</div>';
  }

  // Transactions table
  if(txns.length){
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin:8px 0 4px">RECENT TRANSACTIONS</div>';
    h+='<table class="bb-table"><thead><tr><th>Date</th><th>Insider</th><th>Title</th><th>Type</th><th>Shares</th><th>Price</th><th>Value</th></tr></thead><tbody>';
    txns.slice(0,20).forEach(tx=>{
      const tc=tx.transaction_type==='Buy'?'var(--green)':'var(--red)';
      const bg=tx.is_significant?'background:rgba(255,140,0,.08)':'';
      h+='<tr style="'+bg+'"><td style="color:var(--text-tri)">'+esc(tx.transaction_date||'')+'</td><td>'+esc(tx.insider_name||'')+'</td><td style="color:var(--text-tri);font-size:10px">'+esc(tx.title||'')+'</td><td style="color:'+tc+';font-weight:700">'+esc(tx.transaction_type||'')+'</td><td style="text-align:right;font-family:var(--font-mono)">'+fmtK(tx.shares)+'</td><td style="text-align:right;font-family:var(--font-mono)">$'+fmt(tx.price)+'</td><td style="text-align:right;font-family:var(--font-mono)">$'+fmtK(tx.value)+'</td></tr>';
    });
    h+='</tbody></table>';
  }
  h+='<div style="color:var(--text-tri);font-size:9px;margin-top:8px">Sources: '+(d.sources||[]).join(', ')+'</div>';
  el.innerHTML=h;
}

// ── PATTERN ──
function renderPATTERN(el,d,t) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:12px">'+esc(d.error)+'</div>';return;}
  const patterns=d.patterns_detected||[];
  let h='<div style="color:var(--accent);font-weight:700;margin-bottom:8px">'+esc(d.ticker||t)+' — Pattern Recognition</div>';

  // Data unavailable warning
  if(d.data_unavailable&&!patterns.length){
    h+='<div style="text-align:center;padding:24px 16px;color:var(--accent2)">';
    h+='<div style="font-size:28px;margin-bottom:8px">&#128270;</div>';
    h+='<div style="font-weight:700;font-size:12px;margin-bottom:4px">NO PATTERNS DETECTED</div>';
    h+='<div style="color:var(--text-tri);font-size:10px">'+(d.message||'No significant chart patterns found in the current price data.')+'</div>';
    h+='</div>';
    el.innerHTML=h;return;
  }

  // Technical score
  const tsc=d.technical_score||50;
  const tCol=tsc>60?'var(--green)':tsc>40?'var(--accent2)':'var(--red)';
  h+='<div style="text-align:center;margin-bottom:12px"><div style="font-size:36px;font-weight:700;color:'+tCol+'">'+tsc+'</div>';
  h+='<div style="color:var(--text-tri);font-size:10px">Technical Score | Trend: <span style="color:'+tCol+';font-weight:700;text-transform:uppercase">'+esc(d.trend||'neutral')+'</span></div></div>';

  // Detected patterns
  if(patterns.length){
    h+='<div style="color:var(--accent2);font-size:10px;font-weight:700;margin-bottom:6px">DETECTED PATTERNS ('+patterns.length+')</div>';
    patterns.forEach(p=>{
      const pc=p.type==='bullish'?'var(--green)':p.type==='bearish'?'var(--red)':'var(--accent2)';
      h+='<div style="background:var(--bg);padding:8px;border-radius:4px;border-left:3px solid '+pc+';margin-bottom:6px">';
      h+='<div style="display:flex;justify-content:space-between;align-items:center"><div>';
      h+='<span style="color:'+pc+';font-weight:700">'+esc(p.name)+'</span>';
      h+=' <span style="color:var(--text-tri);font-size:10px;text-transform:uppercase">'+esc(p.type)+'</span></div>';
      h+='<span style="font-weight:700;color:var(--text)">'+p.confidence+'%</span></div>';
      // Confidence bar
      h+='<div style="margin-top:4px;height:4px;background:var(--border);border-radius:2px;overflow:hidden"><div style="height:100%;width:'+p.confidence+'%;background:'+pc+';border-radius:2px"></div></div>';
      // Timeframe and formation dates
      if(p.timeframe||p.formation_start){
        h+='<div style="display:flex;gap:12px;margin-top:4px;font-size:10px;color:var(--accent);font-family:var(--font-mono)">';
        if(p.timeframe) h+='<span>&#128337; '+esc(p.timeframe)+'</span>';
        if(p.formation_start&&p.formation_end) h+='<span>'+esc(p.formation_start)+' &rarr; '+esc(p.formation_end)+'</span>';
        if(p.neckline) h+='<span>Neckline: $'+fmt(p.neckline)+'</span>';
        h+='</div>';
      }
      h+='<div style="display:flex;gap:16px;margin-top:4px;font-size:10px;color:var(--text-tri)">';
      h+='<span>Target: $'+fmt(p.target_price)+'</span>';
      h+='<span>Stop: $'+fmt(p.stop_loss)+'</span>';
      h+='<span>Move: '+fmt(p.target_move_pct)+'%</span>';
      if(p.historical_success_rate){h+='<span>Success: '+fmt(p.historical_success_rate)+'%</span>';}
      h+='</div></div>';
    });
  } else {
    h+='<div style="color:var(--text-tri);text-align:center;padding:16px">No significant patterns detected</div>';
  }

  // Support/Resistance
  const sup=d.support_levels||[], res=d.resistance_levels||[];
  if(sup.length||res.length){
    h+='<div style="display:grid;grid-template-columns:1fr 1fr;gap:12px;margin-top:12px">';
    h+='<div><div style="color:var(--green);font-size:10px;font-weight:700;margin-bottom:4px">SUPPORT LEVELS</div>';
    sup.forEach(s=>{h+='<div style="font-family:var(--font-mono);color:var(--green);font-size:11px">$'+fmt(s)+'</div>';});
    h+='</div>';
    h+='<div><div style="color:var(--red);font-size:10px;font-weight:700;margin-bottom:4px">RESISTANCE LEVELS</div>';
    res.forEach(r=>{h+='<div style="font-family:var(--font-mono);color:var(--red);font-size:11px">$'+fmt(r)+'</div>';});
    h+='</div></div>';
  }
  el.innerHTML=h;
}

function defaultHelp() {
  return '<div style="display:flex;align-items:center;justify-content:center;height:100%;text-align:center;color:var(--text-tri)"><div><div style="color:var(--accent);font-size:20px;font-weight:700;margin-bottom:8px">OPENTERMINAL</div><div>Type a command below and press Enter or click GO</div><div style="margin-top:6px">Example: <span style="color:var(--accent2)">AAPL DES &lt;GO&gt;</span></div><div style="margin-top:4px">Type <span style="color:var(--accent2)">HELP &lt;GO&gt;</span> for all commands</div></div></div>';
}

// ── Fullscreen System ──
function toggleFullscreen(idx) {
  if(fsOpen){closeFullscreen();return;}
  const panel=document.querySelectorAll('.panel')[idx];
  const rect=panel.getBoundingClientRect();
  const fs=document.getElementById('fsPanel');
  const overlay=document.getElementById('fsOverlay');
  const hdr=document.getElementById('hdr'+idx);
  document.getElementById('fsTitle').textContent=hdr.textContent;
  const state=panelState[idx];
  if(state.view){renderFullscreen(document.getElementById('fsBody'),state.view,state.data,state.ticker);}
  else{document.getElementById('fsBody').innerHTML=document.getElementById('body'+idx).innerHTML;}
  fs.style.display='flex';
  fs.style.top=rect.top+'px'; fs.style.left=rect.left+'px'; fs.style.width=rect.width+'px'; fs.style.height=rect.height+'px'; fs.style.opacity='1'; fs.style.transform='none';
  requestAnimationFrame(()=>{overlay.classList.add('show');fs.style.top='8px';fs.style.left='8px';fs.style.width='calc(100vw - 16px)';fs.style.height='calc(100vh - 16px)';});
  fsOpen=true; fsPanelIdx=idx;
}
function closeFullscreen() {
  if(!fsOpen)return;
  const fs=document.getElementById('fsPanel');
  const overlay=document.getElementById('fsOverlay');
  overlay.classList.remove('show');
  fs.style.opacity='0'; fs.style.transform='scale(0.97)';
  setTimeout(()=>{fs.style.display='none';fs.style.opacity='';fs.style.transform='';fsOpen=false;fsPanelIdx=-1;},400);
}
function renderFullscreen(el,view,data,ticker) {
  const fsR={FullAnalysis:renderAnalyzeFS,InsiderTrading:renderInsiderFS,PatternRecognition:renderPatternFS,Comparison:renderCompareFS,DeepView:renderDeepFS};
  const fn=fsR[view];
  if(fn){fn(el,data,ticker);}
  else{el.innerHTML='';const c=document.createElement('div');c.style.maxWidth='1200px';c.style.margin='0 auto';el.appendChild(c);renderView(c,view,data,ticker);}
}

// ── SVG Semi-Gauge Helper ──
function buildSemiGauge(label,value,max) {
  const pct=Math.min(value/max,1);const angle=pct*180;
  const color=pct>0.7?'var(--red)':pct>0.4?'var(--accent2)':'var(--green)';
  const r=60,cx=70,cy=70;
  const endAngle=Math.PI-(angle*Math.PI/180);
  const x=cx+r*Math.cos(endAngle),y=cy-r*Math.sin(endAngle);
  const la=angle>180?1:0;
  return '<div class="fs-gauge"><svg viewBox="0 0 140 80" width="200"><path d="M '+(cx-r)+' '+cy+' A '+r+' '+r+' 0 0 1 '+(cx+r)+' '+cy+'" fill="none" stroke="var(--border)" stroke-width="8" stroke-linecap="round"/><path d="M '+(cx-r)+' '+cy+' A '+r+' '+r+' 0 '+la+' 1 '+x.toFixed(1)+' '+y.toFixed(1)+'" fill="none" stroke="'+color+'" stroke-width="8" stroke-linecap="round"/></svg><div class="fs-gauge-value">'+value+'</div><div class="fs-gauge-label">'+esc(label)+'</div></div>';
}

// ── Animated Counters ──
function animateCounters(container) {
  container.querySelectorAll('.fs-bento-value.mono').forEach(el=>{
    const text=el.textContent;const match=text.match(/[\d.]+/);if(!match)return;
    const target=parseFloat(match[0]);const prefix=text.substring(0,text.indexOf(match[0]));const suffix=text.substring(text.indexOf(match[0])+match[0].length);
    const dur=800;const startTime=performance.now();
    function tick(now){const p=Math.min((now-startTime)/dur,1);const eased=1-Math.pow(1-p,3);el.textContent=prefix+(target*eased).toFixed(match[0].includes('.')?2:0)+suffix;if(p<1)requestAnimationFrame(tick);}
    requestAnimationFrame(tick);
  });
}

// ── ANALYZE Fullscreen ──
function renderAnalyzeFS(el,d,t) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:24px">'+esc(d.error)+'</div>';return;}
  const lr=d.layer_results||{},ai=d.ai_synthesis||{},db=d.dashboard||lr.dashboard||{};
  const regime=lr.regime_detection||{},ml=lr.ml_meta_model||{},heston=lr.heston||{};
  const scenario=lr.scenario_triangle||{},evt=lr.evt||{},squeeze=lr.squeeze_sim||{};
  const drift=lr.model_drift||{};
  const sim=heston.simulation||{},sc=scenario.scenarios||{};
  const verdict=db.verdict||'HOLD';
  const confidence=db.model_confidence!=null?Math.round(db.model_confidence*100):50;
  const blended=Math.round((db.blended_probability||0.5)*100);
  const vc=verdict.includes('BUY')?'var(--green)':verdict.includes('SELL')?'var(--red)':'var(--accent2)';
  let h='<div style="max-width:1200px;margin:0 auto">';
  // Verdict Banner
  h+='<div class="fs-verdict-banner"><div class="fs-verdict-label">'+esc(t)+' — 16-LAYER QUANTITATIVE ANALYSIS</div>';
  h+='<div class="fs-verdict-text" style="color:'+vc+'">'+esc(verdict)+'</div>';
  h+='<div class="fs-verdict-sub">Confidence: '+confidence+'/100 | Blended: '+blended+'% | Regime: '+esc(regime.composite_state||'N/A')+' | '+(db.compute_time_seconds||0)+'s</div></div>';
  // Layer Progress
  const lc=db.layers_complete||0;
  h+='<div class="fs-layer-progress">';
  for(let i=0;i<16;i++)h+='<div class="fs-layer-seg '+(i<lc?'complete':'')+'" style="animation-delay:'+i*50+'ms"></div>';
  h+='<div class="fs-layer-label">'+lc+'/16 layers complete</div></div>';
  // Bento Metrics
  h+='<div class="fs-section-title">KEY METRICS</div><div class="fs-bento-grid">';
  const items=[['Macro Regime',regime.composite_state||'N/A',''],['Hurst Exponent',(regime.hurst_exponent||'N/A'),'mono'],['ML Signal',ml.signal||'N/A',(ml.signal||'').includes('Bull')?'green':(ml.signal||'').includes('Bear')?'red':''],
    ['30d Forecast','$'+fmt(sim.median_price||0),'mono'],['5th Percentile','$'+fmt(sim['5th_percentile']||0),'mono'],['95th Percentile','$'+fmt(sim['95th_percentile']||0),'mono'],
    ['Crisis VaR 99%',(evt.crisis_adjusted_var_99!=null?fmt(evt.crisis_adjusted_var_99*100):'N/A')+'%','mono red'],['Squeeze Risk',(squeeze.squeeze_instability_index||0)+'/100','mono'],['Model Confidence',(drift.confidence_tier||'N/A'),confidence>70?'green':'']];
  items.forEach(function(it,i){h+='<div class="fs-bento-card" style="animation-delay:'+i*60+'ms"><div class="fs-bento-label">'+esc(it[0])+'</div><div class="fs-bento-value '+it[2]+'">'+esc(String(it[1]))+'</div></div>';});
  h+='</div>';
  // Gauge
  h+=buildSemiGauge('Squeeze Risk',squeeze.squeeze_instability_index||0,100);
  // AI Analysts (Alpha, Beta, Gamma)
  h+='<div class="fs-section-title">AI ANALYSTS</div>';
  if(ai.consensus){
    const cv=ai.consensus.verdict||'';const cvc=cv.includes('BUY')?'var(--green)':cv.includes('SELL')?'var(--red)':'var(--accent2)';
    h+='<div style="text-align:center;padding:12px;margin-bottom:12px;background:var(--bg);border:1px solid '+cvc+';border-radius:8px">';
    h+='<div style="font-size:10px;color:var(--text-tri);text-transform:uppercase">Final Verdict'+(ai.consensus.reviewed_by?' — '+esc(ai.consensus.reviewed_by):'')+'</div>';
    h+='<div style="color:'+cvc+';font-weight:700;font-size:20px;margin:6px 0">'+esc(cv)+'</div>';
    h+='<div style="font-size:11px;color:var(--text-tri)">Confidence: '+ai.consensus.confidence+'% | '+esc(ai.consensus.agreement||'')+'</div></div>';
  }
  h+='<div class="fs-analysts-grid">';
  if(ai.analysts&&ai.analysts.length){ai.analysts.forEach(function(a){if(a.error)return;
    const isGamma=a.name&&a.name.includes('Gamma');const borderCol=isGamma?'var(--violet)':'var(--cyan)';
    const avc=a.verdict&&a.verdict.includes('BUY')?'var(--green)':a.verdict&&a.verdict.includes('SELL')?'var(--red)':'var(--accent2)';
    h+='<div class="fs-analyst-card" style="border-left:3px solid '+borderCol+'"><div class="fs-analyst-name" style="color:'+borderCol+'">'+esc(a.name)+'</div><div class="fs-analyst-verdict">Verdict: <span style="color:'+avc+';font-weight:700">'+esc(a.verdict||'N/A')+'</span> | Confidence: '+a.confidence+'/100</div><div class="fs-analyst-text">'+esc((a.text||'').substring(0,700))+'</div></div>';
  });}else if(ai.template_text){h+='<div class="fs-analyst-card" style="grid-column:1/-1"><div class="fs-analyst-name">Template Analysis</div><div class="fs-analyst-text">'+esc(ai.template_text)+'</div></div>';}
  h+='</div>';
  // Scenario Triangle
  if(sc.best||sc.base||sc.worst){
    h+='<div class="fs-section-title">SCENARIO TRIANGLE</div><div class="fs-scenarios-grid">';
    ['best','base','worst'].forEach(function(k){var s=sc[k]||{};var col=k==='best'?'var(--green)':k==='worst'?'var(--red)':'var(--accent2)';
      h+='<div class="fs-scenario-card" style="border-top:3px solid '+col+'"><div class="fs-scenario-label" style="color:'+col+'">'+k.toUpperCase()+' CASE</div><div class="fs-scenario-price">$'+fmt(s.price||0)+'</div><div class="fs-scenario-detail">'+(s.return_pct||0)+'% | prob: '+Math.round((s.probability||0)*100)+'%</div></div>';
    }); h+='</div>';
  }
  h+='</div>';
  el.innerHTML=h;
  animateCounters(el);
}

// ── INSIDER Fullscreen ──
function renderInsiderFS(el,d,t) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:24px">'+esc(d.error)+'</div>';return;}
  const summary=d.summary||{},txns=d.transactions||[];
  const sentLabel=summary.sentiment_label||'Neutral';
  const sentCol=summary.sentiment_score>60?'var(--green)':summary.sentiment_score>40?'var(--accent2)':'var(--red)';
  let h='<div style="max-width:1200px;margin:0 auto">';
  h+='<div class="fs-sentiment-banner"><div class="fs-sentiment-icon" style="color:'+sentCol+'">'+(sentLabel.toLowerCase().includes('bull')?'&#9650;':'&#9660;')+'</div>';
  h+='<div class="fs-sentiment-label" style="color:'+sentCol+'">'+esc(sentLabel)+'</div><div class="fs-sentiment-score">'+(summary.sentiment_score||0)+'/100</div></div>';
  // Metrics row
  h+='<div class="fs-bento-grid" style="grid-template-columns:repeat(4,1fr)">';
  h+='<div class="fs-bento-card"><div class="fs-bento-label">BUY VALUE</div><div class="fs-bento-value mono">$'+fmtK(summary.total_buy_value||0)+'</div></div>';
  h+='<div class="fs-bento-card"><div class="fs-bento-label">SELL VALUE</div><div class="fs-bento-value mono">$'+fmtK(summary.total_sell_value||0)+'</div></div>';
  h+='<div class="fs-bento-card"><div class="fs-bento-label">NET VALUE</div><div class="fs-bento-value mono" style="color:'+((summary.net_value||0)>=0?'var(--green)':'var(--red)')+'">$'+fmtK(summary.net_value||0)+'</div></div>';
  h+='<div class="fs-bento-card"><div class="fs-bento-label">SIGNIFICANT</div><div class="fs-bento-value mono">'+(summary.significant_transactions||0)+'</div></div>';
  h+='</div>';
  // Donut placeholder
  h+='<div style="display:flex;gap:24px;margin-bottom:24px"><div id="fsInsiderDonut" style="width:300px;height:250px;flex-shrink:0"></div>';
  // Timeline
  h+='<div style="flex:1"><div class="fs-section-title" style="margin-top:0">TRANSACTION TIMELINE</div>';
  txns.slice(0,12).forEach(function(tx,i){
    var isBuy=tx.transaction_type==='Buy';var col=isBuy?'var(--green)':'var(--red)';
    h+='<div class="fs-timeline-item" style="animation-delay:'+i*60+'ms"><div class="fs-timeline-dot" style="background:'+col+'"></div><div><div class="fs-timeline-date">'+esc(tx.transaction_date||'')+'</div><div class="fs-timeline-name">'+esc(tx.insider_name||'')+' <span style="color:var(--text-tri)">'+esc(tx.title||'')+'</span></div><div class="fs-timeline-detail" style="color:'+col+'">'+esc(tx.transaction_type||'')+' '+fmtK(tx.shares)+' shares @ $'+fmt(tx.price)+' = $'+fmtK(tx.value)+'</div></div></div>';
  });
  h+='</div></div></div>';
  el.innerHTML=h;
  // Plotly donut
  setTimeout(function(){
    var bv=summary.total_buy_value||0,sv=summary.total_sell_value||0;
    if(document.getElementById('fsInsiderDonut'))
    var dpt=getPlotlyTheme();Plotly.newPlot('fsInsiderDonut',[{type:'pie',hole:0.6,values:[bv,sv],labels:['Buy','Sell'],marker:{colors:[dpt.green,dpt.red]},textinfo:'label+percent'}],{paper_bgcolor:'transparent',font:{color:dpt.font.color,size:11},showlegend:false,margin:{t:20,b:20,l:20,r:20}},{responsive:true});
  },150);
}

// ── PATTERN Fullscreen ──
function renderPatternFS(el,d,t) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:24px">'+esc(d.error)+'</div>';return;}
  const patterns=d.patterns_detected||[];
  const tsc=d.technical_score||50;
  const tCol=tsc>60?'var(--green)':tsc>40?'var(--accent2)':'var(--red)';
  let h='<div style="max-width:1200px;margin:0 auto">';
  h+=buildSemiGauge('Technical Score',tsc,100);
  const arrow=(d.trend||'neutral').toLowerCase().includes('bull')?'&#9650;':(d.trend||'').toLowerCase().includes('bear')?'&#9660;':'&#9654;';
  h+='<div style="text-align:center;margin-bottom:24px;font-size:18px;color:'+tCol+';font-weight:700">'+arrow+' '+esc((d.trend||'Neutral').toUpperCase())+'</div>';
  h+='<div class="fs-section-title">DETECTED PATTERNS ('+patterns.length+')</div>';
  patterns.forEach(function(p){
    var pc=p.type==='bullish'?'var(--green)':p.type==='bearish'?'var(--red)':'var(--accent2)';
    h+='<div class="fs-pattern-card" style="border-left:4px solid '+pc+'"><div style="display:flex;justify-content:space-between;align-items:center"><span class="fs-pattern-name">'+esc(p.name)+'</span><span class="fs-pattern-type" style="color:'+pc+'">'+esc(p.type||'')+'</span></div>';
    h+='<div class="fs-conf-bar-track" style="margin:8px 0"><div class="fs-conf-bar-fill" style="width:'+p.confidence+'%;background:'+pc+'"></div></div>';
    // Timeframe and formation dates
    if(p.timeframe||p.formation_start){
      h+='<div style="display:flex;gap:16px;font-size:11px;color:var(--accent);font-family:var(--font-mono);margin-bottom:4px">';
      if(p.timeframe) h+='<span>&#128337; '+esc(p.timeframe)+'</span>';
      if(p.formation_start&&p.formation_end) h+='<span>'+esc(p.formation_start)+' → '+esc(p.formation_end)+'</span>';
      if(p.neckline) h+='<span>Neckline: $'+fmt(p.neckline)+'</span>';
      h+='</div>';
    }
    h+='<div style="display:flex;gap:16px;font-size:11px;color:var(--text-sec);font-family:var(--font-mono)"><span>Target: $'+fmt(p.target_price)+'</span><span>Stop: $'+fmt(p.stop_loss)+'</span><span>Move: '+fmt(p.target_move_pct)+'%</span>'+(p.historical_success_rate?'<span>Win: '+fmt(p.historical_success_rate)+'%</span>':'')+'</div></div>';
  });
  // Support/Resistance
  var sup=d.support_levels||[],res=d.resistance_levels||[];
  if(sup.length||res.length){
    h+='<div style="display:grid;grid-template-columns:1fr 1fr;gap:16px;margin-top:24px">';
    h+='<div><div class="fs-section-title" style="color:var(--green)">SUPPORT</div>';
    sup.forEach(function(s){h+='<div style="font-family:var(--font-mono);color:var(--green);font-size:14px;margin-bottom:4px">$'+fmt(s)+'</div>';});
    h+='</div><div><div class="fs-section-title" style="color:var(--red)">RESISTANCE</div>';
    res.forEach(function(r){h+='<div style="font-family:var(--font-mono);color:var(--red);font-size:14px;margin-bottom:4px">$'+fmt(r)+'</div>';});
    h+='</div></div>';
  }
  h+='</div>';
  el.innerHTML=h;
}

// ── COMPARE Fullscreen ──
function renderCompareFS(el,d) {
  if(d.error){el.innerHTML='<div style="color:var(--red);padding:24px">'+esc(d.error)+'</div>';return;}
  const tickers=d.tickers||[],matrix=d.metrics_matrix||{},rankings=d.rankings||[],alloc=d.allocation||{};
  let h='<div style="max-width:1400px;margin:0 auto">';
  // Most bullish
  if(d.most_bullish){
    h+='<div class="fs-verdict-banner" style="border-bottom-color:var(--green)"><div class="fs-verdict-label">MOST BULLISH</div>';
    h+='<div class="fs-verdict-text" style="color:var(--green)">'+esc(d.most_bullish)+'</div>';
    h+='<div class="fs-verdict-sub">Composite Score: '+(d.composite_scores||{})[d.most_bullish]+'</div></div>';
  }
  // Leaderboard
  h+='<div class="fs-section-title">RANKINGS</div>';
  rankings.forEach(function(r,i){
    var m=matrix[r.ticker]||{};var col=r.composite_score>60?'var(--green)':r.composite_score>40?'var(--accent2)':'var(--red)';
    h+='<div class="fs-lb-row" style="animation-delay:'+i*100+'ms"><div class="fs-lb-rank" style="color:'+col+'">#'+r.rank+'</div><div class="fs-lb-ticker">'+esc(r.ticker)+'</div><div class="fs-lb-bar-track"><div class="fs-lb-bar-fill" style="width:'+r.composite_score+'%;background:'+col+'"></div></div><div class="fs-lb-score">'+r.composite_score+'</div></div>';
  });
  // Charts row
  h+='<div class="fs-charts-row"><div id="fsRadarChart" style="width:50%;height:350px"></div><div id="fsPieChart" style="width:50%;height:350px"></div></div>';
  // Metrics table
  h+='<div class="fs-section-title">METRIC COMPARISON</div>';
  var mLabels=[['blended_probability','Blended Prob%'],['risk_reward','Risk/Reward'],['squeeze_risk','Squeeze Risk'],['worst_case_loss','Worst Loss%'],['hurst','Hurst'],['model_confidence','Model Conf']];
  h+='<table class="bb-table"><thead><tr><th>Metric</th>';
  tickers.forEach(function(t){h+='<th>'+esc(t)+'</th>';});
  h+='</tr></thead><tbody>';
  mLabels.forEach(function(ml){h+='<tr><td style="color:var(--text-tri)">'+esc(ml[1])+'</td>';tickers.forEach(function(t){var v=(matrix[t]||{})[ml[0]];h+='<td style="text-align:right;font-family:var(--font-mono)">'+(v!=null?fmt(v):'—')+'</td>';});h+='</tr>';});
  h+='</tbody></table>';
  // AI comparison
  if(d.ai_comparison&&d.ai_comparison.analysts){
    h+='<div class="fs-section-title">AI COMPARISON</div><div class="fs-analysts-grid">';
    (d.ai_comparison.analysts||[]).forEach(function(a){if(a.error)return;
      h+='<div class="fs-analyst-card"><div class="fs-analyst-name">'+esc(a.name)+'</div><div class="fs-analyst-text">'+esc((a.text||'').substring(0,400))+'</div></div>';
    });h+='</div>';
  }
  h+='</div>';
  el.innerHTML=h;
  // Plotly charts
  setTimeout(function(){
    var pt=getPlotlyTheme();
    var cats=['Blended Prob','Risk/Reward','Confidence','Hurst','Expected Return'];
    var traces=tickers.map(function(t){var m=matrix[t]||{};return{type:'scatterpolar',name:t,fill:'toself',r:[m.blended_probability||0,(m.risk_reward||0)*20,(m.model_confidence||0)*100,(m.hurst||0)*100,Math.max(0,(m.expected_return||0)*5)],theta:cats};});
    if(document.getElementById('fsRadarChart'))
    Plotly.newPlot('fsRadarChart',traces,{polar:{bgcolor:pt.plot_bgcolor,radialaxis:{visible:true,range:[0,100],gridcolor:pt.gridcolor},angularaxis:{gridcolor:pt.gridcolor}},paper_bgcolor:pt.paper_bgcolor,font:pt.font,showlegend:true,legend:{font:{size:10}},margin:{t:30,b:30,l:30,r:30}},{responsive:true});
    if(document.getElementById('fsPieChart'))
    Plotly.newPlot('fsPieChart',[{type:'pie',values:tickers.map(function(t){return alloc[t]||0;}),labels:tickers,hole:0.5,textinfo:'label+percent'}],{paper_bgcolor:'transparent',font:pt.font,showlegend:false,margin:{t:20,b:20,l:20,r:20}},{responsive:true});
  },150);
}

// ── Merge All ──
// ── Page Navigation ──
let currentPage = 'terminal';
function navigateTo(page) {
  currentPage = page;
  document.getElementById('page-terminal').style.display = page==='terminal'?'flex':'none';
  document.getElementById('page-trading').style.display = page==='trading'?'flex':'none';
  document.querySelectorAll('.nav-tab').forEach(tab => {
    tab.classList.toggle('active', tab.dataset.page===page);
  });
  if(page==='trading') refreshTradingPage();
}

// ── Deep View Renderer ──
// ── Mini Gauge Builder (for inline panels) ──
function buildMiniGauge(label,value,max,invert) {
  const pct=Math.min(Math.abs(value)/max,1);const angle=pct*180;
  const color=invert?(pct>0.6?'var(--green)':pct>0.3?'var(--accent2)':'var(--red)'):(pct>0.7?'var(--red)':pct>0.4?'var(--accent2)':'var(--green)');
  const r=40,cx=45,cy=45;
  const endAngle=Math.PI-(angle*Math.PI/180);
  const x=cx+r*Math.cos(endAngle),y=cy-r*Math.sin(endAngle);
  const la=angle>180?1:0;
  return '<div class="mini-gauge"><svg viewBox="0 0 90 52" width="100"><path d="M '+(cx-r)+' '+cy+' A '+r+' '+r+' 0 0 1 '+(cx+r)+' '+cy+'" fill="none" stroke="var(--border)" stroke-width="5" stroke-linecap="round"/><path d="M '+(cx-r)+' '+cy+' A '+r+' '+r+' 0 '+la+' 1 '+x.toFixed(1)+' '+y.toFixed(1)+'" fill="none" stroke="'+color+'" stroke-width="5" stroke-linecap="round"/></svg><div class="mini-gauge-value" style="color:'+color+'">'+value+'</div><div class="mini-gauge-label">'+esc(label)+'</div></div>';
}

// ── Heat Map Color Helper ──
function hmColor(val,min,max) {
  const pt=getPlotlyTheme();
  const t=Math.max(0,Math.min(1,(val-min)/(max-min||1)));
  return t<0.5?hexToRgba(pt.red,0.3+(1-t)*0.5):hexToRgba(pt.green,0.3+t*0.5);
}

// ── Progress Ring Builder ──
function buildProgressRing(pct,size,label,color) {
  const r=size/2-4,c=Math.PI*2*r,offset=c*(1-pct/100);
  return '<div class="progress-ring"><svg width="'+size+'" height="'+size+'"><circle cx="'+(size/2)+'" cy="'+(size/2)+'" r="'+r+'" fill="none" stroke="var(--border)" stroke-width="3"/><circle cx="'+(size/2)+'" cy="'+(size/2)+'" r="'+r+'" fill="none" stroke="'+(color||'var(--accent)')+'" stroke-width="3" stroke-dasharray="'+c+'" stroke-dashoffset="'+offset+'" stroke-linecap="round"/><text x="'+(size/2)+'" y="'+(size/2)+'" text-anchor="middle" dominant-baseline="central" fill="var(--text)" font-family="var(--font-mono)" font-size="'+(size/4)+'" font-weight="700">'+Math.round(pct)+'</text></svg><div style="font-size:8px;color:var(--text-tri);text-transform:uppercase;margin-top:2px">'+esc(label)+'</div></div>';
}

function renderDEEP(el,d,t) {
  if(!d||!d.sections){el.innerHTML='<div style="color:var(--text-tri)">Loading deep view...</div>';return;}
  const S=d.sections, sm=d.summary||{};
  const tier=d.tier||'STANDARD';
  const pt=getPlotlyTheme();
  const price=sm.current_price||0;
  const verdict=sm.verdict||'N/A';
  const vc=verdict.includes('BUY')?'var(--green)':verdict.includes('SELL')?'var(--red)':'var(--accent2)';
  let h='';
  const panelId=parseInt(el.id.replace('body',''))||activePanel;
  const chartIds=[];

  // Tier Badge
  const tierBadge=tier==='ULTRA'?'<span class="viz-badge ultra">ULTRA</span>':tier==='PRO'?'<span class="viz-badge pro">PRO</span>':'<span class="viz-badge standard">STANDARD</span>';

  // Overview Banner
  const ov=S.overview||{}, prof=ov.profile||{}, met=ov.metrics||{};
  h+='<div style="text-align:center;padding:10px 0;border-bottom:2px solid '+vc+';margin-bottom:10px">';
  h+='<div style="font-size:15px;font-weight:700;color:var(--accent)">'+esc(prof.name||t)+' '+tierBadge+'</div>';
  h+='<div style="font-size:26px;font-weight:700;color:'+vc+'">'+esc(verdict)+'</div>';
  h+='<div style="color:var(--text-tri);font-size:10px">'+esc(prof.exchange||'')+' | '+esc(prof.sector||'')+' | $'+fmt(price)+'</div>';
  h+='</div>';

  // Company Metrics
  h+='<div class="deep-section-title">COMPANY OVERVIEW</div>';
  h+='<div class="metrics">';
  h+=mbox('Price',fmtC(prof.price||met.price||price));
  h+=mbox('Mkt Cap',fmtK(prof.market_cap||met.market_cap));
  h+=mbox('P/E',fmt(met.pe_ratio));
  h+=mbox('EPS',fmtC(met.eps));
  h+=mbox('Beta',fmt(met.beta));
  h+=mbox('Div Yield',met.dividend_yield!=null?(met.dividend_yield*100).toFixed(2)+'%':'—');
  h+='</div>';

  // ═══════════════════════════════════════════
  // STANDARD TIER — Enhanced 16-Layer Analysis
  // ═══════════════════════════════════════════
  const an=S.analyze||{};
  if(!an.error){
    const lr=an.layer_results||{},db=lr.dashboard||{},ml=lr.ml_meta_model||{},rg=lr.regime_detection||{};
    const sc=lr.scenario_triangle||{},sq=lr.squeeze_sim||{},ev=lr.evt||{},hs=lr.heston||{};
    const sim=hs.simulation||{};
    const corr=lr.correlation_dynamics||{};
    const macro=lr.macro_factors||{};
    const stress=lr.stress_test||{};
    const v2=db.verdict||verdict;
    const c2=v2.includes('BUY')?'var(--green)':v2.includes('SELL')?'var(--red)':'var(--accent2)';

    // Layer progress bar
    const lc=db.layers_complete||0;
    h+='<div class="deep-section-title">'+lc+'/16-LAYER ANALYSIS <span style="color:var(--text-tri);font-weight:400">'+fmt(db.compute_time_seconds||0)+'s</span></div>';
    h+='<div style="display:flex;gap:2px;margin-bottom:8px">';
    for(let i=0;i<16;i++){const col=i<lc?'var(--green)':'var(--border)';h+='<div style="flex:1;height:4px;background:'+col+';border-radius:2px"></div>';}
    h+='</div>';

    // Verdict + Gauges Row
    h+='<div style="display:flex;align-items:center;justify-content:space-around;margin-bottom:10px;padding:8px;background:var(--elevated);border-radius:var(--radius-card)">';
    h+='<div style="text-align:center"><div style="font-size:24px;font-weight:700;color:'+c2+'">'+esc(v2)+'</div><div style="font-size:9px;color:var(--text-tri)">VERDICT</div></div>';
    h+=buildMiniGauge('Blended',Math.round((ml.blended_probability||0.5)*100),100,true);
    h+=buildMiniGauge('Squeeze',Math.round(sq.squeeze_instability_index||0),100,false);
    h+=buildMiniGauge('Confidence',db.model_confidence!=null?Math.round(db.model_confidence*100):50,100,true);
    h+='</div>';

    // Key Metrics Grid
    h+='<div class="metrics">';
    h+=mbox('Regime',rg.composite_state||'N/A');
    h+=mbox('Hurst',fmt(rg.hurst_exponent||0.5,4));
    h+=mbox('ML Signal',ml.signal||'Neutral');
    h+=mbox('30d Forecast',fmtC(sim.median_price));
    h+=mbox('5th Pct',fmtC(sim['5th']||sim.pct_5));
    h+=mbox('95th Pct',fmtC(sim['95th']||sim.pct_95));
    h+=mbox('Crisis VaR',fmt(ev.crisis_adjusted_var_99||0,2)+'%');
    h+=mbox('Risk/Reward',fmt(sc.risk_reward_ratio||0,2));
    h+='</div>';

    // ── Correlation Heat Map (Plotly heatmap) ──
    const currCorr=corr.current_correlations||{};
    const corrKeys=Object.keys(currCorr);
    if(corrKeys.length){
      h+='<div class="deep-section-title">CORRELATION HEAT MAP</div>';
      h+='<div id="deepCorrHeatmap'+panelId+'" style="width:100%;height:280px"></div>';
      chartIds.push({id:'deepCorrHeatmap'+panelId,type:'corrHeatmap',data:currCorr,keys:corrKeys});
    }

    // ── Feature Importance Heat Map (Standard) ──
    const fimp=ml.feature_importance||{};
    const fimpKeys=Object.keys(fimp);
    if(fimpKeys.length){
      h+='<div class="deep-section-title">FEATURE IMPORTANCE</div>';
      h+='<div id="deepFimp'+panelId+'" style="width:100%;height:200px"></div>';
      chartIds.push({id:'deepFimp'+panelId,type:'fimp',data:fimp});
    }

    // Scenario Triangle
    if(sc.best||sc.base||sc.worst){
      h+='<div class="deep-section-title">SCENARIO TRIANGLE</div>';
      h+='<div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:6px">';
      [['BEST',sc.best,'var(--green)'],['BASE',sc.base,'var(--accent2)'],['WORST',sc.worst,'var(--red)']].forEach(([lbl,s,col])=>{
        if(s){h+='<div style="text-align:center;padding:8px;background:var(--elevated);border-radius:var(--radius-card);border-top:2px solid '+col+'"><div style="color:'+col+';font-size:9px;font-weight:700">'+lbl+'</div><div style="font-size:16px;font-weight:700;font-family:var(--font-mono);color:var(--text)">'+fmtC(s.price)+'</div><div style="color:var(--text-tri);font-size:9px">'+fmt(s.return_pct||0)+'% | prob: '+Math.round((s.probability||0)*100)+'%</div></div>';}
      });
      h+='</div>';
    }

    // ── Stress Test Heat Map (Standard) ──
    const stressScenarios=stress.scenarios||{};
    const stressKeys=Array.isArray(stressScenarios)?[]:Object.keys(stressScenarios);
    if(stressKeys.length||Array.isArray(stressScenarios)&&stressScenarios.length){
      h+='<div class="deep-section-title">STRESS TEST SCENARIOS</div>';
      h+='<div id="deepStressHeat'+panelId+'" style="width:100%;height:220px"></div>';
      chartIds.push({id:'deepStressHeat'+panelId,type:'stressHeatmap',data:stressScenarios,keys:stressKeys});
    }

    // AI Analysts (Alpha, Beta, Gamma)
    const ai=an.ai_synthesis||{};
    if(ai.analysts&&ai.analysts.length){
      h+='<div class="deep-section-title">AI ANALYSTS</div>';
      // Consensus banner
      if(ai.consensus){
        const cv=ai.consensus.verdict||'';
        const cvc=cv.includes('BUY')?'var(--green)':cv.includes('SELL')?'var(--red)':'var(--accent2)';
        const ag=ai.consensus.agreement||'';
        const agc=ag.includes('STRONG')?'var(--green)':ag.includes('PARTIAL')?'var(--accent2)':'var(--red)';
        h+='<div style="padding:10px;margin-bottom:8px;background:var(--bg);border-radius:var(--radius-card);border:1px solid '+cvc+';text-align:center">';
        h+='<div style="font-size:9px;color:var(--text-tri);text-transform:uppercase;letter-spacing:.06em">Final Verdict'+(ai.consensus.reviewed_by?' — reviewed by '+esc(ai.consensus.reviewed_by):'')+'</div>';
        h+='<div style="color:'+cvc+';font-weight:700;font-size:16px;margin:4px 0">'+esc(cv)+'</div>';
        h+='<div style="display:flex;gap:12px;justify-content:center;font-size:10px">';
        h+='<span style="color:var(--text-tri)">Confidence: <b style="color:var(--text)">'+ai.consensus.confidence+'%</b></span>';
        h+='<span style="color:'+agc+'">'+esc(ag)+'</span>';
        if(ai.consensus.score_spread!=null)h+='<span style="color:var(--text-tri)">Spread: '+ai.consensus.score_spread+'</span>';
        h+='</div></div>';
      }
      ai.analysts.forEach(a=>{
        if(a.error)return;
        const isGamma=a.name&&a.name.includes('Gamma');
        const borderCol=isGamma?'var(--violet)':'var(--cyan)';
        const avc=a.verdict&&a.verdict.includes('BUY')?'var(--green)':a.verdict&&a.verdict.includes('SELL')?'var(--red)':'var(--accent2)';
        h+='<div style="padding:10px;margin-bottom:6px;background:var(--elevated);border-radius:var(--radius-card);border-left:3px solid '+borderCol+';font-size:11px;box-shadow:0 1px 4px rgba(0,0,0,0.2)">';
        h+='<div style="display:flex;justify-content:space-between;align-items:center;margin-bottom:6px">';
        h+='<span style="font-weight:700;color:'+borderCol+'">'+esc(a.name||'Analyst')+'</span>';
        if(a.verdict)h+='<span style="color:'+avc+';font-weight:700;font-size:12px">'+esc(a.verdict)+' <span style="font-size:10px;opacity:.7">('+a.confidence+'/100)</span></span>';
        h+='</div>';
        h+='<div style="color:var(--text-sec);font-size:10px;line-height:1.5;white-space:pre-wrap;max-height:150px;overflow-y:auto">'+esc((a.text||a.analysis||'').substring(0,700))+'</div>';
        if(isGamma&&a.review_notes){
          const rn=a.review_notes;
          h+='<div style="margin-top:6px;padding-top:6px;border-top:1px solid var(--border);font-size:9px;color:var(--text-tri)">';
          h+='Agreement: <b>'+esc(rn.alpha_beta_agreement||'')+'</b>';
          if(rn.risk_override_applied)h+=' | <span style="color:var(--red);font-weight:700">RISK OVERRIDE</span>';
          if(rn.cross_validation_flags&&rn.cross_validation_flags.length)h+=' | Flags: '+esc(rn.cross_validation_flags.join('; '));
          h+='</div>';
        }
        h+='</div>';
      });
    }

    // ═══════════════════════════════════════════
    // PRO TIER — Advanced Analytics
    // ═══════════════════════════════════════════
    if(tier==='PRO'||tier==='ULTRA'){
      const liq=lr.liquidity_ev||{};
      const ens=lr.ensemble_forecast||{};
      const sect=lr.sector_rotation||{};
      const betaDrift=corr.beta_drift||{};
      const shapA=ml.shap_analysis||{};

      h+='<div style="margin-top:16px;padding:8px 0;border-top:2px solid var(--accent);border-bottom:1px solid var(--border)">';
      h+='<div style="font-size:12px;font-weight:700;color:var(--accent);letter-spacing:.06em">PRO ANALYTICS</div></div>';

      // ── Liquidity Analysis ──
      if(!liq.error){
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">LIQUIDITY ANALYSIS</div><span class="viz-badge pro">PRO</span></div>';
        h+='<div class="viz-grid viz-grid-4">';
        h+='<div class="viz-card"><div class="viz-card-header">Liquidity Score</div><div class="viz-card-value" style="color:'+(liq.liquidity_score>60?'var(--green)':liq.liquidity_score>30?'var(--accent2)':'var(--red)')+'">'+fmt(liq.liquidity_score||0,0)+'/100</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Eff. Spread</div><div class="viz-card-value">'+fmt(liq.effective_spread_bps||0,1)+' bps</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Kyle Lambda</div><div class="viz-card-value">'+fmt(liq.kyle_lambda||0,4)+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Adj. EV</div><div class="viz-card-value" style="color:'+(liq.slippage_adjusted_ev>0?'var(--green)':'var(--red)')+'">'+fmt((liq.slippage_adjusted_ev||0)*100,2)+'%</div></div>';
        h+='</div>';
        h+='<div id="deepLiqGauge'+panelId+'" style="width:100%;height:140px"></div>';
        chartIds.push({id:'deepLiqGauge'+panelId,type:'gauge',value:liq.liquidity_score||0,title:'Liquidity Score'});
        h+='</div>';
      }

      // ── Ensemble Forecast ──
      if(!ens.error){
        const ensDir=(ens.ensemble_direction||ens.direction||'Neutral').toLowerCase();
        const dirCol=ensDir.includes('bull')?'var(--green)':ensDir.includes('bear')?'var(--red)':'var(--accent2)';
        const dirLabel=ensDir.includes('bull')?'BULLISH':ensDir.includes('bear')?'BEARISH':'NEUTRAL';
        const ensConf=(ens.ensemble_confidence||ens.confidence||0);
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">ENSEMBLE FORECAST</div><span class="viz-badge pro">PRO</span></div>';
        h+='<div style="display:flex;align-items:center;gap:16px;margin-bottom:8px">';
        h+='<div style="text-align:center;flex:1"><div class="signal-dot '+(ensDir.includes('bull')?'bull':ensDir.includes('bear')?'bear':'neutral')+'"></div>';
        h+='<span style="font-size:16px;font-weight:700;color:'+dirCol+'">'+dirLabel+'</span>';
        h+='<div style="font-size:9px;color:var(--text-tri)">Confidence: '+fmt(ensConf*100,0)+'%</div></div>';
        h+='<div class="viz-grid viz-grid-3" style="flex:2">';
        h+='<div class="viz-card"><div class="viz-card-header">ARIMA</div><div class="viz-card-value">'+fmt(ens.arima_return_pct||ens.arima_forecast||0,2)+'%</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">ML</div><div class="viz-card-value">'+fmt(ens.nn_return_pct||ens.ml_forecast||0,2)+'%</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Agreement</div><div class="viz-card-value" style="color:'+((ens.model_agreement||ens.agreement)?'var(--green)':'var(--red)')+'">'+((ens.model_agreement||ens.agreement)?'YES':'NO')+'</div></div>';
        h+='</div></div></div>';
      }

      // ── Beta Drift ──
      if(betaDrift.current_beta!=null&&!betaDrift.error){
        const driftCol=betaDrift.drift_detected?'var(--red)':'var(--green)';
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">BETA DRIFT ANALYSIS</div><span class="viz-badge pro">PRO</span></div>';
        h+='<div class="viz-grid viz-grid-4">';
        h+='<div class="viz-card"><div class="viz-card-header">Current Beta</div><div class="viz-card-value">'+fmt(betaDrift.current_beta,3)+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Drift</div><div class="viz-card-value" style="color:'+driftCol+'">'+esc(betaDrift.drift_direction||'stable')+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Stability</div><div class="viz-card-value">'+fmt(betaDrift.beta_stability_score,0)+'/100</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Percentile</div><div class="viz-card-value">'+fmt(betaDrift.beta_percentile,0)+'%</div></div>';
        h+='</div>';
        // Rolling beta chart
        if(betaDrift.rolling_betas&&betaDrift.rolling_betas.length>2){
          h+='<div id="deepBetaChart'+panelId+'" style="width:100%;height:200px"></div>';
          chartIds.push({id:'deepBetaChart'+panelId,type:'betaLine',data:betaDrift});
        }
        h+='</div>';
      }

      // ── SHAP Analysis ──
      if(shapA.available&&shapA.shap_values){
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">SHAP FEATURE ATTRIBUTION</div><span class="viz-badge pro">PRO</span></div>';
        h+='<div id="deepShap'+panelId+'" style="width:100%;height:220px"></div>';
        chartIds.push({id:'deepShap'+panelId,type:'shap',data:shapA});
        // Top drivers
        if(shapA.top_drivers){
          h+='<div style="display:flex;gap:6px;margin-top:6px;flex-wrap:wrap">';
          shapA.top_drivers.forEach((d,i)=>{
            const sv=shapA.shap_values[d]||0;
            const col=sv>0?'var(--green)':'var(--red)';
            h+='<div style="background:var(--bg);border:1px solid '+col+';border-radius:var(--radius-btn);padding:3px 8px;font-size:9px"><span style="color:'+col+';font-weight:700">#'+(i+1)+'</span> '+esc(d)+' <span style="color:'+col+';font-family:var(--font-mono)">'+(sv>0?'+':'')+fmt(sv,3)+'</span></div>';
          });
          h+='</div>';
        }
        h+='</div>';
      }

      // ── Sector Rotation ──
      if(!sect.error&&sect.rotation_signal){
        const rotCol=sect.rotation_signal==='FAVORABLE'?'var(--green)':sect.rotation_signal==='UNFAVORABLE'?'var(--red)':'var(--accent2)';
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">SECTOR ROTATION</div><span class="viz-badge pro">PRO</span></div>';
        h+='<div style="display:flex;align-items:center;gap:12px">';
        h+='<div class="signal-dot '+(sect.rotation_signal==='FAVORABLE'?'bull':sect.rotation_signal==='UNFAVORABLE'?'bear':'neutral')+'"></div>';
        h+='<span style="font-size:14px;font-weight:700;color:'+rotCol+'">'+esc(sect.rotation_signal)+'</span>';
        h+='<span style="font-size:10px;color:var(--text-tri)">Relative Strength: '+fmt(sect.relative_strength||0,2)+'</span>';
        h+='</div></div>';
      }
    }

    // ═══════════════════════════════════════════
    // ULTRA TIER — Institutional-Grade
    // ═══════════════════════════════════════════
    if(tier==='ULTRA'){
      const conf=lr.confluence_tiers||{};
      const flow=lr.order_flow||{};
      const crypto=lr.crypto_intel||{};

      h+='<div style="margin-top:16px;padding:8px 0;border-top:2px solid var(--violet);border-bottom:1px solid var(--border)">';
      h+='<div style="font-size:12px;font-weight:700;background:var(--gradient-accent);-webkit-background-clip:text;-webkit-text-fill-color:transparent;letter-spacing:.06em">ULTRA ANALYTICS</div></div>';

      // ── Three-Tier Confluence ──
      if(!conf.error&&(conf.long_trend||conf.medium_trend||conf.short_trend)){
        const tiers={LONG:conf.long_trend||{},MEDIUM:conf.medium_trend||{},SHORT:conf.short_trend||{}};
        const agreement=conf.agreement_score||0;
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">THREE-TIER CONFLUENCE</div><span class="viz-badge ultra">ULTRA</span></div>';
        h+='<div style="display:flex;justify-content:space-around;align-items:center;margin-bottom:10px">';
        // Traffic light visualization
        ['LONG','MEDIUM','SHORT'].forEach(k=>{
          const t2=tiers[k]||{};
          const sig=t2.signal||t2.direction||'neutral';
          const col=sig.toLowerCase().includes('bull')?'var(--green)':sig.toLowerCase().includes('bear')?'var(--red)':'var(--accent2)';
          h+='<div class="traffic-light">';
          h+='<div class="tl-lamp on" style="color:'+col+';background:'+col+'20;border-color:'+col+'">'+esc(sig.charAt(0).toUpperCase())+'</div>';
          h+='<div class="tl-label">'+esc(k)+'</div>';
          h+='</div>';
        });
        // Agreement ring
        h+=buildProgressRing(agreement/3*100,60,'AGREE',agreement>=2?'var(--green)':'var(--accent2)');
        h+='</div>';
        h+='<div style="text-align:center;font-size:11px"><span class="signal-dot '+(conf.confluence_signal==='BULLISH'?'bull':conf.confluence_signal==='BEARISH'?'bear':'neutral')+'"></span>';
        h+='<span style="font-weight:700;color:'+(conf.confluence_signal==='BULLISH'?'var(--green)':conf.confluence_signal==='BEARISH'?'var(--red)':'var(--accent2)')+'">'+esc(conf.confluence_signal||'NEUTRAL')+'</span>';
        h+=' <span style="color:var(--text-tri)">Agreement: '+agreement+'/3</span></div>';
        h+='</div>';
      }

      // ── Order Flow ──
      if(!flow.error){
        const bias=flow.flow_bias||flow.bias||'neutral';
        const biasCol=bias.toLowerCase().includes('bull')?'var(--green)':bias.toLowerCase().includes('bear')?'var(--red)':'var(--accent2)';
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">ORDER FLOW ANALYSIS</div><span class="viz-badge ultra">ULTRA</span></div>';
        h+='<div class="viz-grid viz-grid-4">';
        h+='<div class="viz-card"><div class="viz-card-header">Flow Bias</div><div class="viz-card-value" style="color:'+biasCol+'">'+esc(bias.toUpperCase())+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">VWAP</div><div class="viz-card-value">'+fmtC(flow.vwap)+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Cum. Delta</div><div class="viz-card-value" style="color:'+((flow.cumulative_delta||0)>0?'var(--green)':'var(--red)')+'">'+fmtK(flow.cumulative_delta||0)+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Imbalance</div><div class="viz-card-value">'+fmt(flow.order_flow_imbalance||0,2)+'</div></div>';
        h+='</div>';
        // Flow imbalance gauge
        h+='<div id="deepFlowGauge'+panelId+'" style="width:100%;height:140px"></div>';
        chartIds.push({id:'deepFlowGauge'+panelId,type:'flowGauge',data:flow});
        h+='</div>';
      }

      // ── Crypto Intelligence ──
      if(!crypto.error&&crypto.is_crypto){
        const fg=crypto.fear_greed_value||50;
        const fgLabel=crypto.fear_greed_proxy||'Neutral';
        const fgCol=fg>60?'var(--green)':fg<40?'var(--red)':'var(--accent2)';
        h+='<div class="viz-section"><div class="viz-header"><div class="viz-title">CRYPTO INTELLIGENCE</div><span class="viz-badge ultra">ULTRA</span></div>';
        h+='<div style="display:flex;align-items:center;justify-content:space-around;margin-bottom:10px">';
        h+=buildMiniGauge('Fear/Greed',fg,100,true);
        h+='<div style="text-align:center"><div style="font-size:14px;font-weight:700;color:'+fgCol+'">'+esc(fgLabel)+'</div><div style="font-size:9px;color:var(--text-tri)">'+esc(crypto.volatility_regime||'')+'</div></div>';
        h+=buildMiniGauge('Momentum',crypto.crypto_momentum_score||0,100,true);
        h+='</div>';
        h+='<div class="viz-grid viz-grid-3">';
        h+='<div class="viz-card"><div class="viz-card-header">Accumulation</div><div class="viz-card-value">'+fmt(crypto.accumulation_score||0,0)+'/100</div><div class="viz-card-sub">'+esc(crypto.exchange_flow_bias||'')+'</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Whale Activity</div><div class="viz-card-value" style="color:'+((crypto.whale_activity_level||'low')==='high'?'var(--red)':'var(--text)')+'">'+esc((crypto.whale_activity_level||'low').toUpperCase())+'</div><div class="viz-card-sub">'+(crypto.whale_detections||[]).length+' detections</div></div>';
        h+='<div class="viz-card"><div class="viz-card-header">Signal</div><div class="viz-card-value" style="color:'+((crypto.signal||'')=='BULLISH'?'var(--green)':'var(--red)')+'">'+esc(crypto.signal||'N/A')+'</div></div>';
        h+='</div></div>';
      }
    }
  }

  // Price Chart
  const ch=S.chart||{};
  if(ch.ohlcv&&ch.ohlcv.length){
    h+='<div class="deep-section-title">PRICE CHART</div>';
    h+='<div id="deepChart'+panelId+'" style="width:100%;height:300px"></div>';
  } else {
    h+='<div class="deep-section-title">PRICE CHART</div>';
    h+='<div style="padding:20px;color:var(--text-tri);font-size:12px;text-align:center">No OHLCV data available for this ticker from data providers.</div>';
  }

  // Patterns
  const pa=S.patterns||{};
  if(pa.patterns_detected&&pa.patterns_detected.length){
    const ts=pa.technical_score||0;
    const tc=ts>=60?'var(--green)':ts>=40?'var(--accent2)':'var(--red)';
    h+='<div class="deep-section-title">CHART PATTERNS ('+pa.patterns_detected.length+') — Score: <span style="color:'+tc+'">'+ts+'</span> | Trend: '+esc(pa.trend||'')+'</div>';
    pa.patterns_detected.forEach(p=>{
      const bc=p.type==='bullish'?'var(--green)':p.type==='bearish'?'var(--red)':'var(--accent2)';
      h+='<div style="padding:6px 8px;margin-bottom:4px;background:var(--elevated);border-radius:var(--radius-card);border-left:3px solid '+bc+'"><div style="display:flex;justify-content:space-between"><span style="font-weight:700;font-size:11px;color:var(--text)">'+esc(p.name)+' <span style="color:'+bc+';font-size:9px">'+esc(p.type||'').toUpperCase()+'</span></span><span style="font-family:var(--font-mono);font-size:11px;color:var(--text)">'+Math.round(p.confidence||0)+'%</span></div>';
      h+='<div style="height:3px;background:var(--border);border-radius:2px;margin:3px 0"><div style="height:100%;width:'+Math.min(p.confidence||0,100)+'%;background:'+bc+';border-radius:2px"></div></div>';
      if(p.timeframe||p.formation_start) h+='<div style="font-size:9px;color:var(--accent)">&#128337; '+(p.timeframe||'')+(p.formation_start?' | '+p.formation_start+' → '+(p.formation_end||''):'')+(p.neckline?' | Neckline: $'+fmt(p.neckline):'')+'</div>';
      h+='<div style="font-size:9px;color:var(--text-tri)">Target: '+fmtC(p.target_price)+' Stop: '+fmtC(p.stop_loss)+' Move: '+fmt(p.target_move_pct||0)+'%</div></div>';
    });
  }

  // Insider
  const ins=S.insider||{};
  if(ins.transactions&&ins.transactions.length){
    const su=ins.summary||{};
    const sc2=su.sentiment_score||50;
    const slbl=su.sentiment_label||'Neutral';
    const ic=sc2>=60?'var(--green)':sc2<=40?'var(--red)':'var(--accent2)';
    h+='<div class="deep-section-title">INSIDER TRADING — <span style="color:'+ic+'">'+esc(slbl)+' ('+sc2+'/100)</span></div>';
    h+='<div class="metrics" style="grid-template-columns:repeat(4,1fr)">';
    h+=mbox('Net Buys',su.total_buys||0);
    h+=mbox('Net Sells',su.total_sells||0);
    h+='<div class="mbox"><div class="lbl">Net Value</div><div class="val" style="color:'+(su.net_value>=0?'var(--green)':'var(--red)')+'">$'+fmtK(su.net_value||0)+'</div></div>';
    h+=mbox('Significant',ins.transactions.filter(x=>x.is_significant).length);
    h+='</div>';
    // Insider heat map by month
    h+='<div id="deepInsiderHeat'+panelId+'" style="width:100%;height:180px"></div>';
    chartIds.push({id:'deepInsiderHeat'+panelId,type:'insiderBar',data:ins.transactions||[]});
    h+='<table class="bb-table"><thead><tr><th>Date</th><th>Insider</th><th>Type</th><th>Shares</th><th>Value</th></tr></thead><tbody>';
    ins.transactions.slice(0,5).forEach(tx=>{
      const txc=tx.transaction_type==='Buy'?'var(--green)':'var(--red)';
      h+='<tr><td style="font-size:10px;color:var(--text-tri)">'+esc(tx.transaction_date)+'</td><td>'+esc(tx.insider_name)+'</td><td style="color:'+txc+';font-weight:700">'+esc(tx.transaction_type)+'</td><td style="font-family:var(--font-mono)">'+Number(tx.shares).toLocaleString()+'</td><td style="font-family:var(--font-mono)">$'+fmtK(tx.value)+'</td></tr>';
    });
    h+='</tbody></table>';
  }

  // Trade Action Buttons
  h+='<div class="deep-trade-bar">';
  h+='<button class="deep-trade-btn" style="background:var(--green);color:#000" onclick="openTradeModal(\''+esc(t)+'\','+price+',\'paper\')">PAPER TRADE</button>';
  h+='<button class="deep-trade-btn" style="background:var(--blue);color:#fff" onclick="openTradeModal(\''+esc(t)+'\','+price+',\'real\')">LOG REAL TRADE</button>';
  h+='</div>';

  el.innerHTML=h;

  // ── Render all Plotly charts after DOM update ──
  setTimeout(()=>{
    const pt=getPlotlyTheme();

    // Candlestick chart
    if(ch.ohlcv&&ch.ohlcv.length){
      const ohlcv=ch.ohlcv;
      const traces=[{type:'candlestick',x:ohlcv.map(r=>r.date),open:ohlcv.map(r=>r.open),high:ohlcv.map(r=>r.high),low:ohlcv.map(r=>r.low),close:ohlcv.map(r=>r.close),increasing:{line:{color:pt.green}},decreasing:{line:{color:pt.red}},hovertemplate:'Date: %{x}<br>O: %{open:.2f}<br>H: %{high:.2f}<br>L: %{low:.2f}<br>C: %{close:.2f}<extra></extra>'}];
      if(ch.indicators&&ch.indicators.sma50)traces.push({type:'scatter',mode:'lines',name:'SMA50',x:ch.indicators.sma50.map(r=>r.date),y:ch.indicators.sma50.map(r=>r.value),line:{color:pt.blue,width:1},hovertemplate:'SMA50: %{y:.2f}<extra></extra>'});
      Plotly.newPlot('deepChart'+panelId,traces,getChartLayout(pt,{title:'Price Action — '+t,height:300,margin:{t:40,r:10,b:30,l:50},xaxis:{rangeslider:{visible:false}}}),{responsive:true});
    }

    // Dynamic charts
    chartIds.forEach(ci=>{
      const el2=document.getElementById(ci.id);
      if(!el2)return;

      if(ci.type==='fimp'){
        const keys=Object.keys(ci.data).sort((a,b)=>ci.data[b]-ci.data[a]);
        const vals=keys.map(k=>ci.data[k]);
        const colors=vals.map(v=>{const t2=v/Math.max(...vals);return hexToRgba(pt.accent,0.5+t2*0.5);});
        Plotly.newPlot(ci.id,[{type:'bar',x:vals,y:keys,orientation:'h',marker:{color:colors},hovertemplate:'%{y}: %{x:.4f}<extra></extra>'}],getChartLayout(pt,{title:'ML Feature Importance',height:200,fontSize:10,margin:{t:40,r:10,b:20,l:100},yaxis:{autorange:'reversed'}}),{responsive:true,displayModeBar:false});
      }

      if(ci.type==='gauge'){
        Plotly.newPlot(ci.id,[{type:'indicator',mode:'gauge+number',value:ci.value,title:{text:ci.title,font:{size:11,color:pt.font.color}},gauge:{axis:{range:[0,100],tickcolor:pt.font.color},bar:{color:ci.value>60?pt.green:ci.value>30?pt.accent:pt.red},bgcolor:pt.plot_bgcolor,borderwidth:0,steps:[{range:[0,30],color:hexToRgba(pt.red,0.1)},{range:[30,60],color:hexToRgba(pt.accent,0.1)},{range:[60,100],color:hexToRgba(pt.green,0.1)}]}}],{paper_bgcolor:'transparent',font:{...pt.font,size:11},margin:{t:35,r:20,b:10,l:20},height:140},{responsive:true,displayModeBar:false});
      }

      if(ci.type==='betaLine'){
        const betas=ci.data.rolling_betas||[];
        const mean=ci.data.mean_beta||0;
        const std=ci.data.std_beta||0;
        Plotly.newPlot(ci.id,[
          {type:'scatter',y:betas,mode:'lines',name:'Beta',line:{color:pt.cyan,width:2},hovertemplate:'Day %{x}: β = %{y:.3f}<extra></extra>'},
          {type:'scatter',y:betas.map(()=>mean),mode:'lines',name:'Mean',line:{color:pt.text_tri,width:1,dash:'dash'}},
          {type:'scatter',y:betas.map(()=>mean+std),mode:'lines',name:'+1σ',line:{color:pt.red,width:1,dash:'dot'},showlegend:false},
          {type:'scatter',y:betas.map(()=>mean-std),mode:'lines',name:'-1σ',line:{color:pt.red,width:1,dash:'dot'},fill:'tonexty',fillcolor:hexToRgba(pt.red,0.05),showlegend:false},
        ],getChartLayout(pt,{title:'Rolling Beta — Market Sensitivity',height:200,fontSize:10,margin:{t:40,r:10,b:30,l:50},xTitle:'Days',yTitle:'Beta',extra:{showlegend:true,legend:{font:{size:9},x:0,y:1.15,orientation:'h'}}}),{responsive:true,displayModeBar:false});
      }

      if(ci.type==='shap'){
        const sv=ci.data.shap_values||{};
        const sorted=Object.entries(sv).sort((a,b)=>Math.abs(b[1])-Math.abs(a[1]));
        const names=sorted.map(s=>s[0]);
        const vals=sorted.map(s=>s[1]);
        const colors=vals.map(v=>v>0?hexToRgba(pt.green,0.8):hexToRgba(pt.red,0.8));
        Plotly.newPlot(ci.id,[{type:'bar',x:vals,y:names,orientation:'h',marker:{color:colors},hovertemplate:'%{y}: %{x:+.4f}<extra></extra>'}],getChartLayout(pt,{title:'SHAP Feature Attribution',height:220,fontSize:10,margin:{t:40,r:10,b:20,l:110},xTitle:'SHAP Value',yaxis:{autorange:'reversed'},xaxis:{zeroline:true,zerolinecolor:pt.font.color}}),{responsive:true,displayModeBar:false});
      }

      if(ci.type==='flowGauge'){
        const imb=ci.data.order_flow_imbalance||0;
        Plotly.newPlot(ci.id,[{type:'indicator',mode:'gauge+number',value:imb,title:{text:'Order Flow Imbalance',font:{size:11,color:pt.font.color}},number:{suffix:'',font:{size:22}},gauge:{axis:{range:[-1,1],tickcolor:pt.font.color},bar:{color:imb>0?pt.green:pt.red},bgcolor:pt.plot_bgcolor,borderwidth:0,steps:[{range:[-1,-0.3],color:hexToRgba(pt.red,0.15)},{range:[-0.3,0.3],color:hexToRgba(pt.accent,0.08)},{range:[0.3,1],color:hexToRgba(pt.green,0.15)}]}}],{paper_bgcolor:'transparent',font:{...pt.font,size:11},margin:{t:35,r:30,b:10,l:30},height:140},{responsive:true,displayModeBar:false});
      }

      if(ci.type==='insiderBar'){
        const txns=ci.data;
        const buys={},sells={};
        txns.forEach(tx=>{
          const m=(tx.transaction_date||'').substring(0,7)||'unknown';
          if(tx.transaction_type==='Buy')buys[m]=(buys[m]||0)+(tx.value||0);
          else sells[m]=(sells[m]||0)+(tx.value||0);
        });
        const months=[...new Set([...Object.keys(buys),...Object.keys(sells)])].sort();
        if(months.length>0){
          Plotly.newPlot(ci.id,[
            {type:'bar',x:months,y:months.map(m=>buys[m]||0),name:'Buys',marker:{color:hexToRgba(pt.green,0.7)},hovertemplate:'%{x}<br>Buys: $%{y:,.0f}<extra></extra>'},
            {type:'bar',x:months,y:months.map(m=>-(sells[m]||0)),name:'Sells',marker:{color:hexToRgba(pt.red,0.7)},hovertemplate:'%{x}<br>Sells: $%{y:,.0f}<extra></extra>'},
          ],getChartLayout(pt,{title:'Insider Transactions',height:180,fontSize:10,margin:{t:40,r:10,b:30,l:60},yTitle:'$',extra:{barmode:'relative'}}),{responsive:true,displayModeBar:false});
        }
      }

      // ── Correlation Heatmap (Plotly) ──
      if(ci.type==='corrHeatmap'){
        const keys=ci.keys||Object.keys(ci.data);
        const vals=keys.map(k=>ci.data[k]);
        // Build matrix-like display (single row for factor correlations)
        const colors=vals.map(v=>v>0?hexToRgba(pt.green,Math.abs(v)*0.8+0.2):hexToRgba(pt.red,Math.abs(v)*0.8+0.2));
        Plotly.newPlot(ci.id,[{
          type:'bar',x:keys,y:vals,marker:{color:colors},
          text:vals.map(v=>v.toFixed(3)),textposition:'auto',textfont:{size:11,color:'#fff'},
          hovertemplate:'%{x}: %{y:.4f}<extra></extra>'
        }],getChartLayout(pt,{title:'Factor Correlations',height:280,fontSize:10,margin:{t:40,r:10,b:80,l:50},yTitle:'Correlation',xaxis:{tickangle:-45}}),{responsive:true,displayModeBar:false});
      }

      // ── Stress Test Heatmap (Plotly) ──
      if(ci.type==='stressHeatmap'){
        const keys=ci.keys||[];
        const names=[],shocks=[],severities=[];
        keys.forEach(k=>{
          const s=ci.data[k]||{};
          names.push(k);
          shocks.push(s.stock_shock_pct||0);
          severities.push(s.severity||'');
        });
        const colors=shocks.map(v=>v<-15?hexToRgba(pt.red,0.9):v<-5?hexToRgba(pt.red,0.5):hexToRgba(pt.accent,0.4));
        Plotly.newPlot(ci.id,[{
          type:'bar',x:names,y:shocks,marker:{color:colors},
          text:shocks.map((v,i)=>v.toFixed(1)+'% ('+severities[i]+')'),textposition:'auto',textfont:{size:10,color:'#fff'},
          hovertemplate:'%{x}<br>Shock: %{y:.1f}%<extra></extra>'
        }],getChartLayout(pt,{title:'Stress Test Scenarios',height:220,fontSize:10,margin:{t:40,r:10,b:80,l:50},yTitle:'Portfolio Impact %',xaxis:{tickangle:-45}}),{responsive:true,displayModeBar:false});
      }
    });
  },80);
}

// ── Fullscreen Deep View ──
function renderDeepFS(el,d,t) {
  el.innerHTML='';
  const c=document.createElement('div');
  c.style.maxWidth='1200px';c.style.margin='0 auto';
  el.appendChild(c);
  renderDEEP(c,d,t);
}

function defaultHelp(){return '<div style="padding:24px;text-align:center"><div style="font-size:18px;font-weight:700;color:var(--accent);margin-bottom:12px">OPENTERMINAL v7.2</div><div style="color:var(--text-sec);font-size:12px;margin-bottom:16px">Three-Tier Quantitative Analysis Engine</div><div style="display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px;max-width:500px;margin:0 auto 16px"><div style="background:var(--elevated);padding:12px;border-radius:var(--radius-card);border-top:2px solid var(--text-sec)"><div style="font-weight:700;font-size:11px;color:var(--text-sec)">STANDARD</div><div style="font-size:9px;color:var(--text-tri)">16-Layer Engine</div></div><div style="background:var(--elevated);padding:12px;border-radius:var(--radius-card);border-top:2px solid var(--accent)"><div style="font-weight:700;font-size:11px;color:var(--accent)">PRO</div><div style="font-size:9px;color:var(--text-tri)">+Liquidity, SHAP, Ensemble</div></div><div style="background:var(--elevated);padding:12px;border-radius:var(--radius-card);border-top:2px solid var(--violet)"><div style="font-weight:700;font-size:11px;color:var(--violet)">ULTRA</div><div style="font-size:9px;color:var(--text-tri)">+Confluence, Order Flow, Crypto</div></div></div><div style="color:var(--text-tri);font-size:10px">Type a ticker (e.g. AAPL) and hit GO. Use the STANDARD|PRO|ULTRA toggle in each panel header.</div></div>';}

// ── Trade Modal ──
let tradeModalState={};
async function openTradeModal(ticker,price,type) {
  tradeModalState={ticker,price,type};
  const label=type==='paper'?'PAPER TRADE':'LOG REAL TRADE';
  document.getElementById('tradeModalTitle').textContent=label+' — '+ticker;
  let balText='';
  try{const br=await fetch('/api/trading/balance?trade_type='+type);const b=await br.json();balText='<div style="background:var(--bg);padding:8px;border-radius:var(--radius-btn);margin-bottom:12px;text-align:center"><span style="color:var(--text-tri);font-size:10px">AVAILABLE CASH: </span><span style="color:var(--green);font-weight:700;font-family:var(--font-mono)">$'+fmt(b.available_cash)+'</span></div>';}catch(e){}
  document.getElementById('tradeModalBody').innerHTML=
    balText+
    '<div style="margin-bottom:12px"><label style="color:var(--text-tri);font-size:10px;display:block;margin-bottom:4px">SIDE</label><select id="tradeSide" style="width:100%;padding:6px;background:var(--bg);color:var(--text);border:1px solid var(--border);border-radius:var(--radius-btn);font-family:var(--font-mono)"><option value="BUY">BUY</option><option value="SELL">SELL</option></select></div>'+
    '<div style="margin-bottom:12px"><label style="color:var(--text-tri);font-size:10px;display:block;margin-bottom:4px">QUANTITY</label><input id="tradeQty" type="number" value="100" style="width:100%;padding:6px;background:var(--bg);color:var(--text);border:1px solid var(--border);border-radius:var(--radius-btn);font-family:var(--font-mono)"></div>'+
    '<div style="margin-bottom:12px"><label style="color:var(--text-tri);font-size:10px;display:block;margin-bottom:4px">ENTRY PRICE</label><input id="tradePrice" type="number" value="'+price+'" step="0.01" style="width:100%;padding:6px;background:var(--bg);color:var(--text);border:1px solid var(--border);border-radius:var(--radius-btn);font-family:var(--font-mono)"></div>'+
    '<div style="margin-bottom:12px"><label style="color:var(--text-tri);font-size:10px;display:block;margin-bottom:4px">NOTES (optional)</label><input id="tradeNotes" type="text" placeholder="" style="width:100%;padding:6px;background:var(--bg);color:var(--text);border:1px solid var(--border);border-radius:var(--radius-btn);font-family:var(--font-mono)"></div>'+
    '<button onclick="submitTrade()" style="width:100%;padding:8px;background:var(--green);color:#000;border:none;border-radius:var(--radius-btn);font-weight:700;cursor:pointer;font-family:var(--font-body);font-size:12px">CONFIRM TRADE</button>';
  document.getElementById('tradeModal').style.display='flex';
}
function closeTradeModal(){document.getElementById('tradeModal').style.display='none';}
async function submitTrade() {
  const{ticker,type}=tradeModalState;
  const side=document.getElementById('tradeSide').value;
  const qty=parseFloat(document.getElementById('tradeQty').value);
  const price=parseFloat(document.getElementById('tradePrice').value);
  const notes=document.getElementById('tradeNotes').value||'';
  const cost=price*qty;
  try{
    const balResp=await fetch('/api/trading/balance?trade_type='+type);
    const bal=await balResp.json();
    if(cost>bal.available_cash){alert('Insufficient funds. Trade cost: $'+cost.toLocaleString(undefined,{minimumFractionDigits:2})+', Available: $'+bal.available_cash.toLocaleString(undefined,{minimumFractionDigits:2}));return;}
    const resp=await fetch('/api/trading/place',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({trade_type:type,ticker:ticker,side:side,quantity:qty,entry_price:price,notes:notes})});
    const result=await resp.json();
    if(!resp.ok)throw new Error(result.detail||'Trade failed');
    closeTradeModal();
    refreshTradingTab();
  }catch(e){alert('Error: '+e.message);}
}

// ── Trading Page ──
let tradingTab='paper';
function refreshTradingPage() {
  const el=document.getElementById('trading-content');
  if(!el)return;
  let h='<div class="trading-tab-bar">';
  ['paper','real','algo'].forEach(tab=>{
    const label=tab==='paper'?'PAPER TRADING':tab==='real'?'REAL TRADE LOG':'ALGO BOT';
    h+='<button class="trading-tab'+(tradingTab===tab?' active':'')+'" onclick="setTradingTab(\''+tab+'\')">'+label+'</button>';
  });
  h+='</div><div id="trading-tab-content"><div class="loading"><span>Loading...</span></div></div>';
  el.innerHTML=h;
  refreshTradingTab();
}
function setTradingTab(tab){tradingTab=tab;refreshTradingPage();}
async function refreshTradingTab(){
  const el=document.getElementById('trading-tab-content');
  if(!el)return;
  if(tradingTab==='algo')await renderAlgoTab(el);
  else await renderTradesTab(el,tradingTab);
}
async function renderTradesTab(el,type){
  try{
    const[tradesResp,summaryResp,balanceResp]=await Promise.all([
      fetch('/api/trading/list?trade_type='+type),
      fetch('/api/trading/summary?trade_type='+type),
      fetch('/api/trading/balance?trade_type='+type)
    ]);
    const trades=await tradesResp.json();
    const summary=await summaryResp.json();
    const balance=await balanceResp.json();
    let h='';
    const typeLabel=type==='paper'?'Paper':'Real (IRL Tracking)';
    h+='<div style="color:var(--text-tri);font-size:10px;margin-bottom:8px">'+typeLabel+' trades '+(type==='real'?'— Log the same trades you make in real life for ML training':'')+'</div>';
    // Account Balance Banner
    h+='<div style="display:flex;gap:12px;margin-bottom:16px;padding:14px;background:var(--elevated);border:1px solid var(--border);border-radius:var(--radius-card);align-items:center">';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Account Value</div><div style="color:var(--accent);font-size:22px;font-weight:700;font-family:var(--font-mono)">$'+fmt(balance.account_value)+'</div></div>';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Available Cash</div><div style="color:var(--green);font-size:17px;font-weight:700;font-family:var(--font-mono)">$'+fmt(balance.available_cash)+'</div></div>';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Invested</div><div style="color:var(--text);font-size:17px;font-weight:700;font-family:var(--font-mono)">$'+fmt(balance.invested)+'</div></div>';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Realized P&L</div><div style="color:'+(balance.realized_pnl>=0?'var(--green)':'var(--red)')+';font-size:17px;font-weight:700;font-family:var(--font-mono)">'+(balance.realized_pnl>=0?'+':'')+' $'+fmt(Math.abs(balance.realized_pnl))+'</div></div>';
    h+='</div>';
    h+='<div class="metrics" style="grid-template-columns:repeat(6,1fr);margin-bottom:16px">';
    h+=mbox('Total',summary.total_trades||0);
    h+=mbox('Open',summary.open_trades||0);
    h+=mbox('Closed',summary.closed_trades||0);
    h+='<div class="mbox"><div class="lbl">Total P&L</div><div class="val '+(summary.total_pnl>0?'pos':summary.total_pnl<0?'neg':'')+'">$'+fmt(summary.total_pnl||0)+'</div></div>';
    h+=mbox('Win Rate',(summary.win_rate||0).toFixed(1)+'%');
    h+=mbox('Avg P&L%',fmt(summary.avg_pnl_pct||0)+'%');
    h+='</div>';
    if(!trades.length){h+='<div style="text-align:center;padding:40px;color:var(--text-tri)">No '+type+' trades yet. Analyze a ticker and click the trade button.</div>';el.innerHTML=h;return;}
    h+='<table class="bb-table"><thead><tr><th>Ticker</th><th>Side</th><th>Qty</th><th>Entry</th><th>Exit</th><th>P&L</th><th>P&L%</th><th>Status</th><th>Opened</th><th>Action</th></tr></thead><tbody>';
    trades.forEach(t=>{
      const pc=t.pnl>0?'var(--green)':t.pnl<0?'var(--red)':'var(--text)';
      h+='<tr><td style="color:var(--accent2);font-weight:700">'+esc(t.ticker)+'</td>';
      h+='<td style="color:'+(t.side==='BUY'?'var(--green)':'var(--red)')+'">'+esc(t.side)+'</td>';
      h+='<td>'+t.quantity+'</td>';
      h+='<td style="font-family:var(--font-mono)">$'+fmt(t.entry_price)+'</td>';
      h+='<td style="font-family:var(--font-mono)">'+(t.exit_price?'$'+fmt(t.exit_price):'—')+'</td>';
      h+='<td style="color:'+pc+';font-family:var(--font-mono)">$'+fmt(t.pnl)+'</td>';
      h+='<td style="color:'+pc+';font-family:var(--font-mono)">'+fmt(t.pnl_pct)+'%</td>';
      h+='<td style="color:'+(t.status==='open'?'var(--green)':'var(--text-tri)')+'">'+esc(t.status)+'</td>';
      h+='<td style="font-size:10px;color:var(--text-tri)">'+esc(t.opened_at).substring(0,10)+'</td>';
      h+='<td>'+(t.status==='open'?'<button onclick="closeTrade('+t.id+')" style="background:var(--red);color:#fff;border:none;padding:2px 8px;border-radius:var(--radius-btn);font-size:10px;cursor:pointer">CLOSE</button>':'—')+'</td></tr>';
    });
    h+='</tbody></table>';
    el.innerHTML=h;
  }catch(e){el.innerHTML='<div style="color:var(--red)">Error loading trades: '+esc(e.message)+'</div>';}
}
async function renderAlgoTab(el){
  try{
    const[statusResp,tradesResp,logResp,summaryResp,balanceResp]=await Promise.all([
      fetch('/api/trading/algo/status'),
      fetch('/api/trading/list?trade_type=algo'),
      fetch('/api/trading/algo/log?limit=30'),
      fetch('/api/trading/summary?trade_type=algo'),
      fetch('/api/trading/balance?trade_type=algo')
    ]);
    const status=await statusResp.json();
    const trades=await tradesResp.json();
    const log=await logResp.json();
    const summary=await summaryResp.json();
    const balance=await balanceResp.json();
    const enabled=status.enabled;
    let h='';
    // Status banner
    h+='<div class="algo-banner"><div><div style="color:var(--accent);font-weight:700;font-size:13px">ALGO BOT</div><div style="color:'+(enabled?'var(--green)':'var(--red)')+';font-size:11px;font-weight:700">'+(enabled?'ACTIVE — Auto paper-trading tickers you analyze':'PAUSED')+'</div></div>';
    h+='<button onclick="toggleAlgoBot()" style="background:'+(enabled?'var(--red)':'var(--green)')+';color:#fff;border:none;padding:6px 16px;border-radius:var(--radius-btn);font-weight:700;cursor:pointer;font-family:var(--font-body)">'+(enabled?'PAUSE':'ENABLE')+'</button></div>';
    // Account Balance Banner
    h+='<div style="display:flex;gap:12px;margin-bottom:16px;padding:14px;background:var(--elevated);border:1px solid var(--border);border-radius:var(--radius-card);align-items:center">';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Account Value</div><div style="color:var(--accent);font-size:22px;font-weight:700;font-family:var(--font-mono)">$'+fmt(balance.account_value)+'</div></div>';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Available Cash</div><div style="color:var(--green);font-size:17px;font-weight:700;font-family:var(--font-mono)">$'+fmt(balance.available_cash)+'</div></div>';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Invested</div><div style="color:var(--text);font-size:17px;font-weight:700;font-family:var(--font-mono)">$'+fmt(balance.invested)+'</div></div>';
    h+='<div style="flex:1;text-align:center"><div style="color:var(--text-tri);font-size:9px;text-transform:uppercase;letter-spacing:.5px">Realized P&L</div><div style="color:'+(balance.realized_pnl>=0?'var(--green)':'var(--red)')+';font-size:17px;font-weight:700;font-family:var(--font-mono)">'+(balance.realized_pnl>=0?'+':'')+' $'+fmt(Math.abs(balance.realized_pnl))+'</div></div>';
    h+='</div>';
    // Config
    const cfg=status.config||{};
    h+='<div class="metrics" style="grid-template-columns:repeat(5,1fr);margin-bottom:16px">';
    h+=mbox('Min Score',cfg.min_composite_score||62);
    h+=mbox('Min Prob',cfg.min_blended_probability||0.58);
    h+=mbox('Max Positions',cfg.max_open_positions||10);
    h+=mbox('Default Qty',cfg.default_quantity||100);
    h+=mbox('Stop Loss%',cfg.default_stop_loss_pct||5);
    h+='</div>';
    // Performance
    h+='<div class="metrics" style="grid-template-columns:repeat(4,1fr);margin-bottom:16px">';
    h+=mbox('Algo Trades',summary.total_trades||0);
    h+='<div class="mbox"><div class="lbl">Total P&L</div><div class="val '+(summary.total_pnl>0?'pos':summary.total_pnl<0?'neg':'')+'">$'+fmt(summary.total_pnl||0)+'</div></div>';
    h+=mbox('Win Rate',(summary.win_rate||0).toFixed(1)+'%');
    h+=mbox('Avg P&L%',fmt(summary.avg_pnl_pct||0)+'%');
    h+='</div>';
    // Trades
    if(trades.length){
      h+='<div class="deep-section-title">ALGO TRADES</div>';
      h+='<table class="bb-table"><thead><tr><th>Ticker</th><th>Side</th><th>Qty</th><th>Entry</th><th>Exit</th><th>P&L</th><th>Score</th><th>Status</th><th>Action</th></tr></thead><tbody>';
      trades.forEach(t=>{
        const pc=t.pnl>0?'var(--green)':t.pnl<0?'var(--red)':'var(--text)';
        h+='<tr><td style="color:var(--accent2);font-weight:700">'+esc(t.ticker)+'</td>';
        h+='<td style="color:var(--green)">'+esc(t.side)+'</td>';
        h+='<td>'+t.quantity+'</td>';
        h+='<td style="font-family:var(--font-mono)">$'+fmt(t.entry_price)+'</td>';
        h+='<td style="font-family:var(--font-mono)">'+(t.exit_price?'$'+fmt(t.exit_price):'—')+'</td>';
        h+='<td style="color:'+pc+';font-family:var(--font-mono)">$'+fmt(t.pnl)+'</td>';
        h+='<td style="font-family:var(--font-mono)">'+fmt(t.composite_score,1)+'</td>';
        h+='<td style="color:'+(t.status==='open'?'var(--green)':'var(--text-tri)')+'">'+esc(t.status)+'</td>';
        h+='<td>'+(t.status==='open'?'<button onclick="closeTrade('+t.id+')" style="background:var(--red);color:#fff;border:none;padding:2px 8px;border-radius:var(--radius-btn);font-size:10px;cursor:pointer">CLOSE</button>':'—')+'</td></tr>';
      });
      h+='</tbody></table>';
    }
    // Decision Log
    h+='<div class="deep-section-title" style="margin-top:16px">RECENT DECISIONS</div>';
    if(!log.length){h+='<div style="text-align:center;padding:20px;color:var(--text-tri)">No evaluations yet. Analyze tickers in the terminal and the bot will evaluate them.</div>';}
    else{
      h+='<table class="bb-table"><thead><tr><th>Time</th><th>Ticker</th><th>Score</th><th>Prob</th><th>Verdict</th><th>Decision</th><th>Reason</th></tr></thead><tbody>';
      log.forEach(l=>{
        const dc=l.decision==='TRADE'?'var(--green)':l.decision==='SKIP'?'var(--text-tri)':'var(--accent2)';
        h+='<tr><td style="font-size:10px;color:var(--text-tri)">'+esc(l.evaluated_at).substring(11,19)+'</td>';
        h+='<td style="color:var(--accent2);font-weight:700">'+esc(l.ticker)+'</td>';
        h+='<td style="font-family:var(--font-mono)">'+fmt(l.composite_score,1)+'</td>';
        h+='<td style="font-family:var(--font-mono)">'+fmt(l.blended_probability,3)+'</td>';
        h+='<td>'+esc(l.verdict)+'</td>';
        h+='<td style="color:'+dc+';font-weight:700">'+esc(l.decision)+'</td>';
        h+='<td style="font-size:10px;color:var(--text-tri)">'+esc(l.reason)+'</td></tr>';
      });
      h+='</tbody></table>';
    }
    el.innerHTML=h;
  }catch(e){el.innerHTML='<div style="color:var(--red)">Error: '+esc(e.message)+'</div>';}
}
async function toggleAlgoBot(){
  await fetch('/api/trading/algo/toggle',{method:'POST'});
  refreshTradingTab();
}
async function closeTrade(tradeId){
  const price=prompt('Enter exit price:');
  if(!price)return;
  try{
    await fetch('/api/trading/close',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({trade_id:tradeId,exit_price:parseFloat(price)})});
    refreshTradingTab();
  }catch(e){alert('Error: '+e.message);}
}

async function mergeAll() {
  const fs=document.getElementById('fsPanel'),overlay=document.getElementById('fsOverlay'),fsBody=document.getElementById('fsBody');
  document.getElementById('fsTitle').textContent='CROSS-PANEL COMPARISON — MERGE ALL';
  fsBody.innerHTML='<div style="display:flex;align-items:center;justify-content:center;height:100%;color:var(--accent)"><div style="text-align:center"><div style="font-size:24px;font-weight:700;margin-bottom:8px">Merging analyses...</div><div style="color:var(--text-tri)">Comparing all cached tickers</div></div></div>';
  fs.style.display='flex';fs.style.top='5vh';fs.style.left='5vw';fs.style.width='90vw';fs.style.height='90vh';fs.style.opacity='1';fs.style.transform='none';
  overlay.classList.add('show');fsOpen=true;
  try {
    const resp=await fetch('/api/command',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({input:'COMPARE',tier:mergeTier})});
    const result=await resp.json();
    if(!resp.ok)throw new Error(result.detail||'Failed');
    if(result.error||(result.data&&result.data.error)){
      const errMsg=result.error||result.data.error;
      fsBody.innerHTML='<div style="display:flex;align-items:center;justify-content:center;height:100%;text-align:center"><div><div style="font-size:48px;margin-bottom:16px">&#128269;</div><div style="font-size:18px;font-weight:700;color:var(--accent);margin-bottom:8px">Not Enough Data</div><div style="color:var(--text-sec);max-width:400px">'+esc(errMsg)+'</div><div style="color:var(--text-tri);font-size:12px;margin-top:16px">Analyze at least 2 tickers first, then click MERGE ALL</div></div></div>';
      return;
    }
    renderCompareFS(fsBody,result.data);
  }catch(e){fsBody.innerHTML='<div style="color:var(--red);padding:24px;text-align:center"><b>ERROR:</b> '+esc(e.message)+'</div>';}
}

// ── Show default help on panel 0 ──
if(typeof defaultHelp==='function') document.getElementById('body0').innerHTML = defaultHelp();

// ── Key bindings ──
document.getElementById('cmdinput').addEventListener('keydown', e => {
  if(e.key==='Enter'){e.preventDefault();go();}
  else if(e.key==='ArrowUp'){e.preventDefault();if(histIdx<history.length-1){histIdx++;document.getElementById('cmdinput').value=history[histIdx];}}
  else if(e.key==='ArrowDown'){e.preventDefault();if(histIdx>0){histIdx--;document.getElementById('cmdinput').value=history[histIdx];}else{histIdx=-1;document.getElementById('cmdinput').value='';}}
});
document.addEventListener('keydown', e => {
  if(e.key==='Escape'){if(fsOpen){e.preventDefault();closeFullscreen();return;}setCtx(null);document.getElementById('kboverlay').classList.remove('show');return;}
  if(e.key==='F2'){e.preventDefault();mergeAll();return;}
  const yk={F5:'GOVT',F6:'CORP',F7:'EQUITY',F8:'CMDTY',F9:'INDEX',F10:'CURNCY'};
  if(yk[e.key]){e.preventDefault();setCtx(yk[e.key]);return;}
  if(e.key==='F1'){e.preventDefault();toggleKB();return;}
  if(e.ctrlKey&&e.key>='1'&&e.key<='4'){e.preventDefault();setActive(parseInt(e.key)-1);}
});

// ── Clock ──
setInterval(()=>{document.getElementById('clock').textContent=new Date().toLocaleTimeString('en-US',{hour12:false});},1000);

// ── WebSocket for live tickers ──
function connectWS() {
  try {
    const proto=location.protocol==='https:'?'wss:':'ws:';
    const ws=new WebSocket(proto+'//'+location.host+'/ws/live');
    ws.onopen=()=>{document.getElementById('connDot').classList.add('on');};
    ws.onmessage=e=>{
      try{const m=JSON.parse(e.data);if(m.type==='ticker_update'){
        const tape=document.getElementById('tickerTape');
        tape.innerHTML=m.data.map(t=>'<div class="ticker-item"><span class="sym">'+t.ticker+'</span><span>'+fmt(t.price)+'</span><span class="'+(t.change_percent>0?'pos':'neg')+'">'+(t.change_percent>0?'+':'')+fmt(t.change_percent)+'%</span></div>').join('');
      }}catch(x){}
    };
    ws.onclose=()=>{document.getElementById('connDot').classList.remove('on');setTimeout(connectWS,5000);};
  } catch(e) { setTimeout(connectWS,5000); }
}
connectWS();
</script>
</body>
</html>"""


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host=HOST, port=PORT)
