# FinePrint design system

A calm fintech look: light surfaces, one indigo brand colour and soft pastel colours for clause types. All tokens live in `web/src/styles.css`.

## Colour

| Token | Hex | Used for |
|---|---|---|
| `--ink` | `#12172B` | Main text |
| `--muted` | `#5C6485` | Secondary text |
| `--bg` | `#F6F7FC` | Page background |
| `--surface` | `#FFFFFF` | Cards |
| `--border` | `#E4E7F2` | Card and table borders |
| `--primary` | `#4353EA` | Buttons, links, active navigation |
| `--violet` | `#8B7CFF` | Brand gradient, focus |
| `--ok` | `#1FA58A` | Found, net received |
| `--warn` | `#9B6E21` | Low confidence, not stated |
| `--risk` | `#E5586B` | High-impact findings, borrowing cost |

**Clause pastels** (fill / stroke / text) give each clause type its own colour in the graph, the simulator and the Terms page:

| Name | Fill | Stroke | Text | Used for |
|---|---|---|---|---|
| Lavender | `#ECE9FF` | `#8B7CFF` | `#3B2FA0` | Default, APR |
| Peach | `#FFE9DC` | `#FF9F6B` | `#8A3C10` | Late fee, bounce, foreclosure |
| Mint | `#DFF6EC` | `#4CC9A0` | `#0F6B4F` | Rate reset, money |
| Sky | `#E0F0FF` | `#5AAEF5` | `#12507F` | Auto-debit, fee schedule |
| Rose | `#FFE3EA` | `#F27A96` | `#8C2340` | Penal interest, recovery |
| Butter | `#FFF4CF` | `#E8C14A` | `#7A5A00` | Permissions, other charges |

## Type
- **Headings:** Plus Jakarta Sans 600/700
- **Body:** Inter 400/500/600
- **Hindi:** Noto Sans Devanagari, with a taller line height (1.6)
- **Agreement quotes:** Source Serif 4

## Layout
- 72 px icon sidebar on desktop; it becomes a bottom bar on phones (under 720 px).
- Sticky top bar with the document name, the language switch and a "Not legal advice" note.
- Cards: 20 px radius, soft shadow, 24 px padding.
- The evidence panel slides in from the right on desktop and opens as a sheet on phones.

## Principles
- **Proof everywhere:** every number has a "p. 2 · C04" pill that opens the exact sentence.
- **Status, not alarm:** found / low confidence / not found, and "worth checking" rather than "illegal".
- **One idea per screen:** Overview, Terms, Clause graph, Simulator, Ask.
- **Motion with care:** figures count up once, and graph lines draw in; all motion stops when the system asks for reduced motion.
