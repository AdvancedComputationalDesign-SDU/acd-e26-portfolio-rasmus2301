# Assignment 1: [Spiral with stripes]

## Contents

- [Algorithm and Parameters](#algorithm-and-parameters)
- [Technical Explanation](#technical-explanation)
- [Results](#results)
- [Development Record](#development-record)
- [AI Assistance Record](#ai-assistance-record)
- [References](#references)

## Algorithm and Parameters

Visual representation: What happens when a spiral is combined with vertical stripes, and when each RGB channel shows the same spiral rotated by a third of a turn?



1. The square coordinate domain and `N × N` sampling.
x and y wun from 0 to 1 as a N x N grid with N=96. Rows correspond to y, coloums to x. 

2. Seeded parameters: A random number generator is created with the fixed seed 42, so the same "random" values are produced every time the script runs. The generator picks two whole numbers between 3 and 8: the first sets how tight the spiral are, and the second sets how many spiral arms there are. With seed 42, this gives a ring of 3 and 7 arms. Whole numbers are used on purpose: the arm count must be a whole number so the spiral joins up after a full turn around the center. 

3. Spiral component
d = sqrt((x − 0.5)² + (y − 0.5)²)` (distance from center)
θ = arctan2(y − 0.5, x − 0.5)` (angle, −π to π)
spiral = 0.5 + 0.5·cos(2π·ring_frequency·d + arms·θ)

4. Component 2: Stripes
stripes = 0.5 + 0.5·tanh(6·sin(2π·5·x))`, values 0 to 1.

5. Interaction between spiral and stripes
field = spiral · stripes 
Light stripes show the spiral, dark stripes push it toward black. 

6. RGB channels
The same spiral turns 0, 2π/3 and 4π/3, and are then multiplied by stripes. 

7. Height
The height is = red channel which equals spiral * stripes. 

8. Checks and export. 
I mainly reused the provided stuff for this part as i saw no reason why my design changes these things. They work, and have through my work been good at letting me know when i needed to fix something. 



| Setting | Your recorded value or rule |
| --- | --- |
| Environment and execution | Python 3.9.10, NumPy 2.0.2, Matplotlib 3.9.4 (Miniconda env acd). Run: python Assignment_1.py|
| Domain and sampling | x, y ∈ [0, 1] (equal spans); N = 96; RGB shape (96, 96, 3) |
| Design parameters | ring frequency (how tightly the spirals are), arms (number of spiral arms), stripe frequency = 5 (number of stripes), sharpness = 6 (stripe edge sharpness), center (0.5, 0.5) |
| Randomness | Seed 42 = ring_frequency = 3, arms = 7 |
| Channels and value treatment | Same spiral with phases 0, 2π/3, 4π/3, each * stripes. Range is already [0, 1]; no remapping or clipping |
| Height and display | Height = red channel; z-limits (0, 1); vertical box aspect 0.4|
| Sampling, boundaries, and orientation | sample_step = 1 (full grid on the surface); no cropping or shifts; origin="lower" in both display and export |


## Technical Explanation

My intention was to make a pattern where two very different patterns interact: a spiral, and stripes. The spiral comes from a cosine of distance  plus arms * angle, which shifts the rings as you move around the center so they join into spiral arms. Because the stripes multiply the spiral, they act like a mask. Where the stripes are near 1 the spiral is visible, and where they are near 0 the pixel turns black. Using tanh makes the stripe edges look crisp without breaking continuity.

The color comes from evaluating the same spiral three times with phase offsets of a third of a turn. Where red is brightest, green and blue are weaker, so the colors rotate around the arms like a rainbowish pattern.

For the surface I used the red channel as height. It preserves the spiral pattern and the stripes, but it loses the green and blue arms, which appear as low regions even though they are bright in the image. I did not use the RGB average. 

## Results

 Selected Square RGB Image

![Selected RGB composition](images/my_pattern.png)

Spiral (seed 42: ring_frequency = 3, arms = 7) multiplied by 5 vertical tanh stripes (sharpness = 6), with RGB channels phase-shifted by 2π/3. The interaction is visible in how the stripes cut the spiral into five vertical colored bands, while the curved arms continue across the black gaps, so you still see one connected spiral. At the center, all seven arms and all colors meet in one point.


## Matching Colored Surface

![Surface derived from the same composition](images/my_surface.png)

Height = red channel (spiral × stripes), z-limits (0, 1), vertical box aspect 0.4, so the display is flattened and the heights have no physical units. The surface reveals the stripes very clearly as flat black valleys between rows of colored peaks. The spiral is harder to read in 3D: only areas where red is strong become peaks, so green and green-blue parts of the arms sit low even though they are bright in the flat image. 


### Three-Value Parameter Study

Parameter: sharpness (how crisp the stripe edges are). Values: 1, 6, 20.
Fixed for all three: domain [0, 1] × [0, 1], N = 96, seed 42 (ring_frequency = 3, arms = 7), stripe_frequency = 5, center (0.5, 0.5), same RGB rules.

| sharpness = 1 | sharpness = 6 (selected) | sharpness = 20 |
| --- | --- | --- |
| ![sharpness 1](images/study_sharpness_1.png) | ![sharpness 6](images/study_sharpness_6.png) | ![sharpness 20](images/study_sharpness_20.png) |

Before running, I expected that sharpness = 1 would give soft, blurry stripes, and that sharpness = 20 would give much harder edges than 6.

At sharpness = 1 the stripes are soft almost like shadows. At sharpness = 6 the stripes become almost solid black stripes with crisp edges. At sharpness = 20 the result looks almost identical to 6; the edges are only slightly harder. 

I chose sharpness = 6 because it gives clear, crisp stripes while the edges still have a smooth transition.

## Development Record

## Development Record

I wanted to investigate how a spiral interacts with stripes when the two are multiplied, and what happens when each RGB channel shows the same spiral rotated by a third of a turn. Before running, I expected the classic hypnosis spiral with some sort of stripes. 

The stripes started as a plain sine, 0.5 + 0.5·sin(2π·5·x), which gave soft, blurry stripes. I changed them to 0.5 + 0.5·tanh(6·sin(2π·5·x)) to get crisp stripes. 

Sharpness 1 made the stripes so soft that they never became fully black, like shadows. Sharpness 6 and 20 looked almost identical. I selected 6 because it gives crisp stripes while the transition stays smooth.


Small calculation: At the left edge (x = 0), sin(0) = 0, so the stripe value should be exactly 0.5. I checked the first column of stripes, and every value was 0.5, as expected.

Range check: The script printed an RGB range from about 0 to 1, so all colors were valid and nothing had to be adjusted.

Finer resolution: I ran the same script with 384 × 384 pixels instead of 96 × 96, with the same seed and settings. I expected the same picture, just smoother. That was what happened: the bands, arms and center are in the same places. At 96 pixels the edges look blocky and the center is messy, because the arms get thinner than one pixel there. At 384 pixels the arms meet cleanly in the center. So 96 pixels is enough for the overall pattern, but not for the finest details in the center.

![N = 384](images/pattern_N384.png)


Learning and limitations: I found this assignment hard to understand, but when jumping into it and playing around i figured it out, i think. I talked alot with classmates about how to do different things, which also helped alot. I understand how to make patterns and the RGB system seems to make sense now. The locked random is also a nice way of creating the same "random" picture each time, making it easier to control whats going on when making the rest of the script. I still feel limited in many parts of python. I dont think i would be able to make this assignment without a template. 

## AI Assistance Record

### Tools and Scope

Interface: ClickUp Brain (AI assistant built into ClickUp).
Model: Claude Opus 5.5 
Dates:4–6 November 2026.
Mode: Chat
Purpose: Explaining the starter code and Git, suggesting the spiral formula, debugging errors, reviewing my script.
Affected parts: Sections 2–5 of Assignment_1.py (spiral, RGB channels), the extra save line for the parameter study.

### Selected Interactions

1. Spiral instead of rings
Request: "Could we make a spiral instead of normal rings?"

Response: spiral = 0.5 + 0.5 * np.cos(2 * np.pi * ring_freq * distance + arms * angle), with the explanation that arms must be a whole number, otherwise a seam appears where the angle jumps from −π to π.

Contribution and decision: Section 3 of Assignment_1.py (commit "Step 3. Making pattern"). Before, I had only the starter ramp, after, I had the spiral. 

Checks and learning: I expected rings that twist into arms. I ran the script and saw a spiral. Setting arms to 0 would give plain rings, which helped me understand that the distance part makes the rings and the angle part twists them.

2. Different RGB channels
Request: "and now i need help creating rgb colors that shifts"

Response: Three versions of the spiral with phase offsets + 2*np.pi/3 and + 4*np.pi/3, each multiplied by stripes.

Contribution and decision: In section 4 of Assignment_1.py, which replaced red = green = blue = field.copy() (a grey image).

Checks and learning: At first I thought `0.5 +` caused the rotation. The AI corrected me: the phase offset at the end rotates the colors, while `0.5 + 0.5·` only moves the values from −1..1 to 0..1. I worked through a pixel example (1.0, 0.25, 0.25) and understood why a dark stripe gives black: anything times zero is zero. I ran the script and saw the rainbow spiral with black stripes, and the RGB range printed between 0 and 1. I also played around with the different colors making single colors from the spiral go through the stripes. 

3. Debugging and review
Request: "My script aint working, can you tell me why and how to fix"

Response: The AI found a typo (`cx, xy` instead of `cx, cy`), a leftover starter line that overwrote my field with the ramp, an accidental edit that merged a code line and a comment (a SyntaxError), and later that I had deleted the RGB checks.

Contribution and decision: Fixes in sections 3 and 4. I accepted all of them and restored the RGB checks, because they confirm the image has the right shape and valid colors.

Checks and learning: After the fixes, I ran the script myself, and it worked without errors. I learned to read Python error messages (the line number points to where the problem is) and that the checks are there to catch mistakes before the picture is shown.


## References

Course starter file for Assignment 1: overall structure, coordinate grid, checks, plotting and saving code.

Course brief (BRIEF.md): requirements, algorithm outline and partial NumPy examples.

Classmate [Lukas (my man)]: the idea of using a seeded random whole number as a frequency. I adapted it for the spiral's ring frequency and number of arms instead of the stripes.

ClickUp Brain (AI assistant, Claude Opus 5.5): the spiral formula, phase-shifted RGB channels, debugging and README drafting. See AI Assistance Record.

NumPy documentation:
  - `numpy.linspace`, `numpy.meshgrid`: https://numpy.org/doc/stable/reference/generated/numpy.meshgrid.html
  - `numpy.arctan2`: https://numpy.org/doc/stable/reference/generated/numpy.arctan2.html
  - `numpy.tanh`: https://numpy.org/doc/stable/reference/generated/numpy.tanh.html
  - `numpy.random.default_rng` and `Generator.integers`: https://numpy.org/doc/stable/reference/random/generated/numpy.random.Generator.integers.html
- **Matplotlib documentation:**
  - `imshow`: https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.imshow.html
  - `plot_surface`: https://matplotlib.org/stable/api/_as_gen/mpl_toolkits.mplot3d.axes3d.Axes3D.plot_surface.html
  - `imsave`: https://matplotlib.org/stable/api/_as_gen/matplotlib.pyplot.imsave.html

