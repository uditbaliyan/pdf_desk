# Images to PDF

## What it does
Turns JPG and PNG files into one PDF, one image per page. Output: `images.pdf`.

## How it works
`images_to_pdf()` uses Pillow, applies camera rotation (EXIF) and puts transparent areas on white.

## Limits
Total 50 MB. One pixel becomes one point, so large photos make very large pages. Pillow re-encodes the images.

## Errors
- "This isn't an image we can read": the file is damaged or another format.
- "Oops, something didn't work": open the browser console for details.
