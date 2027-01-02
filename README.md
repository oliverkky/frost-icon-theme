# Frost

A frosted-glass icon theme for Linux that can share your desktop’s wallpaper colours. Folders pick up your accent, apps and files use related gradients, and the desktop colours the symbolic status icons.

![A Wallust palette applied to the same folders and files in dark and light file-manager previews](docs/wallust.png)

This fork of [Sayantan’s Frost](https://github.com/thissayantan/frost-icon-theme) adds Wallust support, aligns the folder and app templates, and redraws details that used to disappear at small sizes. It includes **18 places, 115 apps, 134 file types and 84 status icons**.

[Theme overview](docs/showcase.png) · [Before and after](docs/frost-comparison.png) · [Size comparison](docs/preview-sizes.png) · [All file types](docs/preview-filetypes.png)

## Install this fork

Start with [Bun](https://bun.sh), Git and Python 3. On NixOS you can open a shell with the build tools and optional wallpaper dependencies first.

```sh
nix shell nixpkgs#bun nixpkgs#python3 nixpkgs#gtk3 nixpkgs#wallust nixpkgs#imagemagick
export LD_LIBRARY_PATH="$(nix build --no-link --print-out-paths nixpkgs#stdenv.cc.cc.lib)/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
```

Clone the fork and preview the default colours. The preview goes to `dist/preview/sheet.png`.

```sh
git clone https://github.com/oliverkky/frost-icon-theme.git
cd frost-icon-theme
bun install --frozen-lockfile
bun run preview --from-src --window
```

For the default palette, build and install with the commands below. For wallpaper colours, use the [Wallust build](#match-your-wallpaper) instead.

```sh
bun run build
sh install.sh --from dist
```

Keep **`--from dist`** when installing this fork. It installs your local build. Running the installer without arguments downloads an upstream release.

The installer replaces the current user’s `Frost` directory under `$XDG_DATA_HOME/icons` (usually `~/.local/share/icons`). Select **Frost** in your desktop’s icon settings. On GNOME you can also run `gsettings set org.gnome.desktop.interface icon-theme Frost`.

- Add `--mime` to the install command for optional file associations for developer files such as `.env`, `bun.lock` and `go.mod`.
- To uninstall, select another icon theme and run `sh install.sh --uninstall`.

## Match your wallpaper

### Use the palette your desktop already generated

If Wallust writes `~/.cache/wallust/colors.json`, Frost can read it directly. It respects `XDG_CACHE_HOME`. Folders follow the hue of `color4`, and Frost adjusts gradient lightness to keep white symbols readable.

```sh
bun run preview --window --colors wallust
bun run build --colors wallust
sh install.sh --from dist
```

For another Wallust or pywal JSON export, use `--colors "wallust:/path/to/colors.json"`. The export should contain a `colors` object with `color0` through `color15` in `#RRGGBB` format.

### Keep app colours recognisable

Frost normally applies your palette to everything. Add `--app-colors default` to keep the original Frost colours for applications, including Files. Folders and file types still follow your wallpaper. Use `--app-colors theme` to apply the palette to apps again.

```sh
bun run preview --colors wallust --app-colors default --grid --size 96 --only folder-music,application-pdf,firefox,discord,blender,steam
bun run build --colors wallust --app-colors default
sh install.sh --from dist
```

The same switch works with presets and custom palettes. In the colour builder, select **Keep original Frost app colours**. In a JSON config, set `"appColors": "default"`. A specific entry in `icons` always wins, so you can still give an individual app a custom colour.

### Try a different image

With Wallust and ImageMagick installed, preview any local image without changing your desktop or terminal colours.

```sh
image="$HOME/Pictures/landscape.jpg"
bun run preview --window --colors "wallust:$image" --wallpaper "$image"
```

`--colors` generates the palette. `--wallpaper` places the photo behind the preview windows. The folders sit on opaque light and dark surfaces. To keep the result, run `bun run build --colors "wallust:$image"` followed by `sh install.sh --from dist`.

### Refresh after a wallpaper change

Each build captures one palette and saves it in `dist/Frost/frost-colors.json`. To follow changes automatically, have your wallpaper manager run this from the checkout **after** it writes the new palette.

```sh
bun run build --colors wallust && sh install.sh --from dist
```

Some apps cache icons until they restart. The separate NixOS integration for GTK and Quickshell updates the `Frost-Wallust` and `Frost-Apps` SVG themes together. If your system already runs `update-frost-theme`, use that hook alone. It reads this checkout from `~/proj/frost-icon-theme` or `FROST_CHECKOUT`.

The NixOS updater remembers your selection in `$XDG_CONFIG_HOME/frost/app-colors` (usually `~/.config/frost/app-colors`). Run either command once to update GTK and Quickshell. Subsequent wallpaper changes keep that choice.

```sh
update-frost-theme --app-colors default  # Original Frost app colours
update-frost-theme --app-colors theme    # Wallpaper colours for apps
```

## Choose your own colours

Use a [preset](presets) with `--colors warm`, `forest`, `ocean`, `pastel` or `mono`. For finer control, save a file such as `frost.colors.json` and change only the entries you want.

```json
{
  "version": 1,
  "folders": { "light": "#93C5FD", "deep": "#2455B8" },
  "filetypes": { "json": "seagreen" },
  "icons": { "user-home": "coral" }
}
```

```sh
bun tools/colors.ts check frost.colors.json
bun run preview --window --colors frost.colors.json
bun run build --colors frost.colors.json
sh install.sh --from dist
```

A single CSS colour generates both gradient stops. Use `light` and `deep` for exact control. The [JSON schema](schema/frost-colors.schema.json) lists the available palette names, file categories and icons.

## Artwork and development

![Frost folders, application icons, file types and panel symbols](docs/showcase.png)

The standard build renders full-colour SVGs to PNG at nine sizes from 16 to 256 px, each at 1× and 2×. File labels appear at 48 px and above. Smaller icons use simplified shapes and pixel-aligned details. Symbolic icons stay as SVGs so the desktop can recolour them. Missing icons fall back through Papirus, Adwaita, Breeze and hicolor.

```sh
bun run lint
bun run typecheck
bun run test
bun run preview --from-src --only folder,user-home,folder-download --sizes 16,24,48,128
bun run verify
```

To see which installed launchers use Frost, run `bun run inventory`. For the NixOS integration, use `bun run inventory --theme Frost-Wallust` or `bun run inventory --theme Frost-Apps`. The inventory follows XDG search order, including Nix profiles and Wine subdirectories.

Run `verify` after a build. It checks the generated theme, GTK lookups and MIME associations. It needs GTK 4 with Python GObject bindings, `gtk-update-icon-cache` and `update-mime-database`. KDE and Qt checks run when their tools are available.

[Contributing](CONTRIBUTING.md) · [Design guide](docs/DESIGN.md) · [Build pipeline](docs/ARCHITECTURE.md) · [Full icon gallery](docs/preview.png)

## Credits and licence

Frost is [MIT licensed](LICENSE). The original theme and tools are by [Sayantan](https://github.com/thissayantan). The visual direction was inspired by [Kristaps Elsiņš / uibits’ Glassmorphism icon set](https://www.figma.com/community/file/1389159203053638214/glassmorphism-glass-icon-set-free) (CC BY 4.0). The Markdown mark is by Dustin Curtis (CC0).
