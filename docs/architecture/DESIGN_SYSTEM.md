# Design system

One visual language for every module. Tokens live in
`frontend/src/shared/styles/tokens.css`; component styles in `components.css`; React
components in `frontend/src/shared/components` (import from the folder's `index.ts`).

## Direction

A calm, professional motion-analysis product: teal primary, sage companion, slightly
green-tinted neutrals, restrained elevation, rounded-but-not-bubbly corners, no
decorative motion. Not a developer console, not clinical imagery.

| Token group | Highlights |
|---|---|
| Colour | `--color-primary` teal 600 `#0e7869`; neutrals `--rv-gray-*`; semantic info / success / warning / danger with soft backgrounds |
| Motion series | `--color-series-reference` (teal, **solid line**) and `--color-series-attempt` (clay `#c0663a`, **dashed line**) — distinguishable without colour |
| Type | Inter Variable (body), Manrope Variable (headings), bundled locally — no external font CDN |
| Spacing | 4 px grid `--space-1` … `--space-16` |
| Radius | 6 / 10 / 14 / 20 px |
| Layout | Sidebar 280 px ≥ 1024 px; top bar + drawer below; content max 1180 px |

## Components

| Component | Use |
|---|---|
| `Button`, `ButtonLink` | `primary` (one per view), `secondary`, `subtle`, `ghost`; sizes `sm/md/lg`; `iconOnly` needs `aria-label` |
| `Card`, `CardHeader` | Section containers; `tone="muted"` for secondary information |
| `PageHeader` | Every page: eyebrow, H1, description, optional actions |
| `Field`, `Input`, `Select` | Labelled controls with hint/error wiring |
| `Tabs` | WAI-ARIA tabs with arrow-key navigation |
| `StatusLabel` | Text + optional icon pill; never colour-only |
| `Dialog` | Native `<dialog>` modal or `drawer` variant |
| `EmptyState` | Honest "nothing here yet / not available" states |
| `LoadingState`, `Skeleton` | Loading feedback (respects reduced motion) |
| `ErrorMessage`, `Notice` | User-facing errors (only in response to user actions) and information |
| `ExerciseCatalog`, `ExercisePictogram`, `MirrorIllustration`, `BrandMark` | Product-specific visuals |

## Content rules

- Use the contract's UI vocabulary: *Estimated movement difference*, *Review priority*,
  *Unable to assess*, *Original timing*, *DTW-aligned phase*, *Human note*.
- LOW priority is never "safe"; HIGH is never "injury" or "incorrect".
- No numeric recovery or quality scores; no invented counts — use `EmptyState`.
- Never show infrastructure (health, database, CI, module owners) to users.
- Accessibility: visible focus rings, skip link, keyboard-operable controls,
  `aria-current` navigation, reduced-motion support, AA contrast.
