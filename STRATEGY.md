# Strategy — Draw the Cutest Puppy

## What the judge rewards (in order)

1. Cuteness at first glance — the puppy must read as adorable in under a
   second, before any detail is inspected.
2. Craft — composition, colour, detail.
3. Originality — a fresh, distinctive take, not a generic puppy picture.
4. Fit to the theme — clearly a cute puppy, drawn with code.

## Our answer

- **Face fills the frame, dead centre, eyes first.** The two huge glossy
  eyes are the largest, highest-contrast shapes in the image; everything
  else is arranged around them. A pairwise judge sees "aww" before it
  sees anything else.
- **Classic puppy signals, all at once, none competing.** Floppy ears,
  big eyes, shiny nose, tongue out, blush, tiny paws — the full puppy
  vocabulary in one calm, symmetric, front-facing pose. Symmetry keeps the
  first glance clean; asymmetry (tilt, props) would cost readability at
  thumbnail size.
- **Warm, limited palette.** Golden fur, cream muzzle/chest, caramel ears,
  peach background. Warm colours read as friendly and soft; the only cool
  accent is the dark eyes and nose, which is exactly where the gaze
  should land.
- **Small original touches.** A red heart and faint paw prints in the
  background, fur speckles on the head, a forehead tuft — details that
  reward a second look without cluttering the first.
- **No text in the image.** The brief says cuteness must be shown, not
  explained; a caption would spend pixels the puppy could use.

## Engineering

- Python 3 standard library only; the PNG encoder is written by hand
  (zlib + CRC chunks) because the grader sandbox has no imaging libraries.
- Deterministic: fixed RNG seed, no network, no time, no file reads —
  byte-identical output on every run (verified: same SHA-256 twice).
- Fast: ~2 s per run against a 60 s grader budget; output 118,553 bytes
  against a 1 MiB cap; 1024x1024 against a 1024x1024 cap.
- Output directory comes from `MAKEFUN_OUTPUT_DIR` (default `/output`);
  the program never chmods `/output` itself and writes `entry.png` as
  mode 0644.
