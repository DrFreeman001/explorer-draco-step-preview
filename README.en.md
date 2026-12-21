# explorer-draco-step-preview

*[Version française](README.md)*

Thumbnails and 3D preview of **Draco** (`.drc`), **STEP** (`.step`, `.stp`), **STL**, **OBJ**, **3MF**, **PLY**, **GLB/GLTF** and **AMF** files right in Windows File Explorer: folder icons and the preview pane (Alt+P), where the model can be rotated with the mouse.

![STEP, STL, OBJ, PLY, 3MF, GLB and Draco thumbnails in Windows Explorer](docs/images/explorer-preview.png)

![Preview pane: rotating with the mouse, then top, front, right and starting views (keys 1, 3, 6, 0) on a multi-colour Bambu project](docs/images/preview-en.webp)

- **Draco**: every face is drawn with OpenGL, Z up as in a slicer.
- **STEP**: read with OpenCascade, with part and face colours; glazing (polycarbonate, glass…) is see-through. Tested up to a 142 MB assembly (Rat Rig V-Core 4.1, 790 parts).
- **STL, OBJ, 3MF**: face colours (VisCAM and Magics binary STL), vertex colours (OBJ) and material colours (3MF); text or binary STL, even truncated; multi-part 3MF projects. Takes over PowerToys STL thumbnails and the Windows 3MF handler, restored on uninstall.
- **Slicer projects**: filament colours from Bambu Studio, OrcaSlicer and PrusaSlicer, per object, per part and multi-colour painting.
- **Views**: keys 0 to 6 as in slicers (1 top, 2 bottom, 3 front, 4 back, 5 left, 6 right, 0 or R starting view), after clicking in the model.
- **Measure**: press M, then click two points on the model: distance in millimetres, with its X, Y and Z offsets.
- **Dimensions**: size in millimetres and triangle count at the bottom of the preview pane.
- **Fresh thumbnails**: right-click a folder, "Refresh 3D thumbnails" ("Show more options" on Windows 11).
- **Isolated**: each preview runs in a separate low-integrity process with memory and time limits. A malicious or oversized file cannot hang Explorer.
- **Reversible**: per-user install, no administrator rights. The default app is never changed, and uninstalling restores the registry exactly.

Started alongside [dracoconv](https://github.com/DrFreeman001/dracoconv), the Draco converter for 3D-printing model collections.

## Installation

**Easiest:** download `explorer-draco-step-preview-<version>-setup.exe` from the [releases](https://github.com/DrFreeman001/explorer-draco-step-preview/releases/latest) and run it (about 56 MB, nothing else to install: Python and OpenCascade are included). Per-user install, no administrator rights; uninstall from "Installed apps", which restores the registry. The installer is not signed, so Windows SmartScreen may say "unknown publisher": "More info", then "Run anyway".

> **Uninstall Microsoft "3D Viewer" if it is present.** Microsoft no longer develops this Store app, and it keeps the preview pane for STL, OBJ and 3MF to itself: thumbnails are ours, but the preview stays its own. Settings → Apps → Installed apps → 3D Viewer → Uninstall, then restart Explorer. The installer tells you if it finds it.

**From source:** Windows 10 or 11 x64, Python 3.11 or newer, Microsoft C++ build tools (Visual Studio Build Tools, "Desktop development with C++" workload). From PowerShell:

```powershell
git clone https://github.com/DrFreeman001/explorer-draco-step-preview.git
cd explorer-draco-step-preview
py -m venv .venv
.venv\Scripts\python -m pip install -e .
.venv\Scripts\python windows\preview\configure.py
python -I windows\preview\fetch_occt.py     # once, for STEP: OpenCascade (about 140 MB) into third_party
.\windows\preview\build.ps1
.venv\Scripts\python windows\preview\register.py install
```

Then restart Explorer, or sign out. Without `fetch_occt.py`, only `.drc` files are handled.

Uninstall:

```powershell
.venv\Scripts\python windows\preview\register.py uninstall
```

To build the installer (Inno Setup 6 required): `.\windows\installer\build_installer.ps1`.

Keep the folder in place while the extension is installed: the registry points to it, and `windows\preview\build\registration.json` is used for an exact uninstall.

## Draco Viewer and navigation

Launch **Draco Viewer** from Start or, with the Python package, run `draco-viewer "part.3mf"` or `python -m explorer_preview.viewer_app`. Open, recent files and drag-and-drop use one window per file. ←/→ browse the folder in the same window. The pane’s ↗ button opens an independent snapshot of the stream: Explorer does not provide the path, so folder browsing and history are unavailable for this copy.

Left-drag to orbit; right-drag, middle-drag or Shift + left-drag to pan. Scroll to zoom towards the pointer. Double-click a surface to move the pivot. R, 0 or F reset the view; H toggles the controls. Both modes support views 1–6 and measurement with M. Draco point clouds render as points without surface measurement.

The information panel checks whether each edge belongs to two triangles after welding identical coordinates (up to 2 million faces and 6 million vertices). This does not detect self-intersections. Volume assumes consistent face orientation; masses assume a solid part (PLA 1.24, PETG 1.27, ASA 1.07 g/cm³).

## Limits

Add this section to `windows/preview/build/preview.ini` under the program folder, preserving `[helper]` and UTF-16 encoding. Close and reopen windows to change limits.

```ini
[limits]
previews=3
windows=4
reserveGiB=0
```

- `previews`: 1–3 panes; thumbnails run one at a time, do not use these slots and wait up to 3 s for their turn. Waiting panes retry every second without copying the stream before admission. `windows`: 1–8 standalone windows.
- One heavy load per session across all modes. `reserveGiB`: physical reserve in GiB (1–1024; 0 = 10% of RAM rounded down to whole GiB, minimum 2 GiB). 5 GiB of available commit is also required (3 GiB for the preview, 2 GiB of margin). Updates keep these settings. This is a startup check, not a permanent reservation.
- 64 MiB for Draco, 200 MiB otherwise; up to 20 million vertices and 30 million faces, memory permitting. STL and blocks with distinct face colors may need three vertices per triangle. Each Explorer job is limited to 3 GiB and four processes; 90 s for startup or thumbnail generation, not viewing.
- The keyboard works only after clicking in the model.
- Large STEP files are slow: about 50 s for 142 MB. The mesh is kept for at most one hour so the thumbnail and the preview do not read it twice.
- If Microsoft "3D Viewer" is installed, it keeps the preview pane for STL, OBJ and 3MF: a Store app wins over registry settings. Thumbnails stay ours. To get the preview too, uninstall 3D Viewer (see [Installation](#installation)).
- Cached thumbnails are not redrawn: Windows keeps them until the file changes or the cache is cleared (Disk Cleanup → Thumbnails).

Technical notes (French): [windows/preview/README.md](windows/preview/README.md). Measurements: [windows/preview/verification.md](windows/preview/verification.md).

## License

Apache-2.0. Third-party components: [THIRD-PARTY-NOTICES.md](THIRD-PARTY-NOTICES.md).
