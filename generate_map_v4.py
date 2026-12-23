#!/usr/bin/env python3
"""
Carte du Monde Fantasy — V4 « Terre du Dieu Mort »
Style: Warhammer Fantasy 1ère édition / Seigneur des Anneaux — pen-and-ink, dark fantasy, atmosphérique.

Améliorations vs V3:
  - Résolution 3000×2000 (min 2400×1600)
  - Hillshade multi-directionnel sur terrain
  - Rivières vectorielles avec affluents et largeur variable
  - Texture pen-and-ink (stipple + hachures) superposée
  - Côtes fractales détaillées avec bathymétrie
  - Noms de lieux évocateurs (cités, forêts, monts, déserts)
  - Routes commerciales (terrestres + maritimes) avec ports
  - Marqueurs de créatures (wyvernes, géants, griffons, dragons, lézards, condors, raies)
  - Rose des vents décorative, légende complète
  - Typographie hiérarchique avec contour sombre
  - Fond #0a0a10, couleurs terreuses désaturées

Usage:  /path/to/venv/bin/python generate_map_v4.py
Output: ./wiki/world_map.png
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import matplotlib.patheffects as pe
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Circle, Polygon as MplPolygon
from matplotlib.path import Path as MplPath
from matplotlib.patches import PathPatch, FancyArrow
from scipy import ndimage
from scipy.spatial import cKDTree
from scipy.interpolate import interp1d
import random
import math
import os

# ═══════════════════════════════════════════════════════════════
#  CONFIG
# ═══════════════════════════════════════════════════════════════
SEED = 1337
np.random.seed(SEED)
random.seed(SEED)

W, H = 3000, 2000           # pixels de travail pour le terrain
DPI = 200                    # DPI de sortie
FIG_W, FIG_H = W / DPI, H / DPI   # 15×10 inches

OUTPUT_PATH = './wiki/world_map.png'

BG_COLOR = '#0a0a10'

# Grille de coordonnées 0–100
xs = np.linspace(0, 100, W)
ys = np.linspace(0, 100, H)
X, Y = np.meshgrid(xs, ys)


# ═══════════════════════════════════════════════════════════════
#  HELPERS — BRUIT FRACTAL
# ═══════════════════════════════════════════════════════════════
def fractal_noise(width, height, octaves=6, persistence=0.55, scale=0.02, seed=SEED):
    """Bruit fractal multi-octave via zoom d'images aléatoires lissées."""
    rng = np.random.RandomState(seed)
    noise = np.zeros((height, width))
    amplitude = 1.0
    total_amp = 0.0
    for o in range(octaves):
        freq = scale * (2 ** o)
        amp = amplitude ** o * persistence
        lr_w = max(4, int(width * freq))
        lr_h = max(4, int(height * freq))
        lr = rng.rand(lr_h, lr_w)
        zh = height / lr_h
        zw = width / lr_w
        up = ndimage.zoom(lr, (zh, zw), order=3, mode='reflect')
        if up.shape[0] >= height and up.shape[1] >= width:
            noise += amp * up[:height, :width]
        else:
            padded = np.zeros((height, width))
            ph, pw = up.shape
            padded[:ph, :pw] = up[:height, :width]
            noise += amp * padded
        total_amp += amp ** o
    return noise / (total_amp + 1e-10)


def smooth(arr, sigma=6):
    return ndimage.gaussian_filter(arr, sigma=sigma)


def dist_to_false(mask_true):
    """Distance des cellules True vers la plus proche False."""
    inv = ~mask_true
    if inv.all():
        return np.zeros_like(mask_true, dtype=float)
    return ndimage.distance_transform_edt(inv)


# ═══════════════════════════════════════════════════════════════
#  1. FORME DU CONTINENT
# ═══════════════════════════════════════════════════════════════
def build_continent(X, Y, seed=SEED):
    rng = np.random.RandomState(seed + 1)
    cx, cy = 50, 48

    # Blobs organiques — continent allongé E-O
    blobs = [
        (cx,      cy,      40, 30, 1.0),
        (cx + 20, cy - 4,  24, 22, 0.72),
        (cx - 22, cy + 4,  22, 20, 0.65),
        (cx - 8,  cy + 22, 19, 17, 0.52),
        (cx + 10, cy - 20, 17, 16, 0.50),
        (cx - 32, cy - 6,  15, 14, 0.42),
        (cx + 30, cy + 16, 13, 11, 0.36),
        (cx + 5,  cy - 28, 10, 9,  0.30),  # péninsule nord-est
        (cx - 15, cy - 25, 9,  8,  0.28),  # appendice nord-ouest
    ]
    field = np.zeros_like(X)
    for bx, by, rx, ry, w in blobs:
        d = ((X - bx) / rx) ** 2 + ((Y - by) / ry) ** 2
        field += w * np.exp(-d * 1.4)

    # Bruit fractal pour irrégularité des côtes
    noise = fractal_noise(W, H, octaves=6, persistence=0.42, scale=0.0035, seed=seed + 2)
    noise = (noise - noise.min()) / (noise.max() - noise.min() + 1e-10)
    noise = noise * 2 - 1
    field += noise * 0.38

    # Seuil + lissage
    threshold = 0.46
    mask = field > threshold
    mask = ndimage.gaussian_filter(mask.astype(float), sigma=3) > 0.5
    return mask, field


continent_mask, continent_field = build_continent(X, Y, seed=SEED)


# ═══════════════════════════════════════════════════════════════
#  2. CHAÎNES DE MONTAGNES
# ═══════════════════════════════════════════════════════════════
def mountain_ridge(X, Y, points, width=7.0, height_boost=1.0, seed_off=0):
    """Crée une crête montagneuse le long d'une polyligne."""
    pts = np.array(points, dtype=float)
    t = np.linspace(0, 1, 300)
    kind = 'cubic' if len(pts) >= 4 else ('linear' if len(pts) >= 2 else 'nearest')
    fx = interp1d(np.linspace(0, 1, len(pts)), pts[:, 0], kind=kind)
    fy = interp1d(np.linspace(0, 1, len(pts)), pts[:, 1], kind=kind)
    ridge_x = fx(t)
    ridge_y = fy(t)
    ridge_pts = np.column_stack([ridge_x, ridge_y])
    tree = cKDTree(ridge_pts)
    pts_flat = np.column_stack([X.ravel(), Y.ravel()])
    chunk = 500000
    dists = []
    for i in range(0, len(pts_flat), chunk):
        d, _ = tree.query(pts_flat[i:i+chunk])
        dists.extend(d)
    dists = np.array(dists).reshape(X.shape)
    ridge_field = np.exp(-(dists / width) ** 2)
    noise = fractal_noise(W, H, octaves=4, persistence=0.5, scale=0.012, seed=seed_off)
    ridge_field *= 0.65 + 0.35 * noise
    return ridge_field * height_boost

# Crête centrale — Empire Lumineux (plateau montagneux centre-est)
central_ridge = mountain_ridge(X, Y, [
    (44, 62), (48, 56), (53, 52), (57, 48), (60, 44), (63, 40), (65, 36)
], width=6, height_boost=1.0, seed_off=100)

# Montagnes occidentales — Sorcellerie/Citadelle (escarpées)
western_ridge = mountain_ridge(X, Y, [
    (18, 56), (22, 48), (26, 42), (30, 36), (33, 33)
], width=5, height_boost=0.92, seed_off=200)

# Montagnes septentrionales — Art Runique (fer, clans)
northern_ridge = mountain_ridge(X, Y, [
    (28, 76), (35, 79), (42, 77), (49, 75), (55, 72), (60, 68)
], width=5, height_boost=0.88, seed_off=300)

# Hautes terres nord-est — Art Naturel (forêts anciennes + volcans)
ne_highland = mountain_ridge(X, Y, [
    (60, 74), (66, 70), (71, 65), (74, 58), (72, 52)
], width=8, height_boost=0.72, seed_off=400)

# Volcans (points névralgiques — Art Naturel)
volcano1 = np.exp(-((X - 69) ** 2 + (Y - 67) ** 2) / (2 * 5 ** 2))
volcano2 = np.exp(-((X - 73) ** 2 + (Y - 61) ** 2) / (2 * 4 ** 2))
volcano3 = np.exp(-((X - 64) ** 2 + (Y - 72) ** 2) / (2 * 4 ** 2))

# Montagnes rocailleuses sud-ouest — Astrologie (aride, désert + bord de mer)
sw_ridge = mountain_ridge(X, Y, [
    (14, 32), (17, 27), (21, 22), (25, 18), (29, 15)
], width=7, height_boost=0.65, seed_off=500)

# Collines sud-est — Art du Sang (steppes arides, pas de hautes montagnes)
se_hills = mountain_ridge(X, Y, [
    (54, 22), (58, 19), (62, 17), (66, 19), (70, 22)
], width=14, height_boost=0.32, seed_off=600)

# Petites collines centrale-ouest — Art de l'Éloquence (plaines, disparu)
cw_hills = mountain_ridge(X, Y, [
    (38, 40), (40, 36), (42, 34)
], width=10, height_boost=0.18, seed_off=700)


# ═══════════════════════════════════════════════════════════════
#  3. ÉLÉVATION
# ═══════════════════════════════════════════════════════════════
elevation = np.zeros_like(X, dtype=float)
elevation += central_ridge * 0.55
elevation += western_ridge * 0.52
elevation += northern_ridge * 0.48
elevation += ne_highland * 0.40
elevation += volcano1 * 0.20
elevation += volcano2 * 0.16
elevation += volcano3 * 0.14
elevation += sw_ridge * 0.30
elevation += se_hills * 0.18
elevation += cw_hills * 0.10
elevation += continent_field * 0.14

# Bruit de terrain à moyenne échelle
terrain_noise = fractal_noise(W, H, octaves=6, persistence=0.45, scale=0.005, seed=SEED + 10)
elevation += terrain_noise * 0.14

# Masquer l'océan
elevation[~continent_mask] = -0.5
elevation = ndimage.gaussian_filter(elevation, sigma=2)

# Normaliser l'élévation sur la terre
land_elev = elevation.copy()
land_vals = land_elev[continent_mask]
elev_min, elev_max = land_vals.min(), land_vals.max()
land_elev_norm = np.zeros_like(elevation)
valid = continent_mask & (elev_max > elev_min)
land_elev_norm[valid] = (elevation[valid] - elev_min) / (elev_max - elev_min)


# ═══════════════════════════════════════════════════════════════
#  4. HUMIDITÉ / PRÉCIPITATIONS (effet d'ombre pluviométrique)
# ═══════════════════════════════════════════════════════════════
wind_noise = fractal_noise(W, H, octaves=3, persistence=0.3, scale=0.003, seed=SEED + 20)

coast_dist = dist_to_false(continent_mask)
coast_norm = coast_dist / (coast_dist.max() + 1e-10)

moisture = np.zeros_like(X)
# Côte ouest humide (vent dominant d'ouest)
moisture += np.exp(-((X - 5) / 28) ** 2) * 0.55
# Humidité côtière générale
moisture += np.exp(-coast_norm * 2.5) * 0.35
# Côte nord humide
moisture += np.exp(-((Y - 95) / 25) ** 2) * 0.30

# Ombre pluviométrique des montagnes occidentales
shadow_w = 1.0 - np.maximum.accumulate(western_ridge, axis=1) * 0.55
shadow_w = np.clip(shadow_w, 0.25, 1.0)
shadow_c = 1.0 - np.maximum.accumulate(central_ridge, axis=1) * 0.45
shadow_c = np.clip(shadow_c, 0.35, 1.0)
moisture = moisture * shadow_w * shadow_c

# Sud-ouest très sec (désert — Astrologie)
sw_dry = np.exp(-((X - 22) ** 2 + (Y - 18) ** 2) / (2 * 14 ** 2))
moisture -= sw_dry * 0.50

# Nord-est un peu plus sec (latitude + volcans)
ne_dry = np.exp(-((X - 70) ** 2 + (Y - 65) ** 2) / (2 * 20 ** 2))
moisture -= ne_dry * 0.12

# Sud-est aride (steppes — Art du Sang)
se_dry = np.exp(-((X - 63) ** 2 + (Y - 18) ** 2) / (2 * 15 ** 2))
moisture -= se_dry * 0.35

moisture += wind_noise * 0.15
moisture = np.clip(moisture, 0, 1)
moisture = np.where(continent_mask, moisture, 0)


# ═══════════════════════════════════════════════════════════════
#  5. CLASSIFICATION DES BIOMES
# ═══════════════════════════════════════════════════════════════
# Codes: 0=océan profond, 1=mer côtière, 2=désert, 3=steppe,
#         4=plaines, 5=forêt, 6=forêt ancestrale, 7=hautes terres,
#         8=montagne, 9=pics neigeux, 10=volcan

def classify_biomes(elev, moist, mask):
    biome = np.full_like(elev, -1, dtype=int)
    land = mask.copy()

    snow = land & (elev > 0.82)
    mountain = land & (elev > 0.65) & ~snow
    highland = land & (elev > 0.48) & ~mountain & ~snow
    lowland = land & ~snow & ~mountain & ~highland

    # Volcans (NE)
    volcano_mask = lowland & (elev > 0.15) & (X > 62) & (Y > 58) & (elev > 0.12)

    desert = lowland & (moist < 0.22)
    steppe = lowland & (moist >= 0.22) & (moist < 0.38)
    forest = lowland & (moist >= 0.50)
    ancient_forest = lowland & (moist > 0.55) & (X > 58) & (Y > 52)
    forest = forest & ~ancient_forest
    remaining = lowland & ~desert & ~steppe & ~forest & ~ancient_forest & ~volcano_mask
    plains = remaining & (moist >= 0.38)
    plains = plains | (remaining & ~plains)

    biome[~mask] = 0
    coastal = ~mask & (dist_to_false(~mask) < 14)
    biome[coastal] = 1
    biome[desert & mask] = 2
    biome[steppe & mask] = 3
    biome[plains & mask] = 4
    biome[forest & mask] = 5
    biome[ancient_forest] = 6
    biome[highland & mask] = 7
    biome[mountain & mask] = 8
    biome[snow] = 9
    biome[volcano_mask] = 10
    unassigned = mask & (biome == -1)
    if unassigned.any():
        biome[unassigned] = 4
    return biome

biome = classify_biomes(land_elev_norm, moisture, continent_mask)


# ═══════════════════════════════════════════════════════════════
#  6. PALETTE COULEURS — DARK FANTASY TERREUX DÉSATURÉ
# ═══════════════════════════════════════════════════════════════
biome_colors = {
    0:  (6,  10, 22),      # océan profond — bleu nuit très sombre
    1:  (14, 24, 44),      # mer côtière — bleu sombre
    2:  (95, 78, 48),      # désert — sable terreux
    3:  (78, 72, 48),      # steppe — jaune-brun sec
    4:  (48, 54, 36),      # plaines — olive sombre
    5:  (30, 42, 28),      # forêt — vert sombre
    6:  (20, 32, 18),      # forêt ancestrale — vert très sombre, mystérieux
    7:  (55, 48, 40),      # hautes terres — rocheux brun
    8:  (68, 58, 50),      # montagne — pierre
    9:  (115, 110, 105),   # pics neigeux — gris pâle
    10: (80, 35, 25),      # volcan — rouge sombre brûlé
}

# Image RGB
rgb = np.zeros((H, W, 3), dtype=np.float32)
for code, (r, g, b) in biome_colors.items():
    m = biome == code
    rgb[m] = [r / 255, g / 255, b / 255]


# ═══════════════════════════════════════════════════════════════
#  7. HILLSHADE — éclairage multi-directionnel
# ═══════════════════════════════════════════════════════════════
gy, gx = np.gradient(land_elev_norm)
slope = np.sqrt(gx ** 2 + gy ** 2)
aspect = np.arctan2(-gx, gy)

# Lumière principale NW + lumière secondaire SE (adoucit les ombres)
light1_az = 315.0 * np.pi / 180.0
light1_el = 45.0 * np.pi / 180.0
hs1 = np.sin(light1_el) * np.cos(aspect - light1_az) * 0.5 + 0.5

light2_az = 135.0 * np.pi / 180.0
light2_el = 30.0 * np.pi / 180.0
hs2 = np.sin(light2_el) * np.cos(aspect - light2_az) * 0.5 + 0.5

# Combiner: 70% lumière principale, 30% secondaire
hillshade = 0.70 * hs1 + 0.30 * hs2

# Pente: zones escarpées plus sombres (effet encre)
slope_shade = 1.0 - np.clip(slope * 3, 0, 0.35)

# Appliquer le hillshade sur la terre
land_mask = continent_mask
shade_factor = np.ones_like(rgb)
combined_shade = 0.60 + 0.40 * hillshade
combined_shade *= slope_shade
for c in range(3):
    shade_factor[land_mask, c] = combined_shade[land_mask]

rgb = np.clip(rgb * shade_factor, 0, 1)

# Texture pen-and-ink: stipple subtil
stipple = fractal_noise(W, H, octaves=4, persistence=0.35, scale=0.04, seed=SEED + 30)
stipple = (stipple - stipple.min()) / (stipple.max() - stipple.min() + 1e-10)
for c in range(3):
    rgb[land_mask, c] += (stipple[land_mask] - 0.5) * 0.05

rgb = np.clip(rgb, 0, 1)


# ═══════════════════════════════════════════════════════════════
#  8. BATHYMÉTRIE OCÉAN — dégradé de profondeur
# ═══════════════════════════════════════════════════════════════
ocean_to_land = dist_to_false(continent_mask)
ocean_depth = np.clip(ocean_to_land / 22.0, 0, 1)
ocean_mask = ~continent_mask
deep = np.array(biome_colors[0]) / 255
coastal = np.array(biome_colors[1]) / 255
for c in range(3):
    rgb[ocean_mask, c] = coastal[c] * (1 - ocean_depth[ocean_mask]) + deep[c] * ocean_depth[ocean_mask]

# Niveau de détail dans l'océan: vagues stylisées
ocean_texture = fractal_noise(W, H, octaves=3, persistence=0.25, scale=0.008, seed=SEED + 40)
for c in range(3):
    rgb[ocean_mask, c] += (ocean_texture[ocean_mask] - 0.5) * 0.02

rgb = np.clip(rgb, 0, 1)


# ═══════════════════════════════════════════════════════════════
#  9. RÉSEAU DE RIVIÈRES (vectoriel, avec affluents)
# ═══════════════════════════════════════════════════════════════
def generate_rivers(elevation, mask, num_main=16, num_trib=30, seed=SEED):
    """Génère des rivières par descente de gradient, avec affluents."""
    rng = np.random.RandomState(seed + 50)
    rivers = []  # liste de (points, width_scale)

    land_elev = elevation.copy()
    land_elev[~mask] = -999

    def trace_river(start, max_steps=600, step_size=1.8):
        path = [tuple(start)]
        current = np.array(start, dtype=float)
        for _ in range(max_steps):
            r, c = int(current[0]), int(current[1])
            if r < 2 or r >= H - 2 or c < 2 or c >= W - 2:
                break
            rmin, rmax = max(1, r - 4), min(H - 2, r + 5)
            cmin, cmax = max(1, c - 4), min(W - 2, c + 5)
            local = land_elev[rmin:rmax+1, cmin:cmax+1]
            lg_y, lg_x = np.gradient(local)
            cy, cx_ = r - rmin, c - cmin
            dy = lg_y[cy, cx_]
            dx = lg_x[cy, cx_]
            norm = np.sqrt(dx**2 + dy**2) + 1e-10
            new_r = current[0] - step_size * dy / norm
            new_c = current[1] - step_size * dx / norm
            nr, nc = int(new_r), int(new_c)
            if nr < 0 or nr >= H or nc < 0 or nc >= W:
                path.append((nr, nc))
                break
            if not mask[nr, nc]:
                path.append((nr, nc))
                break
            current = np.array([new_r, new_c])
            path.append((int(new_r), int(new_c)))
            # Anti-stagnation
            if len(path) > 8:
                recent = path[-6:]
                if all(p[0] == recent[0][0] and p[1] == recent[0][1] for p in recent[1:]):
                    break
        # Lissage
        if len(path) > 12:
            smoothed = []
            for j in range(len(path)):
                win = path[max(0, j-3):min(len(path), j+4)]
                sr = sum(p[0] for p in win) / len(win)
                sc = sum(p[1] for p in win) / len(win)
                smoothed.append((int(sr), int(sc)))
            path = smoothed
        return path

    # Rivières principales
    for i in range(num_main):
        high = mask & (elevation > 0.38)
        if not high.any():
            continue
        hp = np.argwhere(high)
        weights = elevation[high] ** 2
        weights = weights / weights.sum()
        idx = rng.choice(len(hp), p=weights)
        start = hp[idx]
        path = trace_river(start)
        if len(path) > 20:
            rivers.append((path, 1.0))

    # Affluents (points de départ plus bas, plus courts)
    for i in range(num_trib):
        high = mask & (elevation > 0.25) & (elevation < 0.55)
        if not high.any():
            continue
        hp = np.argwhere(high)
        idx = rng.randint(len(hp))
        start = hp[idx]
        path = trace_river(start, max_steps=350)
        if len(path) > 12:
            rivers.append((path, 0.45))

    return rivers

river_list = generate_rivers(land_elev_norm, continent_mask, num_main=18, num_trib=35, seed=SEED)

# Convertir les pixels (row, col) en coordonnées (x, y) 0-100
def px_to_xy(r, c):
    x = c / W * 100
    y = 100 - r / H * 100
    return x, y


# ═══════════════════════════════════════════════════════════════
#  10. DONNÉES DE PLACEMENT — TRIBUS, LIEUX, ROUTES, CRÉATURES
# ═══════════════════════════════════════════════════════════════
tribes = {
    'Empire Lumineux':        {'center': (58, 45), 'color': '#C8A040', 'radius': 13, 'icon': 'cathedral'},
    'Sorcellerie':            {'center': (26, 38), 'color': '#8B6BA0', 'radius': 11, 'icon': 'tower'},
    'Art Naturel':            {'center': (68, 62), 'color': '#4E8A45', 'radius': 12, 'icon': 'tree'},
    'Art Runique':            {'center': (44, 75), 'color': '#B0703A', 'radius': 11, 'icon': 'rune'},
    'Art du Sang':            {'center': (62, 18), 'color': '#A03028', 'radius': 11, 'icon': 'shaman'},
    'Art de l\'Astrologie':   {'center': (22, 22), 'color': '#3EA0B0', 'radius': 13, 'icon': 'crystal'},
    'Tiseurs de Rangs':       {'center': (48, 48), 'color': '#4A4A5A', 'radius':  9, 'icon': 'hidden'},
    'Art de l\'Éloquence':    {'center': (40, 38), 'color': '#6A80A0', 'radius': 10, 'icon': 'lost'},
}

named_locations = [
    # ── Empire Lumineux ── (étalé pour éviter les collisions)
    {'name': 'Aethelar',            'x': 60, 'y': 46, 'type': 'capital',  'desc': 'Capitale impériale — Cathédrale de la Lumière'},
    {'name': 'Porte de l\'Aube',    'x': 53, 'y': 44, 'type': 'city',     'desc': 'Ville sainte'},
    {'name': 'Vauriac',             'x': 66, 'y': 49, 'type': 'city',     'desc': 'Ville frontière est'},
    {'name': 'Forge-Lumière',       'x': 54, 'y': 53, 'type': 'town',     'desc': 'Arsenal impérial'},
    {'name': 'Havre-de-Lumière',    'x': 65, 'y': 43, 'type': 'town',     'desc': 'Bastion oriental'},
    {'name': 'Val-Saint',           'x': 59, 'y': 55, 'type': 'town',     'desc': 'Vallée monastique'},

    # ── Sorcellerie / Citadelle ──
    {'name': 'La Citadelle',        'x': 26, 'y': 38, 'type': 'landmark', 'desc': 'Tour immense des sorciers'},
    {'name': 'Valdric',             'x': 21, 'y': 41, 'type': 'town',     'desc': 'Village d\'artefactiers'},
    {'name': 'Mornhelm',           'x': 30, 'y': 35, 'type': 'town',     'desc': 'Col des duels'},
    {'name': 'Garde-Sombre',        'x': 24, 'y': 45, 'type': 'town',     'desc': 'Avant-poste occidental'},

    # ── Art Naturel ──
    {'name': 'Sylvaën',             'x': 68, 'y': 64, 'type': 'landmark', 'desc': 'Cœur de la forêt ancestrale'},
    {'name': 'Volcan d\'Irith',     'x': 71, 'y': 67, 'type': 'volcano',  'desc': 'Point névralgique volcanique'},
    {'name': 'Bosquet des Ancêtres','x': 65, 'y': 60, 'type': 'landmark', 'desc': 'Mémoire fongique'},
    {'name': 'Racine-Profonde',     'x': 70, 'y': 58, 'type': 'town',     'desc': 'Hameau sylvestre'},

    # ── Art Runique ──
    {'name': 'Karak-Dûn',          'x': 44, 'y': 76, 'type': 'city',     'desc': 'Capitale des clans du fer'},
    {'name': 'Mines de Fer-Noir',   'x': 48, 'y': 73, 'type': 'mine',     'desc': 'Mines de fer ancestrales'},
    {'name': 'Forge-de-Pierre',     'x': 39, 'y': 78, 'type': 'town',     'desc': 'Forge des golemistes'},
    {'name': 'Hall des Anciens',    'x': 47, 'y': 79, 'type': 'town',     'desc': 'Forum des clans'},

    # ── Art du Sang ──
    {'name': 'Steppe de Gor',       'x': 62, 'y': 18, 'type': 'landmark', 'desc': 'Territoire nomade'},
    {'name': 'Camp du Shaman-Roi',  'x': 60, 'y': 21, 'type': 'camp',     'desc': 'Campement du shaman'},

    # ── Art de l'Astrologie ──
    {'name': 'Oasis de Zahir',      'x': 22, 'y': 22, 'type': 'city',     'desc': 'Cité-État du désert'},
    {'name': 'Port de Mirzah',      'x': 14, 'y': 29, 'type': 'port',     'desc': 'Port + dessalinisation'},
    {'name': 'Cimetières des Géants','x':28, 'y': 16, 'type': 'landmark', 'desc': 'Champs de cristal'},
    {'name': 'Tour des Astres',     'x': 25, 'y': 19, 'type': 'landmark', 'desc': 'Observatoire principal'},
    {'name': 'Cité de Sélénis',      'x': 18, 'y': 26, 'type': 'city',     'desc': 'Cité-État'},
    {'name': 'Centrale de Khâlr',    'x': 20, 'y': 24, 'type': 'landmark', 'desc': 'Dessalinisation monumentale'},

    # ── Tiseurs (cachés) ──
    {'name': 'Antre de Tserand',    'x': 48, 'y': 48, 'type': 'hidden',   'desc': 'Caché — lieu secret'},

    # ── Art de l'Éloquence (disparu) ──
    {'name': 'Ruines de l\'Éloquence','x':40,'y':38,'type':'ruins',       'desc': 'Vestiges de l\'art perdu'},

    # ── Ports et culture maritime ──
    {'name': 'Port de Tiderion',    'x': 35, 'y': 52, 'type': 'port',     'desc': 'Grand port commerçant'},
    {'name': 'Baie d\'Ethmar',      'x': 50, 'y': 30, 'type': 'port',     'desc': 'Port sud'},
    {'name': 'Éscale de Corwyn',    'x': 45, 'y': 67, 'type': 'port',     'desc': 'Port nord'},
    {'name': 'Quai-des-Sables',     'x': 12, 'y': 32, 'type': 'port',     'desc': 'Port désertique'},
    {'name': 'Port-de-Givre',       'x': 52, 'y': 78, 'type': 'port',     'desc': 'Port septentrional'},
]

trade_routes = [
    {'from': 'Aethelar',            'to': 'La Citadelle',         'type': 'land'},
    {'from': 'Aethelar',            'to': 'Oasis de Zahir',       'type': 'land'},
    {'from': 'Aethelar',            'to': 'Karak-Dûn',            'type': 'land'},
    {'from': 'Aethelar',            'to': 'Port de Tiderion',     'type': 'land'},
    {'from': 'Aethelar',            'to': 'Sylvaën',              'type': 'land'},
    {'from': 'La Citadelle',        'to': 'Oasis de Zahir',        'type': 'land'},
    {'from': 'La Citadelle',        'to': 'Port de Tiderion',      'type': 'land'},
    {'from': 'Oasis de Zahir',      'to': 'Port de Mirzah',        'type': 'land'},
    {'from': 'Karak-Dûn',           'to': 'Éscale de Corwyn',      'type': 'land'},
    {'from': 'Karak-Dûn',           'to': 'Port-de-Givre',         'type': 'land'},
    {'from': 'Steppe de Gor',       'to': 'Aethelar',              'type': 'land'},
    {'from': 'Steppe de Gor',       'to': 'Oasis de Zahir',        'type': 'land'},
    {'from': 'Baie d\'Ethmar',      'to': 'Aethelar',              'type': 'land'},
    # Routes maritimes
    {'from': 'Port de Tiderion',    'to': 'Port de Mirzah',        'type': 'sea'},
    {'from': 'Port de Tiderion',    'to': 'Baie d\'Ethmar',        'type': 'sea'},
    {'from': 'Baie d\'Ethmar',      'to': 'Éscale de Corwyn',      'type': 'sea'},
    {'from': 'Port de Mirzah',      'to': 'Quai-des-Sables',       'type': 'sea'},
    {'from': 'Port de Mirzah',      'to': 'Éscale de Corwyn',       'type': 'sea'},
    {'from': 'Éscale de Corwyn',     'to': 'Port-de-Givre',         'type': 'sea'},
]

creature_markers = [
    {'name': 'Élevages de Wyvernes',   'x': 57, 'y': 42, 'icon': 'wyvern',  'desc': 'Cavalerie aérienne impériale'},
    {'name': 'Cimetières de Géants',   'x': 28, 'y': 16, 'icon': 'giant',   'desc': 'Cristaux fossiles'},
    {'name': 'Forêt Ancestrale',       'x': 68, 'y': 62, 'icon': 'forest',  'desc': 'Hippogriffes, ancêtres fusionnés'},
    {'name': 'Nids de Griffons',       'x': 50, 'y': 60, 'icon': 'griffin', 'desc': 'Pics montagneux'},
    {'name': 'Repaire des Dragons',    'x': 66, 'y': 33, 'icon': 'dragon',  'desc': 'Anciens et rares'},
    {'name': 'Lézards de Traîneau',    'x': 24, 'y': 19, 'icon': 'lizard',  'desc': 'Transport dans le désert'},
    {'name': 'Condors Géants',         'x': 16, 'y': 14, 'icon': 'condor',  'desc': 'Montagnes rocailleuses'},
    {'name': 'Raies des Dunes',        'x': 31, 'y': 21, 'icon': 'ray',     'desc': 'Désert vivant'},
]

# Noms géographiques
geo_labels = [
    {'name': 'Océan du Crépuscule',  'x': 6,  'y': 50, 'size': 13, 'rot': 90},
    {'name': 'Mer de l\'Éveil',      'x': 93, 'y': 48, 'size': 13, 'rot': 90},
    {'name': 'Océan Boréal',         'x': 50, 'y': 93, 'size': 13, 'rot': 0},
    {'name': 'Mer du Sud',           'x': 52, 'y': 5,  'size': 13, 'rot': 0},
    {'name': 'Mer de Givre',         'x': 85, 'y': 75, 'size': 11, 'rot': 0},
    {'name': 'Golfe des Cendres',    'x': 72, 'y': 50, 'size': 10, 'rot': 0},
]

# Noms de régions / forêts / montagnes / déserts
region_labels = [
    {'name': 'Désert de Khâr',       'x': 24, 'y': 22, 'size': 11, 'color': '#9A8050', 'rot': 0},
    {'name': 'Forêt d\'Irith',       'x': 73, 'y': 63, 'size': 10, 'color': '#3A5A30', 'rot': 0},
    {'name': 'Monts de Fer',         'x': 44, 'y': 80, 'size': 10, 'color': '#8A7050', 'rot': 0},
    {'name': 'Monts de l\'Ombre',    'x': 24, 'y': 44, 'size': 10, 'color': '#7A6070', 'rot': 90},
    {'name': 'Plateau de Lumière',   'x': 64, 'y': 52, 'size': 10, 'color': '#A08040', 'rot': 0},
    {'name': 'Steppes de Gor',       'x': 66, 'y': 14, 'size': 10, 'color': '#8A7A50', 'rot': 0},
    {'name': 'Plaines d\'Éthmar',    'x': 42, 'y': 32, 'size': 10, 'color': '#5A6A40', 'rot': 0},
    {'name': 'Chaîne du Givre',      'x': 50, 'y': 84, 'size': 10, 'color': '#8A8A8A', 'rot': 0},
]

river_names = [
    {'name': 'Fleuve de l\'Aube',  'x': 56, 'y': 52},
    {'name': 'Rivière de Fer',     'x': 42, 'y': 68},
    {'name': 'Oued de Sélénis',    'x': 20, 'y': 30},
    {'name': 'Fleuve Valdre',      'x': 28, 'y': 44},
    {'name': 'Rivière Gor',        'x': 58, 'y': 24},
    {'name': 'Affluent d\'Irith',  'x': 65, 'y': 55},
    {'name': 'Ruisseau des Cendres','x': 70, 'y': 58},
    {'name': 'Rivière Noire',      'x': 38, 'y': 60},
]


# ═══════════════════════════════════════════════════════════════
#  11. RENDU MATPLOTLIB
# ═══════════════════════════════════════════════════════════════
fig, ax = plt.subplots(1, 1, figsize=(FIG_W, FIG_H), dpi=DPI)
ax.imshow(rgb, extent=[0, 100, 0, 100], origin='upper', aspect='auto', interpolation='bilinear', zorder=1)
ax.set_xlim(0, 100)
ax.set_ylim(0, 100)
ax.axis('off')
ax.set_facecolor(BG_COLOR)
fig.patch.set_facecolor(BG_COLOR)

loc_lookup = {loc['name']: loc for loc in named_locations}

# ─── Lignes de contour pour l'élévation (style pen-and-ink) ───
contour_levels = [0.35, 0.55, 0.72]
cont_colors = ['#2A2520', '#332A22', '#382E24']
for lv, cc in zip(contour_levels, cont_colors):
    try:
        cs = ax.contour(X, Y, land_elev_norm, levels=[lv], colors=[cc],
                        linewidths=0.3, alpha=0.25, zorder=2)
    except Exception:
        pass

# ─── Territoires des tribus (cercles en pointillés) ───
for tname, tdata in tribes.items():
    cx, cy = tdata['center']
    r = tdata['radius']
    color = tdata['color']
    circle = Circle((cx, cy), r, fill=False, edgecolor=color, linewidth=1.0,
                    linestyle='--', alpha=0.30, zorder=5)
    ax.add_patch(circle)
    if tname == 'Tiseurs de Rangs':
        circle2 = Circle((cx, cy), r + 3, fill=False, edgecolor=color, linewidth=0.5,
                         linestyle=':', alpha=0.18, zorder=5)
        ax.add_patch(circle2)

# ─── Rivières (vectorielles, largeur variable) ───
river_color = '#2A3A4A'
for path, width_scale in river_list:
    if len(path) < 3:
        continue
    xs_r = [p[1] / W * 100 for p in path]
    ys_r = [100 - p[0] / H * 100 for p in path]
    n = len(xs_r)
    # Largeur croissante vers l'aval
    for i in range(n - 1):
        progress = i / max(n - 1, 1)
        lw = (0.5 + progress * 1.8) * width_scale
        ax.plot(xs_r[i:i+2], ys_r[i:i+2], color=river_color, linewidth=lw,
                solid_capstyle='round', alpha=0.65, zorder=3)

# ─── Routes commerciales ───
for route in trade_routes:
    if route['from'] not in loc_lookup or route['to'] not in loc_lookup:
        continue
    p1 = loc_lookup[route['from']]
    p2 = loc_lookup[route['to']]
    if route['type'] == 'sea':
        dx, dy = p2['x'] - p1['x'], p2['y'] - p1['y']
        perp_x, perp_y = -dy, dx
        norm = np.sqrt(perp_x**2 + perp_y**2) + 1e-10
        offset = 7
        mid_x = (p1['x'] + p2['x']) / 2 + perp_x / norm * offset
        mid_y = (p1['y'] + p2['y']) / 2 + perp_y / norm * offset
        verts = [(p1['x'], p1['y']), (mid_x, mid_y), (p2['x'], p2['y'])]
        codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
        pp = PathPatch(MplPath(verts, codes), fill=False, edgecolor='#5A7A6A',
                       linewidth=1.0, alpha=0.45, linestyle=(0, (4, 3)), zorder=4)
        ax.add_patch(pp)
    else:
        mid_x = (p1['x'] + p2['x']) / 2 + random.uniform(-2.5, 2.5)
        mid_y = (p1['y'] + p2['y']) / 2 + random.uniform(-2.5, 2.5)
        verts = [(p1['x'], p1['y']), (mid_x, mid_y), (p2['x'], p2['y'])]
        codes = [MplPath.MOVETO, MplPath.CURVE3, MplPath.CURVE3]
        pp = PathPatch(MplPath(verts, codes), fill=False, edgecolor='#9A7A50',
                       linewidth=1.0, alpha=0.50, linestyle=(0, (6, 2)), zorder=4)
        ax.add_patch(pp)

# ─── Marqueurs de lieux ───
icon_colors = {
    'capital':  '#F0CC44',
    'city':     '#D4B56A',
    'town':     '#A08A60',
    'landmark': '#C5A85A',
    'port':     '#5B95B5',
    'volcano':  '#E04530',
    'mine':     '#B07050',
    'camp':     '#B07845',
    'hidden':   '#555566',
    'ruins':    '#6A6A7A',
}
icon_sizes = {
    'capital':  2.0, 'city': 1.3, 'town': 0.9, 'landmark': 1.1,
    'port': 1.0, 'volcano': 1.1, 'mine': 0.9, 'camp': 0.8,
    'hidden': 0.7, 'ruins': 0.8,
}

stroke = pe.withStroke(linewidth=3, foreground=BG_COLOR)
for loc in named_locations:
    x, y = loc['x'], loc['y']
    ltype = loc['type']
    name = loc['name']
    color = icon_colors.get(ltype, '#C5A85A')
    size = icon_sizes.get(ltype, 1.0)

    if ltype == 'capital':
        # Étoile + double cercle pour la capitale
        ax.plot(x, y, marker='*', markersize=size * 16, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=1.2, zorder=10)
        ax.add_patch(Circle((x, y), 1.8, fill=False, edgecolor=color,
                            linewidth=0.8, alpha=0.6, zorder=10))
    elif ltype == 'volcano':
        ax.plot(x, y, marker='^', markersize=size * 13, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=0.8, zorder=10)
    elif ltype == 'port':
        ax.plot(x, y, marker='D', markersize=size * 9, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=0.5, zorder=10)
    elif ltype == 'hidden':
        ax.plot(x, y, marker='x', markersize=size * 12, color=color,
                markeredgewidth=2.5, zorder=10)
    elif ltype == 'ruins':
        ax.plot(x, y, marker='s', markersize=size * 9, color=color,
                fillstyle='none', markeredgewidth=1.8, zorder=10)
    elif ltype == 'mine':
        ax.plot(x, y, marker='v', markersize=size * 10, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=0.6, zorder=10)
    elif ltype == 'camp':
        ax.plot(x, y, marker='P', markersize=size * 10, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=0.5, zorder=10)
    else:
        ax.plot(x, y, marker='o', markersize=size * 8, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=0.5, zorder=10)

    # Étiquette — typographie hiérarchique
    if ltype == 'capital':
        fs, fw, fc = 13, 'bold', '#F0D088'
    elif ltype == 'city':
        fs, fw, fc = 10, 'bold', '#D4BE8A'
    elif ltype in ('landmark', 'port'):
        fs, fw, fc = 9, 'normal', '#C5B595'
    elif ltype in ('volcano', 'mine'):
        fs, fw, fc = 8.5, 'normal', '#D0A070'
    elif ltype == 'hidden':
        fs, fw, fc = 8, 'normal', '#888899'
    elif ltype == 'ruins':
        fs, fw, fc = 8.5, 'normal', '#8A8A9A'
    else:
        fs, fw, fc = 8, 'normal', '#B5A580'

    # Placement intelligent
    if y > 82:
        ly = y - 2.5
        va = 'top'
    elif y < 14:
        ly = y + 2.5
        va = 'bottom'
    else:
        ly = y + 2.0
        va = 'bottom'
    if x > 88:
        lx = x - 1.5; ha = 'right'
    elif x < 12:
        lx = x + 1.5; ha = 'left'
    else:
        lx = x; ha = 'center'

    ax.text(lx, ly, name, fontsize=fs, color=fc, ha=ha, va=va,
            fontweight=fw, fontstyle='italic' if ltype in ('hidden', 'ruins') else 'normal',
            path_effects=[pe.withStroke(linewidth=2.5, foreground=BG_COLOR)],
            zorder=11)

# ─── Étiquettes des tribus ───
for tname, tdata in tribes.items():
    cx, cy = tdata['center']
    color = tdata['color']
    label_y = cy + tdata['radius'] + 2.5
    if tname == 'Tiseurs de Rangs':
        label_text = 'Tiseurs de Rangs\n(cachés)'
        alpha = 0.45
    elif tname == 'Art de l\'Éloquence':
        label_text = 'Art de l\'Éloquence\n(† disparu)'
        alpha = 0.40
    else:
        label_text = tname
        alpha = 0.80
    ax.text(cx, label_y, label_text, fontsize=10.5, color=color,
            ha='center', va='center', fontweight='bold',
            path_effects=[pe.withStroke(linewidth=3, foreground=BG_COLOR)],
            alpha=alpha, zorder=12)

# ─── Marqueurs de créatures ───
creature_styles = {
    'wyvern':  ('W', '#D08840'),
    'giant':   ('G', '#C09060'),
    'forest':  ('✦', '#4A7A35'),
    'griffin': ('>H', '#B08850'),
    'dragon':  ('D', '#C03020'),
    'lizard':  ('L', '#7A9550'),
    'condor':  ('C', '#6A7A8A'),
    'ray':     ('R', '#908060'),
}
for cm in creature_markers:
    x, y = cm['x'], cm['y']
    name = cm['name']
    char, color = creature_styles.get(cm['icon'], ('*', '#CCCCCC'))
    ax.plot(x, y, marker='o', markersize=9, color=color,
            markeredgecolor=BG_COLOR, fillstyle='none',
            markeredgewidth=1.3, alpha=0.70, zorder=9)
    ax.text(x, y, ' ' + char, fontsize=7, color=color, ha='center', va='center',
            fontweight='bold', alpha=0.75, zorder=9.5,
            path_effects=[pe.withStroke(linewidth=1.5, foreground=BG_COLOR)])
    ax.text(x, y - 2.8, name, fontsize=6.5, color='#A09580',
            ha='center', va='top', fontstyle='italic',
            path_effects=[pe.withStroke(linewidth=2, foreground=BG_COLOR)],
            alpha=0.75, zorder=11)

# ─── Noms de rivières ───
for rn in river_names:
    ax.text(rn['x'], rn['y'], rn['name'], fontsize=6.5, color='#3A5570',
            ha='center', va='center', fontstyle='italic',
            path_effects=[pe.withStroke(linewidth=2, foreground=BG_COLOR)],
            alpha=0.55, zorder=8)

# ─── Étiquettes géographiques (mers/océans) ───
for gl in geo_labels:
    ax.text(gl['x'], gl['y'], gl['name'], fontsize=gl['size'], color='#2A4058',
            ha='center', va='center', fontstyle='italic',
            rotation=gl.get('rot', 0), alpha=0.45, zorder=3,
            path_effects=[pe.withStroke(linewidth=2, foreground=BG_COLOR)])

# ─── Étiquettes de régions ───
for rl in region_labels:
    ax.text(rl['x'], rl['y'], rl['name'], fontsize=rl['size'], color=rl['color'],
            ha='center', va='center', fontstyle='italic', fontweight='bold',
            alpha=0.40, zorder=6,
            path_effects=[pe.withStroke(linewidth=2.5, foreground=BG_COLOR)])

# ═══════════════════════════════════════════════════════════════
#  12. LÉGENDE
# ═══════════════════════════════════════════════════════════════
legend_x, legend_y = 1.5, 97.5
legend_w, legend_h = 17, 28

legend_box = FancyBboxPatch((legend_x, legend_y - legend_h), legend_w, legend_h,
                            boxstyle="round,pad=0.3",
                            facecolor='#0D0D15', edgecolor='#3A3540',
                            linewidth=0.8, alpha=0.88, zorder=15)
ax.add_patch(legend_box)
ax.text(legend_x + legend_w / 2, legend_y - 1.2, 'LÉGENDE', fontsize=10, color='#C5B595',
        ha='center', va='top', fontweight='bold', zorder=16,
        path_effects=[pe.withStroke(linewidth=2, foreground=BG_COLOR)])

biome_legend = [
    (0, 'Océan profond',     biome_colors[0]),
    (1, 'Mer côtière',       biome_colors[1]),
    (2, 'Désert aride',      biome_colors[2]),
    (3, 'Steppe',            biome_colors[3]),
    (4, 'Plaines',           biome_colors[4]),
    (5, 'Forêt',             biome_colors[5]),
    (6, 'Forêt ancestrale',  biome_colors[6]),
    (7, 'Hautes terres',     biome_colors[7]),
    (8, 'Montagnes',         biome_colors[8]),
    (9, 'Pics neigeux',      biome_colors[9]),
    (10,'Volcan',            biome_colors[10]),
]

y_pos = legend_y - 4
for code, label, (r, g, b) in biome_legend:
    ax.add_patch(FancyBboxPatch((legend_x + 1, y_pos - 0.8), 2.2, 1.4,
                 boxstyle="round,pad=0.1", facecolor=tuple(c / 255 for c in (r, g, b)),
                 edgecolor='#3A3540', linewidth=0.3, zorder=16))
    ax.text(legend_x + 4.2, y_pos, label, fontsize=6.5, color='#C5B595', va='center', zorder=16)
    y_pos -= 2.0

# Symboles
y_pos -= 1.5
marker_legend = [
    ('*',   '#F0CC44', 'Capitale'),
    ('o',   '#D4B56A', 'Ville'),
    ('^',   '#E04530', 'Volcan'),
    ('D',   '#5B95B5', 'Port'),
    ('v',   '#B07050', 'Mine'),
    ('s',   '#6A6A7A', 'Ruines'),
    ('x',   '#555566', 'Lieu caché'),
    ('--',  '#9A7A50', 'Route terrestre'),
    ('--',  '#5A7A6A', 'Route maritime'),
    ('~',   '#2A3A4A', 'Rivière'),
]
for marker, color, label in marker_legend:
    if marker == '--':
        ls = (0, (6, 2)) if color == '#9A7A50' else (0, (4, 3))
        ax.plot([legend_x + 1.5, legend_x + 3.5], [y_pos, y_pos], color=color,
                linewidth=1.2, linestyle=ls, alpha=0.70, zorder=16)
    elif marker == '~':
        ax.plot([legend_x + 1.5, legend_x + 3.5], [y_pos, y_pos], color=color,
                linewidth=1.5, alpha=0.65, zorder=16)
    else:
        ax.plot(legend_x + 2.5, y_pos, marker=marker, markersize=7, color=color,
                markeredgecolor=BG_COLOR, markeredgewidth=0.4, zorder=16,
                fillstyle='none' if marker == 's' else 'full')
    ax.text(legend_x + 4.2, y_pos, label, fontsize=6.5, color='#C5B595', va='center', zorder=16)
    y_pos -= 1.8


# ═══════════════════════════════════════════════════════════════
#  13. ROSE DES VENTS
# ═══════════════════════════════════════════════════════════════
compass_cx, compass_cy = 92, 90
compass_r = 3.5

# Cercles concentriques
ax.add_patch(Circle((compass_cx, compass_cy), compass_r, fill=False,
             edgecolor='#5A5A6A', linewidth=0.8, alpha=0.55, zorder=15))
ax.add_patch(Circle((compass_cx, compass_cy), compass_r * 0.72, fill=False,
             edgecolor='#4A4A5A', linewidth=0.5, alpha=0.40, zorder=15))
ax.add_patch(Circle((compass_cx, compass_cy), compass_r * 0.35, fill=False,
             edgecolor='#4A4A5A', linewidth=0.4, alpha=0.30, zorder=15))

# Étoile de la rose — 4 pointes cardinales + 4 intercardinales
for angle_deg, length, width_mult in [
    (0, compass_r, 1.0), (90, compass_r, 1.0), (180, compass_r, 1.0), (270, compass_r, 1.0),
    (45, compass_r * 0.7, 0.5), (135, compass_r * 0.7, 0.5),
    (225, compass_r * 0.7, 0.5), (315, compass_r * 0.7, 0.5),
]:
    rad = math.radians(angle_deg)
    ex = compass_cx + length * np.sin(rad)
    ey = compass_cy + length * np.cos(rad)
    # Pointe pleine (cardinales) ou fine (intercardinales)
    lw = 2.0 * width_mult
    ax.annotate('', xy=(ex, ey), xytext=(compass_cx, compass_cy),
                arrowprops=dict(arrowstyle='->', color='#C5A040', lw=lw), zorder=16)

# Lettres cardinales
for angle_deg, label, color, fs in [
    (0, 'N', '#E0C050', 11), (90, 'E', '#9A8A6A', 9),
    (180, 'S', '#9A8A6A', 9), (270, 'O', '#9A8A6A', 9),
]:
    rad = math.radians(angle_deg)
    lx = compass_cx + (compass_r + 0.8) * np.sin(rad)
    ly = compass_cy + (compass_r + 0.8) * np.cos(rad)
    ax.text(lx, ly, label, fontsize=fs, color=color, ha='center', va='center',
            fontweight='bold', zorder=16,
            path_effects=[pe.withStroke(linewidth=2, foreground=BG_COLOR)])


# ═══════════════════════════════════════════════════════════════
#  14. TITRE
# ═══════════════════════════════════════════════════════════════
title_box = FancyBboxPatch((28, 96.5), 44, 3.5, boxstyle="round,pad=0.3",
                           facecolor='#0D0D15', edgecolor='#3A3540',
                           linewidth=0.8, alpha=0.85, zorder=15)
ax.add_patch(title_box)
ax.text(50, 98.5, 'TERRE DU DIEU MORT', fontsize=18, color='#D4B56A',
        ha='center', va='center', fontweight='bold', fontstyle='italic',
        path_effects=[pe.withStroke(linewidth=3.5, foreground=BG_COLOR)], zorder=16)
ax.text(50, 96.8, 'Carte des Chroniques — Terre du Dieu Mort', fontsize=8, color='#8A7A5A',
        ha='center', va='center', fontstyle='italic', zorder=16)


# ═══════════════════════════════════════════════════════════════
#  15. SAUVEGARDE
# ═══════════════════════════════════════════════════════════════
os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
plt.tight_layout(pad=0)
fig.savefig(OUTPUT_PATH, dpi=DPI, bbox_inches='tight', pad_inches=0.1,
            facecolor=BG_COLOR, edgecolor='none')
plt.close()

# Vérification
from PIL import Image
img = Image.open(OUTPUT_PATH)
print(f"Carte sauvegardée: {OUTPUT_PATH}")
print(f"Résolution: {img.size[0]}×{img.size[1]}")
print(f"Taille: {os.path.getsize(OUTPUT_PATH) / 1024:.0f} KB")
