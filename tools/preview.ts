// Contact sheet of the *built* PNGs: rows = icons, column groups = light / dark window surfaces.
//   bun run preview [--only a,b] [--size 256 | --sizes 16,24] [--scale 2] [--zoom 3] [--templates | --from-src]
//                   [--colors FILE|PRESET] [--app-colors theme|default]  (renders sources with a colour config, ADR-007; implies --from-src)
//                   [--grid | --window] [--wallpaper file.jpg] [--out path.png]
import { Resvg } from "@resvg/resvg-js";
import sharp, { type OverlayOptions } from "sharp";
import { existsSync, mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { DIST, SRC, THEME_DIR, dirName, flag, sources, type Source } from "./lib";
import { renderPng, useColors } from "./build";

const BACKGROUNDS = [
  { name: "light", fill: "#FAFAFB", ink: "#55575E" },
  { name: "dark", fill: "#1E1E22", ink: "#A8AAB2" },
];

type Entry = { label: string; png: (size: number, scale: number) => Promise<Buffer> };

function entries(): Entry[] {
  const only = flag("only")?.split(",");
  if (process.argv.includes("--templates")) {
    return ["folder", "glass", "app", "page"].map((t) => {
      const src: Source = { context: "_templates", name: t, file: join(SRC, "_templates", `${t}.svg`), overrides: new Map() };
      return { label: `template: ${t}`, png: (size, scale) => renderPng(src, size, scale) };
    });
  }
  if (process.argv.includes("--from-src") || flag("colors")) {
    // Same derive + render path as the build, in memory — for iterating without touching dist/.
    return sources(only).map((s) => ({ label: s.name, png: (size, scale) => renderPng(s, size, scale) }));
  }
  if (!existsSync(join(THEME_DIR, "index.theme"))) throw new Error("dist/Frost missing — run `bun run build` first");
  return sources(only).map((s) => ({
    label: s.name,
    png: async (size, scale) => readFileSync(join(THEME_DIR, dirName(size, scale, s.context), `${s.name}.png`)),
  }));
}

/** A busy, photo-like backdrop (deterministic, licence-free): soft colour fields + hard light/dark detail. */
function wallpaperSvg(w: number, h: number, busy = true): string {
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
  const hues = ["#1F4E79", "#E07A2E", "#3C8D5A", "#F2D16B", "#7A3B8C", "#0F2233", "#D94F4F", "#9FD3F2"];
  let blobs = "";
  for (let i = 0; i < Math.ceil((w * h) / 9000); i++) {
    blobs += `<circle cx="${(rnd() * w).toFixed(0)}" cy="${(rnd() * h).toFixed(0)}" r="${(20 + rnd() * 90).toFixed(0)}" fill="${hues[Math.floor(rnd() * hues.length)]}" opacity="${(0.35 + rnd() * 0.5).toFixed(2)}"/>`;
  }
  let detail = "";
  for (let i = 0; busy && i < Math.ceil((w * h) / 4000); i++) {
    const x = rnd() * w, y = rnd() * h, l = 10 + rnd() * 60, a = rnd() * 180;
    detail += `<rect x="${x.toFixed(0)}" y="${y.toFixed(0)}" width="${l.toFixed(0)}" height="${(1 + rnd() * 4).toFixed(1)}" transform="rotate(${a.toFixed(0)} ${x.toFixed(0)} ${y.toFixed(0)})" fill="${rnd() > 0.5 ? "#FFFFFF" : "#000000"}" opacity="${(0.25 + rnd() * 0.5).toFixed(2)}"/>`;
  }
  return `<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}">
    <defs><linearGradient id="sky" x1="0" y1="0" x2="0.3" y2="1"><stop offset="0" stop-color="#6FA8DC"/><stop offset=".55" stop-color="#E9B872"/><stop offset="1" stop-color="#2E4A2E"/></linearGradient>
    <filter id="soft"><feGaussianBlur stdDeviation="14"/></filter></defs>
    <rect width="${w}" height="${h}" fill="url(#sky)"/><g filter="url(#soft)">${blobs}</g>${detail}</svg>`;
}

async function backdrop(w: number, h: number, busy = true): Promise<Buffer> {
  const file = flag("wallpaper");
  if (file) return sharp(file).rotate().resize(w, h, { fit: "cover" }).png().toBuffer();
  return Buffer.from(new Resvg(wallpaperSvg(w, h, busy)).render().asPng());
}

const esc = (s: string) => s.replace(/&/g, "&amp;").replace(/</g, "&lt;");
const text = (x: number, y: number, s: string, fill: string, size = 13, anchor = "start", weight = 500) =>
  `<text x="${x}" y="${y}" fill="${fill}" font-family="Ubuntu Sans, Noto Sans, DejaVu Sans, sans-serif" font-size="${size}" font-weight="${weight}" text-anchor="${anchor}">${esc(s)}</text>`;

// Keep the distinguishing suffix of long MIME types and reverse-DNS app IDs visible.
function caption(name: string, limit: number) {
  if (name.length <= limit) return name;
  const short = name.replace(/^(?:application-(?:vnd\.|x-)?|org\.gnome\.|com\.[^.]+\.|net\.[^.]+\.)/, "");
  return short.length <= limit ? short : "…" + short.slice(1 - limit);
}

async function sheet(list: Entry[], sizes: number[], scale: number) {
  const pad = 14, labelW = 190, headerH = 34;
  const cellW = sizes.map((s) => Math.max(s * scale, 28) + pad * 2);
  const groupW = cellW.reduce((a, b) => a + b, 0);
  const rowH = Math.max(...sizes) * scale + pad * 2;
  const W = labelW + groupW * BACKGROUNDS.length, H = headerH + rowH * list.length;

  let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}"><rect width="${W}" height="${H}" fill="#FFFFFF"/>`;
  BACKGROUNDS.forEach((bg, g) => {
    const x0 = labelW + g * groupW;
    svg += `<rect x="${x0}" y="0" width="${groupW}" height="${H}" fill="${bg.fill}"/>`;
  });
  svg += "</svg>";
  const layers: OverlayOptions[] = [];

  let labels = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">`;
  BACKGROUNDS.forEach((bg, g) => {
    let x = labelW + g * groupW;
    sizes.forEach((s, i) => {
      labels += text(x + cellW[i] / 2, 22, `${s}${scale === 2 ? "@2x" : ""}`, bg.ink, 11, "middle");
      x += cellW[i];
    });
  });
  for (const [r, e] of list.entries()) {
    const y0 = headerH + r * rowH;
    labels += text(14, y0 + rowH / 2 + 5, caption(e.label, 21), "#2A2B30", 13);
    const images = await Promise.all(sizes.map((size) => e.png(size, scale)));
    for (const g of BACKGROUNDS.keys()) {
      let x = labelW + g * groupW;
      for (const [i, s] of sizes.entries()) {
        const px = s * scale;
        layers.push({ input: images[i], left: Math.round(x + (cellW[i] - px) / 2), top: Math.round(y0 + (rowH - px) / 2) });
        x += cellW[i];
      }
    }
  }
  labels += "</svg>";
  layers.push({ input: Buffer.from(new Resvg(labels).render().asPng()), left: 0, top: 0 });
  return sharp(Buffer.from(new Resvg(svg).render().asPng())).composite(layers);
}

/** Showcase layout for docs/preview.png: the whole set at 96 px on light and dark panels. */
async function grid(list: Entry[], size: number) {
  const cols = Math.min(8, list.length), cell = size + 56, labelH = 22, title = 40, gap = 0;
  const rows = Math.ceil(list.length / cols);
  const panelW = cols * cell + 48, panelH = title + rows * (cell + labelH) + 24;
  const W = panelW, H = panelH * BACKGROUNDS.length + gap;
  let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">`;
  BACKGROUNDS.forEach((bg, p) => { svg += `<rect y="${p * panelH}" width="${W}" height="${panelH}" fill="${bg.fill}"/>`; });
  svg += "</svg>";
  const layers: OverlayOptions[] = [];
  let labels = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}">`;
  for (const [p, bg] of BACKGROUNDS.entries()) {
    const y0 = p * panelH;
    labels += text(24, y0 + 28, `Frost — ${bg.name}`, bg.ink, 15, "start", 600);
    for (const [i, e] of list.entries()) {
      const cx = 24 + (i % cols) * cell, cy = y0 + title + Math.floor(i / cols) * (cell + labelH);
      layers.push({ input: await e.png(size, 1), left: cx + 28, top: cy + 20 });
      const label = caption(e.label, Math.floor((cell - 12) / 6));
      labels += text(cx + cell / 2, cy + cell + 10, label, bg.ink, 11, "middle", 400);
    }
  }
  labels += "</svg>";
  layers.push({ input: Buffer.from(new Resvg(labels).render().asPng()), left: 0, top: 0 });
  return sharp(Buffer.from(new Resvg(svg).render().asPng())).composite(layers);
}

/** File manager comparison. Wallpaper stays outside the opaque content panes. */
async function windows(list: Entry[]) {
  const files = [
    ["folder-documents", "Documents"], ["folder-download", "Downloads"], ["folder-music", "Music"], ["folder-pictures", "Pictures"],
    ["application-pdf", "Itinerary.pdf"], ["image-jpeg", "Lake.jpg"], ["application-zip", "Archive.zip"], ["text-plain", "Notes.txt"],
  ];
  const width = 1264, height = 548, layers: OverlayOptions[] = [];
  let svg = `<svg xmlns="http://www.w3.org/2000/svg" width="${width}" height="${height}">`;
  const icons = await Promise.all(files.map(([name]) => {
    const entry = list.find(e => e.label === name);
    if (!entry) throw new Error("--window needs the full theme. Omit --only and --templates.");
    return entry.png(96, 1);
  }));
  for (const [i, [surface, bar, ink]] of [
    ["#1E1E1E", "#303030", "#FAFAFA"], ["#FFFFFF", "#F2F2F2", "#252525"],
  ].entries()) {
    const x = 56 + i * 592, y = 80;
    svg += `<g transform="translate(${x} ${y})">
      <rect x="-2" y="3" width="564" height="392" rx="20" fill="#000" opacity=".18"/>
      <rect width="560" height="388" rx="16" fill="${surface}"/>
      <path d="M0 56V16Q0 0 16 0H544Q560 0 560 16V56Z" fill="${bar}"/>
      <g stroke="${ink}" stroke-width="2" fill="none" stroke-linecap="round" stroke-linejoin="round">
        <path d="M34 22l-6 6 6 6"/><path d="M60 22l6 6-6 6" opacity=".35"/>
        <circle cx="466" cy="26" r="6"/><path d="M471 31l5 5M503 23h12M503 28h12M503 33h12"/>
      </g>${text(280, 34, "Home", ink, 17, "middle", 600)}`;
    for (const [j, [, label]] of files.entries()) {
      const cx = 82 + 132 * (j % 4), top = 78 + 152 * Math.floor(j / 4);
      layers.push({ input: icons[j], left: x + cx - 48, top: y + top });
      svg += text(cx, top + 117, label, ink, 14, "middle");
    }
    svg += "</g>";
  }
  layers.unshift({ input: Buffer.from(new Resvg(svg + "</svg>").render().asPng()), left: 0, top: 0 });
  return sharp(await backdrop(width, height, false)).composite(layers);
}

if (import.meta.main) {
  useColors(flag("colors"));
  const list = entries();
  if (!list.length) throw new Error("no icons matched");
  const single = flag("size");
  const sizes = single ? [Number(single)] : (flag("sizes")?.split(",").map(Number) ?? [16, 24, 48, 128]);
  const scale = Number(flag("scale") ?? 1);
  const out = flag("out") ?? join(DIST, "preview", "sheet.png");
  let img = process.argv.includes("--window")
    ? await windows(list)
    : process.argv.includes("--grid") ? await grid(list, Number(single ?? 96)) : await sheet(list, sizes, scale);
  if (flag("wallpaper") && !process.argv.includes("--window")) {
    const { data, info } = await img.png().toBuffer({ resolveWithObject: true });
    img = sharp(await backdrop(info.width + 96, info.height + 96)).composite([{ input: data, left: 48, top: 48 }]);
  }
  const zoom = Number(flag("zoom") ?? 1);
  if (zoom > 1) {
    const buf = await img.png().toBuffer();
    const { width } = await sharp(buf).metadata();
    img = sharp(buf).resize({ width: width! * zoom, kernel: "nearest" });
  }
  mkdirSync(dirname(out), { recursive: true });
  await img.png({ compressionLevel: 9 }).toFile(out);
  console.log(`preview: ${process.argv.includes("--window") ? 8 : list.length} icon(s) → ${out.replace(process.cwd() + "/", "")}`);
}
