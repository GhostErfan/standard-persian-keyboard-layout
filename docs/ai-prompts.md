# Art prompts

Qalam's marketplace listing uses real screenshots (`preview.png`, `docs/card.png`).
Everything below is for extra art — a logo, a banner, a social card — if you
want to make it somewhere else (Ideogram, Midjourney, DALL·E, Firefly, Nano
Banana, whatever you have).

Palette used by the real screenshots (keep to it so the art matches the app):

| Role | Hex |
| --- | --- |
| Background | `#1b1c1e` |
| Surface | `#232427` |
| Text | `#e6e3df` |
| Accent | `#5fd7d7` |
| Warm accent | `#e0a06a` |

## 1. App icon (square, 1024×1024)

> Minimal flat app icon for a Linux desktop plugin. Deep charcoal (#1b1c1e)
> rounded-square background, thin darker inner border. One centered geometric
> Persian letter pe (پ) drawn like a clean calligraphic pen nib, with three
> dots above it. Teal-cyan accent (#5fd7d7) with a soft inner glow. Flat vector
> style, crisp edges, symmetrical, generous padding, no text, no Latin letters,
> high contrast, professional app icon.

Negative prompt: `photo, 3d render, glossy, gradient mesh, drop shadow, text,
watermark, multiple letters, arabic calligraphy with flourishes, busy
background, low contrast, tiny glyph`.

## 2. Banner / social card (1600×900, 16:9)

> Wide banner illustration for a keyboard layout plugin. Dark charcoal
> gradient background with a faint 24px grid. A sleek floating low-profile
> keyboard at a slight three-quarter angle, glowing teal keys. Two keys stand
> out: a Latin "M" keycap and a Persian "پ" keycap, linked by a thin teal light
> trail. Soft bloom, minimal geometric product-shot style, cinematic lighting,
> lots of negative space on the left for a title, no text, no logos.

Negative prompt: `cluttered desk, hands, cables, RGB rainbow, text, watermark,
brand logos, tilted horizon, cartoon`.

## 3. Marketplace hero with title space (1920×1080)

> Clean dark desktop-scene render: the Omarchy-style top bar as a thin strip of
> simple glyphs, one keyboard glyph highlighted in teal, and a small floating
> rounded card below it holding a single toggle switch. Soft charcoal
> background, subtle noise, teal accent, flat UI illustration, generous empty
> space on the right, no readable text, no logos.

## 4. Tiny 512×512 badge (for a README or the marketplace card)

> Square flat badge: charcoal rounded square, centered teal keyboard glyph
> reduced to a simple rounded rectangle with six key dots, one key dot larger
> and Persian-styled. Two colors only, no text, 4px padding, crisp.

## What NOT to generate

- Do not fake a screenshot. The real ones are already in this repo; a generated
  "screenshot" with invented UI would misrepresent the plugin.
- Do not put the words "Qalam" or "قلم" inside a generated image. Image models
  mangle Persian letterforms. Add the wordmark afterwards in a vector editor
  with a real font (e.g. Vazirmatn, Estedad) if you need it.
