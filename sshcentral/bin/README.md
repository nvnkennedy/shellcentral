# sshcentral/bin

The bundled Windows app (`sshcentral-gui.zip`: the GUI built by PyInstaller
into a folder of its own, zipped) lives here in a published release, but it is
**not committed to the source repository** — it's a ~70 MB build artifact.

- In a `pip install sshcentral`, the zip is already inside the wheel. The first
  time it is wanted it is unpacked to `%LOCALAPPDATA%\SSH Central\app-<version>\`
  and later starts run it from there (`sshcentral/bundled.py`).
- To build it from a source checkout:

  ```bash
  python scripts/build_exe.py            # writes sshcentral/bin/sshcentral-gui.zip
  python -m build --wheel
  ```
