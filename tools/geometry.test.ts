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
