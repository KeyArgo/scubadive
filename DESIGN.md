# Design direction: field manual for a screen agent

Direction for the project site under `site/`, built by `tools/build_site.py`.
The site is an editorial field manual with a live capture viewport, because
Scubadive works on screens in picture points and speaks in plain command lines.

## Reading

Reading this as: open-source systems project page for engineers and
design-minded developers, in an editorial field-manual / capture-frame visual
language, dial ENERGY 3 / RHYTHM 3 / MOTION 2.

## Identity and personality

- **Mood:** precise, warm, a little print-shop. Technical without terminal
  costume.
- **Audience:** engineers who want to read the contract and run it locally.
- **One idea per screen:** the hero pairs one oversized editorial title with a
  working command bench. Later sections alternate dense reference, inverted
  evidence ledger, and a numbered run path.

## Palette (2 core + 1 accent, neutrals excluded)

- **Paper and ink (light):** `#F3EDE2` page, `#17130E` text, `#FAF6EE` raised
  paper. Chosen for a printed field-manual feel rather than a white SaaS page.
- **Night capture (dark):** `#14110C` page, `#F3EDE2` text. Both modes ship and
  are verified.
- **Vermilion accent:** `#B92E0C` on paper, `#FF6B45` on night. It appears only
  on the title's cursor mark, the active bench state, link hover/focus, the
  target circle in the demo picture, and the primary control. Chosen as the
  classic capture/cursor annotation color.
- **Inverted ledger:** the evidence section swaps paper and ink to reset rhythm
  without a second accent.
- **Viewport colors:** fixed warm dark desktop, paper sheet, and ink marks so
  the demo picture reads as a captured screen in both themes.

## Typography

- **Fraunces (display):** high-contrast variable serif with optical sizing for
  section titles and the hero. It gives the manual an authored voice and is not
  a default model grotesk. Used upright only, never an italic word inside a
  roman heading.
- **Instrument Sans (body and UI):** a slightly condensed humanist without
  being the usual Inter/Geist pick. Carries prose, nav, buttons, and captions.
- **IBM Plex Mono (commands only):** commands are literal input, so monospace
  earns its place on the tape, code blocks, and field values. Never used for
  headings or as a background aesthetic.

## Composition and motif

- **Identity motif:** the coordinate reticle. Registration crosses sit at the
  corners of the demo viewport, and a crosshair cursor marks the pointer
  position inside it. This repeats the fact that the whole product operates in
  picture coordinates.
- **Hero:** asymmetric 52/48 split. Oversized 2-line title left, command bench
  right. Title, one sentence, and two actions are visible at 1280 x 800.
- **Language:** wide heading and narrow limits ledger above a tabbed command
  reference with a vertical manual index.
- **Inside:** full-width loop diagram above a three-column module index table
  (module, role, lines).
- **Evidence:** inverted block with the shipped-app identity ledger on the
  left and measured repository figures on the right.
- **Run:** left rail of numerals, right column of code slabs with working copy
  buttons.
- **Wiki:** single-column index of real pages grouped by guides, references,
  and source notes.
- **Footer:** one row, not a four-column template.

## Dials and motion reasons

- **ENERGY 3:** oversized title, inverted ledger, and live viewport carry the
  page. Accent stays rare.
- **RHYTHM 3:** every section uses a different composition (split hero,
  reference strip, diagram + table, inverted ledger, numbered path, index).
- **MOTION 2:** motion is limited to three jobs: a one-time 450 ms hero entrance
  that orders attention; the cursor and annotations in the bench moving when a
  command runs so pointer travel is visible; short tab and copy feedback.
  `prefers-reduced-motion` removes all of it and stops the bench autoplay.

## Rule reasons

- **Color:** pulled from paper, ink, and a capture-mark vermilion, with a full
  night mode.
- **Layout:** built from what each section contains: a real interactive bench,
  a real grammar, real module inventory, real evidence, real commands.
- **Typography:** three faces with distinct jobs; no face chosen by default.
- **Spacing:** a 4 px base scale with section gaps that vary by density.
- **Cards:** only the command bench and code slabs are bordered surfaces;
  sections otherwise sit on open paper with rules and whitespace.
- **Icons:** none except the favicon reticle and the bench cursor. Labels do
  the work.
- **Radius:** 2 px on buttons, inputs, and code slabs; 12 px on the viewport
  frame only. No pills.
- **Shadow:** none; borders and inverted blocks carry hierarchy.
- **Glass:** one use only, the translucent platter overlay inside the command
  demos, where it is part of the product's drawing model.
- **No background grid:** rulers exist only on the viewport edges, where they
  mark real picture coordinates.
