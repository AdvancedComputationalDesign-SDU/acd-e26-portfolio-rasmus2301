# Assignment 2: A Wind-Blown Tree with an Attractor and an Obstacle

## Table of Contents

- [Pseudo-Code](#pseudo-code)
- [Technical Explanation](#technical-explanation)
- [Geometric Influences](#geometric-influences)
- [Parameters & Seeds](#parameters--seeds)
- [Appearance Mapping](#appearance-mapping)
- [Experiments](#experiments)
- [Challenges and Solutions](#challenges-and-solutions)
- [Development Record](#development-record)
- [AI Assistance Record](#ai-assistance-record)
- [References](#references)

## Pseudo-Code

**Intention:** Grow a simple binary tree recursively, then let two spatial rules change it: an attractor that pulls branches toward a point (like wind blowing a tree), and an obstacle that cuts off branches that would cross it, could maybe be compared to a building, but not exactly.

**Representation:** Planar (x, y) coordinates. Headings are in degrees, counterclockwise from +x (90 degrees points straight up). Depth counts upward from 0 at the trunk; `max_depth` is the highest included level. 

| Function | Inputs | Returns |
| --- | --- | --- |
| `generate_fractal` | start point, heading, length, depth, params, scene, rng | A new list of records, or `[]` if nothing is produced |
| `growth_rule` | start point, heading, length, depth, params, scene | `(angle, length)` after influence A |
| `accept_segment` | candidate LineString, depth, params, scene | `True` to keep, `False` to reject (influence B) |
| `build_design` (supplied) | params, scene | A fresh seeded run of `generate_fractal` |
| `draw_result` | axes, records, scene | Draws the tree, attractor and obstacle |

```
generate_fractal(start, angle, length, depth):
    # Base case / stopping conditions
    if depth > max_depth or length < min_length:
        return []

    # Influence A (only if influence_a_on): may change the heading
    angle, length = growth_rule(start, angle, length, depth)

    # Build one segment
    end = endpoint(start, angle, length)            # Shapely rotate + translate
    candidate = LineString([start, end])

    # Influence B (only if influence_b_on): may reject the segment
    if not accept_segment(candidate, depth):
        return []                                   # this branch and all its children stop

    records = [ {geometry: candidate, depth: depth} ]

    # Branching: two children inherit state from the parent
    child_length = length * length_scale
    for turn in (+branch_angle, -branch_angle):
        jitter = rng.uniform(-angle_jitter, +angle_jitter)
        records += generate_fractal(end, angle + turn + jitter,
                                    child_length, depth + 1)
    return records
```

```
growth_rule(start, angle, length):                  # Influence A: attractor
    if not influence_a_on: return angle, length
    distance     = Point(start).distance(attractor)
    target_angle = atan2(attractor.y - start.y, attractor.x - start.x)
    turn_needed  = shortest turn from angle to target_angle (-180..180)
    pull         = attract_strength * max(0, 1 - distance / attract_radius)
    return angle + pull * turn_needed, length

accept_segment(candidate):                          # Influence B: obstacle
    if not influence_b_on: return True
    return not candidate.intersects(obstacle)
```

The two switches `influence_a_on` and `influence_b_on` give the four cases: baseline (off/off), A only (on/off), B only (off/on) and combined (on/on). The output file name is chosen automatically from the two switches.

**Evidence:** With nothing rejected, `max_depth` = 0, 1, 2 should give 1, 3 and 7 segments, and `max_depth` = 5 should give 63. See [Development Record](#development-record).


## Technical explanation
A recursive call draws one line segment and then makes to children, one on left side and one one the right. The children get their direction and length from the parents: Start from the endpoint, turn 25 degrees left or right + som wobble, and their length are 70% of their parents length. 

The recursion always stops beacause depth grows by 1 for each set of generation and a call returns '[]' as soon as the depth passes max depth (5). There is also a length stop (min_length=2) as a safety. 

The two spatial rules plug into the baseline at two different points. The attractor changes the direction of the tree and the box (obstacle) then decides if the branches are being kept. 

## Geometric Influences

### Influence A: attractor 

- **Query:** distance and direction from the segment's start point to the attractor `Point(50, 90)`, using Shapely `Point.distance` and `atan2`.

- **Response:** the heading is turned part of the way toward the attractor. The pull is `0.4 Ã— (1 âˆ’ distance / 150)`, so it is stronger close to the attractor and zero beyond 150 units. The length is unchanged.

- **Small expected result:** at the trunk (0, 0), the segment leans slightly, and for each children the branch leans more and more. 

- **Role:** Decides direction of growth and removes nothing.

### Influence B: obstacle (accepts or rejects)

- **Query:** does the candidate LineString intersect the obstacle `box(10, 55, 40, 68)`? (Shapely `intersects`.)

- **Response:** if yes, the segment is rejected. That branch and all its children are stopped.

- **Small expected result:** A big part of the right side of the tree will be missing.

- **Role:** stops growth and does not change any direction.

**Combined effect:** A decides where branches go, and B decides which branches survive. Because the attractor pulls the tree to the right, toward the obstacle, the two rules work against each other.

---

## Parameters & Seeds

All four figures share: start point (0, 0), initial heading 90 degrees, depth 5, branch angle 25 degrees, angle jitter 5 degrees, length 40, scale 0.7, min length 2, seed 26, attractor at (50, 90) with strength 0.4 and radius 150, obstacle `box(10, 55, 40, 68)`, view limits x 80 to 80 and y 5 to 140. Only the two influence switches change. The full settings are also saved in each figure's JSON file.

| Figure | Init | Depth | Angle Î” | Length L | Scale s | Active influences | Seed | Notes |
|---|---|---:|---:|---:|---:|---|---|---|
| Baseline | (0, 0), 90Â° | 5 | 25 degrees (5 degrees jitter) | 40 | 0.7 | None | 26 | 63 segments |
| A only | (0, 0), 90 degrees | 5 | 25 degrees (5 degrees jitter) | 40 | 0.7 | A | 26 | 63 segments |
| B only | (0, 0), 90 degrees | 5 | 25 degrees (5 degrees jitter) | 40 | 0.7 | B | 26 | 32 segments |
| A + B | (0, 0), 90 degrees | 5 | 25 degrees (5 degrees jitter) | 40 | 0.7 | A and B | 26 | 32 segments |

---

## Appearance Mapping

Color and line width are both mapped to recursion depth. `fraction = depth / deepest depth` gives 0 at the trunk and 1 at the tips. The color comes from Matplotlib's `viridis` color map (dark purple at the trunk to yellow at the tips), and the width goes from 3.5 at the trunk down to 0.5 at the tips. This makes it easy to see which generation each branch belongs to, and it looks like a real tree by being thick at the bottom, thin at the ends. The attractor is drawn as a red dot and the obstacle as a light grey box, so the effect of each influence can easily be read directly from the image.

## Experiments

![Baseline: both influences off](images/baseline.png)

Baseline (A off, B off), 63 segments. A nearly symmetric binary tree; the small asymmetry comes from the seeded jitter.

![Influence A only: attractor](images/A_only.png)

A only (attractor on), 63 segments. The whole tree leans toward the red dot, like wind blowing it to the right. Branches closest to the dot bend the most. No segments are removed.

![Influence B only: obstacle](images/B_only.png)

B only (obstacle on), 32 segments. The first right branch crosses the gray box and is rejected, so its whole sub-tree of 31 segments disappears. The left half is identical to the baseline.

![Influences A and B combined](images/combined.png)

A + B, 32 segments. The right half is still cut off by the obstacle, and the surviving left half is pulled over to the right toward the dot. The result is a one-sided tree leaning over the obstacle.

**Prediction:** 
I expected A to bend the tree to the right and B to cut off some branches near the box. 

**Observations:** 
A changes the shape but not the number of segments. B changes the number of segments but not the shape of what is left. In A + B, the two interact: the attractor pulls the remaining branches toward the area of the obstacle. They work against eachother. 

**Random draws:** All four runs use a `random.Random(26)`. The left child is always fully generated before the right child, so when B removes the right half, the left half has already received exactly the same random numbers as in the baseline. A does not use any random numbers, so it does not shift the draws either. This keeps the four outputs directly comparable.

**Sensitivity:** A stronger attractor (like 0.8) made the whole tree collapse into one bundle at the dot, which looked broken, so I kept 0.4. When testing obstacle placements, a box placed lower on the trunk removed almost the entire tree in the combined case, so I chose a position that only removes one main branch.

---

## Challenges and Solutions

- **Challenge:** The first version only drew one curved line instead of a tree.

  - **Solution:** `return records` was indented inside the `for` loop, so the function returned after the first child. Moving it out of the loop made both children grow.

- **Challenge:** The script failed with Python 3.14 and "No module named matplotlib", and Shapely would not install.

  - **Solution:** I was in the wrong environment. Very stupid...

- **Challenge:** The attractor seemed to have no effect.

  - **Solution:** `influence_a_on` was still `False`, and the red dot was not drawn yet. After switching it on and drawing the dot, the effect was clear. A very brief challenge. 

  ## Development Record

- **Intention and prediction:** I wanted to see how a simple tree changes when one rule steers it and another rule erases it.



- **Meaningful revision:** The first baseline returned too early:

  ```python
  # Before: return inside the loop, so only the left child was made. It looked like a single curved line.
  for turn in (params["branch_angle"], -params["branch_angle"]):
      ...
      records += generate_fractal(...)
      return records

  # After: return after the loop, so both children are made. Now it looked like a full tree.
  for turn in (params["branch_angle"], -params["branch_angle"]):
      ...
      records += generate_fractal(...)
  return records
  ```

  The before version gave 6 segments in one arc. The after version gave 63 segments. This was the commit "Creating a tree"

- **Checks:**
  - Small recursive case: With both influences off, `max_depth` = 0, 1, 2 gives 1, 3 and 7 segments, and `max_depth` = 5 gives 63

  - Attractor at a known location: `growth_rule((0, 0), 90, 40, ...)` with A on returns a heading of a bit less than 90 degrees. Expected a small turn to the right, since the attractor is up and to the right and fairly far away.

  - Obstacle at a known boundary: `accept_segment` returns `True` for the trunk from (0, 0) to (0, 40) and `False` for a segment from (0, 40) to (12, 65), which ends inside the box.

- **Study conclusion:** A alone steers without removing anything (63 segments). B alone removes one whole sub-tree but leaves the rest unchanged (32 segments). Together, the attractor bends the surviving half toward the obstacle's side. I selected strength 0.4 and the box at (10, 55, 40, 68) because they show both effects clearly without destroying the tree.

- **Learning and limitations:** 
I found the assignment quite fun and easier to understand than assignment one, since it was easier to draw and understand what i created. I found it hard to find out how to create two influences, but the tree itself was not too hard to create. I think if i had more time i could create some quite interesting trees reminding better of a tree in real life. 

---

## AI Assistance Record

### Tools and Scope

- **Interface:** ClickUp Brain (AI assistant in ClickUp), chat mode. Model: Claude Opus 5.5 (as reported by the tool).

- **Dates:** 19 - 27 November 2026.

- **Purpose:** Environment setup help (Shapely, conda), debugging, helping with the appearance mapping and the output file naming. Setting up (not writing) the `README.md`.

- **Affected parts:** mostly `draw_result` and the output section of `main()` in `A02.py`. Layout of `README.MD`

### Selected Interactions

**1. Environment setup (Shapely)**
- **Request:** "in the second assignment i requires that i install this, how do i do: shapely==2.0.7"
- **Response:** Run `pip install shapely==2.0.7` in the `acd` environment. When my install failed with a long build error, the AI pointed out that my terminal was in `(base)` (Python 3.14), where no ready-made Shapely 2.0.7 package exists, and told me to run `conda activate acd` first. Later, when the script failed with `No module named 'matplotlib'`, it explained that VS Code's Run button was using a different Python and showed me **Python: Select Interpreter**.
- **Contribution:** Conceptual / setup only, with no code changes.
- **Decision:** Accepted. I did not install the Visual C++ build tools the error suggested, because the real problem was the wrong environment.
- **Check and learning:** After switching to `(acd)`, the install worked, and `python -c "import shapely; print(shapely.__version__)"` printed the version. I learned that each conda environment has its own Python and packages, and that the `(acd)` at the start of the terminal line shows which one is active.

**2. Setting up the pictures**
- **Request:** "help me creating four pictures with different names changing depening on what the code says" 
- **Response:** Code suggestions that names each output after the switches (`baseline`, `A_only`, `B_only`, `combined`). 
- **Contribution:** `main()`, which now saves `images/{case_name}.png` and `.json` instead of `starter_tree.png`, and `draw_result`, which draws the reference geometry and uses common limits.
- **Decision:** I implemented some of the code and scrapped some of it. But it helped me. 


**3. README layout**
- **Request:** "Help me setup this document so it looks neat.", followed by pasting `README.md`.
- **Response:** A full rewriting of the document `README.md`.
- **Contribution:** `README.md`. The structure was implemented by AI but most of the words stayed my own. All of the ** and --- stuff is taken from AI, and it made som of the showed code in `README.MD` look better. 
- **Decision:** Adapted the layout.

---
## References

- Course starter script and brief for Assignment 2 (function contracts, `endpoint`, `build_design`, saving code).
- Shapely Manual: https://shapely.readthedocs.io/en/stable/manual.html (`Point`, `LineString`, `box`, `distance`, `intersects`, `rotate`, `translate`).
- Matplotlib Pyplot Tutorial: https://matplotlib.org/stable/tutorials/introductory/pyplot.html
- Matplotlib `viridis` color map: https://matplotlib.org/stable/users/explain/colors/colormaps.html
- ClickUp Brain AI assistance (see AI Assistance Record).