# GigGuard Design System

Dark, cinematic, trustworthy. One light source, deep neutral surfaces, one cool primary color. Color is reserved for meaning: blue means action, green/amber/red mean risk level.

## Principles
1. Risk colors are only for risk. Never use green, amber or red as decoration.
2. One primary color (sky blue). No purple-to-blue gradients, no gradient headings.
3. Depth comes from light (a soft glow behind the hero, subtle borders), not heavy shadows or glass blur everywhere.
4. Show the real product: analyzer results, risk scores, evidence vault. No stock photos, no emoji icons.
5. Vary layout. Not every section centered, not three identical cards in a row.

## Color
| Token | Value | Role |
|---|---|---|
| --bg | #0A0D12 | Page background |
| --surface | #11161D | Cards, panels, navbar |
| --surface-2 | #171E27 | Raised elements, inputs, table headers |
| --border | #232C38 | Dividers, card outlines |
| --text | #E8EDF3 | Headings and body |
| --text-muted | #9AA6B5 | Secondary text, labels |
| --text-faint | #7D8999 | Placeholders, captions (large or non-essential only) |
| --primary | #38BDF8 | Buttons, links, focus rings, active tabs |
| --primary-hover | #7DD3FC | Hover state of primary |
| --on-primary | #04141F | Text on primary buttons |
| --risk-low | #34D399 | Low risk / safe / verified |
| --risk-medium | #FBBF24 | Medium risk / caution |
| --risk-high | #F87171 | High risk / scam warning / error |

Contrast: --text and --text-muted pass 4.5:1 on --bg and --surface. Risk colors pass 3:1 and always come with a label or icon, never color alone.

## Typography
- **Display:** Instrument Serif, hero and section headlines only (gives the cinematic feel)
- **UI/body:** Inter, 400/500/600
- **Mono:** JetBrains Mono, risk scores, hashes, evidence IDs, rule codes
- Fallbacks: serif / system-ui / ui-monospace

| Token | Size / line height | Use |
|---|---|---|
| --text-xs | 13 / 20 | Captions, badges |
| --text-sm | 14 / 22 | Table text, helper text |
| --text-base | 16 / 26 | Body |
| --text-lg | 18 / 28 | Lead paragraphs |
| --text-xl | 24 / 32 | Card titles |
| --text-2xl | 36 / 42 | Section headings |
| --text-3xl | 56 / 60 | Page titles |
| --text-hero | 72 / 72 | Home hero (48 on mobile) |

Body lines max 70 characters.

## Spacing and layout
- Scale (8-based): 4, 8, 12, 16, 24, 32, 48, 64, 96
- Content width: 1200px, text blocks 680px
- Section padding: 96px desktop, 64px mobile
- Grid: 12 columns, 24px gap

## Shape and depth
- Radius: --r-sm 6px (inputs, badges), --r-md 10px (buttons, cards), --r-lg 16px (panels, modals), --r-pill 999px (tags)
- Border: 1px solid --border on all cards
- Elevation (only one): `0 12px 32px rgba(0,0,0,.45)` for modals and dropdowns
- Glow (hero and primary CTA only): `0 0 40px rgba(56,189,248,.25)`
- Cinematic layer: a radial light behind the hero (`radial-gradient(ellipse at 50% 0%, rgba(56,189,248,.14), transparent 60%)`), faint film grain at 3% opacity, soft vignette at page edges

## Components
- **Primary button:** --primary fill, --on-primary text, 10px radius, 44px tall. Hover: --primary-hover. Focus: 2px --primary ring with 2px offset. Disabled: 40% opacity, no glow.
- **Secondary button:** transparent, 1px --border, --text. Hover: --surface-2.
- **Quiet button/link:** --primary text, underline on hover.
- **Inputs:** --surface-2 fill, 1px --border, 44px tall. Focus: --primary border and ring. Error: --risk-high border plus message text.
- **Cards:** --surface, 1px --border, 16px radius, 24px padding. Hover (if clickable): border lightens, no lift.
- **Risk badge:** pill, 12% tint of the risk color as background, full risk color text, icon plus label ("Low", "Medium", "High").
- **Risk score:** large mono number with a thin ring or bar in the risk color.
- **Navbar:** sticky, --surface at 80% with blur, 1px bottom border, logo left, links center, login/register right.
- **Tabs (analyzer):** underline style, active tab in --primary.
- **Tables (rules, evidence):** --surface-2 header, 1px row dividers, mono for IDs.
- **Footer:** --surface, 4 columns, muted links.

## Imagery and icons
- Icons: Lucide, 1.5px stroke, 20px default, --text-muted unless active
- Hero visual: a real screenshot or coded mockup of the analyzer result, lit by the hero glow
- Illustrations: none needed; use product UI and data visuals
- Motion: 200ms ease-out for hover and focus, one fade-up on section reveal, respect `prefers-reduced-motion`

## Pages covered
Home, Register/Login, Offer Analyzer (5 tabs), Evidence Vault, Admin Rules Dashboard. The four excluded features (AI negotiation/reply generation, cross-platform offer comparison, personalized risk profiles, scam pattern analytics) get no UI anywhere.

## CSS variables
```css
:root {
  --bg:#0A0D12; --surface:#11161D; --surface-2:#171E27; --border:#232C38;
  --text:#E8EDF3; --text-muted:#9AA6B5; --text-faint:#7D8999;
  --primary:#38BDF8; --primary-hover:#7DD3FC; --on-primary:#04141F;
  --risk-low:#34D399; --risk-medium:#FBBF24; --risk-high:#F87171;
  --r-sm:6px; --r-md:10px; --r-lg:16px; --r-pill:999px;
  --font-display:"Instrument Serif",Georgia,serif;
  --font-ui:"Inter",system-ui,sans-serif;
  --font-mono:"JetBrains Mono",ui-monospace,monospace;
}
body { background:var(--bg); color:var(--text); font:400 16px/26px var(--font-ui); }
```
