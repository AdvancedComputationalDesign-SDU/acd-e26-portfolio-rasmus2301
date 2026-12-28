# Assignment 3: Adaptive Surface Panelization

A heightmap-driven NURBS surface (one hill and one valley) is covered with NURBS quads. Each pass scores every U and V strip by how badly its panels fit and inserts one grid line through the middle of the worst strip, until every panel meets the fit tolerance. Two starting grids are compared: a 1x1 quad and a 3x2 grid.

## Run Instructions

[Download my Grasshopper definition](adaptive_panelization.gh)

1. Open Rhino 8, type `Grasshopper`, and open `adaptive_panelization.gh` 
2. The definition has two Python 3 Script components:
   - **Heightmap to Surface** (`surface_generation.py`) reads `width`, `depth`, `uv_spacing` and `height_scale` and outputs the reference `surface` and the `lifted_points`.
   - **Surface to Panels** (`adaptive_panelization.py`) reads that `surface` plus `u_count`, `v_count`, `pass_limit` and `fit_tolerance`, and outputs `panel_surfaces` and `panel_errors`.
3. `panel_errors` drives the Gradient (L0 = 0, L1 = `color_limit` = 0.5) and the Custom Preview colours the panels. The previews of both Python components are turned off for the coloured views.
4. To reproduce a run, set the `panels_u` and `panels_v` sliders (wired to `u_count` and `v_count`) to **1x1** or **3x2**, keep `fit_tolerance` = 0.10, and set `pass_limit` to 0, 2, 4, 8 or 16.
5. Images were captured from the saved named view `comparison` with `ViewCaptureToFile` at the same size.

The code in the two `.py` files is identical to the code inside the two components.

## Algorithm

**Heightmap and surface: `build_surface` (`surface_generation.py`)**

```
nx = round(width / uv_spacing) + 1, ny = round(depth / uv_spacing) + 1   (at least 4 each)
x, y = flat grid from (0, 0) to (width, depth) with NumPy linspace + meshgrid
z = height_scale * sin(2*pi*x / width) * sin(pi*y / depth)   -> hill at x = width/4, valley at x = 3*width/4, z = 0 on all edges
lifted points = (x, y, z) for every sample, ordered x first then y
surface = rs.AddSrfPtGrid((nx, ny), lifted points)
```

**Panels and fit: `build_layout` (`adaptive_panelization.py`)**

```
convert grid u, v values (0..1) to the surface's parameter domain
for each U interval i and V interval j:
    corners = surface points at (u_i, v_j), (u_i+1, v_j), (u_i+1, v_j+1), (u_i, v_j+1)   (cyclic order)
    panel   = rs.AddSrfPt(corners)
    centroid = rs.SurfaceAreaCentroid(panel)
    gap  = distance from centroid to its closest point on the reference surface
    area = rs.SurfaceArea(panel)
    store {i, j, surface_id, area, gap}
```

**Strip score: `score_strip`**

```
score = sum over the strip's panels of  area x max(0, gap - fit_tolerance)
```

Panels at or below the tolerance contribute nothing. The score favours strips with large panel areas that miss the surface by a lot, so big, badly fitting regions are refined first, and strips that already fit are left alone.

**Strip selection: `insert_division` and the main loop**

```
for pass in range(pass_limit):
    if every gap <= fit_tolerance: stop
    score every U strip (panels with the same i) and every V strip (panels with the same j)
    winner = highest score; tie-break: wider interval, then U before V, then lower index
    if winner score <= 0: stop
    insert the midpoint of the winner's interval into the sorted U or V list (endpoints kept)
    rebuild and remeasure all panels on the same reference surface
```

**One decision (3 x 2, fit_tolerance = 0.10, pass 1)**

- U values: [0, 0.333, 0.667, 1], V values: [0, 0.5, 1], so 6 panels of about 20 x 20 units.
- U strip 0 (x from 0 to 20, over the hill) holds two panels: (i=0, j=0) with area 401.4 and gap 0.7878, and (i=0, j=1) with area 401.4 and gap 0.7878.
- Score = 2 x 401.4 x (0.7878 - 0.10) ~ **552.1658**, the highest score.
- Inserted value: midpoint of 0 and 0.333, so **U = 0.1667**. The new U list is [0, 0.1667, 0.333, 0.667, 1]: still sorted, both endpoints kept, and one more column, so 6 quads become 8.

## Settings

| Setting | Value |
| --- | --- |
| Height field, amplitude and XY footprint | z = 2 * sin(2*pi*x / 60) * sin(pi*y / 40); amplitude 2.0; footprint 60 x 40 |
| Source point spacing and resulting sample counts | uv_spacing = 1.0, giving 61 x 41 lifted points |
| Starting U and V quad counts for each run | Run 1: 1 x 1. Run 2: 3 x 2 |
| Fit tolerance (model units) | 0.10 |
| Grasshopper gradient bounds | L0 = 0, L1 = 0.5 (`color_limit`), fixed for all views |
| Strip ranking and tie-break | Highest area x excess gap; ties: wider interval, then U before V, then lower index |

## Comparison

Same reference surface, scoring rule, tolerance, viewpoint and colour scale for every image.

### Starting grid 1 x 1

| Pass limit | Passes completed | Quad count | Panels over tolerance | Largest sampled gap |
| --- | --- | --- | --- | --- |
| 0 | 0 | 1 | 0 | 0.0000 |
| 2 | 0 | 1 | 0 | 0.0000 |
| 4 | 0 | 1 | 0 | 0.0000 |

![1 x 1 at pass 0 (same layout at every pass limit)](images/1x1_pass00.png)

*1 x 1: refinement stops before the first pass. The four corners lie on the surface edges where z = 0, so the quad is flat at z = 0. Its centroid (30, 20, 0) falls exactly on the zero line between the hill and the valley, where the surface also has z = 0, so the sampled gap is 0 even though the panel misses the hill and the valley by about 2 units. The same layout appears at every pass limit, therefor there is only one picture*

### Starting grid 3 x 2

| Pass limit | Passes completed | Quad count | Panels over tolerance | Largest sampled gap |
| --- | --- | --- | --- | --- |
| 0 | 0 | 6 | 4 | 0.7878 |
| 2 | 2 | 10 | 8 | 0.5460 |
| 4 | 4 | 20 | 12 | 0.3710 |
| 8 | 8 | 42 | 16 | 0.1447 |
| 16 | 12 (stopped: all panels within tolerance) | 72 | 0 | 0.0846 |

![3 x 2 at pass 0](images/3x2_pass00.png)

*Pass 0: the columns over the hill and the valley are over tolerance (4 panels). The middle column's centroids lie on the zero line, so it fits.*

![3 x 2 at pass 2](images/3x2_pass02.png)

*Pass 2: U = 0.1667 and U = 0.8333 split the hill and valley columns (score 552.247 each).*

![3 x 2 at pass 4](images/3x2_pass04.png)

*Pass 4: the rule switches to V (V = 0.25 and V = 0.75, score 248.532), refining towards the front and back edges.*

![3 x 2 at pass 8](images/3x2_pass08.png)

*Pass 8: V = 0.625, 0.375 and U = 0.25, 0.75 refine around the hill and valley. The largest gap drops to 0.1447.*

![3 x 2 at pass 12, the final layout with pass_limit 16](images/3x2_pass16.png)

*Pass limit 16: refinement stopped after 12 passes because every panel was within 0.10. The last two lines (V = 0.5625 and 0.4375) only had a score of 0.024.*

**Discussion.** The starting grid decided everything. In the 1 x 1 grid, the only sample point landed on the zero line, so the rule never saw the hill or the valley and inserted nothing. In the 3 x 2 grid, the panel centroids landed on the slopes, so the rule found the bad fit immediately. It refined U first, because the hill and valley lie along x, and then V. Because the surface is mirror-symmetric, every decision came in pairs with equal scores (to three decimals). The largest gap fell steadily (0.79 -> 0.55 -> 0.37 -> 0.14 -> 0.08), but the number of panels over tolerance rose from 4 to 16 before dropping to 0, because splitting a bad panel often creates several panels that are still slightly too far off. The cost grew fast at the end: going from 54 to 72 panels fixed an excess score of only 0.024.

**Which layout I would keep:** The 3 x 2 result after 12 passes (72 quads), because it is the first layout where every panel meets the 0.10 tolerance. If fewer panels mattered more than the strict tolerance, the pass 8 layout (42 quads, largest gap 0.145) would be a reasonable compromise.

## Development Record

- **Prediction.** I expected the coarse layout to fit worst over the top of the hill and the bottom of the valley, where the surface bends most, and best along the flat edges.
- **Checks.**
  - *Height-to-Z sample:* the check point (x = 15, y = 20) is a quarter of the width and the middle of the depth, so z should equal height_scale = 2.0. The `out` panel printed `z=2.000`.
  - *Coarse quad count:* 3 x 2 with pass_limit 0 gave `Quads: 6`. Four U values and three V values give 3 x 2 cells.
  - *Strip decision:* the first insert was `U = 0.1667 (strip 0, score 552.247)`, the midpoint of [0, 0.333]. The U list stayed sorted with both endpoints, and the quad count went from 6 to 8 (one new column of 2 panels), then 10 after U = 0.8333.
- **Conclusion.** I would keep the 3 x 2 layout after 12 passes (72 quads). It is the only layout where every panel meets the 0.10 tolerance, with a largest sampled gap of 0.0846. If the tolerance were less strict, the layout after 8 passes (42 quads, largest gap 0.1447) would be a reasonable compromise, because the last four lines cost 30 extra panels for a fairly small improvement. The final two lines only had a score of 0.024, so they added 18 panels to fix a very small excess.

I learned how a scoring rule can turn a geometric measurement (the gap) into a decision about where to add a grid line, and why multiplying by area makes the rule refine large, badly fitting regions first. Because my surface is symmetric, the decisions came in mirrored pairs, first in U across the hill and valley and then in V. The 1 x 1 result taught me a biggest limitation: one sample per panel can miss a large error, because the single centroid landed exactly on the zero line and the rule thought a flat panel fitted a 2-unit hill. 

**Limitation.** The scores within each pair were equal to three decimals, so the order within a pair (for example V = 0.625 before V = 0.375) was decided by tiny floating-point differences rather than by the written tie-break. Rounding the scores before comparing them would make the tie-break apply as described.

## AI Assistance Record

### Tools and Scope

- **Interface:** ClickUp Brain (AI assistant built into ClickUp). **Model:** Claude Opus 5.5 (as reported by the tool).
- **Dates:** 1 - 3 December 2026. **Mode:** Chat.
- **Purpose:** Explaining the brief and the Grasshopper workflow, writing a function for "Heightmap to surface", interpreting my results, and reviewing this README.
- **Affected parts:** "Heightmap to surface" `.py` file, and the reviewing of this README, which I checked.

### Selected Interaction

**1. Function for heightmap**
- **Request:** "Can you help me develop a function that creates a wavy surface for the assignment"
- **Response:** z = height_scale * np.sin(2 * np.pi * x / width) * np.sin(np.pi * y / depth)
- **Contribution:** `def build_surface` in `Heightmap to surface`. 
- **Decision:** Accepted 

## References

- **Course materials:** Assignment 3 brief, starter files (`surface_generation.py`, `adaptive_panelization.py`) and the starter Grasshopper definition.
- **RhinoScriptSyntax documentation:** https://developer.rhino3d.com/api/rhinoscriptsyntax/ (`AddSrfPtGrid`, `AddSrfPt`, `EvaluateSurface`, `SurfaceDomain`, `SurfaceAreaCentroid`, `SurfaceClosestPoint`, `SurfaceArea`, `Distance`)
- **Grasshopper Python scripting guide:** https://developer.rhino3d.com/guides/scripting/scripting-gh-python/
- **NumPy documentation:** https://numpy.org/doc/stable/ (`linspace`, `meshgrid`, `sin`)
- **ClickUp Brain** (AI assistant, Claude Opus 5.5): see AI Assistance Record.
