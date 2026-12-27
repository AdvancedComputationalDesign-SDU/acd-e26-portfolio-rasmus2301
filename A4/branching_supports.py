#! python 3
# Generate Supports | Grasshopper Python 3
#
# Inputs
#   surface   - the reference roof.
#   roots     - points on the ground where supports begin.
#   length    - trunk length; each generation is LENGTH_SCALE times shorter.
#   angle     - how far each child tilts away from its parent in degrees.
#   max_depth - the last generation; it extends until it meets the roof.
#   seed      - fixes the random twist of each split, so runs can be repeated.
# Outputs
#   support_curves - the 3D branches that make up the supports.
#   contact_points - terminal points with verified contact on the roof.

import random
import rhinoscriptsyntax as rs

LENGTH_SCALE = 0.7        # each child is 70% of its parent's length
CONTACT_TOLERANCE = 0.01  # largest allowed gap between a tip and the roof (model units)
RAY_LENGTH = 100.0        # how far a terminal branch may extend to find the roof
MIN_UPWARD = 0.2          # children must keep pointing a little upward


def fmt(p):
    """Format a point as (x, y, z) with two decimals."""
    return f"({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})"


class Branch:
    """One straight support segment that remembers its own growth state."""

    def __init__(self, start, direction, length, depth):
        self.start = start                            # where the branch begins
        self.direction = rs.VectorUnitize(direction)  # which way it grows (length 1)
        self.length = length                          # how long it is
        self.depth = depth                            # generation: 0 = trunk
        self.end = rs.PointAdd(start, rs.VectorScale(self.direction, length))
        self.status = "growing"                       # later it can be: "split", "attached" or "missed"
        self.gap = None                               # distance from the tip to the roof, when its attached

    def first_roof_hit(self, surface, reach):
        """Return the first point where a line from start along direction meets the roof, or None."""
        far_end = rs.PointAdd(self.start, rs.VectorScale(self.direction, reach))
        probe = rs.AddLine(self.start, far_end)
        hits = rs.CurveSurfaceIntersection(probe, surface)
        rs.DeleteObject(probe)  # the probe line was only needed for the test
        if not hits:
            return None
        points = [hit[1] for hit in hits]
        return min(points, key=lambda p: rs.Distance(self.start, p))  # the nearest hit

    def attach(self, hit, surface):
        """End the branch at the roof and measure the remaining gap to verify contact."""
        self.end = hit
        uv = rs.SurfaceClosestPoint(surface, hit)
        self.gap = rs.Distance(hit, rs.EvaluateSurface(surface, uv[0], uv[1]))
        self.status = "attached"

    def decide(self, surface, max_depth, angle, rng):
        """Decide this branch's fate: attach to the roof, miss it, or split into two children."""
        # Rule 1: if the branch already reaches the roof, it attaches there and stops.
        hit = self.first_roof_hit(surface, self.length)
        if hit is not None:
            self.attach(hit, surface)
            return []

        # Rule 2: the last generation extends along its heading until it meets the roof.
        if self.depth >= max_depth:
            hit = self.first_roof_hit(surface, RAY_LENGTH)
            if hit is None:
                self.status = "missed"  # its heading leaves the roof footprint
            else:
                self.attach(hit, surface)
            return []

        # Rule 3: otherwise split into two children, tilted +angle and -angle
        # in a plane that is twisted randomly around this branch.
        self.status = "split"
        side = rs.VectorCrossProduct(self.direction, (1, 0, 0))
        if rs.VectorLength(side) < 1e-6:  # direction was parallel to x, so use y instead
            side = rs.VectorCrossProduct(self.direction, (0, 1, 0))
        twist = rng.uniform(0, 360)  # seeded random twist of the branching plane
        axis = rs.VectorRotate(side, twist, self.direction)

        children = []
        for sign in (1, -1):
            child_direction = rs.VectorRotate(self.direction, sign * angle, axis)
            if child_direction[2] < MIN_UPWARD:  # keep the supports growing upward
                child_direction = rs.VectorAdd(child_direction, (0, 0, 0.5))
            children.append(Branch(self.end, child_direction,
                                   self.length * LENGTH_SCALE, self.depth + 1))
        return children

    def describe(self):
        """One line that shows what this instance remembers."""
        gap = "-" if self.gap is None else f"{self.gap:.4f}"
        return (f"depth {self.depth} | start {fmt(self.start)} | end {fmt(self.end)} | "
                f"length {self.length:.2f} | status {self.status} | gap {gap}")


def grow_support(branch, surface, max_depth, angle, rng, all_branches):
    """Recursion: store this branch, let it decide, then grow each child the same way."""
    all_branches.append(branch)
    for child in branch.decide(surface, max_depth, angle, rng):
        grow_support(child, surface, max_depth, angle, rng, all_branches)


# Run: one vertical trunk per root, all sharing one seeded random generator.
rng = random.Random(int(seed))
branches = []
for root in roots:
    trunk = Branch(root, (0, 0, 1), float(length), 0)
    grow_support(trunk, surface, int(max_depth), float(angle), rng, branches)

support_curves = [rs.AddLine(b.start, b.end) for b in branches]
attached = [b for b in branches if b.status == "attached"]
missed = [b for b in branches if b.status == "missed"]
contact_points = [b.end for b in attached]

# Summary and checks for the README.
print(f"Branches: {len(branches)} | Attached tips: {len(attached)} | Missed tips: {len(missed)}")
if attached:
    worst = max(b.gap for b in attached)
    print(f"Largest contact gap: {worst:.6f} (tolerance {CONTACT_TOLERANCE})")
    print(f"All contacts within tolerance: {worst <= CONTACT_TOLERANCE}")
    print("Traced instance (first attached tip):")
    print(attached[0].describe())