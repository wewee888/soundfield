import concurrent.futures
import html
import json
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path(__file__).resolve().parent.parent
CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
LOCALES_FILE = ROOT / "scripts" / "sample_img_locales.json"
OUT_ROOT = ROOT / "assets" / "images" / "samples"
TMP_DIR = ROOT / "_temp" / "sample_gen"

FONT_STACK = "'Segoe UI', 'Yu Gothic', 'Malgun Gothic', 'Leelawadee UI', 'Microsoft YaHei', system-ui, sans-serif"


def render_a4_html(L: dict, mode: str) -> str:
    if mode == "pro":
        doc_id = "DOC: ST-202610-8902"
        ts = "2026-10-04 22:38:15"
        sub = L["pro_sub"]
        base_lbl = L["baseline_pro"]
        main_db = "54.8"
        badge_cls = "badge-mod"
        badge_txt = f"● {L['badge_mod']}"
        bar_pct = 45.6
        bar_color = "#38BDF8"
        lmax, lmin, laeq, l50 = "72.6", "39.2", "56.4", "52.1"
        l5, l10, l90, l95 = "68.2", "62.4", "42.0", "40.5"
        city, gps, scene = L["city_pro"], L["gps_pro"], L["scene_pro"]
        peak_lbl = "PEAK: 72.6 dB(A)"
        pts = "20,126 105,118 190,120 275,78 360,96 445,104 530,84 615,74 700,110"
        pk_x, pk_y = 275, 78
        sha = "9a7f3c2b8e1d4a6f50c821e90d7432b1fa98e3b47c6d5e1f0a23456789abcdef"
    elif mode == "free":
        doc_id = "DOC: ST-202610-3104"
        ts = "2026-10-04 14:15:22"
        sub = L["free_sub"]
        base_lbl = L["baseline_free"]
        main_db = "48.2"
        badge_cls = "badge-quiet"
        badge_txt = f"● {L['badge_quiet']}"
        bar_pct = 40.2
        bar_color = "#2AFFD4"
        lmax, lmin, laeq, l50 = "64.5", "36.8", "49.6", "47.1"
        l5, l10, l90, l95 = "58.2", "53.4", "39.0", "38.0"
        city, gps, scene = L["city_free"], L["gps_free"], L["scene_free"]
        peak_lbl = "PEAK: 64.5 dB(A)"
        pts = "20,128 105,124 190,90 275,106 360,114 445,104 530,108 615,104 700,116"
        pk_x, pk_y = 190, 90
        sha = L["unsealed"]
    else:  # sentry
        doc_id = "DOC: ST-202610-7731"
        ts = "2026-10-04 23:45:00"
        sub = L["sentry_sub"]
        base_lbl = L["baseline_sentry"]
        main_db = "66.4"
        badge_cls = "badge-warn"
        badge_txt = f"● {L['badge_warn']}"
        bar_pct = 55.3
        bar_color = "#FFB300"
        lmax, lmin, laeq, l50 = "84.1", "49.5", "68.7", "65.0"
        l5, l10, l90, l95 = "78.4", "74.2", "52.8", "50.1"
        city, gps, scene = L["city_sentry"], L["gps_sentry"], L["scene_sentry"]
        peak_lbl = "PEAK: 84.1 dB(A)"
        pts = "20,108 105,76 190,56 275,70 360,84 445,62 530,86 615,106 700,82"
        pk_x, pk_y = 190, 56
        sha = "4b82d910efc6a831b54a79c20d43e51a67f920bcde3456789012345678abcdef"

    top_banner = (
        f'<div class="warn-bar">⚠ {html.escape(L["free_banner"])}</div>'
        if mode == "free"
        else ""
    )
    wm_rows = "".join(
        f'<div class="wm-line">{html.escape(L["free_wm"])} &nbsp;&nbsp; {html.escape(L["free_wm"])}</div>'
        for _ in range(9)
    )
    watermark = f'<div class="wm-layer">{wm_rows}</div>' if mode == "free" else ""
    sha_cls = "sha-warn" if mode == "free" else "sha-ok"

    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:800px;height:1400px;overflow:hidden;position:relative;background:radial-gradient(circle at 50% -10%,#0d253a 0%,#060b14 55%,#04070d 100%);color:#e6f0ff;font-family:{FONT_STACK};padding:22px 26px;display:flex;flex-direction:column;gap:14px}}
.top-meta{{display:flex;justify-content:space-between;align-items:center;font-size:11px;letter-spacing:.08em;color:#8fa6c2;border-bottom:1px solid rgba(255,255,255,.08);padding-bottom:10px}}
.dot-g{{display:inline-block;width:7px;height:7px;border-radius:2px;background:#2affd4;margin-right:8px}}
.doc-pill{{background:rgba(42,255,212,.1);border:1px solid rgba(42,255,212,.35);color:#2affd4;padding:4px 10px;border-radius:6px;font-weight:700;font-family:monospace}}
.warn-bar{{background:rgba(245,158,11,.14);border:1px solid rgba(245,158,11,.45);color:#fbbf24;text-align:center;font-size:12px;font-weight:700;padding:7px 12px;border-radius:8px}}
.brand-row{{display:flex;justify-content:space-between;align-items:center;padding:4px 0}}
.brand-left{{display:flex;align-items:center;gap:12px}}
.logo{{width:40px;height:40px;border-radius:10px;background:rgba(42,255,212,.12);border:1.5px solid #2affd4;display:flex;align-items:center;justify-content:center}}
.brand-title{{font-size:21px;font-weight:800;letter-spacing:.04em}}.brand-title span{{color:#2affd4}}
.brand-sub{{font-size:12px;color:#93a8c4;margin-top:2px}}
.badge-iec{{background:rgba(255,255,255,.05);border:1px solid rgba(255,255,255,.15);padding:4px 10px;border-radius:6px;font-size:11px;font-weight:700;text-align:right;font-family:monospace}}
.sub-line{{display:flex;justify-content:space-between;font-size:11.5px;color:#7f95b2;border-bottom:1px solid rgba(255,255,255,.07);padding-bottom:10px}}
.pass{{color:#2affd4;font-weight:700}}
.card{{background:rgba(13,21,37,.86);border:1px solid rgba(255,255,255,.1);border-radius:12px;padding:16px 18px}}
.hero-top{{display:flex;justify-content:space-between;align-items:center;margin-bottom:6px}}
.hero-kicker{{font-size:11px;color:#89a0bd;letter-spacing:.04em}}
.badge-mod{{background:rgba(56,189,248,.14);border:1px solid rgba(56,189,248,.45);color:#7dd3fc;padding:4px 12px;border-radius:6px;font-size:12px;font-weight:700}}
.badge-quiet{{background:rgba(42,255,212,.12);border:1px solid rgba(42,255,212,.45);color:#2affd4;padding:4px 12px;border-radius:6px;font-size:12px;font-weight:700}}
.badge-warn{{background:rgba(245,158,11,.15);border:1px solid rgba(245,158,11,.5);color:#fbbf24;padding:4px 12px;border-radius:6px;font-size:12px;font-weight:700}}
.hero-val-row{{display:flex;justify-content:space-between;align-items:flex-end;margin:6px 0 12px}}
.big-num{{font-size:56px;font-weight:800;line-height:1;letter-spacing:-.02em}}.big-unit{{font-size:18px;color:#9bb0cb;font-weight:600;margin-left:6px}}
.avg-right{{text-align:right;font-size:12px;color:#8fa6c2}}.avg-right strong{{display:block;font-size:15px;color:#e6f0ff;margin:2px 0}}.avg-delta{{color:#2affd4;font-family:monospace;font-size:11.5px}}
.bar-track{{height:7px;background:rgba(255,255,255,.08);border-radius:99px;position:relative;overflow:visible}}
.bar-fill{{height:100%;width:{bar_pct}%;background:linear-gradient(90deg,#2affd4,{bar_color});border-radius:99px;position:relative}}
.bar-tick{{position:absolute;right:-2px;top:-4px;width:4px;height:15px;background:#fff;border-radius:2px}}
.bar-labels{{display:flex;justify-content:space-between;font-size:11px;color:#859bb8;margin-top:8px}}
.grid-2{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}
.stat-card{{background:rgba(13,21,37,.86);border:1px solid rgba(255,255,255,.1);border-radius:10px;padding:12px 15px}}
.stat-head{{display:flex;justify-content:space-between;font-size:12px;color:#93a8c4;margin-bottom:6px}}
.stat-val{{font-size:26px;font-weight:800;font-family:monospace}}.c-red{{color:#ff5c6c}}.c-green{{color:#2affd4}}.c-blue{{color:#7c9bff}}.c-amber{{color:#ffb520}}
.stat-val span{{font-size:13px;color:#8fa6c2;font-weight:500;margin-left:4px}}
.chart-head{{display:flex;justify-content:space-between;font-size:12px;font-weight:700;margin-bottom:8px;color:#d6e4f7}}
.chart-sub{{font-family:monospace;font-size:11px;color:#7f95b2}}
.section-title{{display:flex;justify-content:space-between;font-size:12px;font-weight:700;color:#d6e4f7;margin-bottom:10px}}
.sub-box{{background:rgba(255,255,255,.025);border:1px solid rgba(255,255,255,.07);border-radius:8px;padding:11px 13px;margin-bottom:10px}}
.sub-box:last-child{{margin-bottom:0}}
.sub-row{{display:flex;justify-content:space-between;font-size:11px;color:#859bb8;margin-bottom:4px}}
.city{{font-size:13.5px;font-weight:700;color:#fff;margin-bottom:3px}}
.scene{{font-size:11.5px;color:#a5b8d1;margin-bottom:4px;line-height:1.45}}
.pct-grid{{display:grid;grid-template-columns:repeat(4,1fr);gap:8px}}
.pct-cell{{background:rgba(255,255,255,.03);border:1px solid rgba(255,255,255,.07);border-radius:7px;padding:8px 10px;display:flex;justify-content:space-between;align-items:center;font-size:11.5px;color:#8fa6c2}}
.pct-cell strong{{color:#fff;font-size:13px;font-family:monospace}}
.cal-line{{display:flex;justify-content:space-between;font-size:11.5px;color:#a5b8d1;padding:2px 0}}
.sha-box{{background:rgba(42,255,212,.04);border:1px solid rgba(255,255,255,.1);border-radius:8px;padding:9px 12px;display:flex;justify-content:space-between;align-items:center;font-family:monospace;font-size:11px;margin-top:8px}}
.sha-ok{{color:#2affd4;font-weight:700}}.sha-warn{{color:#fbbf24;font-weight:700}}
.disc{{font-size:10.5px;line-height:1.5;color:#7f95b2;margin-top:8px}}
.foot{{margin-top:auto;display:flex;justify-content:space-between;font-size:10px;color:#687f9c;letter-spacing:.06em;border-top:1px solid rgba(255,255,255,.06);padding-top:8px}}
.wm-layer{{position:absolute;inset:0;pointer-events:none;overflow:hidden;display:flex;flex-direction:column;justify-content:space-around;transform:rotate(-24deg) scale(1.35);z-index:20}}
.wm-line{{font-size:19px;font-weight:800;letter-spacing:.08em;color:rgba(239,68,68,.24);white-space:nowrap;text-align:center}}
</style></head><body>
{watermark}
<div class="top-meta"><div><span class="dot-g"></span>{html.escape(L["cert_header"])}</div><div class="doc-pill">{doc_id}</div></div>
{top_banner}
<div class="brand-row">
  <div class="brand-left">
    <div class="logo"><svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="#2affd4" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"><polyline points="2 12 6 12 9 5 13 19 16 12 22 12"/></svg></div>
    <div><div class="brand-title">SOUNDTEST<span>.PRO</span></div><div class="brand-sub">{html.escape(sub)}</div></div>
  </div>
  <div class="badge-iec">IEC 61672 CLASS 1<div style="font-size:10px;color:#8fa6c2;margin-top:2px;font-weight:500;">FAST · dBA WEIGHTING</div></div>
</div>
<div class="sub-line"><div>{ts}</div><div>CALIBRATION &nbsp;<span class="pass">VERIFIED (PASS)</span></div></div>

<div class="card">
  <div class="hero-top"><div class="hero-kicker">BASELINE METRIC / {html.escape(base_lbl)}</div><div class="{badge_cls}">{html.escape(badge_txt)}</div></div>
  <div class="hero-val-row">
    <div><span class="big-num">{main_db}</span><span class="big-unit">dB(A)</span></div>
    <div class="avg-right">AVERAGE LEVEL<strong>LAeq (INTEGRATED)</strong><span class="avg-delta">Δ 0.4 dB REF</span></div>
  </div>
  <div class="bar-track"><div class="bar-fill"><div class="bar-tick"></div></div></div>
  <div class="bar-labels"><span>0 dB</span><span style="color:#e6f0ff;font-weight:700;">{main_db} dB</span><span>120 dB</span></div>
</div>

<div class="grid-2">
  <div class="stat-card"><div class="stat-head"><span>{html.escape(L["lbl_max"])}</span><span>PEAK</span></div><div class="stat-val c-red">{lmax}<span>dB</span></div></div>
  <div class="stat-card"><div class="stat-head"><span>{html.escape(L["lbl_min"])}</span><span>FLOOR</span></div><div class="stat-val c-green">{lmin}<span>dB</span></div></div>
  <div class="stat-card"><div class="stat-head"><span>{html.escape(L["lbl_laeq"])}</span><span>AVERAGE</span></div><div class="stat-val c-blue">{laeq}<span>dB</span></div></div>
  <div class="stat-card"><div class="stat-head"><span>{html.escape(L["lbl_l50"])}</span><span>50% PROB</span></div><div class="stat-val c-amber">{l50}<span>dB</span></div></div>
</div>

<div class="card">
  <div class="chart-head"><span>{html.escape(L["trend_title"])}</span><span class="chart-sub">RES: 100ms · 5 MIN</span></div>
  <svg width="712" height="165" viewBox="0 0 712 165" style="display:block;width:100%;">
    <line x1="20" y1="20" x2="700" y2="20" stroke="rgba(255,255,255,.07)" stroke-dasharray="3 3"/>
    <line x1="20" y1="62" x2="700" y2="62" stroke="rgba(255,255,255,.07)" stroke-dasharray="3 3"/>
    <line x1="20" y1="104" x2="700" y2="104" stroke="rgba(255,255,255,.07)" stroke-dasharray="3 3"/>
    <line x1="20" y1="142" x2="700" y2="142" stroke="rgba(255,255,255,.07)"/>
    <text x="20" y="16" fill="#6f85a3" font-size="10">90 dB</text>
    <text x="20" y="58" fill="#6f85a3" font-size="10">65 dB</text>
    <text x="20" y="100" fill="#6f85a3" font-size="10">45 dB</text>
    <text x="20" y="138" fill="#6f85a3" font-size="10">30 dB</text>
    <polyline fill="none" stroke="#2affd4" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" points="{pts}"/>
    <circle cx="{pk_x}" cy="{pk_y}" r="5" fill="#060b14" stroke="#2affd4" stroke-width="2.5"/>
    <rect x="{pk_x-68}" y="{max(2, pk_y-30)}" width="136" height="22" rx="5" fill="#102033" stroke="rgba(255,181,32,.45)"/>
    <text x="{pk_x}" y="{max(16, pk_y-15)}" text-anchor="middle" fill="#ffb520" font-size="11" font-weight="700">● {peak_lbl}</text>
  </svg>
</div>

<div class="card">
  <div class="section-title"><span>{html.escape(L["meta_title"])}</span><span class="pass">● DIGITAL CHAIN VALID</span></div>
  <div class="sub-box">
    <div class="sub-row"><span>{html.escape(L["geo_title"])}</span><span class="pass">RTK ±5M</span></div>
    <div class="city">{html.escape(city)}</div>
    <div class="scene">{html.escape(scene)}</div>
    <div class="sub-row" style="margin:0;"><span>{html.escape(gps)}</span><span>WGS-84 ELLIPSOID</span></div>
  </div>
  <div class="sub-box">
    <div class="sub-row"><span>{html.escape(L["pct_title"])}</span><span>L5 / L10 / L90 / L95</span></div>
    <div class="pct-grid">
      <div class="pct-cell"><span>L5</span><strong>{l5} dB</strong></div>
      <div class="pct-cell"><span>L10</span><strong>{l10} dB</strong></div>
      <div class="pct-cell"><span>L90</span><strong>{l90} dB</strong></div>
      <div class="pct-cell"><span>L95</span><strong>{l95} dB</strong></div>
    </div>
  </div>
  <div class="sub-box">
    <div class="sub-row"><span>{html.escape(L["cal_title"])}</span><span class="pass">CALIBRATED</span></div>
    <div class="cal-line"><span>{html.escape(L["cal_r1"])}</span><span class="pass">PASS (94.0 dB @ 1kHz)</span></div>
    <div class="cal-line"><span>{html.escape(L["cal_r2"])}</span><strong>-12.0 dB</strong></div>
    <div class="cal-line"><span>{html.escape(L["cal_r3"])}</span><strong>±1.2 dB</strong></div>
  </div>
  <div class="sha-box"><span>SHA-256 FINGERPRINT:</span><span class="{sha_cls}">{html.escape(sha)}</span></div>
  <p class="disc">{html.escape(L["disclaimer"])}</p>
</div>
<div class="foot"><span>SOUNDTEST LABS · ACOUSTIC EVIDENCE ARCHIVE</span><strong style="color:#fff;">SOUNDTEST.PRO</strong></div>
</body></html>"""


def render_hud_html(L: dict) -> str:
    return f"""<!doctype html>
<html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1200px;height:800px;overflow:hidden;background:radial-gradient(circle at 20% 20%,#0b1a2e 0%,#050912 65%,#03060b 100%);color:#e6f0ff;font-family:{FONT_STACK};padding:26px 38px;display:flex;flex-direction:column;justify-content:space-between}}
.top{{display:flex;justify-content:space-between;align-items:flex-start;border-bottom:2px solid #2affd4;padding-bottom:12px}}
.title{{font-size:26px;font-weight:800;color:#2affd4;letter-spacing:.03em}}
.sub{{font-size:15px;color:#b8cbe0;margin-top:4px}}
.ts{{text-align:right;font-family:monospace;font-size:16px;color:#d6e4f7;line-height:1.5}}
.mid{{display:flex;align-items:center;justify-content:space-between;gap:28px;margin:12px 0}}
.scene-box{{width:470px;height:260px;border:1.5px solid rgba(42,255,212,.35);border-radius:10px;background:linear-gradient(180deg,#081426,#040a14);position:relative;overflow:hidden;padding:18px;display:flex;flex-direction:column;justify-content:flex-end}}
.win-grid{{position:absolute;inset:24px;display:grid;grid-template-columns:repeat(6,1fr);gap:14px;opacity:.35}}
.win-dot{{width:6px;height:6px;border-radius:1px;background:#38bdf8}}.win-dot.a{{background:#f59e0b}}
.big-db{{position:relative;z-index:2;font-size:84px;font-weight:800;color:#ff6b1a;line-height:1}}
.wave-box{{flex:1;display:flex;align-items:center;justify-content:center}}
.status{{font-size:24px;font-weight:700;color:#f1f5f9;margin:4px 0 10px}}
.cards{{display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-bottom:12px}}
.mcard{{background:rgba(255,255,255,.04);border:1px solid rgba(255,255,255,.15);border-radius:12px;padding:14px 18px}}
.mcard span{{display:block;font-size:13px;color:#9bb0cb;margin-bottom:6px}}
.mcard strong{{font-size:26px;font-family:monospace}}
.meta{{font-size:14px;line-height:1.75;color:#cbd8e8}}
.meta strong{{color:#fff}}
.disc{{font-size:12px;color:#7f95b2;border-top:1px solid rgba(255,255,255,.08);padding-top:10px}}
</style></head><body>
<div class="top">
  <div><div class="title">SOUNDTEST.PRO · {html.escape(L["hud_title"])}</div><div class="sub">{html.escape(L["hud_sub"])}</div></div>
  <div class="ts">2026-10-04 22:38:15<br>dBA · FAST · 48kHz</div>
</div>
<div class="mid">
  <div class="scene-box">
    <div class="win-grid">
      <div class="win-dot"></div><div class="win-dot a"></div><div class="win-dot"></div><div class="win-dot"></div><div class="win-dot a"></div><div class="win-dot"></div>
      <div class="win-dot a"></div><div class="win-dot"></div><div class="win-dot"></div><div class="win-dot a"></div><div class="win-dot"></div><div class="win-dot"></div>
      <div class="win-dot"></div><div class="win-dot"></div><div class="win-dot a"></div><div class="win-dot"></div><div class="win-dot"></div><div class="win-dot a"></div>
    </div>
    <div class="big-db">73 dB</div>
  </div>
  <div class="wave-box">
    <svg width="610" height="140" viewBox="0 0 610 140"><path d="M10 70 Q50 20 90 70 T170 70 T250 70 T330 70 T410 70 T490 70 T570 70 T600 70" fill="none" stroke="#1e9c80" stroke-width="4" stroke-linecap="round"/></svg>
  </div>
</div>
<div class="status">{html.escape(L["hud_status"])}</div>
<div class="cards">
  <div class="mcard"><span>LAeq</span><strong style="color:#38bdf8;">56.4 dB</strong></div>
  <div class="mcard"><span>AVG</span><strong style="color:#38bdf8;">54.8 dB</strong></div>
  <div class="mcard"><span>PEAK</span><strong style="color:#ff6b1a;">72.6 dB</strong></div>
  <div class="mcard"><span>MIN</span><strong style="color:#2affd4;">39.2 dB</strong></div>
</div>
<div class="meta">
  <div><strong>{html.escape(L["hud_loc_lbl"])}:</strong> {html.escape(L["city_pro"])}</div>
  <div><strong>{html.escape(L["hud_gps_lbl"])}:</strong> {html.escape(L["gps_pro"])} · WGS-84</div>
  <div><strong>{html.escape(L["hud_set_lbl"])}:</strong> dBA · FAST · -12.0 dB · Gain +18.0 dB · 48kHz</div>
  <div><strong>{html.escape(L["hud_pct_lbl"])}:</strong> L5 68.2 · L10 62.4 · L50 52.1 · L95 40.5 dB · ±1.2 dB</div>
  <div><strong>{html.escape(L["hud_dev_lbl"])}:</strong> iPhone 15 Pro / Safari Mobile 18.0 · DOC: ST-202610-8902</div>
</div>
<div class="disc">{html.escape(L["disclaimer"])}</div>
</body></html>"""


def render_one(job):
    html_path, png_path, w, h = job
    png_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        CHROME,
        "--headless=new",
        "--disable-gpu",
        "--hide-scrollbars",
        "--force-device-scale-factor=1",
        f"--window-size={w},{h}",
        f"--screenshot={png_path}",
        html_path.as_uri(),
    ]
    subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    return png_path


def main():
    locales = json.loads(LOCALES_FILE.read_text(encoding="utf-8"))
    if TMP_DIR.exists():
        shutil.rmtree(TMP_DIR)
    TMP_DIR.mkdir(parents=True, exist_ok=True)

    jobs = []
    for lang, L in locales.items():
        lang_tmp = TMP_DIR / lang
        lang_tmp.mkdir(parents=True, exist_ok=True)
        out_dir = OUT_ROOT / lang
        specs = [
            ("sample_report_pro_official", render_a4_html(L, "pro"), 800, 1400),
            ("sample_report_free_preview", render_a4_html(L, "free"), 800, 1400),
            ("sample_report_sentry_construction", render_a4_html(L, "sentry"), 800, 1400),
            ("sample_photo_watermark", render_hud_html(L), 1200, 800),
        ]
        for stem, markup, w, h in specs:
            hp = lang_tmp / f"{stem}.html"
            hp.write_text(markup, encoding="utf-8")
            jobs.append((hp, out_dir / f"{stem}.png", w, h))

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        results = list(ex.map(render_one, jobs))

    shutil.rmtree(TMP_DIR, ignore_errors=True)
    print(f"Rendered {len(results)} PNGs:")
    for p in results:
        sz = p.stat().st_size // 1024
        assert sz >= 25, f"Unexpected tiny PNG: {p} ({sz} KB)"
        print(f"  {p.relative_to(ROOT)} ({sz} KB)")


if __name__ == "__main__":
    main()
