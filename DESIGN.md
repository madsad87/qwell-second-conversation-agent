# Design guidelines — QWELL parity

Source: `brand/BRAND.md` in the starter pack (QWELL's working brand notes, built from the GREATER app design system). Guardrail: we do not connect to QWELL's live site or systems during the build — this guide is how we match their look without touching production.

**Which palette?** The public GREATER website logo uses blue/red/yellow (media kit). The **app** design system below is what our dashboard should match — it's the product surface QWELL staff and members actually use, and the pack says so explicitly.

## Tokens (copy into CSS)
```css
:root{
  --ink:#24212B;            /* text, headings, dark buttons/badges */
  --ink-muted:rgba(36,33,43,.72); /* secondary text */
  --pink:#E44B7E;           /* primary buttons, selected chips, progress */
  --white:#FFFFFF;          /* cards and sheets */
  --quiet:#F5F1EC;          /* inputs, chips, soft panels, quote blocks */
  --track:#E6E0D9;          /* hairline borders, empty progress/slider */
  --lavender:#D1C4EB; --rose:#E7C2D8; --blush:#FABFC5; --peach:#FFD6B6; /* tile tints */
  --glow:linear-gradient(180deg,#FAC1AC,#FFDC94 30%,#FAC1AC 62%,#D5AFE2);
}
```
Status colors are ours, not QWELL's — keep them quiet and always paired with a label: ready green `#1E7A4F`, judgment amber `#9A6200`, suppressed red `#A61C3C`. Never color alone (brand rule for charts; applies to our piles too).

## Type — Plus Jakarta Sans (Google Fonts, weights 400–800)
| Role | Size/line | Weight | Use |
|---|---|---|---|
| Display | 32/40 | 800 | Page title ("Who needs you today?") |
| Title | 20/28 | 800 | Card names, section heads |
| Label | 16/20 | 700 | Buttons, names, points/amounts |
| Body | 16/24 | 500 | Drafts, evidence, digest |
| Small | 14/20 | 600 | Tags, categories, meta |

## Shape & spacing
- Radii: 8 / 12 / 16 / 24 px; **pills** for buttons and chips.
- Spacing steps only: 4, 8, 12, 16, 20, 24, 32 px.
- Cards: white on the glow or quiet surface, 1px `--track` border, 16px radius, soft shadow. No hard black borders, no sharp corners — QWELL is warm, not corporate.

## Components
- **Primary button:** pink pill, white **large bold** text only (see accessibility). One per card.
- **Dark button:** ink pill, white text — for judgment actions ("Decide").
- **Ghost button:** white pill, track border, ink text — Snooze / Edit / Hold.
- **Chips:** pill, small semibold. Selected = pink. Evidence/status chips use quiet surface or tile tints with ink text.
- **Evidence quote:** quiet surface, 4px pink left bar, italic body. Exact words, always with source + date.
- **Queue columns:** Ready / Needs judgment / Suppressed, each with icon + words + count — never a bare traffic light.
- **Scorecard:** avatar circle in a tile tint, key/value rows on hairlines, permission toggles with words ("Paused Dec 8", "No record — ask first") next to the switch. A toggle without a label is a bug.
- **Timeline:** track-colored rail, pink dots, date bold + one plain sentence.
- **Voice panel:** blush→pink radial orb, transcript bubbles (quiet for agent, ink for director), push-to-talk + typed fallback always visible.

## Accessibility (brand rules, non-negotiable)
- White on pink ≈ 3.7:1 — large bold text only. Small text = ink on light.
- Never rely on color alone: every status gets an icon and words.
- Body text 16px minimum for anything the director must read; meta can be 14px.
- Touch targets ≥ 44px; approve is the biggest thing on the card.

## Voice — how QWELL sounds
Warm, plain, direct. A friend who knows the city. ("Where you're welcome." "Thanks for vouching!")
- Talk to one person; use "you". Short sentences, everyday words. Say what happens next.
- Be specific: "Your sponsorship put 1,200 newsletters in front of members in June" — never "drove engagement".
- Thank plainly; never guilt anyone into giving. No urgency tricks, no "we'll be sad if you leave".
- Privacy in the words too: never hint we know who someone is or where they've been. Partners get totals, never names.
- Names: **QWELL** all caps; **GREATER** the app ("Greater" on app screens); **LGBTQIA+** for the community. Tagline if needed: "LGBTQIA+ solutions at the scale of our problems."
- Every outgoing draft: says it comes from QWELL, says how to opt out, contains no invented numbers, names, or tax ID.

## Do / Don't
- ✅ Glow background, white rounded cards, pink for the one action that matters
- ✅ Quoted evidence on every recommendation; "no draft generated" stated proudly
- ✅ Plain labels a new volunteer understands: "Needs your judgment", not "Tier-2 escalation"
- ❌ Website media-kit blue/red/yellow in the dashboard (logo context only)
- ❌ Scores, grades, or red/amber/green people-ratings — evidence kinds instead
- ❌ Dark-mode-first, dense tables, jargon, tiny gray text
- ❌ Copying logos/assets from the live site — use `brand/qwell-logo.png` from the starter pack

## Mockup reference
`mockups/index.html` follows this guide: queue, scorecard, draft + voice, pipeline and build-lane diagrams. If the build and the mockup disagree, this file wins.
