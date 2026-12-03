import html
import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "scripts" / "samples_data"
IMG_LOCALES = json.loads((ROOT / "scripts" / "sample_img_locales.json").read_text(encoding="utf-8"))

HREFLANGS = """  <link rel="alternate" hreflang="x-default" href="https://soundtest.pro/samples"/>
  <link rel="alternate" hreflang="de" href="https://soundtest.pro/de/samples"/>
  <link rel="alternate" hreflang="en" href="https://soundtest.pro/en/samples"/>
  <link rel="alternate" hreflang="es" href="https://soundtest.pro/es/samples"/>
  <link rel="alternate" hreflang="fr" href="https://soundtest.pro/fr/samples"/>
  <link rel="alternate" hreflang="ja" href="https://soundtest.pro/ja/samples"/>
  <link rel="alternate" hreflang="ko" href="https://soundtest.pro/ko/samples"/>
  <link rel="alternate" hreflang="th" href="https://soundtest.pro/th/samples"/>
  <link rel="alternate" hreflang="vi" href="https://soundtest.pro/vi/samples"/>
  <link rel="alternate" hreflang="zh" href="https://soundtest.pro/zh/samples"/>"""

FOOTER_LANGS = """          <div class="footer-flags" aria-label="Language matrix">
            <a class="footer-flag" href="/" title="English">English</a>
            <a class="footer-flag" href="/zh/" title="中文">中文</a>
            <a class="footer-flag" href="/es/" title="Español">Español</a>
            <a class="footer-flag" href="/fr/" title="Français">Français</a>
            <a class="footer-flag" href="/de/" title="Deutsch">Deutsch</a>
            <a class="footer-flag" href="/ja/" title="日本語">日本語</a>
            <a class="footer-flag" href="/ko/" title="한국어">한국어</a>
            <a class="footer-flag" href="/vi/" title="Tiếng Việt">Tiếng Việt</a>
            <a class="footer-flag" href="/th/" title="ไทย">ไทย</a>
          </div>"""

FOOTER_COL_LANGS = """        <div class="footer-col">
          <h4>{hdr}</h4>
          <ul>
            <li><a href="/">English</a></li>
            <li><a href="/zh/">中文</a></li>
            <li><a href="/es/">Español</a></li>
            <li><a href="/fr/">Français</a></li>
            <li><a href="/de/">Deutsch</a></li>
            <li><a href="/ja/">日本語</a></li>
            <li><a href="/ko/">한국어</a></li>
            <li><a href="/vi/">Tiếng Việt</a></li>
            <li><a href="/th/">ไทย</a></li>
          </ul>
        </div>"""


def parse_lat_lng(gps_str: str):
    m = re.search(r"(-?\d+\.\d+)\s*,\s*(-?\d+\.\d+)", gps_str)
    if m:
        return m.group(1), m.group(2)
    return "40.754900", "-73.984000"


def render_page(d: dict, is_root: bool) -> str:
    lang = d["lang"]
    pfx = "" if is_root else f"/{lang}"
    canon = "https://soundtest.pro/samples" if is_root else f"https://soundtest.pro/{lang}/samples"
    app_url = "/soundtest.html" if (is_root or lang == "en") else f"/soundtest.html?lang={lang}"
    uc_pfx = "/use-cases" if (is_root or lang == "en") else f"/use-cases/{lang}"
    img_dir = f"/assets/images/samples/{lang}"

    img_pro = f"{img_dir}/sample_report_pro_official.png?v=20261203c"
    img_hud = f"{img_dir}/sample_photo_watermark.png?v=20261203c"
    img_free = f"{img_dir}/sample_report_free_preview.png?v=20261203c"
    img_sentry = f"{img_dir}/sample_report_sentry_construction.png?v=20261203c"

    lat, lng = parse_lat_lng(IMG_LOCALES[lang]["gps_pro"])
    lat_short, lng_short = f"{float(lat):.4f}", f"{float(lng):.4f}"

    bc_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": d["bc_home"], "item": f"https://soundtest.pro{pfx}/"},
            {"@type": "ListItem", "position": 2, "name": d["bc_samples"], "item": canon},
        ],
    }, ensure_ascii=False)
    img_json = json.dumps({
        "@context": "https://schema.org",
        "@type": "ImageObject",
        "contentUrl": f"https://soundtest.pro{img_pro}",
        "url": f"https://soundtest.pro{img_pro}",
        "name": d["bc_samples"],
        "description": d["s1"]["title"],
        "width": "800",
        "height": "1400",
        "author": {"@type": "Organization", "name": "SOUNDTEST.PRO"},
        "copyrightHolder": {"@type": "Organization", "name": "SOUNDTEST.PRO"},
    }, ensure_ascii=False)

    manifest_obj = {
        "schema": "soundtest.pro-evidence-manifest-v1",
        "evidenceId": "STP-202610-8902",
        "exportedAt": "2026-10-04T22:38:25.000Z",
        "mediaFile": "soundtest-evidence-2026-10-04.webm",
        "hashes": {
            "mediaSha256": "9a7f3c2b8e1d4a6f50c821e90d7432b1fa98e3b47c6d5e1f0a23456789abcdef",
            "metadataSha256": "4b82d910efc6a831b54a79c20d43e51a67f920bcde3456789012345678abcdef",
        },
        "record": {
            "time": "2026-10-04T22:38:15.000Z",
            "durationSeconds": 15,
            "avgDb": 54.8,
            "peakDb": 72.6,
            "minDb": 39.2,
            "leqDb": 56.4,
            "ln": {"L5": 68.2, "L10": 62.4, "L50": 52.1, "L90": 42.0, "L95": 40.5},
            "weighting": "dBA",
            "timeWeight": "FAST",
            "calibration": {"calOffset": -12.0, "micGainDb": 18.0, "errorRange": "1.2"},
            "location": {"lat": float(lat), "lng": float(lng), "acc": 5, "address": d["s6"]["addr"]},
        },
        "compliance": ["ISO 1996 Environmental Noise Assessment", "IEC 61672 Class 1 Filter Reference Calculations"],
        "disclaimer": d["s6"]["disc"],
    }
    manifest_pretty = html.escape(json.dumps(manifest_obj, indent=2, ensure_ascii=False))

    nav, h, t, s1, s2, s3, s4, s5, s6, g, lb, f = (
        d["nav"], d["hero"], d["tabs"], d["s1"], d["s2"], d["s3"], d["s4"], d["s5"], d["s6"], d["guide"], d["lb"], d["footer"]
    )
    csv_hdr_th = "".join(f"<th>{x}</th>" for x in ["ID", s5["hdrs"][0], s5["hdrs"][1], "LAeq", s5["hdrs"][2], "L10", "L50", s5["hdrs"][3], s5["hdrs"][4], s5["hdrs"][5]])

    def li_list(items, cls=""):
        attr = f' style="{cls}"' if cls else ""
        return "\n              ".join(f"<li{attr}>{it}</li>" for it in items)

    csv_addr = d["s6"]["addr"].replace('"', "'")
    csv_disc = d["s6"]["disc"].replace('"', "'")
    csv_rows_js = (
        f"ID,Evidence_ID,Date,Time,Duration(s),LAeq_dB,Avg_dB,Peak_dB,Min_dB,L5_dB,L10_dB,L50_dB,L90_dB,L95_dB,Weighting,TimeWeight,Media_SHA256,Metadata_SHA256,Estimated_Error,Place,Lat,Lng,Acc_m,Disclaimer\\n"
        f"#001,STP-202610-8902,2026-10-04,22:38:15,1,42.5,41.2,48.0,39.2,46.5,45.0,40.2,39.5,39.2,dBA,FAST,9a7f3c2b8e1d4a6f50c821e90d7432b1fa98e3b47c6d5e1f0a23456789abcdef,4b82d910efc6a831b54a79c20d43e51a67f920bcde3456789012345678abcdef,1.2,\"{csv_addr}\",{lat},{lng},5,\"{csv_disc}\"\\n"
        f"#002,STP-202610-8902,2026-10-04,22:38:16,2,43.1,43.5,49.2,39.5,48.0,46.1,40.5,39.8,39.4,dBA,FAST,9a7f3c2b8e1d4a6f50c821e90d7432b1fa98e3b47c6d5e1f0a23456789abcdef,4b82d910efc6a831b54a79c20d43e51a67f920bcde3456789012345678abcdef,1.2,\"{csv_addr}\",{lat},{lng},5,\"{csv_disc}\"\\n"
        f"#003,STP-202610-8902,2026-10-04,22:38:17,3,49.8,58.4,60.1,40.1,59.0,54.2,42.1,40.0,39.6,dBA,FAST,9a7f3c2b8e1d4a6f50c821e90d7432b1fa98e3b47c6d5e1f0a23456789abcdef,4b82d910efc6a831b54a79c20d43e51a67f920bcde3456789012345678abcdef,1.2,\"{csv_addr}\",{lat},{lng},5,\"{csv_disc}\"\\n"
        f"#004,STP-202610-8902,2026-10-04,22:38:18,4,56.4,72.6,72.6,40.8,70.5,62.4,52.1,41.5,40.2,dBA,FAST,9a7f3c2b8e1d4a6f50c821e90d7432b1fa98e3b47c6d5e1f0a23456789abcdef,4b82d910efc6a831b54a79c20d43e51a67f920bcde3456789012345678abcdef,1.2,\"{csv_addr}\",{lat},{lng},5,\"{csv_disc}\""
    )

    zoom_svg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.35-4.35"/><path d="M11 8v6M8 11h6"/></svg>'
    dl_svg = '<svg width="15" height="15" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="7 10 12 15 17 10"/><line x1="12" y1="15" x2="12" y2="3"/></svg>'

    return f"""<!DOCTYPE html>
<html lang="{d["html_lang"]}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="description" content="{d["meta_desc"]}">
  <meta name="keywords" content="{d["meta_kw"]}">
  <title>{d["title"]}</title>
  <link rel="canonical" href="{canon}">
{HREFLANGS}
  <link rel="alternate" type="text/markdown" href="https://soundtest.pro/llms.txt" title="LLMs.txt">
  <link rel="stylesheet" href="/assets/site.css?v=20261203b">
  <link rel="manifest" href="/manifest.webmanifest">
  <script src="/assets/lang-flags.js?v=20261203b" defer></script>
  <script src="/assets/site-i18n.js?v=20261005j" defer></script>
  <script src="/assets/site-auth.js?v=20261006a" defer></script>
  <script src="/assets/site-experience.js?v=20261011" defer></script>
  <meta property="og:type" content="website">
  <meta property="og:site_name" content="SOUNDTEST.PRO">
  <meta property="og:url" content="{canon}">
  <meta property="og:title" content="{d["title"]}">
  <meta property="og:description" content="{d["meta_desc"]}">
  <meta property="og:image" content="https://soundtest.pro{img_pro}">
  <meta property="og:image:width" content="800">
  <meta property="og:image:height" content="1400">
  <meta property="og:locale" content="{d["og_locale"]}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{d["title"]}">
  <meta name="twitter:description" content="{d["meta_desc"]}">
  <meta name="twitter:image" content="https://soundtest.pro{img_pro}">
  <script type="application/ld+json">{bc_json}</script>
  <script type="application/ld+json">{img_json}</script>
  <script async src="https://www.googletagmanager.com/gtag/js?id=G-81TT89GC8L"></script>
  <script>
    window.dataLayer = window.dataLayer || [];
    function gtag(){{dataLayer.push(arguments);}}
    gtag('js', new Date());
    gtag('config', 'G-81TT89GC8L');
  </script>
</head>
<body>
  <main class="site-shell">
    <nav class="site-nav site-nav--floating" aria-label="Primary">
      <div class="site-nav-main">
        <a class="brand brand-glow" href="{pfx}/" aria-label="SOUNDTEST.PRO home">
          <span class="brand-mark" aria-hidden="true"></span>
          <span class="brand-text">SOUNDTEST<small>.PRO</small></span>
        </a>
        <div class="nav-links">
          <a href="{pfx}/">{nav["home"]}</a>
          <a href="{app_url}">{nav["app"]}</a>
          <a href="{pfx}/samples.html" class="active">{nav["samples"]}</a>
          <a href="{pfx}/accuracy.html">{nav["acc"]}</a>
          <a href="{pfx}/standards.html">{nav["std"]}</a>
          <a href="{pfx}/noise-levels.html">{nav["lvl"]}</a>
          <a href="{pfx}/auth.html">{nav["acct"]}</a>
        </div>
      </div>
      <div class="nav-utility">
        <a class="nav-upgrade" href="{pfx}/#pricing">
          <span class="star" aria-hidden="true">★</span>
          <span>{nav["up"]}</span>
        </a>
      </div>
    </nav>

    <section class="hero page-hero">
      <div class="hero-split">
        <div class="hero-split-text reveal">
          <span class="privacy-badge">{h["badge"]}</span>
          <span class="eyebrow">{h["eyebrow"]}</span>
          <h1 class="hero-headline"><span class="hero-title-main">{h["h1_main"]}</span> | <em>{h["h1_em"]}</em></h1>
          <p class="hero-lead">{h["lead"]}</p>
          <div class="hero-actions">
            <a class="button primary" href="{app_url}">{h["cta_start"]}</a>
            <a class="button" href="{pfx}/accuracy.html">{h["cta_acc"]}</a>
          </div>
        </div>
        <aside class="echo-stage reveal" aria-label="SOUNDTEST.PRO">
          <div class="echo-stage-tags">
            <span class="echo-stage-tag"><span class="dot" aria-hidden="true"></span>{h["t1"]}</span>
            <span class="echo-stage-tag"><span class="dot violet" aria-hidden="true"></span>{h["t2"]}</span>
            <span class="echo-stage-tag"><span class="dot rose" aria-hidden="true"></span>{h["t3"]}</span>
          </div>
          <div class="echo-mascot" role="img" aria-label="SOUNDTEST.PRO Sentry"></div>
          <div class="echo-hud" aria-hidden="true">
            <span class="echo-hud-dot" style="background:var(--accent-3)"></span>
            <span class="echo-hud-value" style="color:var(--accent-3)">REC</span>
            <span class="echo-hud-label">{h["hud_lbl"]}</span>
          </div>
        </aside>
      </div>
    </section>

    <div class="samples-filter-bar reveal" role="toolbar" aria-label="Sample Category Filters">
      <button type="button" class="sample-tab-btn active" data-category="all">{t["all"]} <span class="tab-count">6</span></button>
      <button type="button" class="sample-tab-btn" data-category="pro-report">{t["pro"]} <span class="tab-count">Pro</span></button>
      <button type="button" class="sample-tab-btn" data-category="hud-photo">{t["hud"]} <span class="tab-count">Photo</span></button>
      <button type="button" class="sample-tab-btn" data-category="comparison">{t["cmp"]} <span class="tab-count">Compare</span></button>
      <button type="button" class="sample-tab-btn" data-category="sentry">{t["sentry"]} <span class="tab-count">Sentry</span></button>
      <button type="button" class="sample-tab-btn" data-category="csv-data">{t["csv"]} <span class="tab-count">CSV</span></button>
      <button type="button" class="sample-tab-btn" data-category="json-manifest">{t["json"]} <span class="tab-count">SHA-256</span></button>
    </div>

    <div class="samples-list">
      <section class="sample-card-deluxe reveal" data-sample-category="pro-report">
        <div class="sample-preview-media" data-lightbox-src="{img_pro}" data-lightbox-title="{s1["title"]}" title="{s1["pill"]}">
          <span class="sample-floating-tag tag-pro">{s1["tag"]}</span>
          <img src="{img_pro}" alt="{s1["alt"]}" width="800" height="1400" loading="eager" fetchpriority="high">
          <div class="sample-preview-overlay"><span class="sample-zoom-pill">{zoom_svg} {s1["pill"]}</span></div>
        </div>
        <div class="sample-info-pane">
          <div>
            <div class="sample-meta-header"><span class="sample-doc-id">DOC: ST-202610-8902</span><span class="sample-scenario-badge">{s1["badge"]}</span></div>
            <h2 class="sample-title">{s1["title"]}</h2>
            <p class="sample-desc">{s1["desc"]}</p>
            <div class="sample-metrics-strip">
              <div class="sample-metric-item"><span class="sample-metric-label">{s1["m"][0]}</span><span class="sample-metric-value val-orange">72.6 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s1["m"][1]}</span><span class="sample-metric-value val-amber">56.4 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s1["m"][2]}</span><span class="sample-metric-value val-orange">62.4 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s1["m"][3]}</span><span class="sample-metric-value val-green">±5m</span></div>
            </div>
            <ul class="sample-checklist">
              {li_list(s1["c"])}
            </ul>
          </div>
          <div class="sample-actions-row">
            <button type="button" class="btn-sample-zoom" data-lightbox-src="{img_pro}" data-lightbox-title="{s1["title"]}">{s1["zoom"]}</button>
            <a href="{img_pro}" download="soundtest-pro-official-report-{lang}.png" class="btn-sample-dl">{dl_svg} {s1["dl"]}</a>
            <a href="{app_url}" class="button primary" style="font-size:13px;padding:9px 18px;">{s1["go"]}</a>
          </div>
        </div>
      </section>

      <section class="sample-card-deluxe reverse reveal" data-sample-category="hud-photo">
        <div class="sample-preview-media" data-lightbox-src="{img_hud}" data-lightbox-title="{s2["title"]}" title="{s2["pill"]}">
          <span class="sample-floating-tag tag-photo">{s2["tag"]}</span>
          <img src="{img_hud}" alt="{s2["alt"]}" width="1200" height="800" loading="lazy">
          <div class="sample-preview-overlay"><span class="sample-zoom-pill">{zoom_svg} {s2["pill"]}</span></div>
        </div>
        <div class="sample-info-pane">
          <div>
            <div class="sample-meta-header"><span class="sample-doc-id">HUD: PHOTO-LIVE-8902</span><span class="sample-scenario-badge">{s2["badge"]}</span></div>
            <h2 class="sample-title">{s2["title"]}</h2>
            <p class="sample-desc">{s2["desc"]}</p>
            <div class="sample-metrics-strip">
              <div class="sample-metric-item"><span class="sample-metric-label">{s2["m"][0]}</span><span class="sample-metric-value val-orange">73 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s2["m"][1]}</span><span class="sample-metric-value val-amber">54.8 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s2["m"][2]}</span><span class="sample-metric-value val-green">39.2 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s2["m"][3]}</span><span class="sample-metric-value">48kHz / 16b</span></div>
            </div>
            <ul class="sample-checklist">
              {li_list(s2["c"])}
            </ul>
          </div>
          <div class="sample-actions-row">
            <button type="button" class="btn-sample-zoom" data-lightbox-src="{img_hud}" data-lightbox-title="{s2["title"]}">{s1["zoom"]}</button>
            <a href="{img_hud}" download="soundtest-photo-hud-{lang}.png" class="btn-sample-dl">{dl_svg} {s2["dl"]}</a>
            <a href="{app_url}" class="button primary" style="font-size:13px;padding:9px 18px;">{s2["go"]}</a>
          </div>
        </div>
      </section>

      <section class="comparison-showcase reveal" data-sample-category="comparison">
        <div style="text-align:center;max-width:760px;margin:0 auto 1.5rem;">
          <span class="privacy-badge">{s3["badge"]}</span>
          <h2 style="font-size:1.8rem;font-weight:800;color:#fff;margin:0.5rem 0;">{s3["title"]}</h2>
          <p style="font-size:0.95rem;color:var(--tx2);line-height:1.6;">{s3["desc"]}</p>
        </div>
        <div class="comparison-grid">
          <div class="comparison-box">
            <div class="comparison-img-wrap" data-lightbox-src="{img_free}" data-lightbox-title="{s3["free_title"]}">
              <span class="sample-floating-tag tag-watermark">{s3["free_tag"]}</span>
              <img src="{img_free}" alt="{s3["free_alt"]}" width="800" height="1400" loading="lazy">
              <div class="sample-preview-overlay"><span class="sample-zoom-pill">{s3["free_pill"]}</span></div>
            </div>
            <h3 style="font-size:1.2rem;font-weight:700;color:#fff;margin-bottom:0.75rem;">{s3["free_title"]}</h3>
            <ul class="sample-checklist" style="margin-bottom:1.5rem;">
              {li_list(s3["free_c"], "color:var(--tx2);")}
            </ul>
            <div style="margin-top:auto;">
              <button type="button" class="btn-sample-zoom" style="width:100%;justify-content:center;" data-lightbox-src="{img_free}" data-lightbox-title="{s3["free_title"]}">{s3["free_btn"]}</button>
            </div>
          </div>
          <div class="comparison-box is-pro">
            <div class="comparison-img-wrap" data-lightbox-src="{img_pro}" data-lightbox-title="{s3["pro_title"]}">
              <span class="sample-floating-tag tag-pro">{s3["pro_tag"]}</span>
              <img src="{img_pro}" alt="{s3["pro_alt"]}" width="800" height="1400" loading="lazy">
              <div class="sample-preview-overlay"><span class="sample-zoom-pill">{s3["pro_pill"]}</span></div>
            </div>
            <h3 style="font-size:1.2rem;font-weight:700;color:#2AFFD4;margin-bottom:0.75rem;">{s3["pro_title"]}</h3>
            <ul class="sample-checklist" style="margin-bottom:1.5rem;">
              {li_list(s3["pro_c"])}
            </ul>
            <div style="margin-top:auto;display:flex;gap:10px;">
              <button type="button" class="btn-sample-zoom" style="flex:1;justify-content:center;" data-lightbox-src="{img_pro}" data-lightbox-title="{s3["pro_title"]}">{s3["pro_btn"]}</button>
              <a href="{pfx}/#pricing" class="button primary" style="flex:1;text-align:center;padding:9px 12px;font-size:13px;">{s3["pro_up"]}</a>
            </div>
          </div>
        </div>
      </section>

      <section class="sample-card-deluxe reveal" data-sample-category="sentry">
        <div class="sample-preview-media" data-lightbox-src="{img_sentry}" data-lightbox-title="{s4["title"]}" title="{s1["pill"]}">
          <span class="sample-floating-tag tag-sentry">{s4["tag"]}</span>
          <img src="{img_sentry}" alt="{s4["alt"]}" width="800" height="1400" loading="lazy">
          <div class="sample-preview-overlay"><span class="sample-zoom-pill">{zoom_svg} {s1["pill"]}</span></div>
        </div>
        <div class="sample-info-pane">
          <div>
            <div class="sample-meta-header"><span class="sample-doc-id">DOC: ST-202610-7731</span><span class="sample-scenario-badge">{s4["badge"]}</span></div>
            <h2 class="sample-title">{s4["title"]}</h2>
            <p class="sample-desc">{s4["desc"]}</p>
            <div class="sample-metrics-strip">
              <div class="sample-metric-item"><span class="sample-metric-label">{s4["m"][0]}</span><span class="sample-metric-value val-red">84.1 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s4["m"][1]}</span><span class="sample-metric-value val-orange">68.7 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s4["m"][2]}</span><span class="sample-metric-value val-red">+29.1 dB</span></div>
              <div class="sample-metric-item"><span class="sample-metric-label">{s4["m"][3]}</span><span class="sample-metric-value">55.0 dB</span></div>
            </div>
            <ul class="sample-checklist">
              {li_list(s4["c"])}
            </ul>
          </div>
          <div class="sample-actions-row">
            <button type="button" class="btn-sample-zoom" data-lightbox-src="{img_sentry}" data-lightbox-title="{s4["title"]}">{s1["zoom"]}</button>
            <a href="{img_sentry}" download="soundtest-construction-sentry-{lang}.png" class="btn-sample-dl">{dl_svg} {s1["dl"]}</a>
            <a href="{uc_pfx}/construction-noise-monitoring.html" class="button" style="font-size:13px;padding:9px 18px;">{s4["guide"]}</a>
          </div>
        </div>
      </section>

      <section class="sample-card-deluxe reverse reveal" data-sample-category="csv-data">
        <div class="sample-info-pane" style="order:2;">
          <div>
            <div class="sample-meta-header"><span class="sample-doc-id">EXPORT: CSV-TIME-SERIES</span><span class="sample-scenario-badge">{s5["badge"]}</span></div>
            <h2 class="sample-title">{s5["title"]}</h2>
            <p class="sample-desc">{s5["desc"]}</p>
            <ul class="sample-checklist">
              {li_list(s5["c"])}
            </ul>
          </div>
          <div class="sample-actions-row">
            <button type="button" class="btn-sample-zoom" id="copyCsvBtn">{s5["copy"]}</button>
            <button type="button" class="btn-sample-dl" id="dlCsvSampleBtn">{dl_svg} {s5["dl"]}</button>
          </div>
        </div>
        <div class="code-preview-wrap" style="order:1;display:flex;flex-direction:column;">
          <div class="code-preview-topbar">
            <span class="code-preview-title">soundtest.pro-timeseries-preview.csv</span>
            <span style="font-size:11px;color:rgba(214,232,250,0.6);">UTF-8 · RFC 4180</span>
          </div>
          <div class="csv-table-preview-wrap">
            <table class="csv-styled-table" id="sampleCsvTable">
              <thead><tr>{csv_hdr_th}</tr></thead>
              <tbody>
                <tr><td>#001</td><td>22:38:15</td><td style="color:#2AFFD4;font-weight:700;">41.2</td><td>42.5</td><td>48.0</td><td>45.0</td><td>40.2</td><td>dBA / FAST</td><td>{lat_short}, {lng_short}</td><td style="color:#818cf8;">9a7f3c...</td></tr>
                <tr><td>#002</td><td>22:38:16</td><td style="color:#2AFFD4;font-weight:700;">43.5</td><td>43.1</td><td>49.2</td><td>46.1</td><td>40.5</td><td>dBA / FAST</td><td>{lat_short}, {lng_short}</td><td style="color:#818cf8;">9a7f3c...</td></tr>
                <tr><td>#003</td><td>22:38:17</td><td style="color:#FFB300;font-weight:700;">58.4</td><td>49.8</td><td>60.1</td><td>54.2</td><td>42.1</td><td>dBA / FAST</td><td>{lat_short}, {lng_short}</td><td style="color:#818cf8;">9a7f3c...</td></tr>
                <tr><td>#004</td><td>22:38:18</td><td style="color:#FF3B30;font-weight:800;">72.6 ★</td><td>56.4</td><td>72.6</td><td>62.4</td><td>52.1</td><td>dBA / FAST</td><td>{lat_short}, {lng_short}</td><td style="color:#818cf8;">9a7f3c...</td></tr>
              </tbody>
            </table>
          </div>
        </div>
      </section>

      <section class="sample-card-deluxe reveal" data-sample-category="json-manifest">
        <div class="sample-info-pane">
          <div>
            <div class="sample-meta-header"><span class="sample-doc-id">SPEC: MANIFEST-V1</span><span class="sample-scenario-badge">{s6["badge"]}</span></div>
            <h2 class="sample-title">{s6["title"]}</h2>
            <p class="sample-desc">{s6["desc"]}</p>
            <ul class="sample-checklist">
              {li_list(s6["c"])}
            </ul>
          </div>
          <div class="sample-actions-row">
            <button type="button" class="btn-sample-zoom" id="copyJsonBtn">{s6["copy"]}</button>
            <button type="button" class="btn-sample-dl" id="dlJsonSampleBtn">{dl_svg} {s6["dl"]}</button>
          </div>
        </div>
        <div class="code-preview-wrap">
          <div class="code-preview-topbar">
            <span class="code-preview-title">soundtest.pro-STP-202610-8902-manifest.json</span>
            <span style="font-size:11px;color:rgba(214,232,250,0.6);">JSON Schema v1</span>
          </div>
          <pre class="code-preview-body" id="sampleJsonCode"><code>{manifest_pretty}</code></pre>
        </div>
      </section>
    </div>

    <section class="section grid two reveal" style="margin-top:3rem;">
      <div class="card">
        <div class="card-badge">{g["g1_badge"]}</div>
        <h2 style="font-size:1.35rem;font-weight:800;color:#fff;margin-bottom:0.75rem;">{g["g1_title"]}</h2>
        <ul class="check-list">
          {li_list(g["g1_c"])}
        </ul>
      </div>
      <div class="card" style="border-color:rgba(239,68,68,0.3);background:linear-gradient(180deg,rgba(239,68,68,0.05) 0%,rgba(10,16,30,0.8) 100%);">
        <div class="card-badge" style="background:rgba(239,68,68,0.2);color:#fca5a5;border-color:rgba(239,68,68,0.4);">{g["g2_badge"]}</div>
        <h2 style="font-size:1.35rem;font-weight:800;color:#fff;margin-bottom:0.75rem;">{g["g2_title"]}</h2>
        <p style="font-size:0.92rem;color:var(--tx2);line-height:1.65;margin-bottom:1rem;">{g["g2_p1"]}</p>
        <p style="font-size:0.92rem;color:var(--tx2);line-height:1.65;">{g["g2_p2"]}</p>
      </div>
    </section>

    <div id="sampleLightbox" class="chart-lightbox" role="dialog" aria-modal="true" aria-label="{lb["title"]}">
      <div class="lightbox-topbar">
        <div class="lightbox-title"><span id="sampleLightboxTitle">{lb["title"]}</span></div>
        <div class="lightbox-controls">
          <button type="button" class="lightbox-btn" id="sampleZoomOutBtn" aria-label="Zoom Out">−</button>
          <button type="button" class="lightbox-btn" id="sampleZoomInBtn" aria-label="Zoom In">+</button>
          <button type="button" class="lightbox-btn" id="sampleZoomResetBtn" aria-label="Reset Zoom">100%</button>
          <a id="sampleLightboxNewTab" href="#sampleLightbox" target="_blank" rel="noopener" class="lightbox-btn">{lb["newtab"]}</a>
          <button type="button" class="lightbox-btn lightbox-btn-close" id="sampleCloseLightboxBtn" aria-label="Close">✕</button>
        </div>
      </div>
      <div class="lightbox-viewport" id="sampleLightboxViewport">
        <img id="sampleLightboxImg" src="{img_pro}" alt="{lb["title"]}" width="1200" height="800" loading="lazy">
      </div>
    </div>

    <footer class="footer-deluxe" role="contentinfo">
      <div class="footer-grid">
        <div class="footer-col footer-brand">
          <a class="brand brand-glow" href="{pfx}/" aria-label="SOUNDTEST.PRO home"><span class="brand-mark" aria-hidden="true"></span><span class="brand-text">SOUNDTEST<small>.PRO</small></span></a>
          <p>{f["desc"]}</p>
{FOOTER_LANGS}
        </div>
        <div class="footer-col">
          <h4>{f["prod"]}</h4>
          <ul>
            <li><a href="{app_url}">{f["l_app"]}</a></li>
            <li><a href="{app_url}">{f["l_meter"]}</a></li>
            <li><a href="{pfx}/samples.html">{f["l_samples"]}</a></li>
            <li><a href="{pfx}/accuracy.html">{f["l_acc"]}</a></li>
            <li><a href="{pfx}/download.html">{f["l_dl"]}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{f["res"]}</h4>
          <ul>
            <li><a href="{pfx}/standards.html">{f["l_std"]}</a></li>
            <li><a href="{pfx}/noise-levels.html">{f["l_lvl"]}</a></li>
            <li><a href="{pfx}/changelog.html">{f["l_log"]}</a></li>
            <li><a href="{uc_pfx}/neighbor-noise-evidence.html">{f["l_nb"]}</a></li>
            <li><a href="{uc_pfx}/construction-noise-monitoring.html">{f["l_con"]}</a></li>
            <li><a href="{uc_pfx}/rental-dispute-evidence.html">{f["l_rent"]}</a></li>
          </ul>
        </div>
        <div class="footer-col">
          <h4>{f["legal"]}</h4>
          <ul>
            <li><a href="{pfx}/privacy.html">{f["l_priv"]}</a></li>
            <li><a href="{pfx}/about.html">{f["l_about"]}</a></li>
            <li><a href="{pfx}/terms.html">{f["l_terms"]}</a></li>
            <li><a href="{pfx}/refund.html">Refund Policy</a></li>
            <li><a href="{pfx}/disclaimer.html">{f["l_disc"]}</a></li>
            <li><a href="{pfx}/auth.html">{f["l_acct"]}</a></li>
          </ul>
        </div>
{FOOTER_COL_LANGS.format(hdr=f["langs"])}
      </div>
      <div class="footer-meta">
        <span>{f["copy"]}</span>
        <div style="font-size:12px;color:var(--soft);margin-top:6px;">{f["support"]}: <a href="mailto:support@soundtest.pro" style="color:var(--accent);text-underline-offset:2px;font-weight:600;">support@soundtest.pro</a></div>
      </div>
    </footer>
  </main>

  <script>
    document.addEventListener('DOMContentLoaded', () => {{
      const tabBtns = document.querySelectorAll('.sample-tab-btn');
      const sampleCards = document.querySelectorAll('[data-sample-category]');
      tabBtns.forEach(btn => {{
        btn.addEventListener('click', () => {{
          tabBtns.forEach(b => b.classList.remove('active'));
          btn.classList.add('active');
          const cat = btn.getAttribute('data-category');
          sampleCards.forEach(card => {{
            card.style.display = (cat === 'all' || card.getAttribute('data-sample-category') === cat) ? '' : 'none';
          }});
        }});
      }});

      const lightbox = document.getElementById('sampleLightbox');
      const lightboxImg = document.getElementById('sampleLightboxImg');
      const lightboxTitle = document.getElementById('sampleLightboxTitle');
      const lightboxNewTab = document.getElementById('sampleLightboxNewTab');
      const closeBtn = document.getElementById('sampleCloseLightboxBtn');
      const zoomInBtn = document.getElementById('sampleZoomInBtn');
      const zoomOutBtn = document.getElementById('sampleZoomOutBtn');
      const zoomResetBtn = document.getElementById('sampleZoomResetBtn');
      let zoomLevel = 1;
      function updateZoom() {{
        if (!lightboxImg) return;
        lightboxImg.classList.remove('zoomed-15', 'zoomed-20');
        if (zoomLevel === 1.5) lightboxImg.classList.add('zoomed-15');
        else if (zoomLevel === 2) lightboxImg.classList.add('zoomed-20');
      }}
      function openLightbox(src, title) {{
        if (!lightbox || !lightboxImg) return;
        lightboxImg.src = src;
        lightboxTitle.textContent = title || {json.dumps(lb["title"], ensure_ascii=False)};
        lightboxNewTab.href = src;
        lightbox.classList.add('is-open');
        document.body.style.overflow = 'hidden';
        zoomLevel = 1; updateZoom();
      }}
      function closeLightbox() {{
        if (!lightbox) return;
        lightbox.classList.remove('is-open');
        document.body.style.overflow = '';
      }}
      document.querySelectorAll('[data-lightbox-src]').forEach(el => {{
        el.addEventListener('click', e => {{
          e.stopPropagation();
          openLightbox(el.getAttribute('data-lightbox-src'), el.getAttribute('data-lightbox-title'));
        }});
      }});
      if (closeBtn) closeBtn.addEventListener('click', closeLightbox);
      if (zoomInBtn) zoomInBtn.addEventListener('click', () => {{ if (zoomLevel < 2) {{ zoomLevel = zoomLevel === 1 ? 1.5 : 2; updateZoom(); }} }});
      if (zoomOutBtn) zoomOutBtn.addEventListener('click', () => {{ if (zoomLevel > 1) {{ zoomLevel = zoomLevel === 2 ? 1.5 : 1; updateZoom(); }} }});
      if (zoomResetBtn) zoomResetBtn.addEventListener('click', () => {{ zoomLevel = 1; updateZoom(); }});
      if (lightbox) lightbox.addEventListener('click', e => {{ if (e.target === lightbox || e.target.id === 'sampleLightboxViewport') closeLightbox(); }});
      document.addEventListener('keydown', e => {{ if (e.key === 'Escape' && lightbox && lightbox.classList.contains('is-open')) closeLightbox(); }});

      const csvText = `{csv_rows_js}`;
      const copyCsvBtn = document.getElementById('copyCsvBtn');
      if (copyCsvBtn) {{
        copyCsvBtn.addEventListener('click', () => {{
          navigator.clipboard.writeText(csvText).then(() => {{
            const old = copyCsvBtn.innerHTML;
            copyCsvBtn.innerHTML = {json.dumps(s5["copied"], ensure_ascii=False)};
            setTimeout(() => copyCsvBtn.innerHTML = old, 2500);
          }});
        }});
      }}
      const dlCsvBtn = document.getElementById('dlCsvSampleBtn');
      if (dlCsvBtn) {{
        dlCsvBtn.addEventListener('click', () => {{
          const blob = new Blob(['\\ufeff' + csvText], {{ type: 'text/csv;charset=utf-8' }});
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a'); a.href = url; a.download = 'soundtest.pro-sample-{lang}.csv'; a.click();
          URL.revokeObjectURL(url);
        }});
      }}
      const copyJsonBtn = document.getElementById('copyJsonBtn');
      const jsonBlock = document.getElementById('sampleJsonCode');
      if (copyJsonBtn && jsonBlock) {{
        copyJsonBtn.addEventListener('click', () => {{
          navigator.clipboard.writeText(jsonBlock.textContent).then(() => {{
            const old = copyJsonBtn.innerHTML;
            copyJsonBtn.innerHTML = {json.dumps(s6["copied"], ensure_ascii=False)};
            setTimeout(() => copyJsonBtn.innerHTML = old, 2500);
          }});
        }});
      }}
      const dlJsonBtn = document.getElementById('dlJsonSampleBtn');
      if (dlJsonBtn && jsonBlock) {{
        dlJsonBtn.addEventListener('click', () => {{
          const blob = new Blob([jsonBlock.textContent], {{ type: 'application/json;charset=utf-8' }});
          const url = URL.createObjectURL(blob);
          const a = document.createElement('a'); a.href = url; a.download = 'soundtest.pro-manifest-{lang}.json'; a.click();
          URL.revokeObjectURL(url);
        }});
      }}
    }});
  </script>
</body>
</html>
"""


def patch_zh_samples():
    p = ROOT / "zh" / "samples.html"
    txt = p.read_text(encoding="utf-8")
    txt = re.sub(r'/assets/site\.css(?:\?v=[^"\']+)?', '/assets/site.css?v=20261203b', txt)
    txt = re.sub(r'/assets/lang-flags\.js(?:\?v=[^"\']+)?', '/assets/lang-flags.js?v=20261203b', txt)
    def add_dims(m):
        tag = m.group(0)
        if 'width=' in tag:
            return tag
        if 'sample_photo_watermark' in tag or 'sampleLightboxImg' in tag:
            return tag[:-1] + ' width="1200" height="800">'
        return tag[:-1] + ' width="800" height="1400">'
    txt = re.sub(r'<img\b[^>]+>', add_dims, txt)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    print("Patched zh/samples.html")


def main():
    for jf in sorted(DATA_DIR.glob("*.json")):
        d = json.loads(jf.read_text(encoding="utf-8"))
        lang = d["lang"]
        targets = [(ROOT / "samples.html", True), (ROOT / "en" / "samples.html", False)] if lang == "en" else [(ROOT / lang / "samples.html", False)]
        for out_path, is_root in targets:
            with open(out_path, "w", encoding="utf-8", newline="") as f:
                f.write(render_page(d, is_root))
            print(f"Wrote {out_path.relative_to(ROOT)}")
    patch_zh_samples()


if __name__ == "__main__":
    main()
