#! python 3
"""Generate panels. Paste into a Grasshopper Python 3 Script component.

Inputs: surface, u_count, v_count, pass_limit, fit_tolerance.
Outputs: panel_surfaces and panel_errors. Keep out for the summary.
Attatchment_targets is left empty: the supports attach directly to the roof surface.
"""
import rhinoscriptsyntax as rs
def build_layout(surface_id, grid):
    # Converting from 0-1 to the surfaces own numbers
    u_min, u_max = rs.SurfaceDomain(surface_id, 0)
    v_min, v_max = rs.SurfaceDomain(surface_id, 1)
    us = [u_min + t * (u_max - u_min) for t in grid["u"]]
    vs = [v_min + t * (v_max - v_min) for t in grid["v"]]
    
    # one cell at a time.
    panels = []
    for i in range(len(us) - 1):        # i = which U interval (column)
        for j in range(len(vs) - 1):    # j = which V interval (row)
            # Four corners on the reference surface, in cyclic order around the cell.
            corners = [
                rs.EvaluateSurface(surface_id, us[i], vs[j]), # bottom left
                rs.EvaluateSurface(surface_id, us[i + 1], vs[j]), # bottom right
                rs.EvaluateSurface(surface_id, us[i + 1], vs[j + 1]), # top right
                rs.EvaluateSurface(surface_id, us[i], vs[j + 1]), # top left
            ]
            # building the tile
            panel_id = rs.AddSrfPt(corners)  # One nurbs quad through the four corners.

            # Fit: distance from the panels area centroid to the closest point on the reference surface.
            centroid = rs.SurfaceAreaCentroid(panel_id)[0] # The middle of the tile
            closest_uv = rs.SurfaceClosestPoint(surface_id, centroid) #where on the "cloth" is nearest  
            closest = rs.EvaluateSurface(surface_id, closest_uv[0], closest_uv[1]) 
            gap = rs.Distance(centroid, closest) # How far apart are they

            area = rs.SurfaceArea(panel_id)[0]
            panels.append({"i": i, "j": j, "surface_id": panel_id, "area": area, "gap": gap})

    return {"grid": grid, "panels": panels}


def score_strip(panels, fit_tolerance):
    """Return one score from a strips panel gaps, areas, and fit tolerance.

    A higher score means the strip should be refined first.
    score = sum of (panel area x how much its gap exceeds the tolerance).
    """
    # Start the strips score at zero and add one panel at a time.
    score = 0.0
    for panel in panels:
        # How much is this panel's gap over the tolerance?
        excess = max(0.0, panel["gap"] - fit_tolerance)

        # Big panels that are off count more than small ones, so multiply by the area
        score += panel["area"] * excess
    return score


def insert_division(layout, fit_tolerance):
    """Group panels by U and V interval and choose one strip

    Return a new grid with one value inserted in U or V, or None if there is
    no strip to refine. Keep existing values and endpoints.
    """
    # The current grid (lists of U and V values from 0 to 1) and all the panel records.
    grid = layout["grid"]
    panels = layout["panels"]

    # Collect every strip in one list as (score, interval width, direction, index).
    candidates = []

    # U strips: one U strip is a column meaning all panels with the same i.
    # With 4 U values there are 3 columns (i = 0, 1, 2), therefor -1
    for i in range(len(grid["u"]) - 1):
        strip = [p for p in panels if p["i"] == i]   # the panels in column i
        width = grid["u"][i + 1] - grid["u"][i]      # how wide the column is (used for tie-breaks)
        candidates.append((score_strip(strip, fit_tolerance), width, "u", i))

    # V strips: one V strip is a row, meaning all panels with the same j.
    for j in range(len(grid["v"]) - 1):
        strip = [p for p in panels if p["j"] == j]   # the panels in row j
        width = grid["v"][j + 1] - grid["v"][j]      # how tall the row is
        candidates.append((score_strip(strip, fit_tolerance), width, "v", j))

    # Pick the winner: the highest score.
    # Tie-break: if two scores are equal, the wider strip wins.
    # If those are equal too, max() keeps the first one it met: U before V, lower index first.
    best_score, best_width, direction, index = max(candidates, key=lambda c: (c[0], c[1]))

    # If even the best strip scores 0, every panel already fits, so there is nothing to refine.
    if best_score <= 0:
        return None

    # The new line goes exactly in the middle of the winning strip.
    # Example: if the strip runs from U = 0.50 to 0.75, the new value is 0.625.
    values = grid[direction]
    new_value = (values[index] + values[index + 1]) / 2

    # Copy the grid so the old one is not changed, add the new value, and sort the list.
    # Sorting keeps the values in order, and both endpoints (0 and 1) stay in.
    new_grid = {"u": list(grid["u"]), "v": list(grid["v"])}
    new_grid[direction] = sorted(values + [new_value])

    # Print the decision so it can be traced in the yellow panel.
    print(f"Insert {direction.upper()} = {new_value:.4f} (strip {index}, score {best_score:.3f})")
    return new_grid



panels_u, panels_v = int(u_count), int(v_count)
grid = {
    "u": [i / panels_u for i in range(panels_u + 1)],
    "v": [j / panels_v for j in range(panels_v + 1)],
}

panel_surfaces, panel_errors = [], []
attachment_targets = [] #the supports attaches directly to the roof surface. 
passes_completed = 0

try:
    layout = build_layout(surface, grid)
    
    for _ in range(int(pass_limit)):
        if all(panel["gap"] <= fit_tolerance for panel in layout["panels"]):
            break
        new_grid = insert_division(layout, fit_tolerance)
        if new_grid is None:
            break
        layout = build_layout(surface, new_grid)
        passes_completed += 1
except NotImplementedError as error:
    print(error)
else:
    panel_surfaces = [panel["surface_id"] for panel in layout["panels"]]
    panel_errors = [panel["gap"] for panel in layout["panels"]]
    over_tolerance = sum(gap > fit_tolerance for gap in panel_errors)
    print(f"Passes completed: {passes_completed}")
    print(f"Quads: {len(panel_surfaces)} | Over tolerance: {over_tolerance}")
    print(f"Largest sampled gap: {max(panel_errors):.4f}")
