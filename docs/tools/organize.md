# Organize pages

## What it does
Moves, rotates and removes pages. Output: `organized.pdf`.

## How it works
`arrange()` copies the kept pages into a new PDF and rotates them.

## Limits
50 MB. Previews for the first 60 pages. Bookmarks and document title are lost.

## Errors
- "Keep or select at least one page": all pages were removed.
- "Oops, something didn't work": open the browser console for details.
