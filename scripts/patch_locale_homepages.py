import json
import pathlib
import re

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "scripts" / "homepage_data"

CREEM_YEARLY = "https://www.creem.io/payment/prod_18imyd506sx0xFOcMiqB2c"
CREEM_MONTHLY = "https://www.creem.io/payment/prod_4jTdMPIau4Pzn1HKHPW9NQ"
CREEM_SINGLE = "https://www.creem.io/payment/prod_2Xc2ichF1Xk2mmzrhBxyYC"
CREEM_LIFETIME = "https://www.creem.io/payment/prod_18nHbuAQNpc4n334rM9hGV"


def render_pricing_block(loc: str, p: dict, trust_note_html: str) -> str:
    free_li = "\n            ".join(f"<li>{x}</li>" for x in p["free_li"])
    pro_li = "\n            ".join(f"<li>{x}</li>" for x in p["pro_li"])
    lt_li = "\n            ".join(f"<li>{x}</li>" for x in p["lt_li"])

    return f"""      <div class="billing-toggle-wrap reveal">
        <div class="billing-toggle" role="radiogroup" aria-label="Billing cycle selection">
          <button type="button" class="billing-toggle-btn active" data-billing="yearly" role="radio" aria-checked="true" onclick="setPricingBillingCycle('yearly')">
            <span>{p["yearly_btn"]}</span>
            <span class="billing-discount-badge">{p["yearly_badge"]}</span>
          </button>
          <button type="button" class="billing-toggle-btn" data-billing="monthly" role="radio" aria-checked="false" onclick="setPricingBillingCycle('monthly')">
            <span>{p["monthly_btn"]}</span>
          </button>
        </div>
      </div>

      {trust_note_html}

      <div class="pricing-row pricing-three-cards">
        <div class="price-card reveal">
          <span class="price-pill">{p["free_pill"]}</span>
          <span class="price-name">{p["free_name"]}</span>
          <div class="price-tag">$0</div>
          <div class="price-compare-hint">{p["free_hint"]}</div>
          <ul class="check-list">
            {free_li}
          </ul>
          <a class="button" href="/soundtest.html?lang={loc}">{p["free_cta"]}</a>
        </div>

        <div class="price-card pro reveal">
          <span class="price-badge-popular">{p["pro_pop"]}</span>
          <span class="price-pill">{p["pro_pill"]}</span>
          <span class="price-name">{p["pro_name"]}</span>
          <div class="price-tag billing-period-yearly">
            <del class="price-del">$59.99</del>$24.99<small style="font-size:13px;color:var(--soft);">/yr</small>
            <span class="price-discount-tag" style="background:rgba(44,240,193,0.2);color:#2cf0c1;border-color:rgba(44,240,193,0.5);">{p["pro_yr_tag"]}</span>
          </div>
          <div class="price-tag billing-period-monthly" style="display:none;">
            <del class="price-del">$9.99</del>$4.99<small style="font-size:13px;color:var(--soft);">/mo</small>
            <span class="price-discount-tag" style="background:rgba(124,155,255,0.2);color:#7c9bff;border-color:rgba(124,155,255,0.4);">{p["pro_mo_tag"]}</span>
          </div>
          <div class="price-compare-hint billing-period-yearly">{p["pro_yr_hint"]}</div>
          <div class="price-compare-hint billing-period-monthly" style="display:none;">{p["pro_mo_hint"]}</div>
          <ul class="check-list">
            {pro_li}
          </ul>
          <a class="button primary billing-period-yearly" href="{CREEM_YEARLY}" target="_blank" rel="noopener">{p["pro_yr_cta"]}</a>
          <a class="button primary billing-period-monthly" href="{CREEM_MONTHLY}" target="_blank" rel="noopener" style="display:none;border-color:rgba(124,155,255,0.45);background:linear-gradient(135deg,rgba(124,155,255,0.2),rgba(255,255,255,0.04));color:#a5b4fc;font-weight:750;">{p["pro_mo_cta"]}</a>
          <div class="single-report-link-bar">
            <span>{p["single_q"]}</span>
            <a class="single-link" href="{CREEM_SINGLE}" target="_blank" rel="noopener">{p["single_cta"]}</a>
          </div>
          <a class="button-link" href="/{loc}/auth.html" style="margin-top:6px;font-size:12px;">{p["signin"]}</a>
        </div>

        <div class="price-card lifetime reveal">
          <span class="price-pill">{p["lt_pill"]}</span>
          <span class="price-name">{p["lt_name"]}</span>
          <div class="price-tag">
            <del class="price-del">$199.00</del>$79.99
            <span class="price-discount-tag">{p["lt_tag"]}</span>
          </div>
          <div class="price-compare-hint">{p["lt_hint"]}</div>
          <ul class="check-list">
            {lt_li}
          </ul>
          <a class="button" href="{CREEM_LIFETIME}" target="_blank" rel="noopener" style="border-color:rgba(245,158,11,0.5);background:linear-gradient(135deg,rgba(245,158,11,0.2),rgba(255,255,255,0.04));color:#fbbf24;font-weight:800;">{p["lt_cta"]}</a>
          <a class="button-link" href="/{loc}/auth.html" style="margin-top:6px;font-size:12px;">{p["signin"]}</a>
        </div>
      </div>

      """


def patch_one(loc: str, d: dict):
    p = ROOT / loc / "index.html"
    txt = p.read_text(encoding="utf-8")

    # 1. Patch #features lead + 4 feature card <p>s
    feat = d["feat"]
    old_lead = '<p class="lead">Built for people who arrive anxious about noise and need a calm, professional way to lock the facts before they speak with a landlord, manager, or adviser.</p>'
    if old_lead in txt:
        txt = txt.replace(old_lead, f'<p class="lead">{feat["lead"]}</p>', 1)

    m_grid = re.search(r'(<div class="feature-grid-22">)(.*?)(</div>\s*</section>)', txt, re.S)
    assert m_grid, f"{loc}/index.html missing feature-grid-22"
    grid_inner = m_grid.group(2)
    idx = 0

    def repl_p(m):
        nonlocal idx
        val = feat["p"][idx] if idx < len(feat["p"]) else m.group(1)
        idx += 1
        return f"<p>{val}</p>"

    grid_inner2 = re.sub(r"<p>(.*?)</p>", repl_p, grid_inner, flags=re.S)
    assert idx == 4, f"{loc}/index.html expected 4 feature paragraphs, found {idx}"
    txt = txt[:m_grid.start(2)] + grid_inner2 + txt[m_grid.end(2):]

    # 2. Patch .chip-cluster English badge & heading
    chip = d["chip"]
    txt = txt.replace('<div class="card-badge">Pick a scenario</div>', f'<div class="card-badge">{chip["badge"]}</div>', 1)
    txt = txt.replace('One tap, the recorder loads the right template.', chip["h3"], 1)

    # 3. Patch pricing cards -> 3 cards + billing toggle (if not yet upgraded)
    m_trust = re.search(r'<p class="pricing-trust-note">.*?</p>', txt, re.S)
    assert m_trust, f"{loc}/index.html missing pricing-trust-note"
    trust_note_html = m_trust.group(0)

    if '<div class="billing-toggle-wrap' not in txt:
        pat_pr = re.compile(r'<p class="pricing-trust-note">.*?(?=(?:<!--\s*Full Feature Comparison Matrix\s*-->|<div class="pricing-matrix-wrap))', re.S)
        assert pat_pr.search(txt), f"{loc}/index.html missing pricing-row end marker"
        txt = pat_pr.sub(lambda _: render_pricing_block(loc, d["pricing"], trust_note_html), txt, count=1)

    # 4. Patch #updates section
    upd = d["updates"]
    m_upd = re.search(r'(<section class="section" id="updates">)(.*?)(</section>)', txt, re.S)
    assert m_upd, f"{loc}/index.html missing #updates section"
    eyebrow_m = re.search(r'<span class="eyebrow">(.*?)</span>', m_upd.group(2), re.S)
    eyebrow_txt = eyebrow_m.group(1) if eyebrow_m else "Updates"
    cards_html = "\n        ".join(
        f'<a class="card reveal" href="/{loc}/changelog.html">\n          <div class="card-badge">{c["badge"]}</div>\n          <h3>{c["h3"]}</h3>\n          <p>{c["p"]}</p>\n        </a>'
        for c in upd["cards"]
    )
    new_upd_inner = f"""
      <div class="section-header reveal">
        <span class="eyebrow">{eyebrow_txt}</span>
        <h2>{upd["h2"]}</h2>
        <p class="lead">{upd["lead"]}</p>
      </div>
      <div class="grid">
        {cards_html}
      </div>
    """
    txt = txt[:m_upd.start(2)] + new_upd_inner + txt[m_upd.end(2):]

    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(txt)
    print(f"Patched {loc}/index.html")


def main():
    for jf in sorted(DATA_DIR.glob("*.json")):
        d = json.loads(jf.read_text(encoding="utf-8"))
        patch_one(d["lang"], d)


if __name__ == "__main__":
    main()
