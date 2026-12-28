# PDF Desk documentation

PDF Desk is a static website of PDF tools. Python runs in your browser, so your files are processed on your device. There is no server code.

## Set up locally
You need Git, Python 3 and a current browser. The first load needs internet access.

```bash
git clone https://github.com/uditbaliyan/pdf_desk
cd pdf_desk
python -m http.server 8000
```
Open http://localhost:8000. Do not open `index.html` by double-clicking it: the service worker and Python files need a web server.

## Project map
| Path | Purpose |
|---|---|
| `app/registry.py` | list of tools and their options |
| `app/tools.py` | PDF operations: bytes in, bytes out |
| `app/main.py` | screen logic, runs in a web worker |
| `build.py` | writes the tool pages into `index.html` |
| `pyscript.toml` | Python files copied into the browser |
| `mini-coi.js` | service worker that adds headers |
| `assets/style.css` | styling |
| `tests/` | tests |

## Read next
- [Architecture and request flow](architecture.md)
- Tools: [Merge](tools/merge.md), [Split](tools/split.md), [Organize](tools/organize.md), [Images to PDF](tools/images.md), [Add watermark](tools/watermark.md), [Add page numbers](tools/numbers.md), [Protect](tools/protect.md), [Unlock](tools/unlock.md), [Rotate pages](tools/rotate.md), [Delete pages](tools/delete.md), [Extract pages](tools/extract.md), [Reverse pages](tools/reverse.md), [Crop pages](tools/crop.md), [Edit metadata](tools/metadata.md), [PDF to images](tools/tojpg.md), [Extract images](tools/extractimages.md), [Header and footer](tools/headerfooter.md), [Bates numbering](tools/bates.md), [Compare text](tools/compare.md), [Fill in a form](tools/fillform.md), [Flatten PDF](tools/flatten.md), [Add a signature](tools/sign.md), [Grayscale PDF](tools/grayscale.md), [Extract text](tools/text.md), [Compress](tools/compress.md)
- [Add a tool](add-a-tool.md)
- [Testing](testing.md), [Deployment](deployment.md), [Troubleshooting](troubleshooting.md)
- [Licenses and privacy](licenses-and-privacy.md)
- [Further reading](further-reading.md)
