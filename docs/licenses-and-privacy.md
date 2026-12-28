# Licenses and privacy

## Licenses
| Component | License |
|---|---|
| PyScript | Apache-2.0 |
| Pyodide, micropip | MPL-2.0 |
| pypdf | BSD-3-Clause |
| pypdfium2 | BSD-3-Clause / Apache-2.0, plus licenses of bundled dependencies |
| Pillow | MIT-CMU |
| ReportLab | BSD |
| cryptography | Apache-2.0 or BSD-3-Clause |
| PyMuPDF | AGPL-3.0, or a commercial license |
| mini-coi.js | MIT |
| Lato, Red Hat Text fonts | SIL Open Font License |

PDF Desk is licensed under AGPL-3.0 ([LICENSE](../LICENSE)), which suits its use of PyMuPDF. The site footer links to the source. If you host a changed copy, point that link at your own source. This is not legal advice.

## Privacy
- The code has no upload step. Files are read into browser memory and processed there.
- The site does download code and fonts from pyscript.net, jsDelivr, PyPI's file host and Google Fonts. Those services can see your IP address and browser details.
- The only thing saved by the app is your theme choice, in `localStorage`. The browser also caches downloaded files.
- To check for yourself: open the developer tools Network tab, run a tool, and look for any request that sends your file.
