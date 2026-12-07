# shellcentral/bin

The bundled Windows app (`shellcentral-gui.zip`: the GUI built by PyInstaller
into a folder of its own, zipped) lives here in a published release, but it is
**not committed to the source repository** — it's a ~70 MB build artifact.

- In a `pip install shellcentral`, the zip is already inside the wheel. The first
  time it is wanted it is unpacked to `%LOCALAPPDATA%\Shell Central\app-<version>\`
  and later starts run it from there (`shellcentral/bundled.py`).
- To build it from a source checkout:

  ```bash
  python scripts/build_exe.py            # writes shellcentral/bin/shellcentral-gui.zip
  python -m build --wheel
  ```
