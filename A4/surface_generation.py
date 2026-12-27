#! python 3
#r: numpy

import numpy as np
import rhinoscriptsyntax as rs

# The code from assignment 3 was reused. 

def build_surface(width, depth, uv_spacing, height_scale, base_height):
    # 1. Flat XY grid: number of samples in x and y
    nx = max(4, int(round(width / uv_spacing)) + 1)
    ny = max(4, int(round(depth / uv_spacing)) + 1)
    xs = np.linspace(0, width, nx)
    ys = np.linspace(0, depth, ny)
    x, y = np.meshgrid(xs, ys, indexing="ij")  # x[i, j] and y[i, j] for column i, row j

    # 2. Height field: one hill and one valley along x, fading to 0 at the front and back edges.
    # The roof is lifted to base_height, so it floats above the ground (z = 0)
    z = base_height + height_scale * np.sin(2 * np.pi * x / width) * np.sin(np.pi * y / depth)

    # Lift the points: one Rhino point per grid sample (x first, then y).
    coords = []
    for i in range(nx):
        for j in range(ny):
            coords.append((float(x[i, j]), float(y[i, j]), float(z[i, j])))
    lifted_points = [rs.AddPoint(c) for c in coords]

    # 3. Interpolate one nurbs surface through the lifted grid.
    surface_id = rs.AddSrfPtGrid((nx, ny), coords)

    # Check for the Development Record:
    i, j = nx // 4, ny // 2
    expected = base_height + height_scale
    print(f"Samples: {nx} x {ny}")
    print(f"Check point: x={x[i, j]:.2f}, y={y[i, j]:.2f}, z={z[i, j]:.3f}(expected {expected:.3f})")

    return {"surface": surface_id, "lifted_points": lifted_points}


surface, lifted_points = None, []
try:
    result = build_surface(width, depth, uv_spacing, height_scale, base_height)
except NotImplementedError as error:
    print(error)
else:
    surface = result["surface"]
    lifted_points = result["lifted_points"]