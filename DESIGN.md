---
version: "1"
name: Paper Desk
description: A local, bilingual paper-trading terminal centred on the live chart and trading controls.
colors:
  background: "#0d1316"
  surface: "#111a1e"
  text: "#edf5f2"
  muted: "#a2b3b7"
  accent: "#75ebc0"
  negative: "#f19aa0"
  scrollbar: "#537075"
typography:
  body:
    fontFamily: "Inter, Segoe UI, system-ui, sans-serif"
  thai:
    fontFamily: "Leelawadee UI, Noto Sans Thai, Tahoma, system-ui, sans-serif"
omitted:
  - section: spacing
    reason: Layout follows the existing workspace, panel and table rules in the stylesheet.
  - section: rounded
    reason: Existing panel, control and badge radii remain component-level CSS.
  - section: components
    reason: React components and shared CSS are the runtime references.
---

## Visual direction

Paper Desk takes its rhythm from a market workstation. The chart is the centre of Markets, with a compact watchlist and the active order controls beside it. Portfolio, Research and Settings reuse the same panel and heading conventions. Mint marks positive or live values and rose marks negative or stopped states. Labels carry the same meaning in text.

## Runtime mapping

The runtime owner is `web/src/style.css`. The document roles map to `--bg`, `--surface`, `--text`, `--muted`, `--mint`, `--red` and `--scrollbar-thumb`. The primary font lives in the Tailwind `--font-sans` theme token and the Thai typography lives in the document's Thai language rule. Local font fallbacks support Thai vowels and tone marks without a network font download. Numbers use tabular figures where supported.

Use the existing panel, tagged status and segmented controls. Let Thai labels wrap, keep the emergency action legible and preserve horizontal scrolling inside data tables. The document-wide scrollbars use the surface and scrollbar tokens and defer to system colors in forced-colors mode.

Markets places the current paper trade plan above the selected asset's chart. The plan uses the shared panel and status tag. Price and quantity pairs use tabular figures. During quote expiry or disconnection the panel shows a wait reason and removes the estimates.

## Locale

The header switches between ไทย and English on every screen. The language selector names each language in its own script. Translate user-facing actions, feed states, feedback and risk labels. Preserve provider names, symbols, indicator abbreviations, currency codes and CSV field names. Use the browser's timezone for portfolio and research timestamps. The market chart uses UTC.

Research and Settings use native selects for keyboard and system popup behavior. The application owns their option labels in both languages and presents field validation in the selected language.
Research uses native date inputs whose picker follows the operating system. Dates define UTC boundaries, and the product supplies translated labels and errors.
