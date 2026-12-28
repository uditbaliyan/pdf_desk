# Troubleshooting

Open the browser console first (usually F12).

| Problem | Likely cause and fix |
|---|---|
| "Getting ready" never goes away | slow or blocked connection to pyscript.net, jsDelivr or PyPI; reload, or try another network |
| "Unable to use `window` or `document`" | isolation headers are missing: check that `mini-coi.js` loads, use HTTPS or localhost, reload |
| "we couldn't start" | a start-up package failed to download; reload |
| `Can't find a pure Python 3 wheel` | the package has no build for this Pyodide version; check the pinned versions |
| Edits to tool titles or options do not show | run `python build.py` |
| A new Python file cannot be imported | add it to `pyscript.toml` |
| Tests fail on import | activate the virtual environment and install the packages in [testing](testing.md) |
