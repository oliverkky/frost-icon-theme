// bun test — the single-colour derivation must reproduce Frost's own palette, and configs must validate strictly.
import { expect, test } from "bun:test";
import { differenceEuclidean, parse } from "culori";
import { derivePair, midTone, validate } from "./colors";
import { palette } from "./lib";

const dE = differenceEuclidean("oklab");

test("a token's mid-tone derives that token's own gradient (ΔE_ok < 0.02)", () => {
  for (const t of palette()) {
    const p = derivePair(`oklch(${midTone(t).l} ${midTone(t).c} ${midTone(t).h ?? 0})`);
    expect(dE(parse(p.light)!, parse(t.light)!), `${t.name} light ${p.light} vs ${t.light}`).toBeLessThan(0.02);
    expect(dE(parse(p.deep)!, parse(t.deep)!), `${t.name} deep ${p.deep} vs ${t.deep}`).toBeLessThan(0.02);
  }
});

test("derived gradients run light → deep", () => {
  for (const c of ["coral", "salmon", "#E8573C", "teal", "slategray", "#FFD700", "hsl(280 60% 55%)"]) {
    const p = derivePair(c);
    expect(parse(p.light)!, c).toBeTruthy();
    const [l, d] = [parse(p.light)!, parse(p.deep)!].map((x) => (x as { r: number; g: number; b: number }));
    expect(l.r + l.g + l.b, c).toBeGreaterThan(d.r + d.g + d.b);
  }
});

test("validation: good configs pass, mistakes say what is wrong", () => {
  expect(validate({ version: 1, folders: "coral", filetypes: { json: "salmon" }, palette: { blue: "#E8573C" } })).toEqual([]);
  expect(validate({ filetypes: "sandybrown" })).toEqual([]);
  expect(validate({ icons: { "user-home": { light: "#FFD1C2", deep: "#C2410C" } } })).toEqual([]);
  expect(validate({ folder: "coral" })[0]).toContain('did you mean "folders"');
  expect(validate({ folders: "not-a-colour" })[0]).toContain("is not a CSS colour");
  expect(validate({ palette: { bleu: "red" } })[0]).toContain('did you mean "blue"');
  expect(validate({ filetypes: { jsn: "red" } })[0]).toContain('did you mean "json"');
  expect(validate({ version: 2 })[0]).toContain("version 1");
});

test("folders / filetypes / icons recolour only what they name", async () => {
  const { writeFileSync, mkdtempSync, readFileSync } = await import("node:fs");
  const { join } = await import("node:path");
  const { tmpdir } = await import("node:os");
  const { resolve } = await import("./colors");
  const { sources } = await import("./lib");
  const dir = mkdtempSync(join(tmpdir(), "frost-colors-"));
  const file = join(dir, "c.json");
  writeFileSync(file, JSON.stringify({ folders: "#8A93A3", filetypes: { json: "seagreen" }, icons: { "org.gnome.Calculator": "teal" } }));
  const r = resolve(file);
  const src = (n: string) => sources([n])[0];
  const changed = (n: string) => { const s = src(n), t = readFileSync(s.file, "utf8"); return r.recolor(s, t) !== t; };
  expect(changed("folder")).toBe(true);
  expect(changed("user-home")).toBe(true);
  expect(changed("application-json")).toBe(true);
  expect(changed("org.gnome.Calculator")).toBe(true);
  expect(changed("text-markdown")).toBe(false);
  expect(changed("org.gnome.Settings")).toBe(false);
});

test("a config survives the builder link encoding", async () => {
  const { encodeConfig, decodeConfig } = await import("./colors-core");
  const c = { version: 1 as const, description: "Ünïcode ✓", folders: "coral", filetypes: { json: "#2E8B57" } };
  expect(decodeConfig(encodeConfig(c))).toEqual(c);
  expect(encodeConfig(c)).toMatch(/^[A-Za-z0-9_-]+$/);
});

test("Wallust gradients follow the shell accent and keep white glyphs readable", async () => {
  const { writeFileSync, mkdtempSync, rmSync } = await import("node:fs");
  const { join } = await import("node:path");
  const { tmpdir } = await import("node:os");
  const { resolve } = await import("./colors");
  const { contrastOnWhite } = await import("./colors-core");
  const dir = mkdtempSync(join(tmpdir(), "frost-wallust-"));
  const file = join(dir, "colors.json");
  try {
    const colors = Object.fromEntries(Array.from({ length: 16 }, (_, i) => ["color" + i, "#777777"]));
    for (const accent of ["#004400", "#FFFF00", "#000000", "#FFFFFF", "#3377DD"]) {
      colors.color4 = accent;
      writeFileSync(file, JSON.stringify({ colors }));
      const { config, warnings } = resolve("wallust:" + file);
      expect(warnings).toEqual([]);
      expect(Object.keys(config.palette!).sort()).toEqual(palette().map(t => t.name).sort());
      const pair = config.palette!.blue;
      if (typeof pair === "string") throw new Error("expected a gradient");
      expect(contrastOnWhite(pair.deep)).toBeGreaterThanOrEqual(3.5);
      expect(contrastOnWhite(pair.light)).toBeLessThan(contrastOnWhite(pair.deep));
      if (accent === "#004400" || accent === "#3377DD") {
        const { converter } = await import("culori");
        const hsl = converter("hsl");
        expect(Math.abs(hsl(pair.deep)!.h! - hsl(accent)!.h!)).toBeLessThan(1);
      }
    }
    writeFileSync(file, '{"colors":{}}');
    expect(() => resolve("wallust:" + file)).toThrow("color4");
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});

test("app colours can stay original while the palette still applies to folders and files", async () => {
  const { readFileSync, mkdtempSync, writeFileSync, rmSync } = await import("node:fs");
  const { join } = await import("node:path");
  const { tmpdir } = await import("node:os");
  const { resolve } = await import("./colors");
  const { sources } = await import("./lib");
  const dir = mkdtempSync(join(tmpdir(), "frost-apps-"));
  try {
    expect(validate({ appColors: "invalid" })[0]).toContain("appColors");
    const file = join(dir, "palette.json");
    const config = { palette: Object.fromEntries(palette().map(t => [t.name, "#353780"])) };
    writeFileSync(file, JSON.stringify(config));
    const themed = resolve(file);
    const original = resolve(file, "default");
    // A built theme saves the resolved config. Reloading it must preserve the option.
    writeFileSync(file, JSON.stringify(original.config));
    const saved = resolve(file);
    const forced = resolve(file, "theme");
    for (const src of sources()) {
      const svg = readFileSync(src.file, "utf8");
      const recoloured = themed.recolor(src, svg);
      const expected = src.context === "apps" ? svg : recoloured;
      expect(recoloured !== svg, src.name).toBe(true);
      expect(original.recolor(src, svg) === expected, src.name).toBe(true);
      expect(saved.recolor(src, svg) === expected, src.name).toBe(true);
      expect(forced.recolor(src, svg) === recoloured, src.name).toBe(true);
    }
    const app = sources(["firefox"])[0];
    const svg = readFileSync(app.file, "utf8");
    writeFileSync(file, JSON.stringify({ ...original.config, icons: { firefox: "teal" } }));
    expect(resolve(file).recolor(app, svg)).toContain(derivePair("teal").deep);
  } finally {
    rmSync(dir, { recursive: true, force: true });
  }
});
