#!/usr/bin/env python3
"""banner-qa: validate advertising banners before trafficking.

Checks each image against the standard display / social sizes used in
digital campaigns:

* Dimensions must match a nominal size. A small overshoot of 5-8 px is
  tolerated (imperceptible, easy to trim to nominal).
* DPI is read from the image metadata. High-DPI artwork is not rejected
  for its pixel count alone: if rescaling from its DPI to 72 DPI lands
  on a nominal size, it passes as "adjust DPI to 72". Absurd DPI values
  that do not map to a nominal size do not rescue a file.
* Display banners must weigh less than 150 KB. Social sizes are exempt
  from the weight rule.

Usage:
    python3 banner_qa.py banner1.jpg banner2.png folder/
    python3 banner_qa.py --json creatives/

Exit code is 0 when every file passes, 1 when any file fails.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

try:
    from PIL import Image
except ImportError:  # pragma: no cover
    sys.stderr.write("banner-qa needs Pillow: pip install Pillow\n")
    raise SystemExit(2)

DISPLAY_SIZES = [
    (970, 250), (300, 600), (300, 250), (160, 600),
    (970, 90), (728, 90), (550, 480), (320, 50),
]
SOCIAL_SIZES = [(1200, 1200), (1080, 1080), (1080, 1920)]
ALL_SIZES = DISPLAY_SIZES + SOCIAL_SIZES
MAX_DISPLAY_BYTES = 150 * 1024
PX_TOLERANCE = 8
TARGET_DPI = 72
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".gif", ".webp", ".bmp"}


def nearest_nominal(width: int, height: int):
    """Return (size, kind) if width/height match a nominal size within
    tolerance, else (None, None). kind is 'display' or 'social'."""
    for size in ALL_SIZES:
        if abs(width - size[0]) <= PX_TOLERANCE and \
                abs(height - size[1]) <= PX_TOLERANCE:
            kind = "display" if size in DISPLAY_SIZES else "social"
            return size, kind
    return None, None


def check_file(path: str) -> dict:
    result = {
        "file": path,
        "ok": False,
        "width": None,
        "height": None,
        "dpi": None,
        "bytes": os.path.getsize(path),
        "nominal": None,
        "kind": None,
        "notes": [],
    }
    try:
        with Image.open(path) as img:
            result["width"], result["height"] = img.size
            dpi = img.info.get("dpi")
            if dpi:
                result["dpi"] = round(float(dpi[0]), 1)
    except Exception as exc:  # unreadable / not an image
        result["notes"].append(f"cannot read image: {exc}")
        return result

    width, height, dpi = result["width"], result["height"], result["dpi"]
    nominal, kind = nearest_nominal(width, height)

    if nominal is None and dpi and dpi > TARGET_DPI:
        # High-DPI artwork: does rescaling to 72 DPI hit a nominal size?
        scaled_w = round(width * TARGET_DPI / dpi)
        scaled_h = round(height * TARGET_DPI / dpi)
        nominal, kind = nearest_nominal(scaled_w, scaled_h)
        if nominal is not None:
            result["notes"].append(
                f"{width}x{height} at {dpi:g} DPI maps to nominal "
                f"{nominal[0]}x{nominal[1]} at 72 DPI: adjust DPI/size"
            )

    if nominal is None:
        result["notes"].append(
            f"{width}x{height} is not a standard size "
            f"(dpi={dpi if dpi else 'unknown'})"
        )
        return result

    result["nominal"] = f"{nominal[0]}x{nominal[1]}"
    result["kind"] = kind
    if (width, height) != nominal and not result["notes"]:
        result["notes"].append(
            f"{width}x{height} within {PX_TOLERANCE}px of nominal "
            f"{result['nominal']}: trim to nominal"
        )

    if kind == "display" and result["bytes"] >= MAX_DISPLAY_BYTES:
        result["notes"].append(
            f"{result['bytes'] / 1024:.1f} KB exceeds the 150 KB "
            "display limit: compress"
        )
        return result

    result["ok"] = True
    return result


def collect(paths):
    files = []
    for path in paths:
        if os.path.isdir(path):
            for name in sorted(os.listdir(path)):
                full = os.path.join(path, name)
                if os.path.isfile(full) and \
                        os.path.splitext(name)[1].lower() in IMAGE_EXTS:
                    files.append(full)
        else:
            files.append(path)
    return files


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        prog="banner-qa",
        description="Validate advertising banners: size, DPI and weight.",
    )
    parser.add_argument("paths", nargs="+", help="image files or folders")
    parser.add_argument("--json", action="store_true",
                        help="print results as JSON")
    args = parser.parse_args(argv)

    results = [check_file(p) for p in collect(args.paths)]
    if args.json:
        print(json.dumps(results, indent=2))
    else:
        for r in results:
            status = "OK  " if r["ok"] else "FAIL"
            size = (f"{r['width']}x{r['height']}"
                    if r["width"] else "unreadable")
            print(f"[{status}] {r['file']}  {size}  "
                  f"dpi={r['dpi'] or '-'}  {r['bytes'] / 1024:.1f} KB"
                  + (f"  -> {r['nominal']} ({r['kind']})"
                     if r["nominal"] else ""))
            for note in r["notes"]:
                print(f"       {note}")
        passed = sum(1 for r in results if r["ok"])
        print(f"\n{passed}/{len(results)} passed")
    return 0 if all(r["ok"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
