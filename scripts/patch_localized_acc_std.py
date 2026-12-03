import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = {}
for fname in ("acc_std_locales_eu.json", "acc_std_locales_asia.json"):
    DATA.update(json.loads((ROOT / "scripts" / fname).read_text(encoding="utf-8")))


def render_acc(a: dict) -> str:
    bp_li = "\n          ".join(f"<li>{x}</li>" for x in a["bp_li"])
    return f"""<section class="hero">
      <div class="hero-stack reveal">
        <span class="eyebrow">{a["eyebrow"]}</span>
        <h1 class="hero-headline">{a["h1"]}</h1>
        <p class="hero-lead">{a["lead"]}</p>
      </div>
    </section>

    <section class="section grid">
      <div class="card reveal">
        <div class="card-badge">{a["c1_b"]}</div>
        <h3>{a["c1_h3"]}</h3>
        <p>{a["c1_p"]}</p>
      </div>
      <div class="card reveal">
        <div class="card-badge" style="color:var(--accent-3)">{a["c2_b"]}</div>
        <h3>{a["c2_h3"]}</h3>
        <p>{a["c2_p"]}</p>
      </div>
      <div class="card reveal">
        <div class="card-badge" style="color:var(--accent-2)">{a["c3_b"]}</div>
        <h3>{a["c3_h3"]}</h3>
        <p>{a["c3_p"]}</p>
      </div>
    </section>

    <section class="section grid two">
      <div class="card reveal">
        <div class="card-badge">{a["bp_b"]}</div>
        <h2>{a["bp_h2"]}</h2>
        <ul class="check-list">
          {bp_li}
        </ul>
      </div>
      <div class="notice reveal">{a["notice"]}</div>
    </section>

    """


def render_std(loc: str, s: dict) -> str:
    dr_li = "\n          ".join(f"<li>{x}</li>" for x in s["dr_li"])
    st_li = "\n          ".join(f"<li>{x}</li>" for x in s["st_li"])
    return f"""<section class="hero">
      <div class="hero-stack reveal">
        <span class="eyebrow">{s["eyebrow"]}</span>
        <h1 class="hero-headline">{s["h1"]}</h1>
        <p class="hero-lead">{s["lead"]}</p>
        <div class="hero-actions">
          <a class="button primary" href="/soundtest.html?lang={loc}">{s["btn1"]}</a>
          <a class="button" href="/{loc}/samples.html">{s["btn2"]}</a>
          <a class="button ghost" href="/{loc}/accuracy.html">{s["btn3"]}</a>
        </div>
      </div>
    </section>

    <section class="section grid">
      <div class="card reveal">
        <div class="card-badge">{s["c1_b"]}</div>
        <h3>{s["c1_h3"]}</h3>
        <p>{s["c1_p"]}</p>
        <p class="muted">{s["c1_m"]}</p>
      </div>
      <div class="card reveal">
        <div class="card-badge">{s["c2_b"]}</div>
        <h3>{s["c2_h3"]}</h3>
        <p>{s["c2_p"]}</p>
        <p class="muted">{s["c2_m"]}</p>
      </div>
      <div class="card reveal">
        <div class="card-badge">{s["c3_b"]}</div>
        <h3>{s["c3_h3"]}</h3>
        <p>{s["c3_p"]}</p>
        <p class="muted">{s["c3_m"]}</p>
      </div>
    </section>

    <section class="section grid two">
      <div class="card reveal">
        <div class="card-badge">{s["dr_b"]}</div>
        <h2>{s["dr_h2"]}</h2>
        <ul class="check-list">
          {dr_li}
        </ul>
      </div>
      <div class="notice reveal">{s["notice"]}</div>
    </section>

    <section class="section grid">
      <div class="card reveal">
        <div class="card-badge">{s["st_b"]}</div>
        <h3>{s["st_h3"]}</h3>
        <ul class="check-list">
          {st_li}
        </ul>
        <p class="muted" style="margin-top:12px">{s["st_m"]}</p>
      </div>
    </section>

"""


def main():
    for loc, d in DATA.items():
        # Patch accuracy.html
        ap = ROOT / loc / "accuracy.html"
        atxt = ap.read_text(encoding="utf-8")
        pat_acc = re.compile(r'<section class="hero">.*?(?=<section class="section" id="measurement-method">)', re.S)
        assert pat_acc.search(atxt), f"{loc}/accuracy.html missing target span"
        atxt2 = pat_acc.sub(lambda _: render_acc(d["acc"]), atxt, count=1)
        with open(ap, "w", encoding="utf-8", newline="") as f:
            f.write(atxt2)

        # Patch standards.html
        sp = ROOT / loc / "standards.html"
        stxt = sp.read_text(encoding="utf-8")
        pat_std = re.compile(r'<section class="hero">.*?(?=<section class="section" id="how-to-read-limits">)', re.S)
        assert pat_std.search(stxt), f"{loc}/standards.html missing target span"
        stxt2 = pat_std.sub(lambda _: render_std(loc, d["std"]), stxt, count=1)
        with open(sp, "w", encoding="utf-8", newline="") as f:
            f.write(stxt2)

        print(f"Patched {loc}/accuracy.html and {loc}/standards.html")


if __name__ == "__main__":
    main()
