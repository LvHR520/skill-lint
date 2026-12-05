---
name: pdf-kit
description: PDF tools: merge, split, rotate, and extract pages from any PDF.
---

# PDF kit

Three commands, one for each thing you might need to do to a PDF.

## Merge

Run `scripts/merge.py` with the files in order:

```
python scripts/merge.py a.pdf b.pdf -o merged.pdf
```

## Split

`scripts/split.py report.pdf --pages 1-3`

## Rotate

`scripts/rotate.py scan.pdf --degrees 90`