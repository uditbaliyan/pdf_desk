# Split PDF

## What it does
Saves selected pages as one PDF (`selected.pdf`), or saves several PDFs in `split.zip`: each run of selected pages, every page, or every N pages.

## How it works
`arrange()` for one PDF; `runs()` and `split()` for a ZIP. The source is parsed once.

## Limits
50 MB. Previews for the first 60 pages. Pages cannot yet be selected with the keyboard.

## Errors
- "Select at least one page" or "Keep or select at least one page".
- "Enter a number of 1 or more".
- "Oops, something didn't work": open the browser console for details.
