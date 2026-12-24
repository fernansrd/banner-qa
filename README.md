# banner-qa

A small command-line tool that validates advertising banners before they
are trafficked: dimensions, DPI and file weight, checked from the real
image metadata instead of the file name.

Built from a real creative-QA workflow: clients send display and social
artwork, and every piece has to match a nominal size, sit at 72 DPI and,
for display placements, weigh less than 150 KB. Checking that by hand is
slow and error-prone; `banner-qa` does it in one pass and says exactly
why a file fails.

## What it checks

- **Dimensions** against the standard sizes:
  - Display: 970×250, 300×600, 300×250, 160×600, 970×90, 728×90,
    550×480 (intro / fake cover), 320×50
  - Social: 1200×1200, 1080×1080, 1080×1920
  - An overshoot of 5–8 px is tolerated and flagged as "trim to nominal".
- **DPI** from the image metadata. High-DPI artwork is not rejected for
  its pixel count alone: if rescaling from its DPI to 72 DPI lands on a
  nominal size, it passes with a note to adjust DPI/size. Absurd DPI
  values that do not map to a nominal size do not rescue a file.
- **Weight**: display banners must be under 150 KB. Social sizes are
  exempt from the weight rule.

Every failure comes with the exact reason (real size, DPI, weight), so
the designer can fix it without guessing.

## Install

Requires Python 3.9+ and Pillow:

```bash
pip install Pillow
```

Then run the script directly, or copy `banner_qa.py` anywhere on your
PATH.

## Usage

```bash
# one or more files
python3 banner_qa.py banner-970x250.jpg banner-300x250.png

# a whole folder of creatives
python3 banner_qa.py creatives/

# machine-readable output for scripts and CI
python3 banner_qa.py --json creatives/
```

Example output:

```
[OK  ] creatives/970x250.jpg  970x250  dpi=72  84.2 KB  -> 970x250 (display)
[FAIL] creatives/300x250.png  300x250  dpi=72  412.6 KB  -> 300x250 (display)
       412.6 KB exceeds the 150 KB display limit: compress
[FAIL] creatives/hero.jpg  1234x777  dpi=72  96.0 KB
       1234x777 is not a standard size (dpi=72)

1/3 passed
```

Exit code is `0` when every file passes and `1` when any file fails, so
it drops cleanly into pre-delivery scripts and CI checks.

## License

MIT — see [LICENSE](LICENSE).
