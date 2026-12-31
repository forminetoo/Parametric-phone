# Parametric — Phone / Single-File Edition

[简体中文](README.cn.md) | English

> [!IMPORTANT]
> **Unofficial · Free & Open Source · Do Not Misrepresent as Commercial Software**
>
> - **Unofficial derivative**: This is a personal, modified and repackaged build based on `src/parametric` from the upstream `HeyPuter/everything` repository. It is **not affiliated with, authorized by, endorsed by, or in any way associated with Puter Technologies Inc., Dassault Systèmes (SolidWorks), or Siemens (Parasolid)**. Trademarks are mentioned only to describe compatibility and remain the property of their respective owners.
> - **Free and open source**: Released under **AGPL-3.0-only**. Anyone may freely use, modify and redistribute it. The software itself is **not sold, carries no exclusive license, and comes with no commercial support**. It is provided as-is, without warranty of any kind.
> - **No misrepresentation as commercial software**: It is **forbidden** to sell or market this software as a cracked, licensed, "green"/portable, or official version of SolidWorks or any other commercial CAD product, to conceal its open-source origin, to claim it as proprietary/self-developed, or to charge for the software itself. Any resulting liability for infringement, false advertising or platform violations rests solely with the person doing so. Only separate human services (deployment, customization, training, etc.) may be charged for, subject to AGPL-3.0 and the rules of any applicable platform.

Feature-based 3D CAD/CAM in the browser (constrained sketches, feature modeling, assemblies, sheet metal, weldments, surfaces, CAM, FEA, STEP/IGES/STL import and export), bundled into **a single HTML file you can double-click to open**, and optimized for touch screens on phones.

> **Source & license**: Derived from `src/parametric` of [HeyPuter/everything](https://github.com/heyputer/everything), published by Parametric contributors under the **GNU Affero General Public License v3.0 (AGPL-3.0-only)**. This distribution is a modified derivative and is likewise open source under AGPL-3.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE).
>
> **Why not MIT?** The root `LICENSE` of the upstream repository is MIT (Puter Technologies Inc.), which is why the GitHub repository page shows "MIT license". However, the `src/parametric/` subdirectory carries its own separate `AGPL-3.0-only` license file, and its `package.json` declares `"license": "AGPL-3.0-only"`. Since this project is based on that subdirectory, it follows the stricter AGPL-3.0-only terms.

---

## Quick Start

**Double-click `parametric-phoneV1.0.html`** and open it in a browser (Chrome / Edge / Safari). No Node.js installation, no local server, no internet connection and no account required.

- Fully self-contained single file: the main app, 5 Web Workers, and the 23 MB OpenCascade geometry kernel (WASM) are all inlined into one HTML file.
- On the start screen, click built-in examples such as `Mounting Bracket` / `Pipe Flange` to try it immediately.
- When deployed to an **https site** such as GitHub Pages, the browser gets a real origin and native local storage (OPFS) plus the file picker are enabled automatically for a fuller experience.

## Mobile Preview

<p align="center">
  <img src="mobile-screenshot.jpg" width="320" alt="Mobile view of the AS1_AP203_TEST STEP assembly">
</p>

*Photo of the phone UI with the `AS1_AP203_TEST` STEP assembly open, showing the compact title bar, denser ribbon, content-fitting property panel and bottom view switcher.*

## Changes Relative to Upstream

1. **Single-file bundling**: `build_single_html.py` post-processes the `dist/` output of `npm run build`, inlining WASM as `data:application/wasm;base64`, converting Workers to classic Blob Workers, and dynamic chunks to shared ESM Blobs, so the whole app runs from `file://`. **No TypeScript source files were modified.**
2. **Mobile / touch UI enhancements** (active only under `@media (max-width:760px)` / coarse pointers; desktop is unchanged): tighter title bar so the document name fits, denser toolbar, single-column start screen, safe-area insets and zoom prevention, a one-time gesture hint, and a content-fitting PropertyManager panel with a prominent collapse control so it does not cover the 3D model.
3. **Save exports STEP (`.step`) by default**: under `file://`, browsers block persistent local storage and the original save produces "Could not save". This build instead downloads a standard STEP file on save (opens directly in SolidWorks / Fusion / CATIA) with a friendly success notice; `Download Part File` in the menu still exports the re-editable `.parametric` format.

## Touch Controls

- **One-finger drag** to orbit, **two fingers** to zoom / pan.
- Bottom bar `Tree / Model / Drawing` switches views; the design tree slides up as a drawer from the bottom.
- The property panel shown while editing a feature shrinks to fit its content by default; tap **∨** at its top right to collapse to a minimum, or **×** to close.

## Saving & Opening

| Goal | Action | Format |
|---|---|---|
| Hand off to SolidWorks / other CAD | Click the floppy-disk **Save** | `.step` (STEP AP242, solid body) |
| Keep for later editing | Menu `Download Part File` | `.parametric` (full feature history) |
| Reopen a saved file | `Open from device` and pick a file | `.parametric` / `.step` / `.igs` / `.sldprt` |

> When opened via `file://`, the browser's opaque origin makes the OPFS local parts library unavailable and saving falls back to a file download; `Open from device` uses a generic `<input type=file>` and still reads local files normally. Deploying as an https site restores OPFS automatically.
>
> A STEP file imported into SolidWorks is an "imported body" without Parametric's feature history — symmetric with how this project reads `.sldprt` (imports the body only, not the feature history).

## Rebuild from Source

```bash
npm install
npm run build          # typecheck + license check + generate dist/
python build_single_html.py   # builds parametric-single.html from dist/, rename to parametric-phoneV1.0.html
```

`build_single_html.py` references artifacts under `dist/assets/` by filename; if upstream or dependency versions change the hashed filenames, update the filename constants at the top of the script accordingly.

## Third-Party Licenses & Replaceable Kernel

This software includes third-party components; full license texts are in [`licenses/`](licenses/) (see `THIRD_PARTY_NOTICES.txt` for the list).

The OpenCascade geometry kernel (`replicad-opencascadejs` 1.1.0) is **LGPL-2.1-only**, provided as a separate, replaceable WebAssembly module. To make replacement easy, the original `replicad_single-*.wasm` module is included under `kernel/`; you may replace it with your own build exposing the same interface and repackage.

## Directory Structure

```
parametric-phoneV1.0.html    <- single-file app (double-click to run, main deliverable; license/attribution notice embedded in <head>)
README.md                    <- GitHub home language selector (links to CN / EN)
README.cn.md / README.en.md  <- documentation (Chinese / English)
mobile-screenshot.jpg        <- mobile UI screenshot shown above
build_single_html.py         <- single-file bundling script
LICENSE / NOTICE             <- AGPL-3.0 license and modification/attribution notices
UPSTREAM_README.md           <- original upstream README
src/ public/ index.html      <- complete Corresponding Source (required by AGPL)
package.json / package-lock.json / tsconfig.json / vite.config.ts ... <- build configuration
tests/ tools/ dev/           <- tests (1017) and helper scripts
licenses/                    <- full texts of third-party licenses
kernel/                      <- replaceable OpenCascade WASM kernel
run_parametric.bat           <- one-click Windows local dev launcher (requires node_modules)
```
