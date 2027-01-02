# Frost design language

> Clean. Minimal. Glass. Every icon is **two shapes and a glyph** — nothing more.

Reference mood: *Glassmorphism – Glass Icon set (Free)* by Kristaps Elsiņš / uibits
(Figma Community, CC BY 4.0). Inspiration only — Frost geometry is original.

## 1. Anatomy (the only allowed structure)

Every full-colour icon is built from these layers, bottom to top. Layer `id`s are **mandatory** —
the build derives small-size variants by dropping layers by id.

| # | `id`      | What it is | Recipe |
|---|-----------|------------|--------|
| 1 | `shadow`  | Soft contact shadow | Ellipse under the icon, `#000` 10–14 %, blur σ 5, ry 4, centre ≤ y 117 so the blur never hits the canvas edge |
| 2 | `glow`    | Coloured bloom of the back shape | Copy of `back`, blur σ 6, 23 % opacity, offset y +4 |
| 3 | `back`    | The vivid shape — identity & colour | Linear gradient 135°, palette `light → deep` |
| 4 | `frost`   | Fake backdrop blur | Copy of `back` blurred σ 8, **clipped to `plate`** |
| 4b | `lift`   | Plate contact shadow (only when the plate leaves the back shape) | Copy of `plate`, `#000` 14 %, blur σ 3, offset y +2, **masked to outside the plate** |
| 5 | `plate`   | The frosted glass pane | Fill `#FFF`, vertical gradient 43 % → 13 % opacity |
| 6 | `rim`     | Light catching the glass edge | 1.5 px inner stroke, `#FFF` 83 % top → 22 % bottom |
| 7 | `glyph`   | The meaning | Solid `#FFF`, geometric, no outlines of outlines |

Why `lift` exists: on a light background the part of a white plate that hangs outside the back shape
is white-on-white and vanishes. A faint contact shadow outside the plate's edge gives it a body without
an outline and without greying the glass itself (the mask keeps it off the plate). Folder and page
families don't need it — their plate sits entirely inside the back shape. Chosen over a cooler plate
tint because the tint muddied the plate on dark backgrounds.

Use the white plate silhouette as an SVG mask for the frost and inner rim. Qt SVG ignores
clip paths here, which leaves the outer half of the rim visible. Keep the unpainted 128 × 128
rectangle inside the frost group so Qt gives the blur room to spread to the edge of the plate.

Why `frost` exists: real backdrop blur is impossible in an icon file, but in this style the only
thing behind the plate is the icon's own back shape. Blurring a clipped copy of `back` inside the
plate reproduces the effect exactly and statically.

**Not allowed:** text (except the calendar date), more than one back shape, outlines around the
whole icon, drop shadows on the glyph larger than σ 1, noise/grain, 3D perspective, skeuomorphic detail.

## 2. Grid (128 × 128 canvas, `viewBox="0 0 128 128"`)

- Live area: 8 px padding → 112 × 112. Nothing but `shadow`/`glow` bleeds outside it.
- Generic places use two 92 × 92 rounded squares with radius 22. The back starts at (24, 12)
  and the plate at (12, 24). Centre the glyph on the plate at (58, 70) in a 48 × 48 box.
  The 12-unit offset leaves an even band of colour along the top and right.
- Closed folders span x = 12–116 and y = 16–112. The tab flows down to y = 28.
  The flap starts at y = 44 and shares the bottom corners of the back (radius 12).
  Centre the symbol at (64, 78) in a 46 × 46 box. The open folder has a narrower back and
  a tinted flap that leans out to the right. Keep the tab and baseline aligned.
- App tiles use a 104 × 104 back with radius 28, centred at (64, 64). The template has
  a centred 78 × 80 plate. Adapt its silhouette to the object. File geometry is in §6.

## 3. Palette tokens

Use only these. Each family is a 135° gradient `light → deep`; glow repeats the back gradient.

| Token      | light     | deep      | Used for |
|------------|-----------|-----------|----------|
| `blue`     | `#78ADFF` | `#2355E8` | folders, places, file manager |
| `teal`     | `#57D9CE` | `#007F99` | network, devices, connectivity |
| `green`    | `#68DDA6` | `#00864F` | system utilities, spreadsheets, success |
| `yellow`   | `#FFD563` | `#F49309` | favourites, weather, notes |
| `orange`   | `#FFA961` | `#ED551A` | creation, presentations, archives |
| `red`      | `#FF807B` | `#D91D45` | video, alerts, recording |
| `pink`     | `#FF79AD` | `#D92668` | mail, documents-rich, messaging |
| `violet`   | `#C087FF` | `#7332E0` | chat, audio, media players |
| `graphite` | `#ACB9CC` | `#566680` | generic files, unknown types, terminal |

Glass: plate `#FFFFFF` (opacity per table above). Glyph: `#FFFFFF`. Shadow: `#000000`.

## 4. Small sizes (derived automatically, hand-tuned when needed)

| Size | Layers kept | Notes |
|------|-------------|-------|
| 128, 96, 64, 256 | all | full glass |
| 48 | `glow`(σ 4, 15 %) `back` `frost` `lift` `plate` `rim` `glyph` | shadow dropped |
| 32 | `back` `frost` `lift` `plate` `rim` `glyph` | glow dropped too: its blur is wider than a hinted pixel edge and re-softens the silhouette on light |
| 24, 22 | `back` (`lift`) `plate` `glyph` | flat: folder plate at 25 %, no blur, glyph thickened to 2 px at target size (app family: knockout instead) |
| 16 | `back` `glyph` | silhouette + white glyph only |

**Generic layout at ≤ 48 px** (rect back + a plate that leaves it): the plate is dropped too, the back
grows to the live area (112 × 112, rx 28) and the glyph moves to its centre at 4/3×. A half-visible plate
at 24–48 px is mud (white-on-white on light, grey on dark); a solid tinted squircle with a white glyph is crisp. Folder and page families keep the
table above.

**App family at ≤ 24 px: knockout.** Dropping the plate leaves an app's white details floating (Ghostty's eyes
without the ghost) and a translucent plate dissolves the object, so apps keep the object: plate solid white, glyph
recoloured to the back's `deep` tint (yellow backs use orange's `deep` #ED551A).

**Pixel-grid hints.** A source may carry `<path id="back-shape-<size>">` / `<path id="plate-shape-<size>">`
in `<defs>`; at that size `derive()` swaps the hint's geometry into `#back-shape` / `#plate-shape`, so edges
land on whole pixels (the 128 master's x = 12 is 1.5 px at 16 and 2.25 px at 24 — visibly soft). The folder
template carries hints for 16/22/24/32/48; every folder copied from it inherits them.

Exception, noted deliberately: at 16 px a secondary part may go to full white when 78 % would dissolve
into the back (e.g. `folder-publicshare`'s 1 px connectors).

If an auto-derived size looks wrong, add a hand-drawn `src/<ctx>/<name>.<size>.svg`; the build prefers it.

## 5. Backgrounds

Check every icon on **both** `#FAFAFB` (light) and `#1E1E22` (dark).
Judge folders and files inside opaque windows. The wallpaper supplies the palette and
surrounds the window in previews. Keep it outside the icon grid.
On dark backgrounds the plate must still read as glass, not grey mud: if it does, raise plate
opacity top stop, never add an outline.

## 6. Families (v0.1 scope)

- **Folders** — `folder` + special folders: glyph on the flap (documents, download, music,
  pictures, videos, templates, publicshare, desktop, user-home, remote, drag-accept).
- **Home** uses a single white silhouette with a peaked roof, rounded eaves and an open doorway.
  Draw the door as a cutout so the folder colour shows through at every size.
- **Places** — `user-trash`(+`-full`), `network-workgroup`, `network-server`, `user-bookmarks` (generic glass
  layout; blue trash, yellow bookmarks, teal network).
- **File types (sheet family, owner-chosen 2026-09-20)** — a **colour-tinted frosted glass page** in front
  (14,8 → 100,112, r12, dog-ear cut 22) and a **deeper sheet of the same colour** peeking out lower-right
  (38,22 → 116,120, r14): Frost's back-upper-right / plate-lower-left idea on a page, after the owner's
  glassmorphism references (Moranart "3D Frosted Glass"). Layers: `back` (deep sheet), `frost` (the sheet
  blurred through the glass), `plate` (glass: token *light* at .92 → .78), `depth` (deep 0 → .57 toward the
  lower-right, a white sheen and a rounded folded corner at 48 px and up), `rim`, `glyph`, optional `label`. Root carries `data-family="sheet"`.
  Glyph ≤ 40 × 40 centred at (57, 49) with a label, (57, 62) and 1.3× without. Generated — never hand-edit:
  `tools/gen-mimetypes.py` (categories × types). Template: `src/_templates/page.svg`.
  **One symbol per category, colour = category** (the label says the exact type):

  | Token | Categories (symbol) |
  |---|---|
  | graphite | text (lines), log (dotted lines), unknown (dots), dependency lock (padlock) |
  | blue | Markdown (M↓ — the public-domain Markdown mark), document (heading + paragraph), contact (bust) |
  | green | spreadsheet / CSV (grid), script (`>_`) |
  | yellow | JSON / data (`{•}`), certificate (rosette), key (key) |
  | orange | presentation (bars), archive (zipper), package / installer (box + arrow), disc image (disc) |
  | red | PDF (print layout), video (play), calendar (rings + days), executable / AppImage (bolt) |
  | pink | image (mountains), mail (envelope), e-book (open book) |
  | violet | audio (notes), font (open A), config (gear), diff (±) |
  | teal | source code / markup (`</>`), database (cylinder), container recipe (crates), git (branch) |

  Small sizes (derive, `sheet()`): 48 keeps the glass and swaps in the pixel label; ≤ 32 the glass goes solid
  (token gradient — translucent pastel is too pale for a white glyph); 22/24 keep the sheet peeking 2–3 px;
  16 is a single page. Every symbol has hand-drawn 16/22/24 hints. Page-family line weight is 6 units.

### 6b. Type labels
A short (≤ 4 characters) **type label** — JSON, MD, PEM, LOCK, GO… — in white caps under the glyph, **only
at ≥ 48 px** and never as the main mark (the one exception to "a drawn symbol, not text"). Letterforms are
*drawn*, not a font: vector caps (16-unit box, 3-unit stroke, round joins, 1.12× width, centred at y = 88) at ≥ 64; a hand-made **3 × 5 pixel
font** (1 px strokes, 1 px gaps, M/W 5 wide) at 48. Generic fallbacks (`text-x-generic`, `x-office-*`,
`package-x-generic` …) carry no label. Lint: every label character must exist in both letter sets.

- **Apps** — draw the app’s distinctive silhouette and a white detail that identify it even when
  Wallust maps several apps to similar colours. Use a shared plate for related tools such as the
  seven LibreOffice apps, with a different mark for each. Anatomy: **back** = colour squircle (12,12 → 116,116, r28);
  **plate** = the app's own *object* in frosted glass, inside the back — never a generic square or disc unless the
  object is round (dial, globe, face, lifebuoy, ring chart); **glyph** = one white detail on the plate.
  **Exception — Files (`org.gnome.Nautilus`):** owner-requested (2026-09-19) — it uses the *folder* family (no
  squircle) with three pastel files (coral → peach → mint = light tones of red/orange/green) fanning out from the
  flap's front-left corner, rising right (owner's sketch), blurred through the frosted flap. At ≤ 24 px: three
  1-px pastel bands on whole pixels (hints).
  A plate is **one outline** (overlapping sub-paths make the rim draw seams). The white detail may also stand
  *behind* the plate's front edge (Files' sheet), clipped so only the part above the object shows. Strokes 8 main / 6 secondary.
  Not macOS: no 3D, no realism, no inset-screen-with-bezel, no iOS switch — flat colour, one glass object, one symbol.
  Examples from the original palette include blue Clocks/Disk Usage/Software/Security Center (Files is folder-family blue) · green
  Settings/Tweaks/Updater/Firmware (system) · graphite Terminal/Disks/Logs/Htop · violet Ghostty/Fonts/Extensions ·
  orange Calculator/Sysprof/App Center · pink Image Viewer/Characters
  (messaging, emoji) · red Document Viewer/Help/Screenshot · yellow Text Editor/Passwords · teal Resources/btop++/
  Language/Network. CLI tools share a glass *window* plate (title bar + body): Terminal, btop++, Htop, Sysprof.
  Snap apps with hard-coded icon paths (App Center, Firmware Updater, Security Center) get Frost icons via
  marked per-user launcher copies (owner request). On yellow and graphite backs every glyph part is full white. ≤ 24 px uses the knockout (§4).
  Template: `src/_templates/app.svg`.

## 7b. Project folders (personal overlay — never committed)
A project folder shows **what it contains**: a loose cluster of up to three **white** brand marks on the flap
(owner's mock), the most telling largest — [UI framework/platform, backend, deploy target, else runtime]
(e.g. React · Hono · Cloudflare). Marks are slightly tilted and never overlap (white on white would merge);
the language is left out because it is nearly universal. Three marks read at 64 px; four don't. ≤ 24 px: only
the first mark. Detection and tagging: `tools/tag-folders.ts`; rendering: `tools/local.ts` (`folder-stack-<slugs>`).
Non-projects stay plain; tool dirs without a stack keep their language mark.

## 8. Status icons (symbolic, ADR-005)
Monochrome, recoloured by the Shell; 16 × 16 grid, filled shapes only. **The state language:**

| State | How it looks | Colour |
|---|---|---|
| Normal / on | full glyph | none — the bar stays calm |
| Level (signal, volume, mic, battery) | lit part full, remaining part at 35 % (mic: solid mic, level = lit sound arcs) | none |
| Off (user turned it off) | glyph at 35 % with a 1-px gap + a 2-px `\` slash | none |
| Connecting | glyph at 35 % + three dots | none |
| Connected, no internet | full glyph + "!" disc bottom-right | `warning` |
| Unavailable / no network | glyph at 35 % + a solid 2-px "×" | none |
| Battery 20 % | fill | `warning` |
| Battery 10 / 0 % | frame + "!" instead of fill | `error` |
| Charging | level fill untouched + a bolt badge on the bottom-right corner (1-px moat) | bolt `success` |
| Plugged in, not charging | level fill + a pixel plug badge on the corner | none |
| Charged (100, on AC) | full fill (`success`) + a check badge on the corner | fill + check `success` |
| Volume | pixel-exact speaker (box + tapered cone) + filled half-disc + two 2-px arcs; low · medium · high = 1 · 2 · 3 waves, unlit waves *not drawn* (Fluent/Windows way) | none |
| Mic in use (the top-bar indicator exists only while recording) | solid mic + two sound arcs lit by input level | whole icon `warning` (in-use colour) |
| Over-amplified volume | full waves + "!" disc | `warning` |

Battery fill: 9 columns (20 % → 1 … 100 % → 9); 10 % and 0 % show the "!". `network-wired-offline` and
`-disconnected` are identical on purpose (both mean "no cable/link").

Every coloured state also changes *shape* ("!", ×, bolt, slash) — never colour alone (WCAG 1.4.1). Privacy
indicators (camera, mic in use, screen share) stay one colour: the Shell already paints them.

**One file, every desktop.** Each painted path is `fill="currentColor"` with a KDE colour-scheme class beside the
GTK state class (`class="success ColorScheme-PositiveText"`, plain shapes `ColorScheme-Text`), and the file carries
`<style id="current-color-scheme">`. GNOME Shell and GTK override the fill (`!important`), KDE rewrites the style
block, COSMIC tints the alpha mask (so COSMIC shows state by shape only — which the language above already
guarantees). KDE's tray asks for 22 px: the build pads the 16 px art onto a 22 px canvas (`symbolic/status-22`)
instead of scaling it ×1.375, so pixels stay on the grid.

## 7. Quality bar (checklist per icon)
- [ ] Reads instantly at 48 px on light and dark
- [ ] Recognisable at 16 px
- [ ] Uses only palette tokens; layer ids present
- [ ] Glyph centred on the plate, stroke weight consistent with siblings
- [ ] Looks like it belongs next to the folder icon (the family anchor)
