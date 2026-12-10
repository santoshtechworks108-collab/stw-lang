# Standalone build

Install project and build dependencies with `python -m pip install -e ".[build]"`,
then run `python scripts/build_installer.py`. PyInstaller writes the single-file
launcher to `dist/stw.exe` on Windows. The executable bundles Python and project
dependencies; it does not need a system Python installation to run STW Lang.

On Windows, install Inno Setup and ensure `ISCC.exe` is on `PATH`, then run
`python scripts/build_installer.py --inno` to create `dist/installer/stw-setup.exe`.
The launcher can offer to add its directory to the current user's PATH and, if
requested, install the official Python runtime for other Python applications.
Neither option changes machine-wide settings.
