---
version: alpha
name: SENTINEL-design-system
description: |
  An operator console rendered for the night shift, not a marketing page. The canvas is near-black
  (`#0a0c0e`), text is monospaced throughout (JetBrains Mono), and every piece of investigative data —
  evidence nodes, MITRE technique IDs, confidence scores, timeline entries — is treated as first-class
  visual information rather than decoration around it. The signature visual moment is the live Evidence
  Graph itself: a dark canvas where nodes light up in real confidence colors as the agent investigates,
  not a static mockup of one. MITRE technique IDs render as bracketed tokens (`[T1110]`) — a coincidence
  of format between the security domain's own ID convention and a terminal-bracket aesthetic that the
  system leans into deliberately. Semantic color is functional, not restrained: confidence and severity
  are load-bearing information, so the accent ramp appears everywhere the data needs it, not just in one
  showcase panel.

colors:
  canvas: "#0a0c0e"
  canvas-elevated: "#12151a"
  surface-card: "#181c22"
  surface-soft: "#20242b"
  ink: "#e8ecef"
  ink-bright: "#ffffff"
  body: "#aab2bd"
  mute: "#7c8494"
  faint: "#4c525e"
  hairline: "rgba(232,236,239,0.08)"
  hairline-strong: "rgba(232,236,239,0.16)"
  accent: "#4c9eff"
  accent-hover: "#3a86e0"
  accent-active: "#2a6bc4"
  on-accent: "#0a0c0e"
  confidence-low: "#6b7280"
  confidence-medium: "#eab308"
  confidence-high: "#22c55e"
  severity-critical: "#ef4444"
  severity-high: "#f97316"
  severity-medium: "#eab308"
  severity-low: "#3b82f6"
  danger: "#ef4444"
  danger-hover: "#dc2626"
  danger-active: "#b91c1c"
  success: "#22c55e"
  on-dark: "#e8ecef"

typography:
  display-xl:
    fontFamily: JetBrains Mono
    fontSize: 34px
    fontWeight: 700
    lineHeight: 1.4
    letterSpacing: 0
  heading-md:
    fontFamily: JetBrains Mono
    fontSize: 15px
    fontWeight: 700
    lineHeight: 1.5
    letterSpacing: 0
  body-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: 400
    lineHeight: 1.6
    letterSpacing: 0
  body-strong:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: 600
    lineHeight: 1.6
    letterSpacing: 0
  data-mono:
    fontFamily: JetBrains Mono
    fontSize: 13px
    fontWeight: 400
    lineHeight: 1.5
    letterSpacing: 0
  tag-mono:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: 600
    lineHeight: 1.4
    letterSpacing: 0.2px
  button-md:
    fontFamily: JetBrains Mono
    fontSize: 14px
    fontWeight: 600
    lineHeight: 1.6
    letterSpacing: 0
  caption-md:
    fontFamily: JetBrains Mono
    fontSize: 12px
    fontWeight: 400
    lineHeight: 1.6
    letterSpacing: 0

rounded:
  none: 0px
  sm: 3px
  full: 9999px

spacing:
  xxs: 1px
  xs: 4px
  sm: 8px
  md: 12px
  lg: 16px
  xl: 24px
  xxl: 32px
  section: 64px

components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    typography: "{typography.button-md}"
    rounded: "{rounded.sm}"
    padding: 6px 18px
    height: 34px
  button-primary-active:
    backgroundColor: "{colors.accent-active}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.sm}"
  button-secondary:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    typography: "{typography.button-md}"
    rounded: "{rounded.sm}"
    padding: 6px 18px
  button-danger:
    backgroundColor: "{colors.danger}"
    textColor: "{colors.ink-bright}"
    typography: "{typography.button-md}"
    rounded: "{rounded.sm}"
    padding: 6px 18px
  button-danger-active:
    backgroundColor: "{colors.danger-active}"
    textColor: "{colors.ink-bright}"
    rounded: "{rounded.sm}"
  confidence-bar:
    backgroundColor: "{colors.surface-soft}"
    rounded: "{rounded.full}"
    height: 6px
  severity-badge:
    typography: "{typography.tag-mono}"
    rounded: "{rounded.sm}"
    padding: 2px 8px
  mitre-tag:
    backgroundColor: "{colors.surface-card}"
    textColor: "{colors.body}"
    typography: "{typography.tag-mono}"
    rounded: "{rounded.sm}"
    padding: 2px 6px
  evidence-node:
    backgroundColor: "{colors.canvas-elevated}"
    textColor: "{colors.ink}"
    typography: "{typography.body-md}"
    rounded: "{rounded.sm}"
    padding: 12px 14px
  terminal-log-row:
    backgroundColor: "transparent"
    textColor: "{colors.body}"
    typography: "{typography.data-mono}"
    rounded: "{rounded.none}"
    padding: 4px 0px
  session-status-bar:
    backgroundColor: "{colors.canvas-elevated}"
    textColor: "{colors.body}"
    typography: "{typography.caption-md}"
    rounded: "{rounded.none}"
    height: 40px
  query-input:
    backgroundColor: "{colors.surface-card}"
    textColor: "{colors.ink}"
    typography: "{typography.body-md}"
    rounded: "{rounded.sm}"
    padding: 10px 14px
    height: 44px
  report-tab:
    backgroundColor: "transparent"
    textColor: "{colors.mute}"
    typography: "{typography.button-md}"
    rounded: "{rounded.none}"
    padding: 8px 16px
  report-tab-active:
    backgroundColor: "transparent"
    textColor: "{colors.ink}"
    rounded: "{rounded.none}"
  primary-nav:
    backgroundColor: "{colors.canvas}"
    textColor: "{colors.ink}"
    typography: "{typography.body-strong}"
    rounded: "{rounded.none}"
    height: 52px
---

## Overview

SENTINEL's interface is built for a specific reader: an analyst at 3 a.m., eyes tired, who needs to trust what's on screen without decoding it. There's no marketing page in this system — the product surface *is* the working console, and every design decision optimizes for that room, not for a landing-page pitch.

The canvas is near-black (`{colors.canvas}` — `#0a0c0e`), the way every real SOC tool the analyst already uses looks — Kibana, Splunk, a terminal multiplexer at 2 a.m. Text is monospaced throughout (JetBrains Mono), for the same reason a terminal is monospaced: when you're reading IP addresses, hashes, and log lines, character alignment is not an aesthetic choice, it's how you spot the anomaly in column four. Where OpenCode's monospace identity is an ASCII-art brand statement, SENTINEL's is a working tool's default typeface — the restraint reads as competence, not as a design flourish.

What SENTINEL does *not* borrow from a quiet documentation-site palette is color restraint. Confidence and severity are the two things an analyst is scanning for first, and both are color-coded everywhere they appear — the evidence graph, the report, the timeline, the top status bar. A gray node reads as unconfirmed, an amber node as building confidence, a green node as confirmed, at a glance, before a single word is read. This is a deliberate departure from the "monochrome chrome, color reserved for one hero moment" instinct — in a security tool, color carries meaning the analyst needs *constantly*, not once.

The system's one recurring visual signature is the **live Evidence Graph** itself — not a mockup of a terminal, but the actual dark canvas where the investigation renders in real time as nodes appear, connect, and light up with their confidence color. It plays the same role OpenCode's hero TUI mockup plays — the thing a screenshot of the product immediately identifies — except it's never staged. It's the real thing, mid-investigation, every time it's shown.

**Key Characteristics:**
- Near-black `{colors.canvas}` (`#0a0c0e`) as the default surface — this is a dark-native console, not a light site with a dark mode bolted on
- 100% monospace typography (JetBrains Mono) across every text role, chosen for data legibility, not brand novelty
- Functional semantic color — confidence and severity ramps appear wherever that data appears, not confined to a single showcase panel
- MITRE technique IDs render as bracketed tokens (`[T1110]`) — the security domain's own ID format doubles as the system's bracket-glyph motif
- 3px radius (`{rounded.sm}`) on every interactive element and data chip; structural containers stay sharp-edged (`{rounded.none}`)
- 64px `{spacing.section}` rhythm between major panels — tighter than a marketing page's breathing room, because this is a working dashboard meant to be scanned, not read top to bottom once
- No photography, no illustration, no iconography beyond bracket tokens and the confidence/severity color ramps themselves

## Colors

> **Source surfaces:** the investigation console (query bar + live Evidence Graph), the session report view (SOC + executive tabs), the red-team trigger panel. The dark canvas is identical across all three — there is no light-mode surface in this system.

### Canvas & Surface
- **Canvas** (`{colors.canvas}` — `#0a0c0e`): the only page background. Every panel sits directly on it.
- **Canvas Elevated** (`{colors.canvas-elevated}` — `#12151a`): evidence nodes, the session status bar — one step up from the base canvas, used for anything that needs to read as "sitting above" the background without a hard border.
- **Surface Card** (`{colors.surface-card}` — `#181c22`): MITRE tags, the query input field, confidence-bar track.
- **Surface Soft** (`{colors.surface-soft}` — `#20242b`): hover/alternate-row tint inside dense lists (log rows, timeline entries).
- **Hairline** (`{colors.hairline}` — `rgba(232,236,239,0.08)`): 1px dividers between panel sections.
- **Hairline Strong** (`{colors.hairline-strong}` — `rgba(232,236,239,0.16)`): active-tab underline, stronger inline dividers.

### Text
- **Ink** (`{colors.ink}` — `#e8ecef`): primary text — headings, body copy, evidence node titles.
- **Ink Bright** (`{colors.ink-bright}` — `#ffffff`): reserved for text on filled danger/accent buttons where maximum contrast matters — the red-team trigger label, primary CTA text.
- **Body** (`{colors.body}` — `#aab2bd`): secondary text — evidence descriptions, log row content, report prose.
- **Mute** (`{colors.mute}` — `#7c8494`): metadata — timestamps, tab labels at rest, session IDs.
- **Faint** (`{colors.faint}` — `#4c525e`): disabled state, placeholder text.

### Accent
- **Accent** (`{colors.accent}` — `#4c9eff`): the system's one informational color — primary button fill, active tab indicator, links, the query input's focus ring. Cool and calm, deliberately distinct from the confidence/severity ramp so it never gets misread as a threat signal.

### Confidence Ramp
This is the ramp that matters most in the entire system — it's the color the analyst reads before anything else.
- **Confidence Low** (`{colors.confidence-low}` — `#6b7280`, gray): evidence node not yet evaluated, or confidence under ~30%.
- **Confidence Medium** (`{colors.confidence-medium}` — `#eab308`, amber): building confidence, 30–70%.
- **Confidence High** (`{colors.confidence-high}` — `#22c55e`, green): confirmed, above threshold.

### Severity Ramp
Distinct from confidence deliberately — confidence is "how sure are we this happened," severity is "how bad is it if it did." Conflating the two into one color scale was an early instinct worth resisting; they need to be scannable independently.
- **Critical** (`{colors.severity-critical}` — `#ef4444`, red)
- **High** (`{colors.severity-high}` — `#f97316`, orange)
- **Medium** (`{colors.severity-medium}` — `#eab308`, amber)
- **Low** (`{colors.severity-low}` — `#3b82f6`, blue)

### Semantic
- **Danger** (`{colors.danger}` — `#ef4444`): the red-team injection trigger, destructive confirmations. Intentionally shares its hue with `severity-critical` — the red-team button *should* feel like it's arming something real.
- **Success** (`{colors.success}` — `#22c55e`): shares its hue with `confidence-high` deliberately — "confirmed" and "succeeded" are the same feeling in this system.

## Typography

### Font Family
**JetBrains Mono** carries every text role, at weights 400 (regular), 600 (semibold), and 700 (bold), falling back through `IBM Plex Mono → ui-monospace → SFMono-Regular → Menlo → Monaco → Consolas → Courier New`. It's a free, open face — a deliberate choice for a system meant to be built and deployed fast, not licensed.

Where OpenCode's single-font decision reads as a brand statement, SENTINEL's reads as a tool decision: log lines, IPs, hashes, and technique IDs all need fixed-width alignment to be scannable, so the entire interface just inherits that requirement rather than switching fonts between "data" and "chrome."

### Hierarchy

| Token | Size | Weight | Line Height | Use |
|---|---|---|---|---|
| `{typography.display-xl}` | 34px | 700 | 1.4 | Report headline ("Investigation complete — 91% confidence") |
| `{typography.heading-md}` | 15px | 700 | 1.5 | Panel labels ("Evidence Graph", "SOC Report", "Timeline") |
| `{typography.body-md}` | 14px | 400 | 1.6 | Evidence node descriptions, report prose, query input |
| `{typography.body-strong}` | 14px | 600 | 1.6 | Nav labels, evidence node titles, emphasis in report text |
| `{typography.data-mono}` | 13px | 400 | 1.5 | Raw log rows, timeline entries — one step denser than body text |
| `{typography.tag-mono}` | 12px | 600 | 1.4 | MITRE technique tags, severity badges |
| `{typography.button-md}` | 14px | 600 | 1.6 | All button and tab labels |
| `{typography.caption-md}` | 12px | 400 | 1.6 | Timestamps, session IDs, status bar text |

### Principles
Hierarchy comes from size and weight on one face, same as the reference system — but SENTINEL adds a density axis OpenCode doesn't need: `{typography.data-mono}` exists specifically because raw evidence rows need to sit *tighter* than prose without feeling like a different voice. A page of body copy and a page of log output should look like they belong to the same tool, just at different zoom levels.

## Layout

### Spacing System
- **Base unit:** 8px, with 1/4px steps for tight inline gaps (tag padding, confidence-bar internals).
- **Tokens:** `{spacing.xxs}` (1px) · `{spacing.xs}` (4px) · `{spacing.sm}` (8px) · `{spacing.md}` (12px) · `{spacing.lg}` (16px) · `{spacing.xl}` (24px) · `{spacing.xxl}` (32px) · `{spacing.section}` (64px).
- **Section rhythm:** 64px between major panels (query bar → Evidence Graph → report), tighter than a marketing page's 96px — this is a dashboard meant to be scanned in one sitting, not scrolled through once.
- **Dense-list rhythm:** log rows and timeline entries sit at `{spacing.sm}` (8px) vertical padding — the system's tightest repeated rhythm, because a long evidence trail needs to fit on screen without endless scrolling.

### Grid & Container
- **Console layout:** two-column — a ~640px Evidence Graph canvas on the left, a ~360px live detail panel (selected node's evidence, confidence delta, reasoning) on the right.
- **Report view:** single-column, ~720px max width, with a tab strip (`SOC Report` / `Executive Summary`) at the top.
- **Session status bar:** full-width, fixed at the top of the console — model in use, active session ID, tool-call budget consumed, live confidence score.

### Whitespace Philosophy
Density is intentional, not a compromise. An analyst scanning a real SOC tool expects information density — generous whitespace in the wrong place reads as "this tool doesn't have much to show me." Whitespace in SENTINEL is used to *separate categories of information* (the 64px section rhythm, the hairline rules between panels), never to pad out a single data point.

## Elevation & Depth

| Level | Treatment | Use |
|---|---|---|
| 0 — Flat | No border | Base canvas, log rows, report prose |
| 1 — Elevated fill | `{colors.canvas-elevated}` background, no border | Evidence nodes, session status bar |
| 2 — Hairline | 1px solid `{colors.hairline}` | Panel dividers |
| 3 — Hairline strong | 1px solid `{colors.hairline-strong}` | Active tab underline |
| 4 — Confidence glow | 1px solid border in the node's confidence color, at low opacity | Evidence node currently being evaluated — the only "active state" signal in the system that isn't a hover |

No drop shadows, same principle as the reference system — but SENTINEL substitutes color-coded borders for shadow-based elevation where OpenCode uses a single dark surface. The reasoning: an analyst needs to know *which* node is live right now, and a confidence-colored glow does that job a generic shadow can't.

## Shapes

### Border Radius Scale

| Token | Value | Use |
|---|---|---|
| `{rounded.none}` | 0px | Panels, session status bar, nav, log rows — every structural container |
| `{rounded.sm}` | 3px | Buttons, evidence nodes, MITRE tags, severity badges, the query input |
| `{rounded.full}` | 9999px | Confidence-bar track and fill only |

Sharper than the reference system's 4px — 3px reads slightly more like an instrument panel than a consumer product, which is the intent. The confidence bar is the one fully-rounded element, matching the reference system's avatar-circle exception: exactly one shape gets to be soft, and it's the one showing a continuous value rather than a discrete state.

### Iconography
There is no icon set. Visual signal comes entirely from:
- **Bracket tokens** — MITRE technique IDs (`[T1110]`), confidence percentages (`[91%]`), severity tags (`[CRITICAL]`) — all rendered as plain monospaced text in brackets, never as SVG chips with icon glyphs.
- **The confidence/severity color ramps** — a node's border and fill color *are* its status; there is no separate checkmark or warning-triangle icon layered on top.
- **The live Evidence Graph** — the system's only genuinely graphical element, and it's real data, not a decorative rendering of it.

## Components

> No hover states are specified beyond what's listed — build them as a slight lightening of the element's base fill, consistent with the elevation ladder above, not as a new color.

### Buttons

**`button-primary`** — the system's one high-emphasis action
- Background `{colors.accent}`, text `{colors.on-accent}`, type `{typography.button-md}`, padding `6px 18px`, height ~34px, rounded `{rounded.sm}`.
- Used for "Start investigation" and "Generate report."
- Pressed state: `button-primary-active`, background drops to `{colors.accent-active}`.

**`button-secondary`** — low-emphasis, paired action
- Transparent background, text `{colors.ink}`, same padding and type as primary, no fill.
- Used for "Export," "Copy session ID," and other non-primary actions that sit beside a primary button.

**`button-danger`** — the red-team trigger, and it alone
- Background `{colors.danger}`, text `{colors.ink-bright}`, same sizing as primary.
- This is the only button in the system that should ever feel slightly alarming to click — that's the point. Never reuse this styling for a merely "important" action; it's reserved for the live-injection trigger specifically, so its meaning stays sharp.

### Badges & Tags

**`mitre-tag`** — bracketed technique reference
- Background `{colors.surface-card}`, text `{colors.body}`, type `{typography.tag-mono}`, padding `2px 6px`, rounded `{rounded.sm}`.
- Renders literally as `[T1110]` — the bracket is typed content, matching the reference system's ASCII-bracket philosophy, except here the brackets are load-bearing (they're how MITRE IDs are conventionally written) rather than invented.

**`severity-badge`**
- Background is the relevant severity color at low opacity, text is the same color at full saturation, type `{typography.tag-mono}`, padding `2px 8px`, rounded `{rounded.sm}`.
- Renders as `[CRITICAL]`, `[HIGH]`, `[MEDIUM]`, `[LOW]` — always uppercase, always bracketed, always exactly one per finding.

### Data Display

**`confidence-bar`**
- Track `{colors.surface-card}`, fill in the current confidence-ramp color, height `6px`, rounded `{rounded.full}`.
- Appears beside every evidence node and in the session status bar as the running total. The fill color itself shifts along the confidence ramp as the score changes — gray, to amber, to green — not just the fill length.

**`evidence-node`**
- Background `{colors.canvas-elevated}`, text `{colors.ink}`, type `{typography.body-md}`, padding `12px 14px`, rounded `{rounded.sm}`.
- Contains: node title (`{typography.body-strong}`), the `mitre-tag` for that step, a one-line evidence description (`{typography.body-md}`, `{colors.body}`), and a `confidence-bar` with its numeric delta. The active node (currently being evaluated) gets the confidence-glow border from the elevation table.

**`terminal-log-row`**
- Transparent background, text `{colors.body}`, type `{typography.data-mono}`, padding `4px 0px`.
- Raw evidence lines pulled from Elasticsearch — timestamp, source, event description — rendered exactly as retrieved, no reformatting. This is the one place in the UI that should look unmistakably like real log output, not a designed summary of it.

**`timeline-entry`**
- Same visual treatment as `terminal-log-row` but grouped under a time-bucket header (`{typography.heading-md}`), building the Threat Story view.

### Inputs

**`query-input`**
- Background `{colors.surface-card}`, text `{colors.ink}`, type `{typography.body-md}`, padding `10px 14px`, height ~44px, rounded `{rounded.sm}`.
- Focus state: 1px border in `{colors.accent}`, no glow — flat focus signal, consistent with the reference system's philosophy of "no halo, no blur" even though the palette itself differs.
- Placeholder text in `{colors.faint}`: `Ask SENTINEL what happened...`

### Navigation & Status

**`primary-nav`**
- Background `{colors.canvas}`, text `{colors.ink}` in `{typography.body-strong}`, height ~52px, rounded `{rounded.none}`, 1px `{colors.hairline}` bottom rule.
- Layout: SENTINEL wordmark (plain monospaced text, no logotype) at left, session/report navigation center, `button-danger` red-team trigger at the far right — deliberately placed where a "Download" CTA would sit on a marketing nav, because triggering a live scenario is this product's equivalent primary action.

**`session-status-bar`**
- Background `{colors.canvas-elevated}`, text `{colors.mute}` in `{typography.caption-md}`, height 40px, fixed below the nav.
- Contents, left to right: session ID, active model (`gemma3:4b`), tool-calls used (`4 / 12`), live confidence score with its `confidence-bar`.

### Report View

**`report-tab`** + **`report-tab-active`**
- Default: transparent, text `{colors.mute}`, type `{typography.button-md}`, padding `8px 16px`.
- Active: text `{colors.ink}`, 2px `{colors.hairline-strong}` bottom underline.
- Switches between `SOC Report` and `Executive Summary` — same evidence, two audiences, one toggle.

## Do's and Don'ts

### Do
- Keep `{colors.canvas}` (`#0a0c0e`) as the only background across every surface — there is no light mode in this system.
- Let the confidence and severity ramps do the talking. An analyst should be able to gauge a finding's status from color alone, before reading a word.
- Render MITRE technique IDs as bracketed tokens (`[T1110]`) everywhere they appear — it's both accurate to the domain's own convention and the system's visual signature.
- Show the real, live Evidence Graph as the product's hero surface. Never substitute a static mockup of it.
- Use `{typography.data-mono}` for anything pulled directly from Elasticsearch — raw evidence should look raw.
- Reserve `button-danger` exclusively for the red-team trigger so its meaning never dilutes.

### Don't
- Don't introduce a second typeface for "chrome" versus "data" — the whole point is that both read as one continuous, trustworthy surface.
- Don't add drop shadows or glows anywhere except the confidence-border glow on an actively-evaluating node — that one exception exists to answer a real question ("what's happening right now"), not to decorate.
- Don't merge the confidence ramp and severity ramp into one scale. "How sure are we" and "how bad is it" are different questions and need to stay independently scannable.
- Don't use `{colors.accent}` (informational blue) for anything confidence- or severity-related — it would blur the one ramp that matters most.
- Don't pad evidence nodes past `12px 14px`. Density is a feature here, not a limitation to design around.
- Don't invent icons for status. If it needs an icon, it probably needs a bracketed tag instead.

## Responsive Behavior

### Breakpoints

| Name | Width | Key Changes |
|---|---|---|
| desktop-large | 1440px+ | Default — two-column console (Evidence Graph + detail panel) |
| desktop | 1024px | Detail panel narrows; Evidence Graph retains full interactivity |
| tablet | 850px | Two-column console stacks — detail panel moves below the graph |
| mobile | 640px | Log-first view: the console defaults to the report/timeline view rather than the graph canvas, since a live node-graph doesn't compress usefully below this width |

### Collapsing Strategy
- **Console layout:** desktop two-column → tablet stacked → mobile defaults to report view with the graph available as a secondary tab, not force-fit into a small canvas.
- **Session status bar:** stays fixed and full-width at every breakpoint — it's the analyst's constant reference point and shouldn't disappear or collapse.
- **Report tabs:** remain a simple two-item toggle at every width; never collapses into a dropdown.

### Realistic Scope Note
This is a hackathon-built operator console, not a public product — treat desktop-large as the primary target (that's what's on the projector during the demo) and mobile as a "doesn't break" floor, not a fully designed second experience.

## Iteration Guide

1. Build the `evidence-node` and `confidence-bar` components first — they're referenced by almost everything else (the graph, the status bar, the report) and getting the confidence-color mapping right early avoids rework everywhere downstream.
2. Reference tokens directly (`{colors.confidence-high}`, `{component.mitre-tag}`) in code and copy — don't paraphrase them into ad hoc hex values, or the confidence ramp will drift inconsistent across screens.
3. Keep the confidence ramp and severity ramp visually distinct at a glance even for a colorblind viewer — pair color with the bracketed text label (`[CRITICAL]`, not just a red dot) everywhere severity appears, never color alone.
4. When adding a new component, check whether it can be expressed with an existing bracketed-tag + `{rounded.sm}` + JetBrains Mono vocabulary before introducing a new token — the system is designed to need very few.
5. The live Evidence Graph is the one surface worth extra polish time relative to everything else — it's what's on screen during the judge-triggered red-team demo, and it's the single component doing the most work to prove the system isn't scripted.

## Known Gaps

- **Loading/empty states not specified** — what the console looks like before an investigation starts, or mid-tool-call while waiting on Elasticsearch, needs its own pass.
- **Graph layout algorithm not specified** — this document covers node and edge *styling*, not how nodes are physically arranged on the canvas as the graph grows (tree layout vs. force-directed vs. fixed per-attack-graph positions).
- **Error/failure state styling not present** — how a "tool call failed" or "unclear" evidence node should render distinctly from a normal pending node isn't yet defined.
- **Multi-session view not covered** — this system assumes one active investigation on screen; a queue or history view of past sessions is out of scope for this pass.
