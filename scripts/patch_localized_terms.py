import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = {}
for fname in ("terms_locales_eu.json", "terms_locales_asia.json"):
    DATA.update(json.loads((ROOT / "scripts" / fname).read_text(encoding="utf-8")))


def render_terms(d: dict) -> str:
    s3_li = "\n          ".join(f"<li>{x}</li>" for x in d["s3_li"])
    s4_li = "\n          ".join(f"<li>{x}</li>" for x in d["s4_li"])
    s5_li = "\n          ".join(f"<li>{x}</li>" for x in d["s5_li"])
    s10_li = "\n          ".join(f"<li>{x}</li>" for x in d["s10_li"])

    return f"""<section class="hero page-hero">
      <div class="hero-stack reveal">
        <span class="eyebrow">{d["eyebrow"]}</span>
        <h1 class="hero-headline">{d["h1"]}</h1>
        <p class="hero-lead">{d["lead"]}</p>
      </div>
    </section>

    <section class="section">
      <div class="card reveal" style="margin-bottom:24px;">
        <div class="card-badge">{d["sum_b"]}</div>
        <h3>{d["sum_h3"]}</h3>
        <p>{d["sum_p"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s1_h2"]}</h2>
        <p>{d["s1_p"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s2_h2"]}</h2>
        <p>{d["s2_p1"]}</p>
        <p style="margin-top:10px;">{d["s2_p2"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s3_h2"]}</h2>
        <p>{d["s3_p1"]}</p>
        <ul class="check-list" style="margin: 14px 0;">
          {s3_li}
        </ul>
        <p>{d["s3_p2"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s4_h2"]}</h2>
        <p>{d["s4_p"]}</p>
        <ul class="check-list" style="margin: 14px 0;">
          {s4_li}
        </ul>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s5_h2"]}</h2>
        <p>{d["s5_p1"]}</p>
        <ul class="check-list" style="margin: 14px 0;">
          {s5_li}
        </ul>
        <p>{d["s5_p2"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s6_h2"]}</h2>
        <p>{d["s6_p1"]}</p>
        <p style="margin-top:10px;">{d["s6_p2"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s7_h2"]}</h2>
        <p>{d["s7_p"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s8_h2"]}</h2>
        <p>{d["s8_p1"]}</p>
        <p style="margin-top:10px;">{d["s8_p2"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s9_h2"]}</h2>
        <p>{d["s9_p"]}</p>
      </div>

      <div class="card reveal" style="margin-bottom:24px;">
        <h2>{d["s10_h2"]}</h2>
        <p>{d["s10_p"]}</p>
        <ul style="list-style:none;padding:0;margin:12px 0;line-height:1.8;">
          {s10_li}
        </ul>
      </div>
    </section>

    """


def main():
    for loc, d in DATA.items():
        p = ROOT / loc / "terms.html"
        txt = p.read_text(encoding="utf-8")
        txt2 = re.sub(r'<section class="hero page-hero">.*?(?=<footer)', lambda _: render_terms(d), txt, count=1, flags=re.S)
        txt2 = re.sub(r'<li><a href="[^"]+">Tiếng标识</a></li>', '<li><a href="/vi/">Tiếng Việt</a></li>', txt2)
        assert txt2 != txt, f"{loc}/terms.html unchanged"
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(txt2)
        print(f"Patched {loc}/terms.html")


if __name__ == "__main__":
    main()
