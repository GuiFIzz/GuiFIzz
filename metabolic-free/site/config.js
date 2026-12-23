// Metabolic Flex: one settings file for every page (site + client platform).
// Fill these in before launch. Nothing here is secret: the Supabase "anon" key is
// designed to be public and is protected by row-level security (see data/platform.sql).
window.MF_CONFIG = {
  FOUNDING_SPOTS: 30,        // after this many enrollments, every CTA becomes "join the waitlist"
  SPOTS_TAKEN: 0,            // updated by hand, or live from Supabase once connected
  BOOKING_URL: "https://cal.com/gfcxtreme-fitness-nmylwf/30min", // discovery-call calendar link (Cal.com)
  LEAD_ENDPOINT: "/api/lead", // Cloudflare Pages Function → Systeme.io (functions/api/lead.js)
  GUIDE_LEAD_ENDPOINT: "/api/guide-lead", // Gated-content lead capture (functions/api/guide-lead.js)
  HULK_ENDPOINT: "/api/hulk", // Hulk AI chat widget (functions/api/hulk.js)
  ALTROHEALTH_URL: "https://altroapp.com/gfcxtremefit", // GFC Wellness: Altrohealth storefront/intake link
  ALTROHEALTH_EMBED: false,
  // Deep links into the Altro Health storefront, one per card on the Treatments page.
  // PASTE THE URLs HERE AND NOWHERE ELSE. A card shows its link only when the URL is
  // filled in, so a blank entry is safe: the card simply renders without a link rather
  // than pointing at a dead page.
  //
  // To get each one: open it from your Altro Health dashboard and copy the address bar.
  ALTROHEALTH_QUIZ: "https://www.altroapp.com/gfcxtremefit/start", // what the main CTA opens:
                             // the assessment behind "See what I qualify for".
  ALTROHEALTH_LINKS: {
    // Per-category pages on Altro Health. Note these cannot be checked by fetching them:
    // the storefront is a single-page app that answers 200 to any /c/<slug>, real or not,
    // then resolves the category in the browser. A typo here fails silently as an empty
    // category page, so change a slug only by copying it from the Altro dashboard.
    glp1:     "https://www.altroapp.com/gfcxtremefit/c/weight-loss-body-composition",
    peptides: "https://www.altroapp.com/gfcxtremefit/c/peptide-therapy",
    hormones: "https://www.altroapp.com/gfcxtremefit/c/longevity-immunity",      // see the note in the Treatments page notes:
                                            // this category is Longevity & Immunity, which
                                            // may not be where hormone therapy actually lives
    labs:     "https://www.altroapp.com/gfcxtremefit/c/comprehensive-health-panels",
  },
  // altroapp.com blocks iframe embedding (confirmed "refused to connect") — opens in a new tab instead
  FORTIFY_URL: "https://us.fullscript.com/s/gfcxtremefit/shop", // GFC Fortify: Fullscript storefront
  FORTIFY_EMBED: false,      // Fullscript sends X-Frame-Options: DENY (confirmed) — opens in a new tab instead
  SUPABASE_URL: "",          // client platform backend; empty = demo mode
  SUPABASE_ANON_KEY: "",
  COACH_NAME: "Coach Gui",
  // The training app's public package list, which also carries the reason the program
  // has a three-month minimum. The app is the source of truth for that copy, so the
  // pricing page reads it rather than keeping a second version that drifts.
  // Empty until app.metabolicgfcxtremefit.com is live — the page falls back to the
  // copy written into the HTML, which is the same text.
  PACKAGES_ENDPOINT: "",     // e.g. "https://app.metabolicgfcxtremefit.com/api/gfc/packages"
};

window.MF = {
  spotsLeft() {
    const c = window.MF_CONFIG;
    return Math.max(0, c.FOUNDING_SPOTS - c.SPOTS_TAKEN);
  },
  // While places remain this prints nothing. Scarcity pressure was removed from the
  // page on purpose - the argument for the program is the program. The counters still
  // drive the waitlist switch, which is a fact the visitor needs rather than a nudge:
  // if there is genuinely no place left, saying so beats a sign-up that cannot happen.
  renderSpots(el) {
    if (!el) return;
    const full = this.spotsLeft() === 0;
    el.textContent = full ? "Founding spots full: join the waitlist" : "";
    el.classList.toggle("full", full);
  },
  esc(s) {
    return String(s).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  },

  // Replace the "Why three months?" copy with whatever the training app is serving.
  //
  // THE PAGE ALREADY READS CORRECTLY WITHOUT THIS. The same words are written into the
  // HTML, so the section works with no JavaScript, with the app down, before the app
  // exists at all, and for a crawler. This only keeps the two from drifting once the
  // coach edits the copy in one place — which is the whole reason the app serves it.
  //
  // Everything below writes with textContent, never innerHTML. The text arrives over the
  // network, and a page that injected it as markup would be one compromised response away
  // from running someone else's script on the checkout page.
  async renderWhy(root) {
    const url = window.MF_CONFIG.PACKAGES_ENDPOINT;
    if (!root || !url) return;

    let why;
    try {
      // 4s: past that the visitor has read the static copy and a swap would only make
      // the page jump under them. No credentials — this endpoint is public by design.
      const ctl = new AbortController();
      const timer = setTimeout(() => ctl.abort(), 4000);
      const res = await fetch(url, { signal: ctl.signal, credentials: "omit" });
      clearTimeout(timer);
      if (!res.ok) return;
      why = (await res.json()).why;
    } catch { return; }          // offline, blocked, slow, not deployed — keep the HTML

    if (!why || !why.short) return;

    const set = (sel, text) => {
      const el = root.querySelector(sel);
      if (el && text) el.textContent = text;
    };
    set("[data-why=heading]", why.heading);
    set("[data-why=short]", why.short);
    set("[data-why=closing]", why.closing);
    set("[data-why=disclaimer]", why.disclaimer);

    const list = root.querySelector("[data-why=points]");
    if (list && Array.isArray(why.points) && why.points.length) {
      list.replaceChildren(...why.points.map((p) => {
        const li = document.createElement("li");
        li.textContent = p;
        return li;
      }));
    }
    root.dataset.source = "app";  // so you can tell in devtools which copy you are reading
  },
};
