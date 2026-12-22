---
name: concorde-paper-film-reports
description: How the documents of the Concorde project are built and worded: the AIAA abstract, paper and data package, the validation film and the field construction movie, the geometry and comparison reports (PDF and HTML pages), and the rules for figures, numbers, units, wording and copyright. Use this for any request to write, update, rebuild or review a report, paper section, figure, chart, caption, film scene or status message about the Concorde work, and before a number or a picture goes into a document.
metadata:
  release: external
---

# Paper, film and reports

## The one rule behind the others

No number is typed into a document. Each document reads its numbers from result files, and each figure is drawn from
data by a script. A reader can then trace every value, and a new run updates the text. When a result changes, build
again; do not edit the output.

## What exists and how to build it

| Document | Build | Notes |
|---|---|---|
| AIAA abstract, short paper, data package | `uv run --with reportlab --with pypdfium2 python AIAA/build.py` | `AIAA/README.md`. `values.py` reads every number; `figures.py` draws the figures; `--check <folder>` renders each page for a check by eye |
| Reference case study comparison | `AIAA/refcase/` (`catalogue.py`, `geometry.py`, `figures.py`, `build_pdf.py`) | Redraw the data of the case study with a citation; do not paste a page or a figure of it |
| Validation film | `uv run --with imageio-ffmpeg python film/make_film.py prepare`, `probe`, `render`, `film` | `film/README.md`. Look at the `probe` contact sheet before a full render |
| Field construction movie | `film/field_movie.py all` with `FIELD_MOVIE_REV`, `FIELD_MOVIE_MODEL` | `film/README.md`, second part; skill `concorde-field-movie` |
| Geometry fit report (page and PDF) | `report/geometry_fit/build.py`, `build_pdf.py` | `report/geometry_fit/NOTES.md` gives the source of each figure and the revision of each number |
| nTop against OpenVSP | `uv run --no-project python reports/ntop_vs_openvsp/build.py` | Skill `concorde-openvsp-comparison` |
| Design study page | `uv run python mdao/report/build.py` | Skill `concorde-design-study` |

Each document states the revision of each picture and of each result. The paper results are on the revision they were
run with; a later revision of record does not change them until the runs are repeated.

## Wording

Follow the skills `ntop-writing-style` and, for a page, `ntop-docs-v1` (light page, orange accent). In this project:

- ASD-STE100: simple words, short sentences, one idea in each. No emojis. No em dashes.
- The answer and the reason come first. Then the method, then the results, in connected prose (abstract, methods,
  results), not bullets with bold lead-ins.
- State each conclusion in plain words, then the measured quantity, its value, its unit and the place
  ("OpenVSP is less smooth: the largest curvature of the upper centre line aft of station 131 ft is 10.6 per 1000 ft").
  No figurative shorthand ("a swing", "the gap", "keeps its level").
- No first-person asides and no slogan captions.
- Say what is not done and what is not verified. A value that no source gives is ASSUMED, in the text also.
- Compare like with like. A summary table of CFD against published values shows the difference and the percent
  difference, and states for each row what differs.
- Lessons for a product team go into their own document, not into the report of a result.

## Units

What the user and the readers at nTop see is in US customary units: span and stations in feet, small dimensions in
inches, areas in square feet (skill `aircraft-units`). The model, the tools and the result files stay in metres. The
AIAA paper follows the units of its sources; ask before a change of its unit system.

## Figures

- A plot of length against length has equal axis scales. If a stretched plot is necessary, state the exaggeration in the
  title or the caption.
- Each line and each marker has a legend key (a sample of the line or marker beside its name).
- Each picture states its projection (orthographic or perspective) and its revision.
- A figure of the geometry shows the model on a body with clean edges, not a preview mesh.
- Paper figures: draw at the print width (6.5 in), type of 7 pt or more, few elements. Check a copy at 150 dpi.
- Colour code of the paper figures: black is Styx, blue is FUN3D, orange is published or measured reference data.
- Report pages: nTop docs light page with tokens, so that dark mode works. Films and 3-D pictures: near-black ground,
  Field Blue lines, Aeonik (skill `ntop-design-v1`).

## Pictures and sources with a copyright

- The 1985 air-to-air photograph is reference only. It is shown in `report/overlays` (with a copyright note in each
  caption and in the sources) and in the field construction movie, because the user decided that. Other documents do
  not show it. A public showing needs a licence.
- The case study of Leyman and Rech has a copyright: redraw, cite, do not paste.
- Pictures of unknown source in `reference/share` are not used in the paper. An overlay of CFD on such a picture states
  on the screen that the source and the conditions are not known. These overlays are for the film only.
- The repository is private. Files with the photograph must leave the history before it is made public.

## Publish and send

- A report for other people is published as a page (artifact) and the link is given. To publish a page again, publish
  the same file to the same link with its pictures.
- A picture or file for the user goes to them directly, with a one-line caption that says what it shows.
- A message to other people (Slack, email) is sent only when the user asks for that message.

## Check before a document goes out

1. Build from clean: no figure is left from an older run without a note.
2. Read each number in the text against its result file.
3. Look at each page or frame: no overlap of a heading and a plot, no cut label, legend keys present.
4. One pass for wording: banned patterns, claims without a source or a qualifier, units.
5. List the open points (authors, references to check, what the revision of each picture is).
