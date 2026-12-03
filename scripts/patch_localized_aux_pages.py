import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = {}
for fname in ("aux_locales_eu.json", "aux_locales_asia.json"):
    DATA.update(json.loads((ROOT / "scripts" / fname).read_text(encoding="utf-8")))


def render_download(loc: str, d: dict) -> str:
    li = "\n          ".join(f"<li>{x}</li>" for x in d["req_li"])
    return f"""<section class="hero">
      <div class="hero-stack reveal">
        <span class="eyebrow">{d["eyebrow"]}</span>
        <h1 class="hero-headline">{d["h1"]}</h1>
        <p class="hero-lead">{d["lead"]}</p>
        <div class="hero-actions">
          <a class="button primary" href="/soundtest.html?lang={loc}">{d["btn1"]}</a>
          <a class="button" href="/{loc}/privacy.html">{d["btn2"]}</a>
          <a class="button ghost" href="/{loc}/changelog.html">{d["btn3"]}</a>
        </div>
      </div>
    </section>

    <section class="section grid">
      <div class="card reveal">
        <div class="card-badge">{d["c1_b"]}</div>
        <h3>{d["c1_h3"]}</h3>
        <p>{d["c1_p"]}</p>
        <a class="button primary" href="/soundtest.html?lang={loc}" style="margin-top:14px">{d["c1_btn"]}</a>
      </div>
      <div class="card reveal">
        <div class="card-badge" style="color:var(--accent-2)">{d["c2_b"]}</div>
        <h3>{d["c2_h3"]}</h3>
        <p>{d["c2_p"]}</p>
      </div>
      <div class="card reveal">
        <div class="card-badge" style="color:var(--accent-3)">{d["c3_b"]}</div>
        <h3>{d["c3_h3"]}</h3>
        <p>{d["c3_p"]}</p>
      </div>
    </section>

    <section class="section grid two">
      <div class="card reveal">
        <div class="card-badge">{d["req_b"]}</div>
        <h2>{d["req_h2"]}</h2>
        <ul class="check-list">
          {li}
        </ul>
      </div>
      <div class="notice reveal">{d["notice"]}</div>
    </section>

"""


def render_privacy(d: dict) -> str:
    cards = "\n      ".join(
        f'<div class="card reveal"><div class="card-badge">{c["b"]}</div><h3>{c["h3"]}</h3><p>{c["p"]}</p></div>'
        for c in d["cards"]
    )
    li = "\n          ".join(f"<li>{x}</li>" for x in d["resp_li"])
    return f"""<section class="hero">
      <div class="hero-stack reveal">
        <span class="eyebrow">{d["eyebrow"]}</span>
        <h1 class="hero-headline">{d["h1"]}</h1>
        <p class="hero-lead">{d["lead"]}</p>
      </div>
    </section>

    <section class="section grid">
      {cards}
    </section>

    <section class="section grid two">
      <div class="card reveal">
        <div class="card-badge">{d["resp_b"]}</div>
        <h2>{d["resp_h2"]}</h2>
        <ul class="check-list">
          {li}
        </ul>
      </div>
      <div class="notice reveal">{d["notice"]}</div>
    </section>

"""


def render_about(d: dict) -> str:
    t_li = "\n          ".join(f"<li>{x}</li>" for x in d["t_li"])
    c_li = "\n            ".join(f"<li>{x}</li>" for x in d["c_li"])
    return f"""<section class="section">
      <div class="card reveal" style="margin-bottom:24px;">
        <div class="card-badge">{d["m_b"]}</div>
        <h2>{d["m_h2"]}</h2>
        <p>{d["m_p1"]}</p>
        <p style="margin-top:12px;">{d["m_p2"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <div class="card-badge">{d["t_b"]}</div>
        <h2>{d["t_h2"]}</h2>
        <p>{d["t_p"]}</p>
        <ul class="check-list" style="margin:14px 0;">
          {t_li}
        </ul>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <div class="card-badge">{d["c_b"]}</div>
        <h2>{d["c_h2"]}</h2>
        <p>{d["c_p"]}</p>
        <div style="background:rgba(42,255,212,0.06);border:1px solid rgba(42,255,212,0.25);border-radius:14px;padding:20px;margin-top:16px;">
          <h3 style="color:var(--accent);margin-bottom:12px;">{d["c_h3"]}</h3>
          <ul style="list-style:none;padding:0;line-height:2.0;font-size:14px;">
            {c_li}
          </ul>
        </div>
      </div>
    </section>

    """


def main():
    for loc, d in DATA.items():
        # 1. download.html
        dp = ROOT / loc / "download.html"
        dt = dp.read_text(encoding="utf-8")
        dt2 = re.sub(r'<section class="hero">.*?(?=<footer)', lambda _: render_download(loc, d["dl"]), dt, count=1, flags=re.S)
        assert dt2 != dt, f"{loc}/download.html unchanged"
        with open(dp, "w", encoding="utf-8", newline="") as f:
            f.write(dt2)

        # 2. privacy.html
        pp = ROOT / loc / "privacy.html"
        pt = pp.read_text(encoding="utf-8")
        pt2 = re.sub(r'<section class="hero">.*?(?=<footer)', lambda _: render_privacy(d["priv"]), pt, count=1, flags=re.S)
        assert pt2 != pt, f"{loc}/privacy.html unchanged"
        with open(pp, "w", encoding="utf-8", newline="") as f:
            f.write(pt2)

        # 3. about.html
        ap = ROOT / loc / "about.html"
        at = ap.read_text(encoding="utf-8")
        at2 = re.sub(r'<section class="section">.*?(?=<footer)', lambda _: render_about(d["about"]), at, count=1, flags=re.S)
        at2 = re.sub(r'<li><a href="[^"]+">Tiếng标识</a></li>', '<li><a href="/vi/">Tiếng Việt</a></li>', at2)
        assert at2 != at, f"{loc}/about.html unchanged"
        with open(ap, "w", encoding="utf-8", newline="") as f:
            f.write(at2)

        print(f"Patched {loc}/{{download,privacy,about}}.html")


if __name__ == "__main__":
    main()
