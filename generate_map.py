#!/usr/bin/env python3
"""
Carte du Monde Fantasy — V3
Génère une carte détaillée et réaliste avec:
- Continent organique aux côtes irrégulières (fractal noise)
- Biomes justifiés géographiquement (effets d'ombre pluviométrique, latitude)
- Chaînes montagneuses naturelles
- Réseau de rivières (flow accumulation)
- Noms de lieux, routes commerciales, marqueurs de créatures
- Style dark fantasy : fond sombre, couleurs terreuses, étiquettes élégantes

Usage: python generate_map.py
Output: world_map_v3.png (1920x1080+)
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch
from matplotlib.collections import LineCollection
from scipy import ndimage
from scipy.spatial import cKDTree
import random
import os

# ─── Reproducibility ───
SEED = 42
np.random.seed(SEED)
random.seed(SEED)

# ─── Canvas dimensions ───
W, H = 1920, 1280
DPI = 100
fig_w, fig_h = W / DPI, H / DPI

# ─── Coordinate grid ───
xs = np.linspace(0, 100, W)
ys = np.linspace(0, 100, H)
X, Y = np.meshgrid(xs, ys)

# ─── Helpers ───
def fractal_noise(width, height, octaves=6, persistence=0.55, scale=0.02, seed=SEED):
    """Generate multi-octave fractal noise (Perlin-like via FFT or random smoothing)."""
    rng = np.random.RandomState(seed)
    noise = np.zeros((height, width))
    amplitude = 1.0
    total_amp = 0.0
    for o in range(octaves):
        freq = scale * (2 ** o)
        amp = amplitude ** o * persistence
        # Create low-res noise then upsample
        lr_w = max(4, int(width * freq))
        lr_h = max(4, int(height * freq))
        lr = rng.rand(lr_h, lr_w)
        # Smooth upscale
        zoom_h = height / lr_h
        zoom_w = width / lr_w
        upsampled = ndimage.zoom(lr, (zoom_h, zoom_w), order=3, mode='reflect')
        if upsampled.shape[0] >= height and upsampled.shape[1] >= width:
            noise += amp * upsampled[:height, :width]
        else:
            # Pad
            padded = np.zeros((height, width))
            ph, pw = upsampled.shape
            padded[:ph, :pw] = upsampled[:height, :width]
            noise += amp * padded
        total_amp += amp ** o
    return noise / (total_amp + 1e-10)

def smooth(arr, sigma=8):
    return ndimage.gaussian_filter(arr, sigma=sigma)

def distance_transform_mask(mask):
    """Distance from True cells to nearest False cell."""
    inv = ~mask
    if inv.all():
        return np.zeros_like(mask, dtype=float)
    dist = ndimage.distance_transform_edt(inv)
    return dist

# ─── 1. CONTINENT SHAPE ───
# Build organic continent from overlapping radial functions + noise
# Center the continent slightly, elongated east-west

# Continent mask: overlapping ellipses for organic shape
def continent_shape(X, Y, seed=SEED):
    rng = np.random.RandomState(seed + 1)
    # Main blob - elongated
    cx, cy = 52, 48
    # Use multiple Gaussian-like blobs
    blobs = [
        (cx, cy, 38, 28, 1.0),       # main body
        (cx + 18, cy - 5, 22, 20, 0.7),  # east extension
        (cx - 20, cy + 3, 20, 18, 0.6),  # west lobe
        (cx - 8, cy + 20, 18, 16, 0.5),  # north extension
        (cx + 8, cy - 18, 16, 15, 0.5),  # south extension
        (cx - 30, cy - 8, 14, 14, 0.4),  # far west peninsula
        (cx + 28, cy + 15, 12, 10, 0.35), # NE peninsula
    ]
    field = np.zeros_like(X)
    for bx, by, rx, ry, w in blobs:
        d = ((X - bx) / rx) ** 2 + ((Y - by) / ry) ** 2
        field += w * np.exp(-d * 1.5)
    # Add fractal noise to make coastlines irregular
    noise = fractal_noise(W, H, octaves=5, persistence=0.4, scale=0.004, seed=seed + 2)
    noise = (noise - noise.min()) / (noise.max() - noise.min() + 1e-10)
    noise = noise * 2 - 1  # [-1, 1]
    field += noise * 0.35
    # Threshold
    threshold = 0.45
    mask = field > threshold
    # Smooth the mask edges
    mask_smooth = ndimage.gaussian_filter(mask.astype(float), sigma=3) > 0.5
    return mask_smooth, field

continent_mask, continent_field = continent_shape(X, Y, seed=SEED)

# ─── 2. ELEVATION ───
# Base elevation from continent field, plus mountain ridges

# Mountain ridges - defined as lines with Gaussian falloff
def mountain_ridge(X, Y, points, width=8.0, height_boost=1.0):
    """Create a mountain ridge along a polyline."""
    from scipy.interpolate import interp1d
    pts = np.array(points)
    t = np.linspace(0, 1, 200)
    # Interpolate
    fx = interp1d(np.linspace(0, 1, len(pts)), pts[:, 0], kind='cubic')
    fy = interp1d(np.linspace(0, 1, len(pts)), pts[:, 1], kind='cubic')
    ridge_x = fx(t)
    ridge_y = fy(t)
    # Distance from each grid point to nearest ridge point
    ridge_pts = np.column_stack([ridge_x, ridge_y])
    tree = cKDTree(ridge_pts)
    # Query in chunks to avoid memory issues
    pts_flat = np.column_stack([X.ravel(), Y.ravel()])
    dists = []
    chunk_size = 500000
    for i in range(0, len(pts_flat), chunk_size):
        chunk = pts_flat[i:i+chunk_size]
        d, _ = tree.query(chunk)
        dists.extend(d)
    dists = np.array(dists).reshape(X.shape)
    ridge_field = np.exp(-(dists / width) ** 2)
    # Add noise along ridge
    noise = fractal_noise(W, H, octaves=4, persistence=0.5, scale=0.01, seed=hash(str(points)) % 1000)
    ridge_field *= 0.7 + 0.3 * noise
    return ridge_field * height_boost

# Define mountain ridges strategically:
# - Empire Lumineux: center-east plateau + mountains → central-east ridge
# - Sorcellerie/Citadelle: west mountains → western ridge
# - Art Naturel: north-east volcanos → NE highlands
# - Art Runique: north mountains/iron → northern ridge
# - Art de l'Astrologie: south-west rocky arid mountains → SW ridge
# - Tiseurs: center (scattered, hidden)

# Central mountain spine (Empire + central) — narrower
central_ridge = mountain_ridge(X, Y, [
    (45, 60), (50, 55), (55, 52), (58, 48), (60, 44), (62, 40)
], width=6, height_boost=1.0)

# Western mountains (Sorcellerie / Citadelle) — narrower
western_ridge = mountain_ridge(X, Y, [
    (20, 55), (24, 48), (28, 42), (32, 38), (35, 35)
], width=5, height_boost=0.9)

# Northern mountains (Art Runique - iron) — narrower
northern_ridge = mountain_ridge(X, Y, [
    (30, 75), (38, 78), (46, 76), (54, 74), (60, 70)
], width=5, height_boost=0.85)

# North-east highlands (Art Naturel - volcanos) — narrower
ne_highland = mountain_ridge(X, Y, [
    (62, 72), (68, 68), (72, 64), (75, 58), (73, 52)
], width=7, height_boost=0.7)

# Volcanic hotspots in NE
volcano1 = np.exp(-((X - 68) ** 2 + (Y - 66) ** 2) / (2 * 6 ** 2))
volcano2 = np.exp(-((X - 73) ** 2 + (Y - 60) ** 2) / (2 * 5 ** 2))

# South-west rocky mountains (Astrologie - arid, rocky)
sw_ridge = mountain_ridge(X, Y, [
    (15, 30), (18, 25), (22, 20), (26, 16), (30, 14)
], width=8, height_boost=0.6)

# South-east transition (Art du Sang - steppes, not high mountains)
se_hills = mountain_ridge(X, Y, [
    (55, 20), (58, 18), (62, 16), (66, 18)
], width=14, height_boost=0.3)

# Combine elevation — ridges dominate, not a central dome
elevation = np.zeros_like(X, dtype=float)
elevation += central_ridge * 0.55
elevation += western_ridge * 0.50
elevation += northern_ridge * 0.45
elevation += ne_highland * 0.38
elevation += volcano1 * 0.18
elevation += volcano2 * 0.14
elevation += sw_ridge * 0.28
elevation += se_hills * 0.18
# Base continent elevation (low, just above sea level)
elevation += continent_field * 0.15

# Add general terrain noise
terrain_noise = fractal_noise(W, H, octaves=5, persistence=0.45, scale=0.006, seed=SEED + 10)
elevation += terrain_noise * 0.12

# Mask out ocean
elevation[~continent_mask] = -0.5  # ocean floor
# Smooth
elevation = ndimage.gaussian_filter(elevation, sigma=2)

# Normalize elevation on land
land_elev = elevation.copy()
land_vals = land_elev[continent_mask]
elev_min, elev_max = land_vals.min(), land_vals.max()
land_elev_norm = np.zeros_like(elevation)
mask_valid = continent_mask & (elev_max > elev_min)
if mask_valid.any():
    land_elev_norm[mask_valid] = (elevation[mask_valid] - elev_min) / (elev_max - elev_min)

# ─── 3. MOISTURE / RAINFALL ───
# Simulate wind from the west/southwest carrying moisture
# Rain shadow effect: western mountains block moisture → east is drier
# Coastal areas wetter, interior drier (except where winds bring rain)

# Wind direction: predominantly from the west/southwest
wind_noise = fractal_noise(W, H, octaves=3, persistence=0.3, scale=0.003, seed=SEED + 20)

# Base moisture: higher near coast, decreases inland
# West coast gets more rain (windward), east of mountains gets less (rain shadow)
coast_dist = distance_transform_mask(continent_mask)
coast_dist_normalized = coast_dist / (coast_dist.max() + 1e-10)

# Moisture decreases from west to east (windward to leeward)
# But south has different pattern (trade winds from south for the SW desert)
moisture = np.zeros_like(X)
# West-facing coast is wet
moisture += np.exp(-((X - 5) / 30) ** 2) * 0.5  # western moisture
# General coastal moisture
moisture += np.exp(-coast_dist_normalized * 2) * 0.4
# Rain shadow: reduce moisture east of western mountains
western_mask = western_ridge > 0.15
# Shadow extends east
for i in range(W):
    for j in range(H):
        pass  # too slow, use vectorized

# Vectorized rain shadow
# For each column, if there's mountain to the west, reduce moisture
shadow_factor = np.ones_like(X)
west_mtn_cummax = np.maximum.accumulate(western_ridge, axis=1)  # cumulative max from west
shadow_factor = 1.0 - west_mtn_cummax * 0.5
shadow_factor = np.clip(shadow_factor, 0.3, 1.0)

# Also central mountains cast shadow
central_mtn_cummax = np.maximum.accumulate(central_ridge, axis=1)
shadow_factor_central = 1.0 - central_mtn_cummax * 0.4
shadow_factor_central = np.clip(shadow_factor_central, 0.4, 1.0)

moisture = moisture * shadow_factor * shadow_factor_central

# South-west: particularly dry (high-pressure desert system, rain shadow from western mountains)
sw_dry = np.exp(-((X - 20) ** 2 + (Y - 18) ** 2) / (2 * 15 ** 2))
moisture -= sw_dry * 0.45  # stronger rain shadow

# North-east: also somewhat drier (latitude effect, but with volcanos)
ne_dry = np.exp(-((X - 70) ** 2 + (Y - 65) ** 2) / (2 * 22 ** 2))
moisture -= ne_dry * 0.15

# South-east: arid (rain shadow from central mountains, Art du Sang territory)
se_dry = np.exp(-((X - 62) ** 2 + (Y - 18) ** 2) / (2 * 16 ** 2))
moisture -= se_dry * 0.3

# Add noise
moisture += wind_noise * 0.15
moisture = np.clip(moisture, 0, 1)
# Only on land
moisture_ocean = np.where(continent_mask, moisture, 0)

# ─── 4. BIOME CLASSIFICATION ───
# Based on elevation, moisture, latitude, and special rules

def classify_biomes(elev, moist, mask, continent_mask):
    """Classify each cell into a biome with geographically justified logic."""
    biome = np.full_like(elev, -1, dtype=int)  # -1 = ocean
    
    # Ocean: outside continent mask
    ocean_mask = ~continent_mask
    
    # Land biomes
    land = continent_mask.copy()
    
    # Snowy peaks: very high elevation only (narrow ridges)
    snow = land & (elev > 0.85)
    
    # Mountains: high elevation (narrow bands along ridges)
    mountain = land & (elev > 0.68) & ~snow
    
    # Highland / rocky: medium-high elevation
    highland = land & (elev > 0.52) & ~mountain & ~snow
    
    # Now classify lowlands by moisture:
    # Desert: very low moisture (rain shadow zones)
    # Steppe: low moisture
    # Plains: moderate moisture
    # Forest: high moisture
    # Ancient forest: very high moisture in NE
    
    lowland = land & ~snow & ~mountain & ~highland
    
    # Desert: very dry, specifically in SW (rain shadow from western mountains)
    desert = lowland & (moist < 0.22)
    
    # Arid steppe: dry but not desert (SE territory of Art du Sang)
    steppe = lowland & (moist >= 0.22) & (moist < 0.38)
    
    # Forest: wet areas, especially NE (Art Naturel)
    forest = lowland & (moist >= 0.50)
    
    # Ancient forest: very wet, specifically NE
    ancient_forest = lowland & (moist > 0.55) & (X > 58) & (Y > 52)
    forest = forest & ~ancient_forest
    
    # Plains: moderate moisture (between steppe and forest)
    remaining_low = lowland & ~desert & ~steppe & ~forest & ~ancient_forest
    plains = remaining_low & (moist >= 0.38)
    
    # Anything still unassigned → plains
    unassigned_low = remaining_low & ~plains
    plains = plains | unassigned_low
    
    # Assign biome codes
    # 0=deep ocean, 1=coastal ocean, 2=desert, 3=steppe, 4=plains,
    # 5=forest, 6=ancient_forest, 7=highland, 8=mountain, 9=snow
    
    biome[~continent_mask] = 0  # deep ocean
    # Coastal ocean: near continent
    coastal_ocean_dist = distance_transform_mask(~continent_mask)
    coastal_ocean = ~continent_mask & (coastal_ocean_dist < 12)
    biome[coastal_ocean] = 1
    
    biome[desert & continent_mask] = 2
    biome[steppe & continent_mask] = 3
    biome[plains & continent_mask] = 4
    biome[forest & continent_mask] = 5
    biome[ancient_forest] = 6
    biome[highland & continent_mask] = 7
    biome[mountain & continent_mask] = 8
    biome[snow] = 9
    
    # Ensure all land has a biome
    unassigned = continent_mask & (biome == -1)
    if unassigned.any():
        biome[unassigned] = 4  # default to plains
    
    return biome

biome = classify_biomes(land_elev_norm, moisture, continent_mask, continent_mask)

# ─── 5. COLOR MAP ───
# Dark fantasy palette: earthy, muted, elegant on dark background

# Biome colors (dark fantasy)
biome_colors = {
    0: (8, 14, 28),       # deep ocean - very dark blue
    1: (18, 30, 52),      # coastal ocean - dark teal-blue
    2: (120, 95, 55),     # desert - sandy brown
    3: (90, 85, 55),      # steppe - dry grass / arid yellow-green
    4: (55, 62, 42),      # plains - dark olive green
    5: (35, 48, 32),      # forest - dark green
    6: (25, 38, 22),      # ancient forest - very dark green
    7: (62, 55, 45),      # highland - rocky brown
    8: (75, 65, 55),      # mountain - stone brown
    9: (130, 125, 118),   # snow - pale gray
}

# Create RGB image
rgb = np.zeros((H, W, 3), dtype=np.float32)
for code, (r, g, b) in biome_colors.items():
    mask = biome == code
    rgb[mask] = [r / 255, g / 255, b / 255]

# Add elevation shading (hillshade effect)
# Compute gradients for shading
gy, gx = np.gradient(land_elev_norm)
slope = np.sqrt(gx ** 2 + gy ** 2)
# Light from NW
aspect = np.arctan2(-gx, gy)
# Hillshade
light_az = 315.0 * np.pi / 180.0
light_el = 45.0 * np.pi / 180.0
hillshade = np.sin(light_el) * np.cos(aspect - light_az) * 0.5 + 0.5
# Only apply on land
land_mask = continent_mask
shade_factor = np.ones_like(rgb)
shade_factor[land_mask, 0] = 0.7 + 0.3 * hillshade[land_mask]
shade_factor[land_mask, 1] = 0.7 + 0.3 * hillshade[land_mask]
shade_factor[land_mask, 2] = 0.7 + 0.3 * hillshade[land_mask]
rgb = rgb * shade_factor

# Add subtle texture
texture = fractal_noise(W, H, octaves=3, persistence=0.3, scale=0.05, seed=SEED + 30)
texture = (texture - texture.min()) / (texture.max() - texture.min() + 1e-10)
for c in range(3):
    rgb[land_mask, c] += (texture[land_mask] - 0.5) * 0.06

rgb = np.clip(rgb, 0, 1)

# Ocean gradient: darker deeper (distance from coast into the ocean)
ocean_to_land = distance_transform_mask(continent_mask)  # distance from ocean to nearest land
ocean_depth = np.clip(ocean_to_land / 20.0, 0, 1)
for c in range(3):
    deep = biome_colors[0][c] / 255
    coastal = biome_colors[1][c] / 255
    ocean_mask = ~continent_mask
    # Blend: near coast = coastal color, far = deep ocean color
    depth_factor = ocean_depth[ocean_mask]
    rgb[ocean_mask, c] = coastal * (1 - depth_factor) + deep * depth_factor

# ─── 6. RIVER NETWORK ───
# Generate rivers by following elevation gradients from high to low

def generate_rivers(elevation, continent_mask, num_rivers=22, seed=SEED):
    """Generate river paths from high points to the ocean using gradient descent."""
    rng = np.random.RandomState(seed + 50)
    rivers = []
    
    # Find high points on land
    land_elev = elevation.copy()
    land_elev[~continent_mask] = -999
    
    for i in range(num_rivers):
        # Pick a random high point, weighted by elevation
        high_mask = continent_mask & (elevation > 0.35)
        if not high_mask.any():
            continue
        high_pts = np.argwhere(high_mask)
        weights = elevation[high_mask] ** 2
        weights = weights / weights.sum()
        idx = rng.choice(len(high_pts), p=weights)
        start = high_pts[idx]  # (row, col) = (y, x)
        
        # Trace downhill with smooth gradient descent
        path = [tuple(start)]
        current = np.array(start, dtype=float)
        max_steps = 500
        step_size = 2.0  # pixels per step
        
        for step in range(max_steps):
            r, c = int(current[0]), int(current[1])
            # Get local gradient
            r_min = max(1, r - 3)
            r_max = min(H - 2, r + 3)
            c_min = max(1, c - 3)
            c_max = min(W - 2, c + 3)
            
            # Sub-grid for gradient computation
            local_elev = land_elev[r_min:r_max+1, c_min:c_max+1]
            gy, gx = np.gradient(local_elev)
            # Local gradient at center
            cy, cx = r - r_min, c - c_min
            dy = gy[cy, cx]
            dx = gx[cy, cx]
            
            # Move downhill
            norm = np.sqrt(dx**2 + dy**2) + 1e-10
            new_r = current[0] - step_size * dy / norm
            new_c = current[1] - step_size * dx / norm
            
            new_r_int, new_c_int = int(new_r), int(new_c)
            
            # Check bounds and ocean
            if new_r_int < 0 or new_r_int >= H or new_c_int < 0 or new_c_int >= W:
                break
            if not continent_mask[new_r_int, new_c_int]:
                path.append((new_r_int, new_c_int))
                break
            
            current = np.array([new_r, new_c])
            path.append((int(new_r), int(new_c)))
            
            # Stop if we're not making progress
            if step > 5:
                last5 = path[-5:]
                if all(p[0] == last5[0][0] and p[1] == last5[0][1] for p in last5[1:]):
                    break
        
        if len(path) > 15:
            # Smooth the path
            if len(path) > 10:
                smoothed = []
                for j in range(len(path)):
                    window = path[max(0, j-3):min(len(path), j+4)]
                    sr = sum(p[0] for p in window) / len(window)
                    sc = sum(p[1] for p in window) / len(window)
                    smoothed.append((int(sr), int(sc)))
                path = smoothed
            rivers.append(path)
    
    return rivers

rivers = generate_rivers(land_elev_norm, continent_mask, num_rivers=22, seed=SEED)

# Draw rivers on the RGB image
river_color = np.array([0.18, 0.25, 0.35])
for river in rivers:
    for idx in range(len(river) - 1):
        r1, c1 = river[idx]
        r2, c2 = river[idx + 1]
        # Draw with width based on position (wider downstream)
        progress = idx / max(len(river) - 1, 1)
        width = 1 + int(progress * 2)  # 1-3 pixels
        steps = max(abs(r2 - r1), abs(c2 - c1), 1)
        for s in range(steps + 1):
            r = int(r1 + (r2 - r1) * s / steps)
            c = int(c1 + (c2 - c1) * s / steps)
            for dr in range(-width, width + 1):
                for dc in range(-width, width + 1):
                    if dr*dr + dc*dc <= width*width + 1:
                        rr, cc = r + dr, c + dc
                        if 0 <= rr < H and 0 <= cc < W:
                            rgb[rr, cc] = river_color

# ─── 7. PLACEMENT DATA ───
# Define all key locations with coordinates and properties

# Convert (x, y) in 0-100 space to pixel (row, col)
def to_pixel(x, y):
    col = int(x / 100 * W)
    row = int((100 - y) / 100 * H)  # flip y
    return row, col

# ─── Tribe territories ───
# Empire Lumineux: center-east, plateau/mountains, capital with cathedral
# Sorcellerie/Citadelle: west, mountains
# Art Naturel: north-east, ancient forests + volcanos
# Art Runique: north, mountains/iron mines
# Art du Sang: south-east, arid steppes nomades
# Art de l'Astrologie: south-west, desert + seaside, city-states, rocky arid mountains
# Tiseurs de Rangs: center, dispersed/hidden
# Art de l'Eloquence: center-west, plains, disappeared

tribes = {
    'Empire Lumineux': {
        'center': (58, 45),
        'color': '#D4A84B',  # gold
        'territory_radius': 12,
        'icon': 'cathedral',
    },
    'Sorcellerie (Citadelle)': {
        'center': (26, 38),
        'color': '#9B6FB5',  # purple
        'territory_radius': 10,
        'icon': 'tower',
    },
    'Art Naturel': {
        'center': (68, 62),
        'color': '#5A9B4E',  # green
        'territory_radius': 11,
        'icon': 'tree',
    },
    'Art Runique': {
        'center': (45, 75),
        'color': '#C97A3F',  # copper/rust
        'territory_radius': 10,
        'icon': 'rune',
    },
    'Art du Sang': {
        'center': (62, 18),
        'color': '#B8392E',  # blood red
        'territory_radius': 10,
        'icon': 'shaman',
    },
    'Art de l\'Astrologie': {
        'center': (22, 22),
        'color': '#4EC5D4',  # cyan
        'territory_radius': 12,
        'icon': 'crystal',
    },
    'Tiseurs de Rangs': {
        'center': (48, 48),
        'color': '#5A5A6A',  # dark gray
        'territory_radius': 8,
        'icon': 'hidden',
    },
    'Art de l\'Eloquence': {
        'center': (40, 38),
        'color': '#7A8FB5',  # muted blue
        'territory_radius': 9,
        'icon': 'lost',
    },
}

# ─── Named locations ───
named_locations = [
    # Empire Lumineux
    {'name': 'Aethelar', 'x': 60, 'y': 46, 'type': 'capital', 'desc': 'Capitale impériale — Cathédrale de la Lumière'},
    {'name': 'Porte de l\'Aube', 'x': 56, 'y': 43, 'type': 'city', 'desc': 'Ville sainte'},
    {'name': 'Vauriac', 'x': 63, 'y': 48, 'type': 'town', 'desc': 'Ville frontière est'},
    {'name': 'Forge-Lumière', 'x': 55, 'y': 49, 'type': 'town', 'desc': 'Arsenal impérial'},
    
    # Sorcellerie / Citadelle
    {'name': 'La Citadelle', 'x': 26, 'y': 38, 'type': 'landmark', 'desc': 'Tour immense des sorciers'},
    {'name': 'Valdric', 'x': 22, 'y': 42, 'type': 'town', 'desc': 'Village d\'artefactiers'},
    {'name': 'Mornhelm', 'x': 30, 'y': 36, 'type': 'town', 'desc': 'Col des duels'},
    
    # Art Naturel
    {'name': 'Sylvaën', 'x': 68, 'y': 64, 'type': 'landmark', 'desc': 'Cœur de la forêt ancestrale'},
    {'name': 'Volcan d\'Irith', 'x': 71, 'y': 66, 'type': 'volcano', 'desc': 'Point névralgique volcanique'},
    {'name': 'Bosquet des Ancêtres', 'x': 66, 'y': 60, 'type': 'landmark', 'desc': 'Mémoire fongique'},
    
    # Art Runique
    {'name': 'Karak-Dûn', 'x': 44, 'y': 76, 'type': 'city', 'desc': 'Capitale des clans du fer'},
    {'name': 'Mines de Fer-Noir', 'x': 48, 'y': 73, 'type': 'mine', 'desc': 'Mines de fer ancestrales'},
    {'name': 'Forge-de-Pierre', 'x': 40, 'y': 78, 'type': 'town', 'desc': 'Forge des golemistes'},
    
    # Art du Sang
    {'name': 'Steppe de Gor', 'x': 62, 'y': 18, 'type': 'landmark', 'desc': 'Territoire nomade'},
    {'name': 'Camp du Shaman-Roi', 'x': 60, 'y': 20, 'type': 'camp', 'desc': 'Campement du shaman'},
    
    # Art de l'Astrologie
    {'name': 'Oasis de Zahir', 'x': 22, 'y': 22, 'type': 'city', 'desc': 'Cité-État du désert'},
    {'name': 'Port de Mirzah', 'x': 15, 'y': 28, 'type': 'port', 'desc': 'Port + dessalinisation'},
    {'name': 'Cimetières des Géants', 'x': 28, 'y': 16, 'type': 'landmark', 'desc': 'Champs de cristal'},
    {'name': 'Tour des Astres', 'x': 25, 'y': 19, 'type': 'landmark', 'desc': 'Observatoire principal'},
    {'name': 'Cité de Sélénis', 'x': 18, 'y': 25, 'type': 'city', 'desc': 'Cité-État'},
    
    # Tiseurs (hidden)
    {'name': 'Antre de Tserand', 'x': 48, 'y': 48, 'type': 'hidden', 'desc': 'Caché, lieu secret'},
    
    # Art de l'Eloquence (disparu)
    {'name': 'Ruines de l\'Eloquence', 'x': 40, 'y': 38, 'type': 'ruins', 'desc': 'Vestiges de l\'art perdu'},
    
    # Ports et culture maritime
    {'name': 'Port de Tiderion', 'x': 35, 'y': 50, 'type': 'port', 'desc': 'Grand port commerçant'},
    {'name': 'Baie d\'Ethmar', 'x': 50, 'y': 30, 'type': 'port', 'desc': 'Port sud'},
    {'name': 'Éscale de Corwyn', 'x': 45, 'y': 65, 'type': 'port', 'desc': 'Port nord'},
]

# ─── Trade routes ───
trade_routes = [
    {'from': 'Aethelar', 'to': 'La Citadelle', 'type': 'land'},  # Empire → Sorciers
    {'from': 'Aethelar', 'to': 'Oasis de Zahir', 'type': 'land'},  # Empire → Astrologues
    {'from': 'Aethelar', 'to': 'Karak-Dûn', 'type': 'land'},  # Empire → Runiques
    {'from': 'Aethelar', 'to': 'Port de Tiderion', 'type': 'land'},
    {'from': 'La Citadelle', 'to': 'Oasis de Zahir', 'type': 'land'},  # Sorciers → Astrologues (crystal trade)
    {'from': 'La Citadelle', 'to': 'Port de Tiderion', 'type': 'land'},
    {'from': 'Oasis de Zahir', 'to': 'Port de Mirzah', 'type': 'land'},
    {'from': 'Karak-Dûn', 'to': 'Éscale de Corwyn', 'type': 'land'},
    {'from': 'Aethelar', 'to': 'Sylvaën', 'type': 'land'},  # Empire → Naturels
    {'from': 'Steppe de Gor', 'to': 'Aethelar', 'type': 'land'},  # Nomades → Empire
    # Maritime routes
    {'from': 'Port de Tiderion', 'to': 'Port de Mirzah', 'type': 'sea'},
    {'from': 'Port de Tiderion', 'to': 'Baie d\'Ethmar', 'type': 'sea'},
    {'from': 'Baie d\'Ethmar', 'to': 'Éscale de Corwyn', 'type': 'sea'},
    {'from': 'Port de Mirzah', 'to': 'Éscale de Corwyn', 'type': 'sea'},
]

# ─── Creature markers ───
creature_markers = [
    {'name': 'Élevages de Wyvernes', 'x': 57, 'y': 42, 'icon': 'wyvern', 'desc': 'Cavalerie aérienne impériale'},
    {'name': 'Cimetières de Géants', 'x': 28, 'y': 16, 'icon': 'giant', 'desc': 'Cristaux fossiles'},
    {'name': 'Forêt Ancestrale', 'x': 68, 'y': 62, 'icon': 'ancient_forest', 'desc': 'Hippogriffes, ancêtres fusionnés'},
    {'name': 'Nids de Griffons', 'x': 50, 'y': 60, 'icon': 'griffin', 'desc': 'Pics montagneux'},
    {'name': 'Repaire des Dragons', 'x': 65, 'y': 35, 'icon': 'dragon', 'desc': 'Anciens et rares'},
    {'name': 'Lézards de Traîneau', 'x': 24, 'y': 19, 'icon': 'lizard', 'desc': 'Transport dans le désert'},
    {'name': 'Condors Géants', 'x': 16, 'y': 14, 'icon': 'condor', 'desc': 'Chevaucheurs cachés'},
    {'name': 'Raies des Dunes', 'x': 30, 'y': 20, 'icon': 'stingray', 'desc': 'Désert vivant'},
]

# ─── 8. RENDERING ───
fig, ax = plt.subplots(1, 1, figsize=(fig_w, fig_h), dpi=DPI)
ax.imshow(rgb, extent=[0, 100, 0, 100], origin='upper', aspect='auto', interpolation='bilinear')
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis('off')

# Build name → location lookup
loc_lookup = {loc['name']: loc for loc in named_locations}

# ─── Draw territory borders (dashed, semi-transparent) ───
from matplotlib.patches import FancyBboxPatch, Circle, Polygon as MplPolygon
from matplotlib.lines import Line2D

for tname, tdata in tribes.items():
    cx, cy = tdata['center']
    r = tdata['territory_radius']
    color = tdata['color']
    # Draw territory circle (dashed)
    circle = Circle((cx, cy), r, fill=False, edgecolor=color, linewidth=1.2,
                     linestyle='--', alpha=0.35, zorder=5)
    ax.add_patch(circle)
    
    # If hidden/lost tribe, different style
    if tname == 'Tiseurs de Rangs':
        circle2 = Circle((cx, cy), r + 3, fill=False, edgecolor=color, linewidth=0.5,
                         linestyle=':', alpha=0.2, zorder=5)
        ax.add_patch(circle2)

# ─── Draw trade routes ───
for route in trade_routes:
    if route['from'] not in loc_lookup or route['to'] not in loc_lookup:
        continue
    p1 = loc_lookup[route['from']]
    p2 = loc_lookup[route['to']]
    
    if route['type'] == 'sea':
        # Curved sea route
        mid_x = (p1['x'] + p2['x']) / 2
        mid_y = (p1['y'] + p2['y']) / 2
        # Offset curve outward
        dx, dy = p2['x'] - p1['x'], p2['y'] - p1['y']
        perp_x, perp_y = -dy, dx
        norm = np.sqrt(perp_x**2 + perp_y**2) + 1e-10
        offset = 8
        mid_x += perp_x / norm * offset
        mid_y += perp_y / norm * offset
        
        verts = [(p1['x'], p1['y']), (mid_x, mid_y), (p2['x'], p2['y'])]
        from matplotlib.path import Path as MplPath
        from matplotlib.patches import PathPatch
        path_data = [(MplPath.MOVETO, verts[0]), (MplPath.CURVE3, verts[1]), (MplPath.CURVE3, verts[2])]
        # Simpler: just draw with curve
        codes, verts2 = zip(*path_data)
        pp = PathPatch(MplPath(verts2, codes), fill=False, edgecolor='#7A8C6A',
                       linewidth=1.0, alpha=0.5, linestyle='--', zorder=4)
        ax.add_patch(pp)
    else:
        # Land route: slightly curved line
        mid_x = (p1['x'] + p2['x']) / 2 + random.uniform(-2, 2)
        mid_y = (p1['y'] + p2['y']) / 2 + random.uniform(-2, 2)
        verts = [(p1['x'], p1['y']), (mid_x, mid_y), (p2['x'], p2['y'])]
        from matplotlib.path import Path as MplPath
        from matplotlib.patches import PathPatch
        path_data = [(MplPath.MOVETO, verts[0]), (MplPath.CURVE3, verts[1]), (MplPath.CURVE3, verts[2])]
        codes, verts2 = zip(*path_data)
        pp = PathPatch(MplPath(verts2, codes), fill=False, edgecolor='#B8956B',
                       linewidth=1.2, alpha=0.6, linestyle='-', zorder=4)
        ax.add_patch(pp)

# ─── Draw named locations ───
# Icon styles by type
icon_colors = {
    'capital': '#F5D547',
    'city': '#D4B56A',
    'town': '#9A8A6A',
    'landmark': '#C5A85A',
    'port': '#6BA5C5',
    'volcano': '#E8553A',
    'mine': '#C5805A',
    'camp': '#C58855',
    'hidden': '#666677',
    'ruins': '#7A7A8A',
}

icon_sizes = {
    'capital': 1.8,
    'city': 1.2,
    'town': 0.8,
    'landmark': 1.0,
    'port': 1.0,
    'volcano': 1.0,
    'mine': 0.9,
    'camp': 0.8,
    'hidden': 0.7,
    'ruins': 0.8,
}

for loc in named_locations:
    x, y = loc['x'], loc['y']
    ltype = loc['type']
    name = loc['name']
    desc = loc.get('desc', '')
    color = icon_colors.get(ltype, '#C5A85A')
    size = icon_sizes.get(ltype, 1.0)
    
    # Draw marker
    if ltype == 'capital':
        # Star for capital
        ax.plot(x, y, marker='*', markersize=size*14, color=color, 
                markeredgecolor='#1A1A1A', markeredgewidth=0.8, zorder=10)
    elif ltype == 'volcano':
        # Triangle for volcano
        ax.plot(x, y, marker='^', markersize=size*12, color=color,
                markeredgecolor='#1A1A1A', markeredgewidth=0.8, zorder=10)
    elif ltype == 'port':
        # Diamond for port
        ax.plot(x, y, marker='D', markersize=size*9, color=color,
                markeredgecolor='#1A1A1A', markeredgewidth=0.5, zorder=10)
    elif ltype == 'hidden':
        # X for hidden
        ax.plot(x, y, marker='x', markersize=size*12, color=color,
                markeredgewidth=2, zorder=10)
    elif ltype == 'ruins':
        # Square outline for ruins
        ax.plot(x, y, marker='s', markersize=size*9, color=color,
                fillstyle='none', markeredgewidth=1.5, zorder=10)
    else:
        # Circle for others
        ax.plot(x, y, marker='o', markersize=size*8, color=color,
                markeredgecolor='#1A1A1A', markeredgewidth=0.5, zorder=10)
    
    # Draw label
    label_offset_y = 2.5
    fontsize = 10 if ltype == 'capital' else 8 if ltype in ('city', 'landmark') else 7
    
    # Smart label offset: avoid overlapping
    if y > 80:
        label_y = y - label_offset_y
    elif y < 15:
        label_y = y + label_offset_y
    else:
        label_y = y + label_offset_y
    
    if x > 85:
        label_x = x - 1
        ha = 'right'
    elif x < 15:
        label_x = x + 1
        ha = 'left'
    else:
        label_x = x
        ha = 'center'
    
    txt = ax.text(label_x, label_y, name, fontsize=fontsize, color='#E8DCC8',
                  ha=ha, va='bottom', fontstyle='italic',
                  path_effects=[pe.withStroke(linewidth=2.5, foreground='#0A0A0A')],
                  zorder=11)

# ─── Draw tribe labels (larger, prominent) ───
for tname, tdata in tribes.items():
    cx, cy = tdata['center']
    color = tdata['color']
    
    # Offset label above territory
    label_y = cy + tdata['territory_radius'] + 2
    
    # Special: Tiseurs hidden, Eloquence disappeared
    if tname == 'Tiseurs de Rangs':
        label_text = 'Tiseurs de Rangs\n(cachés)'
        alpha = 0.5
    elif tname == 'Art de l\'Eloquence':
        label_text = 'Art de l\'Eloquence\n(† disparu)'
        alpha = 0.4
    else:
        label_text = tname
        alpha = 0.85
    
    txt = ax.text(cx, label_y, label_text, fontsize=11, color=color,
                  ha='center', va='center', fontweight='bold',
                  path_effects=[pe.withStroke(linewidth=3, foreground='#0A0A0A')],
                  alpha=alpha, zorder=12)

# ─── Draw creature markers ───
creature_icon_map = {
    'wyvern': ('W', '#E89540'),
    'giant': ('G', '#D4A070'),
    'ancient_forest': ('F', '#4A7A35'),
    'griffin': ('>', '#B89555'),
    'dragon': ('D', '#D44030'),
    'lizard': ('L', '#8AA560'),
    'condor': ('C', '#7A8A9A'),
    'stingray': ('R', '#A08060'),
}

for cm in creature_markers:
    x, y = cm['x'], cm['y']
    icon = cm['icon']
    name = cm['name']
    char, color = creature_icon_map.get(icon, ('*', '#CCCCCC'))
    
    # Draw creature marker (small icon)
    ax.plot(x, y, marker='o', markersize=10, color=color,
            markeredgecolor='#1A1A1A', fillstyle='none',
            markeredgewidth=1.5, alpha=0.7, zorder=9)
    
    # Label
    txt = ax.text(x, y - 2.5, name, fontsize=6.5, color='#B0A58A',
                  ha='center', va='top', fontstyle='italic',
                  path_effects=[pe.withStroke(linewidth=2, foreground='#0A0A0A')],
                  alpha=0.8, zorder=11)

# ─── Draw river labels ───
river_names = [
    {'name': 'Fleuve de l\'Aube', 'x': 55, 'y': 52},
    {'name': 'Rivière de Fer', 'x': 42, 'y': 68},
    {'name': 'Oued de Sélénis', 'x': 20, 'y': 30},
    {'name': 'Fleuve Valdre', 'x': 28, 'y': 45},
    {'name': 'Rivière Gor', 'x': 58, 'y': 25},
    {'name': 'Affluent d\'Irith', 'x': 65, 'y': 55},
]

for rn in river_names:
    ax.text(rn['x'], rn['y'], rn['name'], fontsize=7, color='#5A7A9A',
            ha='center', va='center', fontstyle='italic',
            path_effects=[pe.withStroke(linewidth=2, foreground='#0A0A0A')],
            alpha=0.6, zorder=8)

# ─── Geographic labels ───
geo_labels = [
    {'name': 'Océan du Crépuscule', 'x': 8, 'y': 50, 'rot': 0},
    {'name': 'Mer de l\'Éveil', 'x': 92, 'y': 45, 'rot': 0},
    {'name': 'Océan Boréal', 'x': 50, 'y': 92, 'rot': 0},
    {'name': 'Mer du Sud', 'x': 50, 'y': 6, 'rot': 0},
]

for gl in geo_labels:
    ax.text(gl['x'], gl['y'], gl['name'], fontsize=12, color='#3A5570',
            ha='center', va='center', fontstyle='italic',
            alpha=0.5, zorder=3)

# ─── Draw legend ───
legend_x = 2
legend_y_start = 95
legend_items = [
    (0, 'Océan profond', (8, 14, 28)),
    (1, 'Mer côtière', (18, 30, 52)),
    (2, 'Désert aride', (120, 95, 55)),
    (3, 'Steppe', (90, 85, 55)),
    (4, 'Plaines', (55, 62, 42)),
    (5, 'Forêt', (35, 48, 32)),
    (6, 'Forêt ancestrale', (25, 38, 22)),
    (7, 'Hautes terres', (62, 55, 45)),
    (8, 'Montagnes', (75, 65, 55)),
    (9, 'Pics neigeux', (130, 125, 118)),
]

# Legend box
legend_box = FancyBboxPatch((1.5, 72), 16, 25.5, boxstyle="round,pad=0.3",
                            facecolor='#0D0D12', edgecolor='#3A3A45',
                            linewidth=0.8, alpha=0.85, zorder=15)
ax.add_patch(legend_box)

ax.text(9.5, 96.5, 'LÉGENDE', fontsize=9, color='#C5B595',
        ha='center', va='top', fontweight='bold', zorder=16)

for i, (code, label, (r, g, b)) in enumerate(legend_items):
    y_pos = 94 - i * 2.2
    # Color swatch
    ax.add_patch(FancyBboxPatch((3, y_pos - 0.8), 2.5, 1.5,
                 boxstyle="round,pad=0.1", facecolor=tuple(c/255 for c in (r, g, b)),
                 edgecolor='#3A3A45', linewidth=0.3, zorder=16))
    ax.text(6.5, y_pos, label, fontsize=7, color='#C5B595', va='center', zorder=16)

# Legend section 2: symbols
sym_y = 94 - len(legend_items) * 2.2 - 2

# Marker legend
marker_legend = [
    ('*', '#F5D547', 'Capitale'),
    ('o', '#D4B56A', 'Ville'),
    ('^', '#E8553A', 'Volcan'),
    ('D', '#6BA5C5', 'Port'),
    ('s', '#7A7A8A', 'Ruines'),
    ('x', '#666677', 'Lieu caché'),
    ('--', '#B8956B', 'Route commerciale'),
    ('--', '#7A8C6A', 'Route maritime'),
]

for i, (marker, color, label) in enumerate(marker_legend):
    y_pos = sym_y - i * 2.2
    if marker == '--':
        ax.plot([3, 5.5], [y_pos, y_pos], color=color, linewidth=1.2, linestyle='--', alpha=0.7, zorder=16)
    else:
        ax.plot(4.2, y_pos, marker=marker, markersize=8, color=color,
                markeredgecolor='#1A1A1A', markeredgewidth=0.3, zorder=16)
    ax.text(6.5, y_pos, label, fontsize=6.5, color='#C5B595', va='center', zorder=16)

# ─── Title ───
title_box = FancyBboxPatch((30, 97), 40, 3, boxstyle="round,pad=0.3",
                           facecolor='#0D0D12', edgecolor='#3A3A45',
                           linewidth=0.8, alpha=0.8, zorder=15)
ax.add_patch(title_box)
ax.text(50, 98.5, 'LE MONDE DES CHRONIQUES', fontsize=16, color='#D4B56A',
        ha='center', va='center', fontweight='bold', fontstyle='italic',
        path_effects=[pe.withStroke(linewidth=3, foreground='#0A0A0A')],
        zorder=16)
ax.text(50, 96.5, 'Carte V3 — Terre du Dieu Mort', fontsize=8, color='#8A7A5A',
        ha='center', va='center', fontstyle='italic', zorder=16)

# ─── Compass rose ───
compass_cx, compass_cy = 93, 88
compass_r = 3
# Outer circle
ax.add_patch(Circle((compass_cx, compass_cy), compass_r, fill=False,
             edgecolor='#5A5A6A', linewidth=0.8, alpha=0.6, zorder=15))
# Inner circle
ax.add_patch(Circle((compass_cx, compass_cy), compass_r * 0.7, fill=False,
             edgecolor='#4A4A5A', linewidth=0.5, alpha=0.4, zorder=15))
# North arrow
ax.annotate('N', xy=(compass_cx, compass_cy + compass_r), xytext=(compass_cx, compass_cy + compass_r),
            fontsize=10, color='#D4B56A', ha='center', va='center', fontweight='bold', zorder=16)
ax.annotate('', xy=(compass_cx, compass_cy + compass_r - 0.5),
            xytext=(compass_cx, compass_cy),
            arrowprops=dict(arrowstyle='->', color='#D4B56A', lw=1.5), zorder=16)
# Other directions
for angle, label in [(180, 'S'), (90, 'E'), (270, 'O')]:
    import math
    rad = math.radians(angle)
    lx = compass_cx + compass_r * np.sin(rad)
    ly = compass_cy + compass_r * np.cos(rad)
    ax.text(lx, ly, label, fontsize=7, color='#8A7A5A', ha='center', va='center', zorder=16)

# ─── Save ───
output_path = './world_map_v3.png'
plt.tight_layout(pad=0)
fig.savefig(output_path, dpi=DPI, bbox_inches='tight', pad_inches=0,
            facecolor='#08080C', edgecolor='none')
plt.close()

# Verify
from PIL import Image
img = Image.open(output_path)
print(f"Map saved: {output_path}")
print(f"Resolution: {img.size[0]}x{img.size[1]}")
print(f"File size: {os.path.getsize(output_path) / 1024:.1f} KB")
