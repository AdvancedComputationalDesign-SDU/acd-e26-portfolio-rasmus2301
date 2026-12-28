# Rasmus Bøgedal: ACD-E26 Portfolio

[Open my portfolio website][portfolio-site]

[portfolio-site]: https://advancedcomputationaldesign-sdu.github.io/acd-e26-portfolio-rasmus2301/

## Overview

This portfolio documents four computational design studies from Advanced Computational Design. Throughout the course, I explore how simple mathematical rules, such as sine fields, recursion and scoring rules, can be turned into images and geometry. I worked with NumPy and Matplotlib in Python, Shapely, and Python 3 scripts in Rhino 8 Grasshopper, and compared each result through controlled parameter changes.

## Assignments

### [A1: Parametric RGB Composition and 3D Surfaces](A1/)

In A1, I combine a spiral and vertical stripes into an RGB composition, with each colour channel showing the same spiral rotated by a third of a turn. The red channel becomes the height of a matching 3D surface. I compare three values of the stripe sharpness to see how it changes the image.

### [A2: Exploring Fractals through Recursive Geometric Patterns](A2/)

In A2, I build a recursive binary tree with two spatial influences: an attractor that bends branches toward a point, and an obstacle that removes branches crossing it. I compare the baseline, each influence alone, and both together.

### [A3: Adaptive Surface Panelization](A3/)

In A3, I panelize a heightmap-driven NURBS surface in Grasshopper and add grid lines where the panels fit worst, scored by area times excess gap. A single 1 x 1 quad stops immediately because its only sample lands on the surface, while a 3 x 2 grid reaches the 0.10 tolerance after 12 passes with 72 quads.

### [A4: Parametric Structural Canopy](A4/)

In A4, I combine my A3 roof and panels with branching supports built from a `Branch` class. Each branch decides whether to split, attach to the roof or miss it. Changing the branch angle from 30 to 45 degrees spreads the supports wider, and one tip misses the roof.

## Highlights

- **Technique:** building on my own earlier work, for example reusing the A3 surface and panels in A4, and turning the A2 recursion into a class.
- **Best result:** the complete canopy in A4, where all three components work together.
- **Next step:** attaching the supports to panel corners instead of the roof surface, and removing tips that miss.
