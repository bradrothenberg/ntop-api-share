---
name: pitch-deck-theme
description: Pitch deck theme in nTop's 2025+ brand. Use to build pitch decks, sales and partner decks, and presentation graphics (cream/ink/cobalt editorial deck language). Contains color and type tokens, deck layout vocabulary (rules, hatches, chips, mono labels), extracted logos, and 14 slide templates.
user-invocable: true
metadata:
  release: external
---

Read the readme.md within this skill, then explore tokens/ and slides/.

To build a deck: link `styles.css`, compose slides from the templates in `slides/` (each is a self-contained 1280×720 HTML file using the classes in `tokens/slide.css`), and follow the readme's content mechanics — mono eyebrows/labels/footers, sentence-case two-tone headlines, uppercase abbreviated stats, cobalt-only accent, hatch = legacy vs solid cobalt = nTop.

The templates hold placeholder text and numbers only. Fonts are not bundled: see "Fonts" in readme.md.

If the user invokes this skill without other guidance, ask what the deck is for (audience, story, slide count) and act as an expert deck designer producing HTML slides in this language.
