# Troubleshooting

## Start with the exit code

- `0` means the requested operation completed and reconciliation, if used, is
  complete.
- `1` means the CSV and files were inspectable but one or more named findings
  need repair. Read the generated `report.html`.
- `2` means RectoReady could not make a trustworthy report. Follow the printed
  `Fix:` line and run again with a new output directory.

## Common input errors

### The output already exists

RectoReady never overwrites its manifest or artifacts. Choose another
`--output`/`--out` path or move the previous result. This also makes repeated
runs easy to compare.

### The manifest reports an unknown key

Correct the spelling or remove the key. Unknown keys fail fast because silently
ignoring `after_surafce`, for example, would produce the wrong physical plan.

### A filename must stay inside the capture root

Use a relative filename such as `camera-a/IMG_1001.pgm`. Do not use a drive,
leading slash, `..`, or a symlink that resolves outside `--capture-root`.

### The CSV header is rejected

Save UTF-8 CSV with the first row exactly `filename,shot_id`, in that order.
Every following row must have two non-empty values.

## Finding repairs

### RR101 or RR102

Open the planning `report.html` to identify the physical surface(s). For a
missing shot, capture it or add the existing file row. For a duplicate shot,
inspect both files and keep one intended mapping; RectoReady does not choose for
you.

### RR103 or RR105

Copy shot IDs and order from `shot-list.csv`. Do not renumber plan output by
hand, because extra captures affect later sequential IDs.

### RR104

One source filename can map to only one shot. Correct the mistaken row or keep
the distinct retake filename that belongs to the second shot.

### RR106 or RR107

Paths are resolved relative to `--capture-root`. Restore the missing regular
file or replace the zero-byte file. RectoReady checks size, not image decoding;
open the image in your normal viewer when visual quality matters.

## What RectoReady cannot diagnose

RectoReady does not detect blur, glare, poor crop, low resolution, wrong color,
unreadable image encodings, printed-page discontinuities, OCR errors, or an
incorrectly declared leaf structure. Those checks belong after structural
capture reconciliation.
