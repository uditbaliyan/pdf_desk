# Add a tool

Example (simplified): a tool that rotates every page.

1. `app/tools.py`: write the operation. Take bytes, return bytes, raise `Problem` for messages the user should see.
```python
def rotate_all(data, turn="90"):
    return arrange(data, [(i, int(turn)) for i in range(page_count(data))])
```
2. `app/registry.py`: add an entry to `TOOLS`. The key becomes the page address.
```python
    "rotate": ("Rotate PDF", "Turn every page.", "Rotate PDF", [
        ("turn", "Degrees clockwise", ["90", "180", "270"], None)]),
```
3. `app/main.py`: in `run()`, add this before the final `else`. A tool whose function has the same name as its key only needs an `OUTPUT` entry. Also add the key to `GROUPS` in `registry.py`.
```python
    elif tool == "rotate":
        publish(tool, tools.rotate_all(data, **options), "rotated.pdf")
```
4. If the tool needs an extra package, add it to `NEEDS`. Pin its version in `PINS`. Import it inside the function in `tools.py`.
5. Add the key to `MANY` if it takes several files, or `PAGED` if it shows page cards.
6. A new Python file must also be listed in `pyscript.toml`.
7. Run `python build.py`, add a test, run `pytest`, then try it in a browser.
8. Add a page in `docs/tools/`.
