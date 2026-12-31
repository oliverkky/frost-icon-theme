#!/usr/bin/env python3
"""Turn a live Wallust/pywal palette or an image into a portable Frost colour config."""
import argparse
import colorsys
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile

# Match the shell accent, warning and critical roles. Keep some value separation
# between categories even when the wallpaper is nearly monochrome.
ROLES = {
    # token     slot   lightness of the deep stop
    "blue":     (4,   .36),
    "teal":     (6,   .31),
    "green":    (2,   .33),
    "yellow":   (3,   .42),
    "orange":   (9,   .38),
    "red":      (1,   .34),
    "pink":     (13,  .43),
    "violet":   (5,   .36),
    "graphite": (8,   .32),
}


def image_colors(image):
    # Isolate all templates and disable sequences and caching. Previewing an image
    # must never change the user's terminal, desktop or live Wallust palette.
    with tempfile.TemporaryDirectory(prefix="frost-wallust-") as tmp:
        root = Path(tmp)
        (root / "templates").mkdir()
        slots = {f"color{i}": "{{color" + str(i) + "}}" for i in range(16)}
        (root / "templates/colors.json").write_text(json.dumps({"colors": slots}))
        output = root / "palette.json"
        (root / "wallust.toml").write_text(
            'backend = "wal"\npalette = "dark16"\n[templates]\n'
            'frost = { template = "colors.json", target = ' + json.dumps(str(output)) + ' }\n'
        )
        subprocess.run(["wallust", "run", "--quiet", "--skip-sequences", "--no-cache",
                        "--config-dir", tmp, str(image.resolve())], check=True)
        return json.loads(output.read_text())


def gradient(value, level, neutral):
    rgb = [int(value[i:i+2], 16) / 255 for i in (1, 3, 5)]
    hue, lightness, saturation = colorsys.rgb_to_hls(*rgb)
    # A tiny RGB difference in a near-black sample shouldn't become a neon tint.
    chroma = max(rgb) - min(rgb)
    saturation = min(saturation, chroma * 4, .19 if neutral else .84)
    level += (lightness - .5) * .10

    def stop(l, s, max_luminance):
        while True:
            channels = [round(255 * v) for v in colorsys.hls_to_rgb(hue, l, s)]
            def linear(v):
                v /= 255
                return v / 12.92 if v <= .04045 else ((v + .055) / 1.055) ** 2.4
            if sum(w * linear(v) for w, v in zip((.2126, .7152, .0722), channels)) <= max_luminance:
                return "#%02X%02X%02X" % tuple(channels)
            l -= .01

    # Limit the deep end to at least 3.5:1 against white, even for vivid yellow.
    return {"light": stop(level + .31, saturation * .87, .53),
            "deep": stop(level, saturation, .25)}


def config(data):
    colors = data.get("colors") if isinstance(data, dict) else None
    if not isinstance(colors, dict):
        raise ValueError("expected a Wallust JSON object with a colors map")
    palette = {}
    for token, (index, level) in ROLES.items():
        key = f"color{index}"
        value = colors.get(key)
        if not isinstance(value, str) or not re.fullmatch(r"#[0-9A-Fa-f]{6}", value):
            raise ValueError(f"missing or invalid colors.{key}, expected #RRGGBB")
        palette[token] = gradient(value, level, token == "graphite")
    return {"version": 1, "palette": palette}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group()
    source.add_argument("--image", type=Path)
    cache = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    source.add_argument("--json", type=Path, default=cache / "wallust/colors.json")
    args = parser.parse_args()
    try:
        data = image_colors(args.image) if args.image else json.loads(args.json.read_text())
        print(json.dumps(config(data), indent=2))
    except (ValueError, OSError, subprocess.CalledProcessError) as error:
        parser.error(str(error))
