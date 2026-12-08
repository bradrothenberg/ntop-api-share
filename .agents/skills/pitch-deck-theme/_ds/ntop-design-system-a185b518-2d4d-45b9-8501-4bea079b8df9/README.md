# nTop Design System

> The design system for **nTop** (formerly nTopology) — computational design software for engineers building high-performance products.

This repository contains the brand, typographic, color, component, and iconography foundations for designing anything under the nTop brand — marketing pages, product UI, sales decks, documentation, and internal tools.

---

## Company context

nTop is a computational design & analysis platform used by engineering teams in **aerospace, automotive, medical, and consumer-goods** industries. Founded in 2015 as **nTopology**, the company rebranded to **nTop** with the release of **nTop 4** (2023) to reflect a broader platform scope (implicit modeling, field‑driven design, simulation in the loop, process automation) rather than "topology optimization" alone. Headquartered at 199 Lafayette St, New York, NY. CEO & founder: **Bradley Rothenberg**.

The core technology is **implicit modeling** — solids represented as signed distance functions (one mathematical equation per body) instead of fragile boundary representations. This enables:

- **Unbreakable parametric models** — tweak any parameter, geometry updates instantly, no model‑tree failures.
- **Field‑driven design** — geometry modulated by simulation, test, or analytical data.
- **Lattices & architected materials** at manufacturing precision.
- **Rapid iteration** — changes that take minutes in traditional CAD become instantaneous.
- **Process automation** — reusable workflows (nTop Automate) that codify engineering intent.
- **Implicit Interop** — GB‑to‑MB file compression that preserves parametric editability across tools (Autodesk Fusion, EOSPRINT, etc).

### Products & surfaces

| Surface | Audience | Typical content |
|---|---|---|
| **www.ntop.com** (marketing site) | Engineering leads, procurement, curious engineers | Capability overviews, industries (aerospace/auto/medical/consumer), case studies, "Talk to an engineer" CTAs |
| **nTop desktop app** | Practicing design engineers | Notebook-based visual programming environment with a canonical dark viewport, block-based graph, properties panel, ribbon, and a panel-dense layout |
| **learn.ntop.com / support.ntop.com** | Existing users | Hands-on lessons, video tutorials, support KB |
| **Sales & marketing decks** | Customers, events (RAPID+TCT, Formnext) | Dark-mode decks with product renders of complex lattice/implicit parts |

### Customers & signals of tone

Used by engineering teams across aerospace, defense, energy, medical and industrial manufacturing (name specific customers only from approved public case studies). Copy leans toward quantified wins ("50% lighter, 20% stiffer CubeSat"; "67% lighter RCS thruster"; "60% fewer components"). Tone speaks engineer-to-engineer.

---

## Sources consulted

This design system was built from public brand materials. No private codebase, Figma file, or internal tokens were provided.

- **Marketing site:** https://www.ntop.com (home, /software/products/, /applications/, /industries/, /solutions/why-ntop/, /platform/, /software/capabilities/modeling/, /software/capabilities/generative-design/, /software/capabilities/implicit-interop/)
- **Rebrand messaging:** https://www.ntop.com/resources/blog/re-introducing-ntop/
- **Release notes / UI cues:** https://support.ntop.com/hc/en-us/articles/15672556851475-nTop-4-0-What-s-New, https://support.ntop.com/hc/en-us/articles/26062971882131-nTop-5-0-New-Implicit-Modeling-Kernel
- **Learn / docs style:** https://learn.ntop.com/lessons/working-with-imported-geometry/
- **Company overview:** https://www.linkedin.com/company/ntopology, https://www.rapid3devent.com/rapid-me/ntop/
- **Brand asset aggregators:** https://brandfetch.com/ntopology.com

> ⚠️ **Caveat:** Live asset fetching (logo SVGs, webfonts, hero imagery) was not permitted in this environment. Colors and the "n" mark have been reconstructed from extensive public references to nTop's post‑2023 identity (near‑black surface + signature amber/orange accent, geometric sans wordmark). If you have the official brand kit, drop it into `assets/` and update `colors_and_type.css` — everything else will flow through.

---

## Index / manifest

```
README.md                  ← you are here
SKILL.md                   ← agent-invocable skill definition
colors_and_type.css        ← CSS custom properties: color tokens, type scale, spacing, radii, shadows
fonts/                     ← webfont files (or Google Fonts fallbacks, see Type section below)
assets/
  logo-wordmark.svg          nTop wordmark, dark-on-light
  logo-wordmark-light.svg    nTop wordmark, light-on-dark
  logo-mark.svg              the "n" monogram (square, for favicons/app icons)
  logo-mark-amber.svg        the "n" monogram, amber accent
  icon/                      24px stroke icons (Lucide-family substitution — flagged)
  imagery/                   placeholder implicit-geometry renders (use your own for production)
preview/                   ← Design System tab cards
ui_kits/
  website/                   marketing site recreation (hero, nav, case study, footer, forms)
  app/                       desktop-app shell (ribbon, notebook graph, viewport, properties panel)
```

See each UI kit's own `README.md` for component inventory.

### Quick manifest

| File | Purpose |
|---|---|
| `README.md` | This document — company context, voice, visuals, icons |
| `SKILL.md` | Agent-invocable skill definition (how to use this system) |
| `colors_and_type.css` | Design tokens: color, type, spacing, radii, shadows |
| `assets/logo-*.svg` | Wordmark + "n" monogram in dark/light/amber variants |
| `assets/icon/*.svg` | 24px stroke icon set (Lucide-family substitution) |
| `preview/*.html` | Cards shown in the Design System review tab |
| `ui_kits/website/` | Marketing homepage — hero, capabilities, cases, industries, testimonial, CTA, footer |
| `ui_kits/app/` | Desktop app shell — titlebar, ribbon, notebook graph, viewport, properties, status |

---

## CONTENT FUNDAMENTALS

nTop writes **engineer‑to‑engineer**. Copy is confident, specific, quantified, and free of hype‑marketing fluff. It assumes the reader understands what CAD, FEA, CFD, B‑rep, lattices, and DfAM are.

### Voice pillars

1. **Quantified, not hand‑wavy.** Real numbers, real customers. "50% lighter, 20% stiffer CubeSat." "67% lighter RCS thruster." "File sizes reduced from gigabytes to megabytes."
2. **Problem → mechanism → outcome.** Name the pain traditional tools cause, the specific technology that solves it, and the resulting engineering win. Example cadence: "CAD models that can't adapt as requirements shift → implicit models that never break → explore 10× more options without debugging."
3. **Confident, declarative, short.** "Design technology that will not break." "Your data goes in; optimized designs come out." "Build processes, not just parts." Clauses are short; conjunctions ("yet", "instead") do the lifting.
4. **Peer voice, never vendor voice.** "We're engineers at heart." Testimonials are quoted verbatim from named engineers at named companies.

### Tone rules

| Do | Don't |
|---|---|
| "Unbreakable parametric models." | "Revolutionary AI‑powered design magic." |
| "10× more variants in the same time." | "Blazing-fast design exploration." |
| "With embedded FEA and CFD in the loop…" | "Seamlessly synergize your workflows…" |
| "Capture engineering intent once." | "Unlock creative potential." |
| "We used nTop to optimize the design." | "Transformative journey of innovation." |

### Grammar & mechanics

- **Brand name:** Always `nTop`. Never `NTop`, `ntop`, `n-top`, `nTOP`. The historical name `nTopology` is acceptable when referring to the pre‑2023 entity.
- **Person:** Mostly second person ("**you** can generate, explore, and validate geometry"). First‑person plural ("**we** believe your ability to innovate shouldn't be limited by your software") for manifesto / about sections.
- **Case:** Sentence case for headlines, buttons, and nav. Title Case for product names ("nTop Automate", "Implicit Interop", "Field‑Driven Design"). ALL CAPS only for eyebrow labels (`WHY NTOP`, `PLATFORM`), never for body copy.
- **Em dashes** — used freely for parentheticals, as in this very line.
- **Oxford comma.** Yes.
- **Numbers:** Spell out one through nine; numerals for 10+. Always numerals for units, percentages, multiples (`3 mm`, `50% lighter`, `10×`, `80% fewer parts`). The multiplication sign is `×`, not `x`.
- **Units:** SI first (`mm`, `kg`, `N·m`). US customary only when the customer context is US‑aerospace/automotive.
- **Product capability names** are Capitalized Proper Nouns: **Implicit Modeling**, **Field‑Driven Design**, **Design Process Automation**, **Implicit Interop**, **nTop Automate**, **nTop Core**, **TPMS lattices**.

### No‑emoji rule

Emoji do **not** appear in product UI, marketing pages, or decks. Social posts occasionally use muted glyphs (◾, ▪) for bulleted lists; never yellow faces. Use real iconography instead.

### Exemplary copy (lifted)

> "CAD models that can't adapt as requirements shift → Geometry that adapts as constraints evolve."

> "Build processes, not just parts."

> "Your data goes in; optimized designs come out."

> "Logic you can trace, audit, and adapt."

> "We can generate hundreds of lightweight design candidates in every sprint to meet our aggressive timelines and weight reduction targets."

---

## VISUAL FOUNDATIONS

### Core posture

nTop's identity is **engineered, not decorated**. Everything on screen reads as a tool or a measurement, not ornament. The brand mood is **dark, precise, technical, a little unforgiving** — closer to an oscilloscope than a SaaS landing page. The signature is a warm **amber accent** against a cool **near‑black** surface, echoing the "glow" of a rendered implicit body on a dark viewport.

### Color

- **Obsidian** `#0B0D0F` — primary surface for marketing pages, hero sections, decks. Never true `#000` (too flat).
- **Graphite** `#16191D` — app viewport, panel backgrounds in dark mode.
- **Steel 700–300** — neutral ramp for chrome, dividers, secondary text.
- **Paper** `#F5F6F7` — light‑mode body; also used for panel fills in the app.
- **Amber 500** `#FF7A1A` — the accent. Used sparingly: primary CTA, active selection, key highlights on lattice renders, one word in a hero headline, one rule under a title. Never as a fill for large areas.
- **Amber 300 / 700** — hover (lighter) and pressed (darker) states of the accent.
- **Plasma spectrum (Cyan → Amber → Magenta)** for simulation/heatmap data visualizations only. Not a decorative gradient — it indicates a measured field value.
- **Semantic** — success green, warning amber (distinct from brand amber), danger red, info cobalt. All desaturated, all slightly cool.

See `colors_and_type.css` for hex values.

### Type

- **Display & headings:** a neo‑grotesque geometric sans with a tall x‑height and tight tracking. Primary brand face is **Söhne** / **Neue Haas Grotesk** in production; this project substitutes **Inter Tight** from Google Fonts (flagged — replace with licensed file).
- **Body:** Inter, 400/500, -0.005em tracking. Generous measure (~66ch).
- **Monospace:** **JetBrains Mono** for code, block names, dimensions, parameter values, unit labels. Mono shows up frequently in product UI and docs — dimensions in a feature card (`3 mm`), a block name in a screenshot caption (`Convert to Implicit`), a parameter in a case study (`lattice.cell_size = 4mm`).
- **No italics** for emphasis — use weight or color instead.
- **No text drop‑shadows**, ever.

### Layout

- **Grid:** 12‑col, 80px max gutter on desktop, 24px edge padding. Content max‑width around 1280px; hero sections full‑bleed with inner container.
- **Rhythm:** generous vertical spacing. Section padding `128px` top/bottom on desktop marketing; `24–32px` inside product chrome.
- **Fixed elements:** top nav is sticky and loses opacity over hero (backdrop‑filter: blur(12px)); no sticky side rails on marketing. The desktop app uses a fixed top ribbon, left block library, right properties panel, and a bottom status bar — a classic four‑panel CAD layout.

### Backgrounds & imagery

- **Full‑bleed product footage** of implicit/lattice geometry on near‑black is the hero vocabulary. The website captions these "*Actual product footage*". No mockups, no abstract gradients.
- **No hand‑drawn illustration.** No isometric cartoons. No 3D cartoon characters. If an illustration is needed, it is a **technical diagram** — thin white strokes on dark, measured, with dimension labels.
- **No repeating textures / patterns** except the **subtle lattice wireframe** used as a background watermark (4px stroke, 4% opacity) — a direct visual nod to the product.
- **Gradients:** allowed only for (a) the simulation plasma ramp (data), and (b) a vertical **protection gradient** from transparent to `Obsidian 90%` for legibility over product footage. No brand‑decorative gradients on buttons or cards.

### Motion

- **Easing:** `cubic-bezier(0.22, 0.61, 0.36, 1)` ("out‑expo‑ish") for entrances; `cubic-bezier(0.4, 0, 0.2, 1)` for reversible UI transitions. No bounce, no elastic — this is engineering software.
- **Durations:** `120ms` for hover/state; `240ms` for panel/menu reveals; `480ms` for hero reveals and page transitions. Product‑demo footage plays slow (8–15s loops).
- **Entrances:** short slide‑up (8px) with fade. Staggered by 40ms for lists. No big "zoom" or "rotate" reveals.
- **Counter‑animations:** the hero often counters scroll with product footage that advances through a parameter sweep — an implicit expression of the brand message ("adjust a parameter, geometry updates instantly").

### States

- **Hover:** lighten text by one step in the neutral ramp; lift card by 2px with a tightened shadow; amber CTAs shift to **Amber 300**; ghost buttons pick up a `rgba(255,122,26,0.08)` fill.
- **Active / pressed:** shrink by 1px (`transform: translateY(1px)`); shadow collapses to inset; amber shifts to **Amber 700**.
- **Focus:** `2px` **Amber 500** ring with `2px` offset. Never removed, never replaced with default browser outline.
- **Disabled:** 40% opacity, `cursor: not-allowed`, no hover response.

### Borders, radii & shadows

- **Radii:** conservative. `4px` for inputs and small chips, `8px` for buttons and cards, `12px` for modals, `16px` for hero surfaces. **Never fully pill** except on small metadata chips (`999px`).
- **Borders:** `1px solid var(--border)` hairlines. The brand does **not** rely on colored left‑borders to differentiate card types.
- **Shadows:** two systems.
  - **Elevation (light mode):** tight, cool shadows. `0 1px 2px rgba(11,13,15,0.04)`, `0 4px 12px rgba(11,13,15,0.06)`, `0 12px 32px rgba(11,13,15,0.08)`.
  - **Glow (dark mode, sparing):** `0 0 0 1px rgba(255,122,26,0.4), 0 0 24px rgba(255,122,26,0.18)` on the active/primary CTA. Reads as amber "hot metal".
- **Inset shadows** on input fields in dark mode to indicate they're pressed into the surface.

### Transparency & blur

- Sticky top nav over hero: `background: rgba(11,13,15,0.72); backdrop-filter: blur(12px) saturate(140%)`.
- Modal scrims: `rgba(11,13,15,0.6)` with `backdrop-filter: blur(4px)`.
- Otherwise, surfaces are opaque — product UI prefers legibility over vibes.

### Cards

- Light‑mode: `1px solid #E6E8EB`, `12px` radius, `24px` padding, elevation‑2 shadow, no gradient fill.
- Dark‑mode: `1px solid rgba(255,255,255,0.06)`, `#14171B` fill, `12px` radius, no shadow (borders do the work in dark mode).
- Case‑study cards use a 16:9 product‑footage still at the top, flush to the edges, with content beneath.

### Imagery color vibe

- **Cool‑neutral** with a single warm accent. Product renders live on near‑black with a signature amber rim‑light or highlight. Zero warm yellow backgrounds, zero purple/pink gradients, zero stock‑photo people smiling at laptops.
- When humans appear, they are engineers in context (workshop, lab, clean‑room) — desaturated, slight grain, cool white balance.

### Do‑not list

- ❌ Bluish‑purple gradients
- ❌ Emoji, ever
- ❌ Rounded cards with only a colored left border
- ❌ Drop‑shadowed text over product footage (use the protection gradient instead)
- ❌ Decorative SVG blobs
- ❌ Skeuomorphic chrome

---

## ICONOGRAPHY

nTop's marketing and product UI lean on a **24px, 1.5px stroke, rounded‑join** geometric icon family — think Lucide / Feather. The desktop app historically uses a mix of custom block‑category icons (rendered inside the notebook graph as tiny square tiles) and a 16–20px chrome icon set for the ribbon.

### Usage rules

- **Stroke over fill.** Filled icons only to indicate "active" state of a toggle.
- **Weight:** 1.5px stroke on 24px icons; 1.25px on 16px chrome.
- **Alignment:** icons always sit on the same baseline as adjacent caps height; visually centered in a 24×24 box, never clipped.
- **Color:** icons inherit `currentColor`. Amber icons only for active selection or primary CTA context.
- **No emoji**, no Unicode pictographs for UI affordances (`→`, `×`, `⋮` as typographic characters are fine in menus). Chevrons, checkmarks, arrows are drawn SVG icons, not `<span>`s.

### What's included in this kit

- `assets/icon/` — a small set of line icons substituted from the **Lucide** family, chosen to match nTop's stroke width and corner style (rounded).
- ⚠️ **Flagged substitution:** nTop's real product ribbon uses a proprietary icon set; we don't have it. For marketing/prototyping, the Lucide substitutes are indistinguishable at a glance. For production UI work, request the source SVGs from the nTop brand team.

### CDN fallback

If you don't want to ship the local SVG files, Lucide is CDN‑available:
```html
<script src="https://unpkg.com/lucide@latest"></script>
<i data-lucide="box"></i>
```

---

## Getting started

1. `@import "colors_and_type.css"` at the top of any stylesheet.
2. Copy `assets/logo-wordmark.svg` and the fonts you need.
3. Build with components from `ui_kits/website/` (marketing) or `ui_kits/app/` (product UI).
4. When in doubt, reach for the voice examples above before writing new copy.
