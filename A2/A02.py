"""Assignment 2: Recursive tree with an attractor and an obstacle.

A binary tree is grown recursively with shapely line segments. 
Influence A (attractor) bends branches toward a point. 
Influence B (obstacle) rejects branches that cross a box. 
Each influence can be switched on and off, making four cases

Coordinates are planar (x, y), headings are degrees counterclockwise from +x,
and depth counts upward from 0 at the trunk.
"""

from pathlib import Path
import json
import math
import random

import matplotlib.pyplot as plt
from shapely.affinity import rotate, translate
from shapely.geometry import LineString, Point, box


def growth_rule(start_point, angle, length, depth, params, scene):
    #Influence A true: return heading and length unchanged (baseline).
    if not params["influence_a_on"]:
        return angle, length

    # Query: where is the attractor, and how far away is it
    here = Point(start_point)
    target = scene["attractor"]
    distance = here.distance(target)
    target_angle = math.degrees(math.atan2(target.y - here.y, target.x - here.x))

    #smallest turn from the current heading to the attractor between -180 and 180 degrees. 
    turn_needed = (target_angle - angle + 180) % 360 - 180

    # response: turn part of the way. Closer to the attractor means a stronger pull. 
    pull = params["attract_strength"] * max(0.0, 1 - distance / params["attract_radius"])
    return angle + pull * turn_needed, length




def accept_segment(candidate, depth, params, scene):
    #Influence B off: accept every segment (baseline).
    if not params["influence_b_on"]:
        return True

    # query: does this segment cross the obstacle?
    # response: if it does, reject it so this branch and all its children stop growing
    return not candidate.intersects(scene["obstacle"])



def endpoint(start_point, angle, length):
    """Return an XY tuple using Shapely rotation and translation (degrees)."""
    step = rotate(Point(length, 0), angle, origin=(0, 0))
    return translate(step, xoff=start_point[0], yoff=start_point[1]).coords[0]


def generate_fractal(start_point, angle, length, depth, params, scene, rng):
    # Base case: stop when the branch is too deep or too short. 
    if depth > params["max_depth"] or length <params["min_length"]:
        return []

    # Let the influence adjust heading and length. 
    angle, length = growth_rule(start_point, angle, length, depth, params, scene)

    # Build one segment from the start point. 
    end = endpoint(start_point, angle, length)
    candidate = LineString([start_point, end])

    # If the segment is rejected, this branch and everything after stops.
    if not accept_segment(candidate, depth, params, scene):
        return []


    records = [{"geometry": candidate, "depth": depth}]

    # Two children start at the end point, turned left and right, shorter and one level deeper. 
    child_length = length * params["length_scale"]
    for turn in (params["branch_angle"], -params["branch_angle"]):
        jitter = rng.uniform(-params["angle_jitter"], params["angle_jitter"])
        records += generate_fractal(end, angle + turn + jitter, child_length, depth + 1, params, scene, rng)
    return records
    


    
def build_design(params, scene):
    """Start a fresh reproducible run; importing this file does not run it."""
    if type(params["max_depth"]) is not int or not 0 <= params["max_depth"] <= 10:
        raise ValueError("Use integer max_depth from 0 to 10 (start small).")
    if not all(math.isfinite(params[key]) for key in ("angle", "length")):
        raise ValueError("Initial angle and length must be finite.")
    if len(params["start_point"]) != 2 or not all(
            math.isfinite(value) for value in params["start_point"]):
        raise ValueError("start_point must contain two finite coordinates.")
    if params["length"] <= 0:
        raise ValueError("Use a positive initial length.")
    rng = random.Random(params["seed"])
    return generate_fractal(params["start_point"], params["angle"],
                            params["length"], 0, params, scene, rng)


def draw_result(ax, records, scene):
    """Draw segment records on ax; scene holds your references. Return None."""
    # Apperance mapping: color and line width follow recursion depth. 
    # Depth 0 (trunk) is dark and thick, the outer branches are light and thin
    deepest = max(record["depth"] for record in records) if records else 0
    for record in records:
        x, y = record["geometry"].xy
        fraction = record["depth"] / deepest if deepest > 0 else 0.0 # 0 at the tunk 1 at the tips
        color = plt.cm.viridis(fraction) # dark purple trunk to yellow tips
        width = 0.5 + 3.0 * (1-fraction) # 3.5 at the trunk down to 0.5 at the tips
        ax.plot(x, y, color=color, linewidth=width)
        

    #Draw the attractor and as a red dot so the effect can be seen on the picture.

    if "attractor" in scene:
        ax.plot(scene["attractor"].x, scene["attractor"].y, "o", color="red", markersize=6)

    # Draw the obstacle as a grey box
    if "obstacle" in scene:
        x, y = scene["obstacle"].exterior.xy
        ax.fill(x, y, color="grey", alpha=0.4)

    ax.set_xlim(-80, 80) #same view for all four cases so they can be compared
    ax.set_ylim(-5, 140)
    ax.set_aspect("equal", adjustable="box")
    ax.axis("off")


def main():
    params = {
        "start_point": (0.0, 0.0),
        "angle": 90.0,
        "length": 40.0,
        "max_depth": 5,
        "seed": 26,
        "influence_a_on": True,
        "influence_b_on": True,
        "branch_angle": 25.0, #Degrees each child turns left and rigth
        "length_scale": 0.7, #Each child is 70% of its parents length
        "min_length": 2.0, #Stop when the segment is shorter than this
        "angle_jitter": 5.0, #Randomly wobble in degrees
        "attract_strength": 0.4, # 0= no pull, 1 = full turn toward attractor
        "attract_radius": 150.0, #beyond this distance there is no pull
    }
    scene = {"attractor": Point(50, 90), #point the branches are pulled toward
              "obstacle": box(10, 55, 40, 68)} # a rectangle the branches cannot cross
    


    records = build_design(params, scene)
    fig, ax = plt.subplots(figsize=(6, 6))
    draw_result(ax, records, scene)
    output_dir = Path(__file__).resolve().parent / "images"
    output_dir.mkdir(exist_ok=True)

    # Name the output after wich influences are on so each case gets its own files
    a_on = params["influence_a_on"]
    b_on = params["influence_b_on"]
    case_names = {(False, False): "baseline", (True, False): "A_only", (False, True): "B_only", (True, True): "combined"}
    case_name = case_names[(a_on, b_on)]

    fig.savefig(output_dir / f"{case_name}.png", dpi=180, bbox_inches="tight", pad_inches=0.1)
    metadata = {"case": case_name, "parameters": params, "scene_wkt": {name: geometry.wkt for name, geometry in scene.items()}, "segments": len(records), "status": f"attractor (A) on: {a_on}. obstacle (B) on: {b_on}.",}
    (output_dir / f"{case_name}.json").write_text(json.dumps(metadata, indent=2)+"\n", encoding="utf-8")
    print(metadata)
    plt.show()
    plt.close(fig)


if __name__ == "__main__":
    main()
