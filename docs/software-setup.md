# Software to set up before any Rhino work

Rhino 8 for **Mac**. Checked 2026-12-03. Most footwear-specific and lattice software is Windows-only, so V2 uses Rhino 8's own tools plus a few Grasshopper add-ons.

## Install (needed)
| # | What | Why | How |
|---|---|---|---|
| 1 | **Rhino 8, latest service release** | ShrinkWrap, SubD and Cycles render all improve in updates | Rhino → Check for Updates |
| 2 | **RhinoMCP plugin** (you have it) | How Claude drives Rhino | In Rhino run `mcpstart` each session |
| 3 | **Bambu Studio, latest** | X2D profile, TPU profiles, slicing time and grams, Cut tool with connectors as a fallback | bambulab.com/en/download/studio |
| 4 | **Weaverbird** (Grasshopper) | Thickens a mesh into a frame with rounded openings: the soft hex mesh for collar, tongue, caps and the pod shell | Rhino: `PackageManager` → search Weaverbird → Install → restart. Mac install is sometimes flaky; if its tab doesn't show, tell me |
| 5 | **Pufferfish** (Grasshopper) | Smooth blends and tweens between curves and surfaces (graded hex sizes, morphing toe to heel) | `PackageManager` → Pufferfish |
| 6 | **A US size 9 shoe last** (3D model) | The inside shape every part is built around. Without it we're guessing the foot | I'll find free STL lasts once you confirm men's or women's 9 |
| 7 | **Python packages** trimesh, manifold3d, numpy, pillow | Checking watertightness, measuring, splitting parts and reading Veruzka's 3MF outside Rhino | I can run `pip3 install --user trimesh manifold3d numpy pillow` if you OK it |

## Already built into Rhino 8 for Mac (nothing to install)
- **SubD:** smooth one-piece forms (v1's lesson).
- **ShrinkWrap:** fuses lattice + shell into one watertight mesh.
- **Kangaroo 2:** relaxing hex grids on curved surfaces.
- **Rhino Render (Cycles) with HDRI environments:** material renders every round, scriptable through MCP. Good enough; KeyShot is optional.

## Optional
| What | Verdict |
|---|---|
| **KeyShot Studio** + its Rhino 8 Mac plugin | Better-looking renders, paid. Only if you already have a licence (education?). Not needed for printing |
| **DendroGH** (`0.9.1-alpha`, OpenVDB volumetric modeling) | **Installed** via `yak` (2026-12-03). Smooth volumetric unions for organic cages |
| **Nautilus** (`2.2.1.0`, field-driven graded patterns) | **Installed** via `yak` (2026-12-03). Graded hex/stretched cells on curved surfaces |
| **`build123d`** (`0.13.0` in `Shoe V2/.venv`) | **Installed** via `uv` (2026-12-03). Exact parametric B-Rep CAD for pod tray, snap lid, and joints |

## Skip (and why)
| What | Why |
|---|---|
| RhinoShoe | Last release was for Rhino 5; reported discontinued |
| Shoemaster, Romans CAD, Jevero, xShoe4Rhino | Windows only, expensive, and weeks to learn |
| nTop | Officially does not support macOS or Apple hardware |
| Intralattice | No working Rhino 8 Mac install found |
| Crystallon | Mac version stuck at 1.0 ("2.0 for Mac coming soon"). Hex we can do with Weaverbird |

## Sources
- RhinoShoe 2.0 for Rhino 5: https://blog.rhino3d.com/2013/06/rhinoshoe-20-for-rhino-5.html
- Footwear plug-in Windows listings: https://www2.food4rhino.com/en/node/3272 , https://food4rhino.com/en/app/jevero
- nTop OS support: https://docs.ntop.com/help-articles/access-and-installation/system-requirements/what-operating-systems-does-ntop-support
- Crystallon: https://food4rhino.com/en/app/crystallon
- Intralattice: https://github.com/dnkrtz/intralattice
- Package Manager: https://developer.rhino3d.com/guides/yak/installing-and-managing-packages/
- Rhino 8 plug-in compatibility list: https://wiki.mcneel.com/rhino/8/plugins
- Dendro Mac beta: https://discourse.mcneel.com/t/dendro-for-mac-beta/190038
- KeyShot for Rhino: https://keyshot.com/integrations/keyshot-for-rhino
