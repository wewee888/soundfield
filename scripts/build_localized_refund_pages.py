import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = json.loads((ROOT / "scripts" / "refund_locales.json").read_text(encoding="utf-8"))

HREFLANGS = """<link rel="alternate" hreflang="x-default" href="https://soundtest.pro/refund"/>
<link rel="alternate" hreflang="de" href="https://soundtest.pro/de/refund"/>
<link rel="alternate" hreflang="en" href="https://soundtest.pro/en/refund"/>
<link rel="alternate" hreflang="es" href="https://soundtest.pro/es/refund"/>
<link rel="alternate" hreflang="fr" href="https://soundtest.pro/fr/refund"/>
<link rel="alternate" hreflang="ja" href="https://soundtest.pro/ja/refund"/>
<link rel="alternate" hreflang="ko" href="https://soundtest.pro/ko/refund"/>
<link rel="alternate" hreflang="th" href="https://soundtest.pro/th/refund"/>
<link rel="alternate" hreflang="vi" href="https://soundtest.pro/vi/refund"/>
<link rel="alternate" hreflang="zh" href="https://soundtest.pro/zh/refund"/>"""


def render_refund(lang: str, d: dict, is_root: bool) -> str:
    pfx = "" if is_root else f"/{lang}"
    canon = "https://soundtest.pro/refund" if is_root else f"https://soundtest.pro/{lang}/refund"
    app_url = "/soundtest.html" if (is_root or lang == "en") else f"/soundtest.html?lang={lang}"
    s1_items = "\n      ".join(f"<li>{item}</li>" for item in d["s1_c"])
    s2_items = "\n      ".join(f"<li>{item}</li>" for item in d["s2_c"])

    return f"""<!DOCTYPE html>
<html lang="{d["html_lang"]}">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, viewport-fit=cover">
<meta name="theme-color" content="#070B14">
<meta name="description" content="{d["meta_desc"]}">
<meta name="keywords" content="{d["meta_kw"]}">
<meta name="application-name" content="SOUNDTEST.PRO Refund">
<meta name="robots" content="noindex, follow">
<link rel="canonical" href="{canon}">
{HREFLANGS}
<link rel="manifest" href="/manifest.webmanifest">
<link rel="icon" type="image/svg+xml" href="/assets/icon.svg">
<title>{d["title"]}</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@600;700;800&family=Inter:wght@400;500;600;700&display=swap" rel="stylesheet">
<link rel="stylesheet" href="/assets/layout-flow.css">
<style>
:root{{
  --bg:#060A12;--surf:#0D1525;--surf2:#111E30;--surf3:#16263A;
  --bdr:rgba(255,255,255,.075);--bdr2:rgba(255,255,255,.145);
  --accent:#2AFFD4;--accent-d:rgba(42,255,212,.13);
  --tx1:#E6F0FF;--tx2:#B6C4D8;--tx3:#7A8AA0;
  --r:14px;--rs:9px;
  --polish-shadow:0 14px 38px rgba(0,0,0,.24),inset 0 1px 0 rgba(255,255,255,.045);
  --sans:'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI','Hiragino Kaku Gothic ProN','Meiryo','Malgun Gothic','Microsoft YaHei',sans-serif;
  --display:'Plus Jakarta Sans','Inter',sans-serif;
  --mono:'SF Mono','Cascadia Code','Consolas',monospace;
  --maxw:880px;
}}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{height:100%}}
body{{
  font-family:var(--sans);color:var(--tx1);
  background:radial-gradient(circle at 50% -8%,rgba(42,255,212,.11),transparent 34%),linear-gradient(180deg,#060A12,#080D17 48%,#050810);
  min-height:100%;line-height:1.65;-webkit-font-smoothing:antialiased;
  display:flex;flex-direction:column;
}}
a{{color:var(--accent);text-decoration:none}}
a:hover{{text-decoration:underline}}
.topbar{{
  position:sticky;top:0;z-index:50;display:flex;align-items:center;justify-content:space-between;
  padding:14px clamp(16px,4vw,32px);background:rgba(6,10,18,.72);backdrop-filter:blur(18px);border-bottom:.5px solid var(--bdr);
}}
.brand{{display:flex;align-items:center;gap:10px;font-family:var(--mono);font-weight:700;font-size:14px;letter-spacing:.07em;color:var(--tx1)}}
.brand-dot{{width:8px;height:8px;border-radius:50%;background:var(--accent)}}
main{{flex:1;width:100%;max-width:var(--maxw);margin:0 auto;padding:clamp(28px,6vw,56px) clamp(16px,4vw,32px)}}
.kicker{{font-family:var(--mono);font-size:11px;letter-spacing:.18em;text-transform:uppercase;color:var(--accent);margin-bottom:14px;display:inline-flex;align-items:center;gap:8px}}
.kicker::before{{content:"";width:18px;height:1px;background:var(--accent)}}
h1{{font-family:var(--display);font-weight:800;font-size:clamp(28px,6vw,42px);line-height:1.15;letter-spacing:-.02em;margin-bottom:14px;color:var(--tx1)}}
.lead{{font-size:clamp(14px,3.4vw,16px);color:var(--tx2);max-width:64ch;margin-bottom:32px}}
.meta{{display:flex;flex-wrap:wrap;gap:10px 18px;margin-bottom:36px;padding:14px 16px;background:var(--surf);border:.5px solid var(--bdr2);border-radius:var(--r);box-shadow:var(--polish-shadow)}}
.meta-item{{font-family:var(--mono);font-size:10px;letter-spacing:.08em;color:var(--tx3);text-transform:uppercase}}
.meta-item strong{{color:var(--tx1);font-weight:600;margin-left:6px}}
section{{margin-bottom:28px}}
section h2{{font-family:var(--display);font-weight:700;font-size:clamp(18px,4.2vw,22px);color:var(--tx1);margin-bottom:14px;letter-spacing:-.01em;display:flex;align-items:baseline;gap:12px}}
section h2 .num{{font-family:var(--mono);font-weight:700;font-size:11px;color:var(--accent);background:var(--accent-d);padding:3px 8px;border-radius:6px;letter-spacing:.08em}}
.policy-pill{{padding:14px 16px;border:.5px solid var(--bdr2);border-radius:var(--rs);background:rgba(255,255,255,.025);font-size:13px;line-height:1.65;color:var(--tx2);margin-bottom:10px}}
.policy-pill strong{{display:block;color:var(--tx1);font-size:13px;margin-bottom:4px;font-weight:600}}
ul.checks{{list-style:none;padding:0;margin:0}}
ul.checks li{{position:relative;padding:11px 0 11px 30px;font-size:13.5px;color:var(--tx2);line-height:1.6;border-bottom:.5px solid var(--bdr)}}
ul.checks li:last-child{{border-bottom:0}}
ul.checks li::before{{content:"";position:absolute;left:0;top:14px;width:16px;height:16px;border-radius:50%;background:var(--accent-d);border:.5px solid var(--accent)}}
ul.checks li::after{{content:"";position:absolute;left:4px;top:19px;width:6px;height:9px;border-right:1.5px solid var(--accent);border-bottom:1.5px solid var(--accent);transform:rotate(45deg)}}
.cta{{display:inline-flex;align-items:center;gap:8px;font-family:var(--mono);font-size:12px;font-weight:600;letter-spacing:.06em;padding:12px 18px;border-radius:10px;border:0;cursor:pointer;background:linear-gradient(135deg,#2AFFD4,#8DFFE9);color:#07090F}}
.cta-row{{display:flex;flex-wrap:wrap;gap:10px;margin-top:16px}}
footer{{margin-top:auto;padding:24px clamp(16px,4vw,32px);border-top:.5px solid var(--bdr);background:rgba(6,10,18,.5);font-family:var(--mono);font-size:10px;letter-spacing:.08em;color:var(--tx3);text-transform:uppercase;text-align:center}}
footer a{{color:var(--tx2)}}
footer .row{{display:flex;flex-wrap:wrap;gap:14px;justify-content:center;margin-bottom:8px}}
</style>
<script async src="https://www.googletagmanager.com/gtag/js?id=G-81TT89GC8L"></script>
<script>window.dataLayer=window.dataLayer||[];function gtag(){{dataLayer.push(arguments);}}gtag('js',new Date());gtag('config','G-81TT89GC8L');</script>
</head>
<body>
<header class="topbar">
  <a href="{app_url}" class="brand" aria-label="SOUNDTEST.PRO"><span class="brand-dot"></span>SOUNDTEST.PRO</a>
</header>
<main>
  <div class="kicker">{d["kicker"]}</div>
  <h1>{d["h1"]}</h1>
  <p class="lead">{d["lead"]}</p>
  <div class="meta">
    <div class="meta-item">{d["m_date_lbl"]}<strong>{d["m_date_val"]}</strong></div>
    <div class="meta-item">{d["m_proc_lbl"]}<strong>{d["m_proc_val"]}</strong></div>
    <div class="meta-item">{d["m_win_lbl"]}<strong>{d["m_win_val"]}</strong></div>
    <div class="meta-item">{d["m_eta_lbl"]}<strong>{d["m_eta_val"]}</strong></div>
  </div>
  <section>
    <h2><span class="num">01</span>{d["s1_h2"]}</h2>
    <div class="policy-pill"><strong>{d["s1_pill_t"]}</strong>{d["s1_pill_b"]}</div>
    <ul class="checks">
      {s1_items}
    </ul>
  </section>
  <section>
    <h2><span class="num">02</span>{d["s2_h2"]}</h2>
    <div class="policy-pill"><strong>{d["s2_pill_t"]}</strong>{d["s2_pill_b"]}</div>
    <ul class="checks">
      {s2_items}
    </ul>
  </section>
  <section>
    <h2><span class="num">03</span>{d["s3_h2"]}</h2>
    <div class="policy-pill"><strong>{d["s3_pill_t"]}</strong>{d["s3_pill_b"]}</div>
  </section>
  <div class="cta-row">
    <a href="mailto:support@soundtest.pro?subject=Refund%20Request" class="cta">{d["cta_email"]}</a>
    <a href="{pfx}/" class="cta" style="background:transparent;border:.5px solid var(--bdr2);color:var(--tx1);">{d["cta_home"]}</a>
  </div>
</main>
<footer>
  <div class="row">
    <a href="{pfx}/">{d["f_home"]}</a>
    <a href="{pfx}/terms.html">{d["f_terms"]}</a>
    <a href="{pfx}/privacy.html">{d["f_priv"]}</a>
    <a href="{pfx}/about.html">{d["f_about"]}</a>
  </div>
  <div>© SOUNDTEST.PRO · ALL RIGHTS RESERVED.</div>
</footer>
</body>
</html>
"""


def main():
    for lang, d in DATA.items():
        targets = [(ROOT / "refund.html", True), (ROOT / "en" / "refund.html", False)] if lang == "en" else [(ROOT / lang / "refund.html", False)]
        for out_path, is_root in targets:
            with open(out_path, "w", encoding="utf-8", newline="") as f:
                f.write(render_refund(lang, d, is_root))
            print(f"Wrote {out_path.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
