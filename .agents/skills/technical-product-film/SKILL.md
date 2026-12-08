---
name: technical-product-film
description: Plan, build, review and revise a short product or engineering film as code, with frames rendered by scripts and assembled with FFmpeg. Use for product films, feature explainers, launch teasers, data-driven motion graphics, re-cuts of existing footage, and edits to a film made this way. Covers the storyboard, the brand style module, the pilot, the review loop, splice edits and delivery checks.
metadata:
  release: external
---

# Technical product film

Make the film the way software is made. A storyboard is the specification. Scripts
produce every frame. One timeline file drives picture and sound. FFmpeg assembles
the result. The person directs in plain language; you write and run the pipeline,
look at your own output, and report honestly what is and is not checked.

Do not use a generative video model for product shots. Real geometry, real
screens and real data are the point. A viewer who knows the product must not be
able to find anything invented.

## 1. Brief

Get these before any work. Ask only for what is missing.

- Audience and the one thing they should remember.
- Where it will play: web page, LinkedIn, trade show loop, sales deck. This fixes
  length, aspect ratio, and whether it must work without sound.
- Length, aspect ratio, frame rate.
- Source material: models, screen captures, simulation results, existing footage,
  reference films or images for the look.
- Brand kit: fonts, logo files, colours, motion rules, voice rules.
- What may be claimed, and which names, marks and customer references are cleared.

## 2. Storyboard, reviewed by the person

Write `STORYBOARD.md` from [the template](assets/storyboard-template.md): one row
per shot with start and end time, picture, on-screen text, source, and transition.
Show it to the person. Do not start full rendering until they agree. Silence is
not approval. If you had to decide something without them, list it under
"Decisions taken without review" with the reason.

Keep a film under 60 seconds unless the brief says otherwise. Each shot needs a
reason to exist that you can say in one sentence.

## 3. Sources and honesty

For each shot, record where the picture and every number come from. Keep these
separate in your notes and on screen:

- Real captures (product viewport, rendered model, recorded data).
- Film graphics drawn to explain them (labels, diagrams, panels).
- Staged or artistic elements (environment, smoke, sound).

Never invent a result, a measurement or a UI the product does not have. Put the
conditions next to a claim, on screen, in small type. Say "simulated" when it is.

## 4. Brand style as one module

Before drawing anything, write one style module (for example `brand_style.py`)
that holds the fonts, colours, line weights, panel shapes and easing curves from
the brand kit. Every graphic imports it. Nothing sets a colour or font directly.
Load the real brand fonts. Do not substitute a similar font. If the fonts are
missing, stop and ask for them.

## 5. One timeline, many consumers

Write one plan module that defines every segment's start and end in frames and
any speed ramps. The renderer, the graphics, the sound and the review tools all
import it. A retime is then one edit, and sound cannot drift from picture.

## 6. Pilot before scale

Render a few seconds of the hardest shots through the whole chain, including the
final encode. Look at the encoded result. Measure time per frame. Only then
render everything, with the same settings.

Make long renders resumable: write each frame to disk, skip frames that exist,
and log progress, so an interruption costs minutes.

## 7. Build each segment as lossless frames

Render each segment to its own numbered PNG folder. Composite graphics over
renders in code. Encode once, at the end:

```
ffmpeg -framerate 30 -i frames/%05d.png -i sound.wav -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -c:a aac -b:a 256k -movflags +faststart film.mp4
```

**Keep the segment frames until the film is final and approved.** If disk space
forces a cleanup, keep one high-quality mezzanine clip per segment and tell the
person what a later edit will cost. Deleting frames turns every later change
into a re-render or a splice.

Where two renderers hand over (a product viewport to a ray-traced render, a line
drawing to a render), use the same camera path in both so the dissolve lines up.

## 8. Review loop

After every encode:

1. Run `scripts/contact_sheet.py` on the encoded film and read the sheet yourself.
   Check each shot against the storyboard, text legibility, and edit boundaries.
2. Decode the whole file and confirm frame count, duration, size and frame rate.
3. Give the person the film and the contact sheet. Ask for notes by timestamp.

A contact sheet does not show flicker, pacing or sound. Say so. The person must
watch the film itself before it is called done.

You cannot hear. Check sound with levels and a spectrogram, state plainly that
it was not checked by ear, and ask the person to listen. For anything that will
be published, prefer licensed music and recorded sound mixed by a person, and
offer a cue sheet (timestamps of cuts, hits and events from the timeline).

## 9. Edits

Apply a clear edit instruction without reopening settled shots. Change the
storyboard to match. For a small change to a finished film, cut at key frames,
stream-copy the untouched parts, encode only the changed part, concatenate, and
verify that the copied frames decode identically to the previous version. Keep
the previous approved file. Name each cut.

## 10. Delivery

Deliver one clearly named final file, the storyboard, the contact sheet, and a
short README that lists sources, what is real and what is staged, the limits of
any claim, and the commands to rebuild. Do not upload or post anywhere unless
the person names the destination and says to.

## What to say when asked for something this method cannot do

- Photoreal footage of people or places: this method does not make it. Suggest
  real footage or stock.
- Final sound: see section 8.
- Rights and approvals: you can list what needs clearance (third-party marks,
  customer names, reference images, fonts, music). The person obtains it.
