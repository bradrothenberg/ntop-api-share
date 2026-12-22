# Pitch deck theme (nTop brand, Aug 2025)

The slide-deck design language for **nTop**, rebuilt from the "Brand Updates — Aug 2025" Figma file (https://www.figma.com/design/nuFasZCQ3lF0VcKk5CYgcV/Brand-Updates---Aug-2025?node-id=322-5111) from a PNG export of a 2026 deck. This system supersedes the earlier amber/obsidian nTop web system for deck work: the 2025+ brand is **cream paper, near-black ink, and a single cobalt blue** — engineered, editorial, drafting-table.

## Sources
- Figma: Brand Updates — Aug 2025 (link above; not directly readable — worked from the PNG export)
- Colors sampled from pixels; logos extracted from the export

## Manifest
```
styles.css            entry point (@imports only)
tokens/colors.css     palette + semantic tokens
tokens/typography.css @font-face for licensed Aeonik/Aeonik Fono + type scale
fonts/                NOT INCLUDED: put the licensed Aeonik and Aeonik Fono OTFs here (see Fonts below)
tokens/slide.css      deck vocabulary: .slide, .eyebrow, .headline, .rule,
                      .dash-h, .dot-v, .sq-label, .chip, .fill-*, .stat,
                      .corner-sq, .slide-footer, .quote-glyph
assets/               official logo files: logo-mark-black/white.svg + .png,
                      logo-lockup-black/white.svg + .png (from brand kit)
guidelines/           foundation specimen cards (Design System tab)
slides/               13 slide templates, authored at 1280×720
SKILL.md              agent skill entry point
```

## Slide templates (slides/)
| File | Use |
|---|---|
| title-dark.html | Opener / section-defining statement on ink |
| statement-timeline.html | Two-tone claim + hatched-vs-cobalt comparison bars |
| features-3col.html | Three labeled columns with geometric diagrams |
| stats-dark.html | Black impact slide, paired giant stats per column |
| case-study.html | Before/after stats, problem–solution, quote, image slot |
| quote.html | Framed single quote with cobalt glyph |
| chart-stat-rail.html | Area/step chart + stacked stat rail |
| market-bars.html | Stacked horizontal bars + cobalt stat rail |
| land-expand-scale.html | Chip-numbered 3-col with giant values + bullets |
| bar-chart-forecast.html | Hatched history bars, cobalt forecast year |
| table-blue.html | Cobalt financial table slide |
| numbered-rows.html | Framed numbered rows (chip + description) |
| team.html | Three b&w portraits in dotted grid |
| thank-you-blue.html | Cobalt closer |

## CONTENT FUNDAMENTALS
Engineer-to-engineer, quantified, declarative. (Voice rules carry over from the prior nTop system — problem → mechanism → outcome, real numbers, no hype.)

Deck-specific mechanics seen in this deck:
- **Eyebrows** are mono, ALL CAPS, top-left: `THE PROBLEM`, `BY THE NUMBERS`, `CASE STUDY`, `REVIEWS`, `OUR DIFFERENCE`, `LOOKING FORWARD`.
- **Headlines** are sentence case, often two sentences with a rhetorical turn ("nTop owns Pre-CAD. Where programs are won or lost."). De-emphasis via gray, emphasis via cobalt — never italics.
- **Mono voice** carries all metadata: labels (`■ METRIC LABEL`), numbered runs (`01 // FIRST POINT`), attributions (`FULL NAME [ TITLE, COMPANY ]` in square brackets), footers (`@NTOPOLOGY INC 2026. ALL RIGHTS RESERVED`).
- Stats are UPPERCASE and abbreviated hard: `7 DAYS`, `2–3 YRS`, `8 IN 5D`, `10,000`.
- Placeholders are `$XX` / `XX%` / `LOREM IPSUM` in the same style as real values.
- No emoji, ever.

## VISUAL FOUNDATIONS
- **Surfaces:** cream `#F6F2EF` is the default; near-black `#0D0C0B` for openers and impact-stat slides; cobalt `#16489D` for financial tables and the closer. One surface per slide, always flat — no gradients, no shadows, no rounded corners.
- **Color discipline:** cobalt is the only hue. It means *nTop / the future / measured value* (solid fills, chips, quote glyphs, emphasis lines). Warm grays mean *legacy / context* (`#C8C4BF` fills, `#646261` body, `#A7A6A5` de-emphasis). Hatch (45° near-black with thin light lines) means *traditional/legacy* in data.
- **Type:** production faces included: **Aeonik** (SemiBold 600 for display/body) and **Aeonik Fono** for all metadata mono — loaded via @font-face in `tokens/typography.css` (Figtree / Fragment Mono remain as fallbacks). Display runs 90–110% line-height, −2% tracking at hero sizes; headlines 600 weight, 1.1 line-height, −0.02em. Giant stats 600, 0.95, uppercase.
- **Layout:** thin-margin grid (22px edges at 1280×720). Content zones framed by 1px rules with square end ticks; rows split by dashed hairlines; columns by dotted/dashed verticals; 7px corner squares mark framed regions. Footer on every content slide: mark bottom-left, mono copyright centered, `NTOP 2026` right. Full-bleed slides move credits to rotated mono in the side margins.
- **Diagrams** are drafting-style: dot grids, nested squares, axis bursts — 1px strokes, square cobalt nodes. No illustration, no 3D cartoons.
- **Imagery:** b&w/desaturated photography (team portraits, program renders) or grayscale product renders on ink. Color photos only inside case-study image slots.
- **Radii/shadows:** none. Everything is square and flat.
- **Motion (if animated):** cuts and 8px slide-up fades, 120–240ms, no bounce.

## ICONOGRAPHY
This deck uses **no icon set**. Affordances are typographic/geometric: filled squares (■, 7px), arrows (→, ↓, ⟶), square brackets, oversized quote glyph in cobalt. Do not introduce stroke icon libraries into deck work; use these glyphs.

## Logos
Official brand-kit files in `assets/`: `logo-mark-black.svg` / `logo-mark-white.svg` (clean vectors of the “n” mark), `logo-lockup-black.svg` / `logo-lockup-white.svg` (mark + wordmark; contain embedded provenance metadata — render fine in browsers), plus PNG versions of each. Slide templates reference the PNGs.

## Caveats
- Customer and partner logos are NOT included — use `[ CUSTOMER LOGO ]` placeholders.
- Blue sampled as `#16489D` from the export (may differ from the Figma source variable if the export color-shifted).

## Fonts
The licensed Aeonik and Aeonik Fono files are not stored in this repository. Copy them from the nTop brand kit into `fonts/` next to this file, with the file names that `tokens/typography.css` lists. Without them the slides fall back to Figtree and Fragment Mono.

## Sample content
The slide templates hold placeholder text and numbers (`$XX`, `FULL NAME`, `METRIC LABEL`). Replace them with the real content of each deck. This theme was made from an earlier fundraising deck; all deal, financial, customer and team details were removed.
