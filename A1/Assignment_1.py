from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt

#Creeting grid by defining canvas, domain and meshgrid
canvas_size = 96
domain_size = 1.0
x_coords = np.linspace(0, domain_size, canvas_size)
y_coords = np.linspace(0, domain_size, canvas_size)
x, y = np.meshgrid(x_coords, y_coords)

# 2. Seeded parameters can vary a continuous rule reproducibly.
seed = 42 #This ensures that i get the same numbers each time the code is run.
rng = np.random.default_rng(seed)#Random number locked to the definded seed.

ring_frequency=rng.integers(3, 9) #How tight is the rings. 
arms = rng.integers(3, 9) #How many spiral arms.
print("Seed:", seed, "Ring frequency:", ring_frequency, "Arms:", arms)#Getting values printed. 



# 3.  Im trying to create a spiral that interacts with a striped wave.
#Creating spiral
cx, cy = 0.5, 0.5 #Center of the spiral in the middle of the canvas.
distance = np.sqrt((x - cx)**2 + (y - cy)**2) #Distance from the center of the spiral.
angle = np.arctan2(y - cy, x - cx) #Angle from the center of the spiral.
spiral = 0.5 + 0.5 * np.cos(2 * np.pi * ring_frequency * distance + arms * angle)# the first part(2*pi*ring_req*distance) creates the rings, the second part (arms*angle) creates the arms of the spiral. The np.cos makes the colour repetition.The cosine swings between -1 (dark) and 1 (bright). 



#Stripes
stripe_freq = 5 #number of stripes 
sharpness = 6    # low number is soft stripes, high number is sharp stripes
stripes = 0.5 + 0.5 * np.tanh(sharpness * np.sin(2 * np.pi * stripe_freq * x))  # Values from 0 to 1.

# Interaction: the stripes switch the spiral on and off.
field = spiral * stripes



# 4. Each color channel gets its own version of the spiral.
# A shift of 2*pi/3 spreads the three colors around the spiral.
red_spiral   = 0.5 + 0.5 * np.cos(2 * np.pi * ring_frequency * distance + arms * angle)
green_spiral = 0.5 + 0.5 * np.cos(2 * np.pi * ring_frequency * distance + arms * angle + 2 * np.pi / 3)
blue_spiral  = 0.5 + 0.5 * np.cos(2 * np.pi * ring_frequency * distance + arms * angle + 4 * np.pi / 3)

# The stripes cut through all three channels, so the dark stripes stay dark.
# They turn black since stripes are zero, and anythyng times zero is zero. 
red   = red_spiral * stripes
green = green_spiral * stripes
blue  = blue_spiral * stripes

canvas_rgb = np.stack((red, green, blue), axis=-1)

# Checking the representation before display. 
if canvas_rgb.shape != (canvas_size, canvas_size, 3):
    raise ValueError("Square RGB must have shape (canvas_size, canvas_size, 3)")
if not np.isfinite(canvas_rgb).all():
    raise ValueError("RGB values must be finite")
rgb_min = canvas_rgb.min()
rgb_max = canvas_rgb.max()
print("RGB range:", rgb_min, rgb_max)
if rgb_min < 0.0 or rgb_max > 1.0:
    raise ValueError(
        "RGB values must be in [0, 1]. Inspect your fields and choose an "
        "explicit remapping, or document deliberate clipping before this check."
    )


# 5. Height comes from the red channel, which is the spiral multiplied by the stripes.
height_field = canvas_rgb[:, :, 0]
height_label = "Red channel (spiral x stripes)"

# Fixed limits so both of my picture variants are shown on the same height scale.
height_limits = (0, 1)

# Preserves: the red spiral arms become ridges, and the dark stripes become flat valleys.
# Loses: where green or blue is strongest, red is low, so those arms show up as low areas.


# Im keeping the checks
if height_field.shape != x.shape:
    raise ValueError("Height must have the same shape as the coordinate arrays")
if not np.isfinite(height_field).all():
    raise ValueError("Height values must be finite; inspect your height mapping")
height_min = height_field.min()
height_max = height_field.max()
if height_limits is None:
    # Leave visible space around a flat surface as well as a varying one.
    padding = 0.05 * max(height_max - height_min, abs(height_min), abs(height_max), 1.0)
    height_limits = (height_min - padding, height_max + padding)
if (not np.isfinite(height_limits).all()
        or height_limits[0] >= height_limits[1]):
    raise ValueError("Height limits must be finite and ordered from low to high")
if height_min < height_limits[0] or height_max > height_limits[1]:
    raise ValueError("Height limits must contain all heights; widen the limits")
print("Coordinates / height:", x.shape, y.shape, height_field.shape)
print("Shape:", canvas_rgb.shape, "Range:", canvas_rgb.min(), canvas_rgb.max())
print("Height range:", height_min, height_max, "Display limits:", height_limits)
print("Seed:", seed)

# 6. View the RGB samples with row 0 at the bottom, matching increasing y.
image_fig, image_ax = plt.subplots(figsize=(5, 5))
image_ax.imshow(canvas_rgb, origin="lower",
                extent=(0, domain_size, 0, domain_size), aspect="equal")
image_ax.set_title("Colored spiral with stripes")
image_ax.axis("off")
image_fig.tight_layout()

# 7. 
sample_step = 1
plot_x = x[::sample_step, ::sample_step]
plot_y = y[::sample_step, ::sample_step]
plot_z = height_field[::sample_step, ::sample_step]
plot_rgb = canvas_rgb[::sample_step, ::sample_step]

surface_fig = plt.figure(figsize=(7, 5))
surface_ax = surface_fig.add_subplot(projection="3d")
surface_ax.plot_surface(plot_x, plot_y, plot_z, facecolors=plot_rgb,
                        rstride=1, cstride=1, shade=False, linewidth=0,
                        antialiased=False)
surface_ax.set(xlabel="x coordinate", ylabel="y coordinate",
               zlabel=height_label, zlim=height_limits)
# A shallow vertical display changes the appearance, not the stored heights.
# State this aspect ratio in your write-up; these heights have no physical units.
surface_ax.set_box_aspect((domain_size, domain_size, 0.4), zoom=0.85)
surface_fig.subplots_adjust(left=0.02, right=0.86, bottom=0.10, top=0.98)

# 8. Save both views beside this script. 
output_dir = Path(__file__).resolve().parent / "images"
output_dir.mkdir(exist_ok=True)
plt.imsave(output_dir / "my_pattern.png", canvas_rgb, origin="lower")

#
plt.imsave(output_dir / f"study_sharpness_{sharpness}.png", canvas_rgb, origin="lower")

surface_fig.savefig(output_dir / "my_surface.png", dpi=180)
# Open both saved files and check that orientation and colors correspond.
plt.show()
# plt.close(image_fig)
# plt.close(surface_fig)
#done