# Testing

```bash
python -m venv .venv
source .venv/bin/activate    # Windows: .venv\Scripts\activate
pip install pypdf==7.4.2 reportlab==4.4.3 pypdfium2==5.16.1 pillow cryptography pymupdf pytest
pytest
```
- `tests/test_tools.py`: the PDF operations.
- `tests/test_main.py`: screen state, using stand-ins for the browser.

These run in desktop Python, not in Pyodide. There is no automated browser test or CI yet.

## Manual browser check
1. Load the site in a private window; wait for the "Getting ready" message to go.
2. Reload it.
3. Run each tool once and open the downloaded file.
4. Try a damaged file and a locked file.
5. Try Copy text, the theme button, and a phone-width window.
