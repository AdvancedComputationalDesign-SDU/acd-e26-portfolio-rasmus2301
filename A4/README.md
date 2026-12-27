# Assignment 4: Parametric Structural Canopy Documentation

![Complete canopy](images/canopy_complete.png)

*Complete canopy: heightmap roof (2 to 6 units high), 72 quad panels and three branching supports. Southwest Isometric view, Ghosted display mode, angle = 30 deg, seedd = 7.*

## Table of Contents

- [Pseudo-Code](#pseudo-code)
- [Technical Explanation](#technical-explanation)
- [Design Variations](#design-variations)
- [Challenges and Solutions](#challenges-and-solutions)
  - [Development Record](#development-record)
- [References and AI Acknowledgments](#references-and-ai-acknowledgments)
  - [AI Assistance Record](#ai-assistance-record)

---

## Pseudo-Code

### Overview of the Grasshopper definition

The definition `parametric_canopy.gh` has three Python 3 Script components:

```
[sliders] -> Generate Surface --surface--> Generate Panels   -> panel_surfaces
                              \
                               --surface--> Generate Supports -> support_curves, contact_points
[3 Construct Point -> Merge] -> roots ----/
```

Both Generate Panels and Generate Supports read the same roof `surface`. The supports attach directly to that surface, so no extra wire between Panels and Supports is needed (the optional `contact_points` / `attachment_targets` ports were removed). Unused inputs were removed: in Grasshopper an input with no data makes the component malfunction.

To reproduce: open `parametric_canopy.gh` in Rhino 8 Grasshopper, set the sliders to the values in the [parameter table](#parameter-tables), turn off the preview of Generate Surface, and use the Front view (comparison) or Southwest Isometric + rendered (complete canopy).

#### Generate Surface (`surface_generation.py`)

- **Description:** builds the roof from a NumPy height field, reused from my A3 code with one change: the roof is lifted to `base_height` so there is space underneath.
- **Inputs:** `width`, `depth`, `uv_spacing`, `height_scale`, `base_height`.
- **Outputs:** `surface` (NURBS reference surface), `lifted_points` (for checking).
- **Assumptions:** the footprint starts at (0, 0); at least 4 samples per direction.

```
nx = round(width / uv_spacing) + 1, ny = round(depth / uv_spacing) + 1   (at least 4)
x, y = flat grid from (0, 0) to (width, depth)
field = sin(2*pi*x / width) * sin(pi*y / depth)          # values from -1 to 1
z = base_height + height_scale * field                   # elevation in model units
lifted points = (x, y, z) for every sample, x first then y
surface = rs.AddSrfPtGrid((nx, ny), lifted points)
print one check sample: x = width/4, y = depth/2 -> expected z = base_height + height_scale
```

#### Generate Panels (`adaptive_panelization.py`)

- **Description:** my A3 adaptive panelization, reused almost unchanged (new header, an empty `attachment_targets`, and a removed debug print).
- **Inputs:** `surface`, `u_count`, `v_count`, `pass_limit`, `fit_tolerance`.
- **Outputs:** `panel_surfaces`, `panel_errors`, `attachment_targets` (empty).
- **Assumptions:** UV values are fractions from 0 to 1 and are converted to the surface domain.

```
grid = regular u_count x v_count fractions
layout = build_layout(surface, grid)          # one rs.AddSrfPt quad per cell, gap at area centroid
repeat up to pass_limit times:
    stop if every gap <= fit_tolerance
    for every U strip and V strip: score = sum(area * max(0, gap - fit_tolerance))
    winner = highest score (tie-break: wider strip, then U before V, then lower index)
    insert the midpoint of the winner's interval, rebuild the layout
output panel surfaces and gaps
```

#### Generate Supports (`branching_supports.py`) - uses the `Branch` class

- **Description:** recursive 3D branching columns that grow from ground points and attach to the underside of the roof.
- **Inputs:** `surface`, `roots` (List Access), `length`, `angle`, `max_depth`, `seed`.
- **Outputs:** `support_curves`, `contact_points`.
- **Assumptions:** roots lie on the ground (z = 0) inside the footprint; constants `LENGTH_SCALE = 0.7`, `CONTACT_TOLERANCE = 0.01`, `RAY_LENGTH = 100`, `MIN_UPWARD = 0.2`.

```
class Branch:                                     
    remembers: start, direction (unit), length, depth, end, status, gap

    decide(surface, max_depth, angle, rng):
        Rule 1: if the segment itself hits the roof -> end = hit point, status = attached, no children
        Rule 2: if depth >= max_depth -> extend along direction (up to RAY_LENGTH)
                    hit  -> end = hit point, status = attached
                    none -> status = missed (heading leaves the roof footprint)
                    no children
        Rule 3: otherwise status = split
                    twist = rng.uniform(0, 360)  (seeded)
                    axis = a vector perpendicular to direction, rotated by twist
                    two children: direction rotated +angle and -angle around axis
                    (if a child points too far down, push it upward)
                    child length = length * 0.7, child depth = depth + 1, child start = this end

    attach(hit): end = hit, gap = distance(hit, closest point on roof)

grow_support(branch):                             # recursion
    store branch
    for child in branch.decide(...): grow_support(child)

for each root: grow_support(Branch(root, straight up, length, depth 0))
support_curves = lines from start to end of every branch
contact_points = ends of all attached branches
print branches, attached, missed, largest gap, and one traced instance
```

---

## Technical Explanation

1. **Heightmap Generation**
   - `field = sin(2*pi*x / width) * sin(pi*y / depth)` gives one full wave along x (a hill around x = 15 and a valley around x = 45) and half a wave along y, so the field is 0 along all four edges. `height_scale` controls how far the roof rises and falls, `width` and `depth` set the size of each wave.
2. **Point Grid Creation**
   - With width 60, depth 40 and `uv_spacing` 1.0, NumPy `linspace` + `meshgrid` lay out 61 x 41 = 2501 samples evenly across the footprint.
3. **Point Grid Manipulation**
   - Each field value becomes an elevation with `z = base_height + height_scale * field`, so the roof ranges from 4 - 2 = 2 to 4 + 2 = 6 units. Check sample at (15, 20): both sine terms are 1, so the expected elevation is 4 + 2 * 1 = 6.000. The printed lifted point was `x=15.00, y=20.00, z=6.000 (expected 6.000)`.
4. **Surface Construction**
   - `rs.AddSrfPtGrid((61, 41), points)` interpolates one NURBS surface through the lifted points, ordered x first and then y.
5. **Tessellation**
   - The A3 rule starts from a 3 x 2 quad grid and inserts one U or V line per pass where `area x excess gap` is highest, until every panel is within 0.10 units. It produced the same result as in A3: 12 passes, 72 quads, 0 over tolerance and a largest gap of 0.0846. Lifting the roof by 4 units moved it but did not change its shape, so the fit stayed the same. (The order inside two near-tied pairs flipped compared with A3, for example V = 0.375 before 0.625, which comes from tiny floating-point differences.) The panels are only used for display; the supports read the reference surface.
6. **Support Structure Generation**
   - Three roots on the ground at (12, 12, 0), (30, 28, 0) and (48, 12, 0) start vertical trunks of length 1.5. The roof above them is at about 5.5, 4.0 and 2.5 units, so each tree has a different amount of space. Each branch splits into two children tilted +/- `angle` in a plane that is randomly twisted (seeded with `seed`), and each generation is 70% shorter. A branch stops when it touches the roof (Rule 1), or when it reaches `max_depth`, where it extends along its heading until it meets the roof (Rule 2). If that extension never meets the roof, the tip is marked as missed. Contact is checked with `rs.CurveSurfaceIntersection`, and the gap is measured as the distance from the tip to the closest point on the roof.

### Tracing one `Branch` instance

From the 30 deg run, the first attached tip printed:

```
depth 3 | start (29.83, 29.04, 2.87) | end (29.54, 29.65, 4.07) | length 0.51 | status attached | gap 0.0000
```

- **State:** a depth-3 (last generation) branch starting at (29.83, 29.04, 2.87), with nominal length 1.5 x 0.7^3 = 0.51.
- **Decision:** its own 0.51 length did not reach the roof (Rule 1 failed), and it was at `max_depth`, so Rule 2 extended it along its heading. It met the roof at (29.54, 29.65, 4.07), about 1.38 units from its start, and its status became `attached`.
- **Check:** at x = 29.54, y = 29.65 the roof formula gives z = 4 + 2 * sin(2*pi*29.54/60) * sin(pi*29.65/40) = about 4.07, which matches the end point. The measured gap is 0.0000, well below the 0.01 tolerance.
- **Where it shows:** it is one of the tips of the middle tree (root at (30, 28)), visible in the close-up below.

---

## Design Variations

### Parameter Tables

| Design | Height scale | Base height | Grid divisions | Branch length | Branch angle | Depth | Seed | Parameter being compared |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| A | 2.0 | 4.0 | 3 x 2 start, 12 passes, 72 quads | 1.5 (x0.7 per level) | 30 deg | 3 | 7 | Branch angle (reference) |
| B | 2.0 | 4.0 | 3 x 2 start, 12 passes, 72 quads | 1.5 (x0.7 per level) | 45 deg | 3 | 7 | Branch angle (comparison) |

Fixed for both: width 60, depth 40, uv_spacing 1.0, fit_tolerance 0.10, roots (12, 12, 0), (30, 28, 0), (48, 12, 0), contact tolerance 0.01, Front view.

| Run | Branches | Attached tips | Missed tips | Largest contact gap |
| --- | --- | --- | --- | --- |
| A (30 deg) | 37 | 20 | 0 | 0.000000 |
| B (45 deg) | 37 | 19 | 1 | 0.000000 |

1. **Variation A - reference**

   ![Canopy A, angle 30](images/canopy_A_angle30.png)

   *Front view, angle 30 deg, seed 7. 37 branches, all 20 tips attached to the roof.*

   A full binary tree to depth 3 has 1 + 2 + 4 + 8 = 15 branches, so three roots would give 45. The run has 37, so 8 branches were never created. This fits one tree stopping a generation early: under the valley the roof is only about 2.5 units high, so its four depth-2 branches already touch the roof (Rule 1) and do not split. That gives 2 x 8 + 4 = 20 tips, which matches. 

2. **Variation B - comparison**

   ![Canopy B, angle 45](images/canopy_B_angle45.png)

   *Front view, angle 45 deg, seed 7. 37 branches, 19 tips attached, 1 missed.*

   Only `angle` changed. The branch count stayed at 37, so the same branches split or stopped early, but the wider angle spreads the tips further apart. One terminal branch now points out past the edge of the roof, so its extension never meets the surface and it is marked as missed (Rule 2). The other 19 contacts are exact (gap 0.000000). The left tree is still the widest and the miss is located on the left one.

### Terminal contact

![Contact detail](images/contact_detail.png)

*Close-up of the traced tip from Variation A. Target: the roof reference surface.
---

## Challenges and Solutions

- **Challenge:** the Generate Panels component ran but printed nothing and showed no error.
  - **Solution:** the unused `contact_points` input had no wire. In Grasshopper an input without data makes the component run zero times. I removed it, and for the same reason removed `program_volumes` and `attachment_targets` on Generate Supports.
- **Challenge:** Generate Surface turned red with `name 'base_height' is not defined`.
  - **Solution:** the code used `base_height`, but the component had no such input. I added the input with the + button, renamed it and connected a slider.
- **Challenge:** Generate Panels only gave 0 passes even with `pass_limit` set.
  - **Solution:** a leftover slider with the value 0.2 was wired to `pass_limit`, and `int(0.2)` is 0. I deleted it and connected the integer slider set to 12.
- **Challenge:** in the isometric view the roof hid the supports, and 2501 lifted points covered everything.
  - **Solution:** I turned off the preview of Generate Surface and used the Ghosted display mode for the complete view, and the Front view for the comparison.

### Development Record

- **Intention and prediction:** I wanted to combine my A3 roof and panels with recursive supports that adapt to the roof height above each root. I expected the tree under the valley to stop earliest, and a wider angle to spread the tips and possibly make some miss the roof.
- **Meaningful revision:** to make room for supports, I changed the A3 elevation rule from `z = height_scale * field` to `z = base_height + height_scale * field` and added `base_height` as an input. Before, the roof edges sat on the ground (z = 0); after, the roof ranges from 2 to 6 units and the supports have space to grow. See commit "Generate Surface: A3 height field lifted to base height".
- **Checks:**
  - Height sample: expected 6.000 at (15, 20), observed 6.000.
  - Panels: 3 x 2 with pass_limit 12 gave 72 quads and a largest gap of 0.0846, the same as A3, as expected because lifting does not change the shape.
  - Branch count: 37 instead of the full 45, consistent with one tree attaching one generation early (20 tips = 2 x 8 + 4).
  - Contact: the traced tip's end z (4.07) matches the roof formula at its x and y, and every contact gap is 0.000000, below the 0.01 tolerance.
- **Study conclusion:** changing only the branch angle from 30 to 45 deg kept the branching structure (37 branches) but spread the tips wider, so one tip missed the roof. I selected 30 deg because every tip attaches while the supports still spread enough to carry a wide part of the roof. 
- **Learning and limitations:** What a class adds compared with A2 (each branch carries its own state and decision), how the recursion still works the same way, how field values become elevations, and why unconnected Grasshopper inputs stop a component. Limitations: contacts are only on the reference surface, not on panel edges or vertices; missed tips are kept rather than pruned; the supports have no thickness. 

---

## References and AI Acknowledgments

- **Own earlier work:** my A2 recursive tree (branching and stopping logic) and my A3 `surface_generation.py` and `adaptive_panelization.py`.
- **Python for CAD:** rhinoscriptsyntax reference (`AddSrfPtGrid`, `AddSrfPt`, `CurveSurfaceIntersection`, `SurfaceClosestPoint`, `VectorRotate`, `VectorCrossProduct`), Rhino.Python guides.
- **Grasshopper:** Grasshopper Python scripting guide (inputs, List Access, outputs).
- **Python and NumPy:** Python tutorial on classes; NumPy `linspace`, `meshgrid`, `sin`.

### AI Assistance Record

#### Tools and Scope

- **Interface:** ClickUp Brain (AI assistant built into ClickUp). **Model:** Claude Opus 5.5 (as reported by the tool).
- **Dates:** 23 - 28 December 2026. **Mode:** Chat.
- **Purpose and affected parts:** Debugging Grasshopper wiring problems, advice on views and display modes, and structuring/setting up and correcting errors in this README (which were created by myself). 

#### Selected Interaction

**Debugging Generate Panels**
- **Request:** "nothing really happens when i try to run these codes in grasshopper" (with a screenshot of an empty output panel), followed by "nothing happens when i click run" and "i cant save it either".
- **Response:** the AI first suspected the code was not saved in the component, then found that the unconnected `contact_points` input made the component run zero times, and noticed a stray 0.2 slider wired to `pass_limit`.
- **Contribution:** wiring in `parametric_canopy.gh` (removed inputs, replaced slider). No code change.
- **Decision:** accepted. I removed the unused inputs on both Generate Panels and Generate Supports.
- **Check and learning:** after the fix the panel showed 12 passes and 72 quads, the same as A3. I learned that Grasshopper runs a component once per input item, so an empty input means zero runs.
