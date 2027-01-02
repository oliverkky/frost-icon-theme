import { expect, test } from "bun:test";
import { Resvg } from "@resvg/resvg-js";
import { join } from "node:path";
import { SRC, SIZES, derive, isFolder, sources, type Source } from "./lib";

function template(name: string): Source {
  return { context: "_templates", name, file: join(SRC, "_templates", name + ".svg"), overrides: new Map() };
}

// Render without the foreground mark so this catches misplaced clips, glows and size hints too.
function body(icon: Source, size: number) {
  const svg = derive(icon, size).replace('<g id="glyph"', '<g display="none" id="glyph"');
  return new Resvg(svg, { fitTo: { mode: "width", value: size }, font: { loadSystemFonts: false } }).render().pixels;
}

test("closed folders and Files share the template silhouette at every hinted size", () => {
  const folders = sources().filter(s => (isFolder(s) && s.name !== "folder-open") || s.name === "org.gnome.Nautilus");
  for (const size of SIZES.filter(s => s <= 48 || s === 128)) {
    const expected = body(template("folder"), size);
    for (const folder of folders) {
      expect(body(folder, size).equals(expected), `${folder.name} at ${size}px`).toBe(true);
    }
  }
});

test("blank templates stay blank at small sizes", () => {
  for (const name of ["folder", "page"]) {
    for (const size of [16, 22, 24, 32, 48]) {
      const icon = template(name);
      const rendered = new Resvg(derive(icon, size), { fitTo: { mode: "width", value: size } }).render();
      expect(rendered.pixels.equals(body(icon, size)), `${name} at ${size}px`).toBe(true);
    }
  }
});

test("music stems curve into both noteheads without a projecting corner (issue #2)", () => {
  // At 8× the old square stem ends made the outside edge jump by about ten pixels.
  for (const [name, split, leftY, rightY] of [
    ["folder-music", 64, 90, 85],
    ["audio-mpeg", 57, 60, 55],
  ] as const) {
    const icon = sources().find(s => s.name === name)!;
    const glyph = derive(icon, 128).split('<g id="glyph"')[1].split('<g id="label"')[0].split("</svg>")[0];
    const svg = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 128 128"><g id="glyph"${glyph}</svg>`;
    const { pixels, width } = new Resvg(svg, { fitTo: { mode: "width", value: 1024 } }).render();
    for (const [limit, center] of [[split, leftY], [split + 30, rightY]]) {
      let previous = 0;
      for (let y = (center - 3) * 8; y < (center + 3) * 8; y++) {
        let x = limit * 8;
        while (x > 0 && pixels[4 * (y * width + x) + 3] < 128) x--;
        expect(x, name).toBeGreaterThan((limit - 20) * 8);
        if (previous) expect(Math.abs(x - previous), name).toBeLessThanOrEqual(2);
        previous = x;
      }
    }
  }
});
