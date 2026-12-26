---
name: Taqi Al-Din Al-Bukari — Personal Portfolio
design_system: Apple HIG
colors:
  primary: "#F2B705"
  background: "#F6F3EC"
  surface: "#FFFDF7"
  text: "#101216"
  muted: "#5B5F68"
  accent: "#7A5200"
  dark: "#0B0D10"
  dark_surface: "#14171D"
  cream: "#F6F3EC"
  cream_muted: "#B9BDC6"
typography:
  families: ["Cairo", "IBM Plex Sans Arabic"]
  body_sizes_px: [16, 15, 13]
spacing:
  base_px: 8
  container_px: 1120
rounded:
  small_px: 12
  medium_px: 24
  large_px: 32
  pill_px: 999
---

# Design System: Taqi Al-Din Al-Bukari — Personal Portfolio

Extracted 2026-12-26 from the site's actual CSS values (`css/style.css`),
after the Apple HIG refinement layer the owner approved on 2026-12-24.
Read this file before any later interface change. Content, project order
and wording are not design decisions and must not change with a redesign.

## Brand and style

Calm cream ground, near-black ink, one gold accent, dark panels for
Projects and Contact. Apple HIG principles only — Clarity, Deference,
Depth — not iOS imitation. The gold is the single accent; do not add a
second accent colour per card or section. (Inferred: the mood is
"quiet professional with one warm accent", from the approved HIG layer.)

## Colors

- Background `#F6F3EC` (cream), surface `#FFFDF7`, card `#FFFFFF`.
- Text `#101216`; soft text `#2A2D33`; muted `#5B5F68`
  (5.77:1 on cream — passes WCAG AA for body text).
- Gold `#F2B705` / `#E9A90B`: accent fills, highlights, active states.
  Never gold body text on cream; gold text on cream is `#7A5200`
  (6.24:1). Gold soft wash: `rgba(242, 183, 5, 0.16)`.
- Dark panels `#0B0D10`, dark cards `#14171D`, cream text `#F6F3EC`,
  cream muted `#B9BDC6` (10.34:1 on dark).
- Dark theme: background `#0B0D10`, surface `#14171D`, card `#15181F`,
  text cream, muted `#B9BDC6`, primary button gold with ink text.
- High-contrast mode (`.hc`) overrides to black/white surfaces and
  stronger lines; it must keep working in both themes.
- Focus indicator: `#7A5200` on light ground, `#F2B705` on dark ground
  (plain gold on cream is only 1.64:1 — not visible enough).

## Typography

- Two loaded families only: **Cairo** (headings, buttons, brand) and
  **IBM Plex Sans Arabic** (body). Both cover Arabic and Latin, so the
  English version uses the same pair. Numbers, section numerals and
  code-like labels use the system monospace stack
  (`ui-monospace, SFMono-Regular, Menlo, Consolas, monospace`) — no
  third webfont.
- Body 16px, line-height 1.75 (Arabic needs the extra leading);
  secondary text 15px; smallest text 13px, including above the fold.
- Headings weight 800; hero `clamp(3rem, 8.4vw, 96px)`, section titles
  `clamp(2.2rem, 5.2vw, 60px)`.
- Never letter-space Arabic text. Latin display headings may use
  slight negative tracking (`-0.015em` to `-0.02em`).
- User font scaling (87.5%–150%) and the accessibility panel are
  features, not decoration; keep them working.

## Layout

- Container `min(1120px, 100% - 40px)`; phone `100% - 28px`.
- Section rhythm `clamp(88px, 11vw, 136px)` block padding; 72px on phone.
- Radius: cards 24px, dark panels 32px, small elements 12px, pills 999px.
- RTL first (`lang="ar" dir="rtl"`), English switches to LTR. Use CSS
  logical properties (`margin-inline`, `padding-inline`,
  `inset-inline-start`) — no physical left/right for layout.
- Directional arrows mirror in RTL; media controls and logos do not.
- Breakpoints: 900px (projects stack, accordion heads hidden),
  640px (phone layout), 380px (tight topbar). No horizontal scrolling
  at 390px in either language.

## Components

- Topbar: floating glass pill (`backdrop-filter: blur(16px)`), brand
  mark `tq.`, scrollable nav, 44px pill buttons (accessibility,
  motion, theme, language). Touch targets are at least 44px everywhere,
  including on phone.
- Buttons: pill, min-height 54px, weight 700. Primary ink on cream
  (gold in dark theme); ghost on surface with a hairline border.
- Cards: surface/card ground, hairline border
  `rgba(16, 18, 22, 0.09)`, soft shadow `0 6px 20px rgba(16,18,22,.05)`,
  hover lift 3px. Skills cards share one surface and the gold accent.
- Projects: dark panel, accordion cards on desktop (first two shown,
  expand for the rest), stacked cards on phone. Project links are
  pills with min-height 46px; the corner arrow is 46px.
- Chips: quiet wash ground, hairline border, 15px text.
- Skip link appears on keyboard focus and moves focus to `<main>`.
  `:focus-visible` outline is 3px with 3px offset, colour per ground.

## Motion

- Named properties only — never `transition: all`. Hover lifts 2–3px,
  reveal fade/rise 0.65s, marquee 48s linear.
- `prefers-reduced-motion` and the on-page motion toggle both stop
  animation and transitions and show revealed content immediately.
- No shimmer, tilt or pulsing decoration beyond the availability dot.

## Do and do not

- Do: keep one accent (gold), two font families, 44px targets,
  AA contrast, logical properties, and verify phone 390×844 plus
  desktop in Arabic and English, light and dark, before delivery.
- Do: preserve a restore point (commit) before any redesign the
  owner may reject; the owner's phone view is the final judge.
- Do not: change content, project order or links during design work.
- Do not: add a third webfont, a second accent, gold body text on
  cream, text below 13px, or physical left/right layout properties.
- Do not: break high-contrast mode, font scaling, the motion toggle,
  or the private Vercel visitor analytics with self-visit exclusion.
