#!/usr/bin/env python3
"""
UNIVERSE EXPLORER  -  an interactive 2D space simulation
Computer Graphics project  |  Python 3 + Pygame 2

RUN:  pip install pygame      then      python universe_explorer.py

=====================================================================================
FILE MAP  (search for the section number, e.g. "# 6." to jump there)
=====================================================================================
  1. CONFIGURATION       window size, colours, TUNABLE SETTINGS, planet data
  2. HELPER FUNCTIONS    colour maths, glow sprites (additive light)
  3. CAMERA              world space -> screen space, zoom and pan
  4. STARFIELD           twinkling parallax stars, shooting stars
  5. PROCEDURAL SPRITES  planets, rings, Sun, nebulae, galaxies (all drawn by code)
  6. SOLAR SYSTEM        Orbiter physics, Planet, Comet, RogueStar, gravity grid  (Stages 1-2)
  7. DEEP SPACE          galaxies and nebulae                                      (Stage 3)
  8. BLACK HOLE          accretion disk, lensing, jets, infalling matter, readout  (Stage 4)
  9. USER INTERFACE      Button class, text helpers
 10. APPLICATION         App class: events, update(), drawing, HUD, main loop

=====================================================================================
HOW TO CHANGE THINGS QUICKLY  (a lecturer asks... you edit...)
=====================================================================================
  "More / fewer stars"            -> STAR_LAYERS, HERO_STARS                  (section 1)
  "Change the window size"        -> WIDTH, HEIGHT                            (section 1)
  "Make the Sun bigger"           -> SUN_R and SUN_DATA["radius"]             (section 1)
  "Add or edit a planet"          -> PLANET_DATA list                         (section 1)
  "Stronger / weaker gravity"     -> GM_SUN (planets), BH_GM (black hole)     (sections 1)
  "Change simulation speeds"      -> SPEEDS                                   (section 1)
  "Change the comet's orbit"      -> COMET_PERIHELION, COMET_APHELION         (section 1)
  "Heavier rogue star"            -> ROGUE_MASS                               (section 1)
  "Gravity grid deeper"           -> GRID_DEPTH                               (section 1)
  "Black hole bigger / no jets"   -> BH_RS, BH_JETS                           (section 1)
  "Change colours of the UI"      -> TEXT, MUTED, ACCENT, ORBIT_COL           (section 1)
  "Change a planet's look"        -> build_planet_base()                      (section 5)
  "Change how galaxies look"      -> build_galaxy() and DeepSpace.__init__    (sections 5, 7)
  "Add a keyboard shortcut"       -> App.handle()  (KEYDOWN part)             (section 10)
  "Add a button"                  -> App.build_ui()                           (section 10)

CONTROLS:  SPACE pause | [ ] speed | 1-4 stage | drag/WASD pan | scroll zoom | click planet
           O orbits | L labels | G gravity grid | H home | R reset orbits | P screenshot
           Right-click: drop a rogue star (stages 2-3) or feed the black hole (stage 4)
           F1 help | F3 FPS | F11 fullscreen | ESC back

STAGES:   1 Solar System   2 Planetary Motion (real gravity)   3 Deep Space   4 Black Hole

GRAPHICS CONCEPTS USED (see the section that implements each):
    World-to-screen camera transform ......... Camera                     (section 3)
    Circular / elliptical motion ............. Orbiter, SolarSystem._orbits (section 6)
    Newtonian gravity  a = GM / r^2 .......... Orbiter.accel, BlackHole.update
    Numerical integration (velocity Verlet) .. Orbiter.step
    Additive blending (light) ................ glow_sprite, blit_glow       (section 2)
    Pre-rendered sprites and transforms ...... build_* functions            (section 5)
    Parallax depth layers .................... Starfield, DeepSpace
    Particle systems ......................... Comet tail, accretion disk, jets, debris
    Gravitational lensing .................... Starfield.draw (lens), BlackHole.draw
    Curved space-time visualisation .......... SolarSystem._grid
    Gravity data readouts .................... App.draw_info, App.draw_bh_panel
"""

import datetime
import math
import random
import sys
from collections import deque

import pygame
from pygame import Vector2

# =============================================================================
# 1. CONFIGURATION
# =============================================================================
TITLE = "UNIVERSE EXPLORER"
AUTHOR = ""          # e.g. "Your Name  |  Computer Graphics"  (shown on title screen)
WIDTH, HEIGHT, FPS = 1280, 720, 60
TILT = 0.5           # squashes orbits vertically to fake a 3D viewing angle
ZOOM_MIN, ZOOM_MAX = 0.35, 5.0
SPEEDS = [0.25, 0.5, 1, 2, 4, 8]
GM_SUN = 0.25 * 128 ** 3     # chosen so Earth's orbit turns at 0.5 rad/s;  a = GM / r^2
SUN_R = 30.0

TEXT = (226, 233, 246)
MUTED = (132, 148, 180)
ACCENT = (110, 185, 255)
ORBIT_COL = (38, 50, 86)

# ---- TUNABLE SETTINGS: change these numbers to customise the simulation ----------
STAR_LAYERS = ((0.03, 170, 1, 0.50), (0.08, 120, 1, 0.75), (0.18, 70, 2, 0.95))  # (parallax, count, pixel size, brightness)
HERO_STARS = 18                # big bright stars with diffraction spikes
SHOOTING_STARS = True          # random shooting stars (Stage 2+)
ASTEROID_COUNT = 260           # asteroid belt between Mars and Jupiter
FAR_NEBULAE, FAR_GALAXIES = 6, 8                    # extra deep-space objects away from the centre (Stage 3)
GRID_LINES, GRID_POINTS, GRID_DEPTH = 21, 36, 200   # gravity-well grid (key G): lines per axis, smoothness, depth
COMET_PERIHELION, COMET_APHELION, COMET_TAIL = 70, 520, 260   # closest / farthest from the Sun, tail particles
ROGUE_MASS, ROGUE_SPEED, ROGUE_MAX = 0.6, 38, 2     # rogue star: mass (x Sun), speed, how many at once
BH_POS = (1250, -420)          # black hole position in the world
BH_RS = 46.0                   # event-horizon radius
BH_GM = 1.15e6                 # strength of the black hole's gravity
BH_DISK_PARTICLES, BH_DEBRIS = 2600, 300            # accretion-disk particles / infalling stars
BH_JETS = True                 # polar jets on / off
BH_MASS_SUN = 10               # only used for the on-screen readout (solar masses)

STAGES = [
    ("Solar System", "The Sun, eight planets and their orbit paths"),
    ("Planetary Motion", "Orbital animation, solar glow and twinkling stars"),
    ("Deep Space", "Galaxies, nebulae and a vast starfield"),
    ("Black Hole", "Gravity, an accretion disk and infalling matter"),
]

PLANET_DATA = [
    dict(name="Mercury", orbit=62, radius=4.0, years=0.241, color=(170, 162, 152), style="craters",
         au="0.39 AU", period="88 days", diameter="4,879 km", moons="None",
         fact="The smallest planet. Surface temperatures swing from -180 °C to 430 °C."),
    dict(name="Venus", orbit=92, radius=7.5, years=0.615, color=(226, 190, 120), style="bands",
         au="0.72 AU", period="225 days", diameter="12,104 km", moons="None",
         fact="The hottest planet, around 465 °C, and it spins backwards."),
    dict(name="Earth", orbit=128, radius=8.0, years=1.0, color=(48, 108, 208), style="earth",
         au="1.00 AU", period="365.25 days", diameter="12,742 km", moons="1",
         fact="The only known world with life and liquid water on its surface."),
    dict(name="Mars", orbit=164, radius=5.5, years=1.881, color=(198, 96, 62), style="mars",
         au="1.52 AU", period="687 days", diameter="6,779 km", moons="2",
         fact="Home to Olympus Mons, the tallest volcano known in the solar system."),
    dict(name="Jupiter", orbit=275, radius=18.0, years=11.86, color=(206, 166, 126), style="bands",
         au="5.20 AU", period="11.9 years", diameter="139,820 km", moons="95+",
         fact="The Great Red Spot is a storm wider than planet Earth."),
    dict(name="Saturn", orbit=345, radius=15.0, years=29.46, color=(210, 180, 140), style="bands",
         au="9.58 AU", period="29.5 years", diameter="116,460 km", moons="270+",
         fact="Its rings are made of ice and rock and span over 270,000 km."),
    dict(name="Uranus", orbit=405, radius=11.0, years=84.01, color=(142, 214, 226), style="plain",
         au="19.2 AU", period="84 years", diameter="50,724 km", moons="28",
         fact="Rotates on its side, tilted about 98 degrees."),
    dict(name="Neptune", orbit=460, radius=10.5, years=164.8, color=(62, 100, 225), style="plain",
         au="30.1 AU", period="165 years", diameter="49,244 km", moons="16",
         fact="Supersonic winds reach roughly 2,000 km/h."),
]
SUN_DATA = dict(name="Sun", orbit=0, radius=30.0, color=(255, 210, 120), au="-", period="-",
                diameter="1.39 million km", moons="-",
                fact="A G-type star that holds 99.8% of the solar system's mass.")


_EXTRA = {  # real AU, surface gravity, escape velocity
    "Mercury": (0.387, "3.70 m/s²", "4.25 km/s"), "Venus": (0.723, "8.87 m/s²", "10.4 km/s"),
    "Earth": (1.0, "9.81 m/s²", "11.2 km/s"), "Mars": (1.524, "3.71 m/s²", "5.03 km/s"),
    "Jupiter": (5.203, "24.8 m/s²", "59.5 km/s"), "Saturn": (9.537, "10.4 m/s²", "35.5 km/s"),
    "Uranus": (19.19, "8.87 m/s²", "21.3 km/s"), "Neptune": (30.07, "11.2 m/s²", "23.5 km/s")}
for _p in PLANET_DATA:
    _p["au_n"], _p["g"], _p["esc"] = _EXTRA[_p["name"]]
SUN_DATA.update(g="274 m/s²", esc="617.5 km/s")


# =============================================================================
# 2. SMALL HELPER FUNCTIONS
# =============================================================================
def clamp(v, lo, hi):
    return lo if v < lo else hi if v > hi else v


def mix(c1, c2, t):
    """Linear blend between two colours (t = 0 gives c1, t = 1 gives c2)."""
    t = clamp(t, 0.0, 1.0)
    return (int(c1[0] + (c2[0] - c1[0]) * t), int(c1[1] + (c2[1] - c1[1]) * t),
            int(c1[2] + (c2[2] - c1[2]) * t))


def shade(c, f):
    """Brighten / darken a colour by factor f."""
    f = max(0.0, f)
    return (min(255, int(c[0] * f)), min(255, int(c[1] * f)), min(255, int(c[2] * f)))


def approach(cur, target, rate, dt):
    """Frame-rate independent smoothing: moves cur towards target."""
    return cur + (target - cur) * (1.0 - math.exp(-rate * dt))


def ease(t):
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


COS = [math.cos(i * math.tau / 120) for i in range(121)]
SIN = [math.sin(i * math.tau / 120) for i in range(121)]

# ---- Glow sprites ------------------------------------------------------------
# A glow is a black square with a bright centre that fades out. We draw it with
# BLEND_RGB_ADD so overlapping glows add up like real light.
_GLOW = {}


def glow_sprite(radius, color, power=2.0):
    key = (radius, color, power)
    spr = _GLOW.get(key)
    if spr is None:
        spr = pygame.Surface((radius * 2, radius * 2))
        for i in range(radius, 0, -1):
            f = (1.0 - i / radius) ** power
            pygame.draw.circle(spr, (int(color[0] * f), int(color[1] * f), int(color[2] * f)),
                               (radius, radius), i)
        _GLOW[key] = spr
    return spr


def blit_glow(dst, center, radius, color, power=2.0, intensity=1.0):
    r = int(min(radius, 600))
    if r < 2 or intensity <= 0.01:
        return
    cx, cy = center
    if cx + r < 0 or cx - r > WIDTH or cy + r < 0 or cy - r > HEIGHT:
        return
    base = glow_sprite(96, color, power)
    spr = base if r == 96 else pygame.transform.smoothscale(base, (2 * r, 2 * r))
    if intensity < 0.99:
        if spr is base:
            spr = base.copy()
        v = int(255 * intensity)
        spr.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
    dst.blit(spr, (int(cx - r), int(cy - r)), special_flags=pygame.BLEND_RGB_ADD)


# =============================================================================
# 3. CAMERA  (world space -> screen space)
# =============================================================================
class Camera:
    """Handles pan and zoom. `parallax` < 1 makes distant layers move less."""

    def __init__(self):
        self.pos = Vector2(0, 0)
        self.target = Vector2(0, 0)
        self.zoom = 1.0
        self.tzoom = 1.0

    def scale(self, p=1.0):
        return 1.0 + (self.zoom - 1.0) * p

    def to_screen(self, wx, wy, p=1.0):
        s = self.scale(p)
        return (WIDTH / 2 + (wx - self.pos.x * p) * s, HEIGHT / 2 + (wy - self.pos.y * p) * s)

    def update(self, dt, follow=None):
        if follow is not None:
            self.target.update(follow)
        k = 1.0 - math.exp(-4.0 * dt)
        self.pos += (self.target - self.pos) * k
        self.zoom += (self.tzoom - self.zoom) * k

    def zoom_at(self, mouse, factor):
        """Zoom while keeping the world point under the cursor in place."""
        old, new = self.tzoom, clamp(self.tzoom * factor, ZOOM_MIN, ZOOM_MAX)
        off = Vector2(mouse) - Vector2(WIDTH / 2, HEIGHT / 2)
        self.target += off * (1 / old - 1 / new)
        self.tzoom = new


# =============================================================================
# 4. STARFIELD, SHOOTING STARS
# =============================================================================
class Starfield:
    """Three parallax layers of twinkling stars plus a few bright 'hero' stars."""
    TINTS = [(255, 255, 255), (200, 215, 255), (255, 238, 210), (255, 205, 175), (180, 200, 255)]
    LAYERS = STAR_LAYERS

    def __init__(self, rng):
        self.stars = []
        for par, count, size, bright in self.LAYERS:
            for _ in range(count):
                self.stars.append((par, rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), size,
                                   bright * rng.uniform(0.55, 1.0), rng.uniform(0, 6.28),
                                   rng.uniform(0.8, 3.2), rng.choice(self.TINTS)))
        self.hero = [(rng.uniform(0, WIDTH), rng.uniform(0, HEIGHT), rng.choice(self.TINTS),
                      rng.uniform(0, 6.28)) for _ in range(HERO_STARS)]

    def draw(self, surf, cam, t, twinkle, lens=None):
        add = pygame.BLEND_RGB_ADD
        for par, x, y, size, b, ph, sp, tint in self.stars:
            sx = (x - cam.pos.x * par) % WIDTH
            sy = (y - cam.pos.y * par) % HEIGHT
            if lens:                                   # gravitational lensing
                bx, by, rs = lens
                dx, dy = sx - bx, sy - by
                d2 = dx * dx + dy * dy
                if d2 < (rs * 7) ** 2:
                    if d2 < (rs * 0.97) ** 2:
                        continue                       # swallowed by the hole
                    k = 1 + (rs * rs * 1.7) / d2       # light bends outwards
                    sx, sy = bx + dx * k, by + dy * k
            wave = (1 + math.sin(t * sp + ph)) * 0.5
            f = b * (1 - twinkle * 0.55 * (1 - wave))
            surf.fill((int(tint[0] * f), int(tint[1] * f), int(tint[2] * f)),
                      (int(sx), int(sy), size, size), special_flags=add)
        for x, y, tint, ph in self.hero:
            sx = (x - cam.pos.x * 0.12) % WIDTH
            sy = (y - cam.pos.y * 0.12) % HEIGHT
            pulse = round((1 - twinkle * 0.3 * (1 + math.sin(t * 1.3 + ph)) * 0.5) * 6) / 6
            surf.blit(glow_sprite(14, shade(tint, pulse * 0.8), 2.2), (int(sx) - 14, int(sy) - 14),
                      special_flags=add)
            ln = 6 + 6 * pulse
            c = shade(tint, 0.55 * pulse)
            pygame.draw.line(surf, c, (sx - ln, sy), (sx + ln, sy))
            pygame.draw.line(surf, c, (sx, sy - ln), (sx, sy + ln))


class ShootingStars:
    def __init__(self, rng):
        self.rng, self.items, self.timer = rng, [], rng.uniform(2, 5)

    def update(self, dt, active):
        r = self.rng
        if active:
            self.timer -= dt
            if self.timer <= 0:
                self.timer = r.uniform(3, 8)
                a, sp = r.uniform(0.3, 0.7), r.uniform(650, 950)
                d = r.choice((-1, 1))
                self.items.append([r.uniform(100, WIDTH - 100), r.uniform(0, HEIGHT * 0.5),
                                   math.cos(a) * sp * d, math.sin(a) * sp, 0.8])
        for s in self.items:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[4] -= dt
        self.items = [s for s in self.items if s[4] > 0]

    def draw(self, surf):
        for x, y, vx, vy, life in self.items:
            f = clamp(life / 0.8, 0, 1)
            pygame.draw.line(surf, shade((200, 225, 255), f), (x, y), (x - vx * 0.09, y - vy * 0.09), 2)
            pygame.draw.line(surf, shade((255, 255, 255), f), (x, y), (x - vx * 0.03, y - vy * 0.03), 2)


# =============================================================================
# 5. PROCEDURAL SPRITES  (everything is drawn with code, no image files needed)
# =============================================================================
def disc_mask(D):
    m = pygame.Surface((D, D), pygame.SRCALPHA)
    pygame.draw.circle(m, (255, 255, 255, 255), (D // 2, D // 2), D // 2)
    return m


def build_planet_base(spec, rng):
    D = 128
    s = pygame.Surface((D, D), pygame.SRCALPHA)
    col, style = spec["color"], spec["style"]
    s.fill((*col, 255))

    def vary(c, a):
        return tuple(clamp(v + rng.randint(-a, a), 0, 255) for v in c)

    if style == "bands":
        y = 0
        while y < D:
            h = rng.randint(4, 12)
            pygame.draw.rect(s, (*vary(col, 26), 255), (0, y, D, h))
            y += h
        if spec["name"] == "Jupiter":
            pygame.draw.ellipse(s, (190, 88, 60, 255), (68, 72, 28, 15))
    elif style == "earth":
        for _ in range(10):
            w, h = rng.randint(14, 34), rng.randint(10, 24)
            pygame.draw.ellipse(s, (*rng.choice(((58, 150, 86), (92, 162, 80), (150, 140, 92))), 255),
                                (rng.randint(0, D - w), rng.randint(12, D - h - 12), w, h))
        for _ in range(9):
            w = rng.randint(20, 44)
            pygame.draw.ellipse(s, (226, 236, 248, 255), (rng.randint(0, D - w), rng.randint(5, D - 15), w, 7))
        pygame.draw.ellipse(s, (240, 246, 252, 255), (30, -12, 70, 22))
        pygame.draw.ellipse(s, (240, 246, 252, 255), (30, D - 10, 70, 22))
    elif style == "mars":
        for _ in range(12):
            w, h = rng.randint(12, 30), rng.randint(8, 18)
            pygame.draw.ellipse(s, (*vary((150, 70, 46), 14), 255), (rng.randint(0, D - w), rng.randint(10, D - h), w, h))
        pygame.draw.ellipse(s, (240, 240, 245, 255), (38, -8, 52, 20))
    elif style == "craters":
        for _ in range(22):
            r = rng.randint(3, 10)
            pygame.draw.circle(s, (*vary((118, 112, 106), 10), 255), (rng.randint(8, D - 8), rng.randint(8, D - 8)), r)
    else:
        for y in range(0, D, 16):
            pygame.draw.rect(s, (*vary(col, 10), 255), (0, y, D, rng.randint(6, 14)))
    s.blit(disc_mask(D), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return s


def build_shade(D=128):
    """Night-side shadow. Built with light coming from the right, rotated at draw time."""
    s = pygame.Surface((D, D), pygame.SRCALPHA)
    R, N = D // 2, 40
    s.fill((0, 0, 10, 228))
    for i in range(N):
        t = i / (N - 1)
        pygame.draw.circle(s, (0, 0, 10, int(228 * (1 - t))), (R + int(R * 0.58 * t), R), int(R * (1.06 - 0.32 * t)))
    s.blit(disc_mask(D), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    return s


def build_rings(D=128):
    R = D // 2
    a_out, a_in = int(R * 2.15), int(R * 1.4)
    w, h = a_out * 2 + 4, int(a_out * 2 * 0.34) + 4
    s = pygame.Surface((w, h), pygame.SRCALPHA)
    cx, cy = w // 2, h // 2
    for a in range(a_in, a_out, 2):
        if 0.60 < (a - a_in) / (a_out - a_in) < 0.66:      # Cassini division
            continue
        v = 178 + 38 * math.sin(a * 0.7)
        b = int(a * 0.34)
        pygame.draw.ellipse(s, (int(v), int(v * 0.9), int(v * 0.72), 255), (cx - a, cy - b, 2 * a, 2 * b), 2)
    front = s.copy()
    front.fill((0, 0, 0, 0), (0, 0, w, h // 2))             # keep only the half in front of the planet
    return s, front


def build_sun_sprite(rng, D=128):
    s = pygame.Surface((D, D), pygame.SRCALPHA)
    R = D // 2
    for i in range(R, 0, -1):
        pygame.draw.circle(s, (*mix((255, 112, 18), (255, 246, 200), (1 - i / R) ** 0.6), 255), (R, R), i)
    for _ in range(7):                                      # sunspots (they rotate with the sprite)
        a, d, w = rng.uniform(0, math.tau), rng.uniform(0, R * 0.6), rng.randint(5, 11)
        pygame.draw.ellipse(s, (214, 98, 22, 255), (R + d * math.cos(a) - w, R + d * math.sin(a) - w // 2, 2 * w, w))
    return s


def build_nebula(rng, palette, w=480, h=340):
    """A cloud made of many soft additive glows placed along a random walk."""
    s = pygame.Surface((w, h))
    x, y = w * 0.5, h * 0.5
    for _ in range(80):
        x = clamp(x + rng.gauss(0, 34), 70, w - 70)
        y = clamp(y + rng.gauss(0, 26), 60, h - 60)
        r = rng.choice((30, 40, 50, 60, 70))
        s.blit(glow_sprite(r, shade(rng.choice(palette), 0.14), 1.6), (int(x - r), int(y - r)),
               special_flags=pygame.BLEND_RGB_ADD)
    for _ in range(40):
        s.fill((200, 210, 255), (rng.randrange(w), rng.randrange(h), 1, 1), special_flags=pygame.BLEND_RGB_ADD)
    return s


def build_galaxy(rng, arms, twist, core, arm_col, size=256):
    """Spiral galaxy: stars are scattered along logarithmic-style spiral arms."""
    s = pygame.Surface((size, size))
    c, R = size / 2, size * 0.46
    for i in range(3200):
        dn = rng.random() ** 0.75
        ang = rng.randrange(arms) * math.tau / arms + dn * twist + rng.gauss(0, 0.22 + 0.28 * (1 - dn))
        x, y = c + dn * R * math.cos(ang), c + dn * R * math.sin(ang)
        col = shade(mix(core, arm_col, dn ** 0.7), rng.uniform(0.35, 1.0) * (1 - 0.55 * dn))
        s.fill(col, (int(x), int(y), 2 if i % 2 else 1, 2 if i % 2 else 1), special_flags=pygame.BLEND_RGB_ADD)
    small = pygame.transform.smoothscale(s, (size // 4, size // 4))
    s.blit(pygame.transform.smoothscale(small, (size, size)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
    g = int(size * 0.2)
    s.blit(glow_sprite(g, shade(core, 0.9), 2.0), (int(c) - g, int(c) - g), special_flags=pygame.BLEND_RGB_ADD)
    return s


# =============================================================================
# 6. SOLAR SYSTEM  (Stage 1 + 2)
# =============================================================================
ROGUES = []          # rogue stars currently in the scene


class RogueStar:
    """A heavy star passing through. Its gravity pulls on every planet and on the comet."""

    def __init__(self, pos, vel):
        self.p, self.v, self.gm = Vector2(pos), Vector2(vel), ROGUE_MASS * GM_SUN


class Orbiter:
    """Anything that moves under gravity. Planets and the comet share this physics.
    Physics runs in 'plane' coordinates; pos() converts to the tilted screen view."""

    def __init__(self):
        self.trail = deque(maxlen=24)
        self.p, self.v, self.acc = Vector2(), Vector2(), Vector2()
        self.last_ang = 0.0

    def accel(self):
        """Newton's law:  a = -GM * r / |r|^3  (pull of the Sun) plus any rogue stars."""
        r2 = self.p.length_squared() + 4.0
        a = self.p * (-GM_SUN / (r2 * math.sqrt(r2)))
        for st in ROGUES:
            d = st.p - self.p
            d2 = d.length_squared() + 400.0
            a += d * (st.gm / (d2 * math.sqrt(d2)))
        return a

    def step(self, h):
        """Velocity-Verlet integration: stable for orbits (energy does not drift)."""
        self.v += self.acc * (h * 0.5)
        self.p += self.v * h
        self.acc = self.accel()
        self.v += self.acc * (h * 0.5)

    def elements(self):
        """Orbit shape from the current state: returns (a, e, w) or None if it escapes the Sun."""
        r, v2 = self.p.length(), self.v.length_squared()
        energy = v2 / 2 - GM_SUN / r
        if energy >= 0:
            return None
        ev = (self.p * (v2 - GM_SUN / r) - self.v * self.p.dot(self.v)) / GM_SUN
        e = ev.length()
        return -GM_SUN / (2 * energy), e, (math.atan2(ev.y, ev.x) if e > 1e-6 else 0.0)

    def pos(self, t=None):
        return Vector2(self.p.x, self.p.y * TILT)


class Planet(Orbiter):
    def __init__(self, spec, rng, shade_sprite):
        super().__init__()
        self.spec, self.name = spec, spec["name"]
        self.orbit, self.radius, self.color = spec["orbit"], spec["radius"], spec["color"]
        self.theta0 = rng.uniform(0, math.tau)
        self.base, self.shade = build_planet_base(spec, rng), shade_sprite
        self.rings = build_rings() if self.name == "Saturn" else None
        self.reset()

    def reset(self):
        """Start on a perfectly circular orbit: speed v = sqrt(GM / r), perpendicular to the radius."""
        c, s = math.cos(self.theta0), math.sin(self.theta0)
        self.p = Vector2(self.orbit * c, self.orbit * s)
        self.v = Vector2(-s, c) * math.sqrt(GM_SUN / self.orbit)
        self.acc = self.accel()
        self.trail.clear()
        self.last_ang = self.theta0


class Comet(Orbiter):
    """A comet on a long ellipse. Its tail is a particle system that always points away from the Sun."""

    def __init__(self, rng):
        super().__init__()
        self.rng, self.name, self.radius, self.color, self.rings = rng, "Comet", 4.0, (170, 215, 255), None
        self.orbit = 128.0          # 1 AU in world units (lets the info panel convert to real distance)
        self.spec = dict(name="Comet", au_n=1.0, au="varies", period="Varies", diameter="About 10 km", moons="None",
                         g="Almost none", esc="A few m/s",
                         fact="Its tail always points away from the Sun, pushed by the solar wind.")
        self.tail, self.emit = [], 0.0
        self.reset()

    def reset(self):
        ra, rp = COMET_APHELION, COMET_PERIHELION
        a = (ra + rp) / 2
        c, s = math.cos(-2.4), math.sin(-2.4)
        self.p = Vector2(ra * c, ra * s)
        self.v = Vector2(s, -c) * math.sqrt(GM_SUN * (2 / ra - 1 / a))      # speed at the far end of the ellipse
        self.acc = self.accel()
        self.trail.clear()
        self.tail.clear()
        self.last_ang = -2.4

    def update_tail(self, dt):
        r = self.p.length()
        self.emit += COMET_TAIL * clamp((330 - r) / 250, 0.1, 1.0) * dt     # brighter tail close to the Sun
        away = self.p.normalize() if r > 1 else Vector2(1, 0)
        side = Vector2(-away.y, away.x)
        rng = self.rng
        while self.emit >= 1 and len(self.tail) < COMET_TAIL * 2:
            self.emit -= 1
            kind = 0 if rng.random() < 0.55 else 1
            if kind == 0:               # ion tail: straight and fast
                vel = away * rng.uniform(140, 200) + side * rng.uniform(-8, 8)
            else:                       # dust tail: slower, drifts along the comet's path
                vel = self.v * 0.35 + away * rng.uniform(40, 75) + side * rng.uniform(-14, 14)
            life = rng.uniform(1.0, 1.8)
            self.tail.append([self.p.x + rng.uniform(-2, 2), self.p.y + rng.uniform(-2, 2), vel.x, vel.y, life, life, kind])
        for t in self.tail:
            t[0] += t[2] * dt
            t[1] += t[3] * dt
            t[4] -= dt
        self.tail = [t for t in self.tail if t[4] > 0]


class SunBody:
    def __init__(self):
        self.spec, self.name, self.radius, self.color = SUN_DATA, "Sun", SUN_DATA["radius"], SUN_DATA["color"]
        self.rings = None

    def pos(self, t=None):
        return Vector2(0, 0)


def draw_planet(surf, pl, center, diameter, light_angle):
    d = int(max(3, diameter))
    if d > 2400:
        return
    cx, cy = int(center[0]), int(center[1])
    if d < 7:
        pygame.draw.circle(surf, pl.color, (cx, cy), max(1, d // 2))
        return
    k = d / 128
    if pl.rings:
        rb = pygame.transform.smoothscale(pl.rings[0], (max(2, int(pl.rings[0].get_width() * k)), max(2, int(pl.rings[0].get_height() * k))))
        surf.blit(rb, rb.get_rect(center=(cx, cy)))
    base = pygame.transform.smoothscale(pl.base, (d, d))
    surf.blit(base, base.get_rect(center=(cx, cy)))
    sh = pygame.transform.rotate(pygame.transform.smoothscale(pl.shade, (d, d)), -math.degrees(light_angle))
    surf.blit(sh, sh.get_rect(center=(cx, cy)))
    if pl.rings:
        rf = pygame.transform.smoothscale(pl.rings[1], (max(2, int(pl.rings[1].get_width() * k)), max(2, int(pl.rings[1].get_height() * k))))
        surf.blit(rf, rf.get_rect(center=(cx, cy)))


class SolarSystem:
    def __init__(self, rng):
        shade_sprite = build_shade()
        self.planets = [Planet(s, rng, shade_sprite) for s in PLANET_DATA]
        self.sun = SunBody()
        self.comet = Comet(rng)
        self.orbiters = self.planets + [self.comet]     # everything driven by gravity
        self.show_grid = False
        ROGUES.clear()
        self.sun_sprite = build_sun_sprite(rng)
        self.belt = []                                       # asteroid belt between Mars and Jupiter
        for _ in range(ASTEROID_COUNT):
            r = rng.uniform(198, 232)
            self.belt.append((r, rng.uniform(0, math.tau), math.sqrt(GM_SUN / r ** 3),
                              rng.choice((1, 1, 2)), rng.randint(95, 175)))

    def bodies(self):
        return [self.sun] + self.planets + [self.comet]

    def draw(self, surf, cam, t, rt, fx, orbits, selected, hover):
        z = cam.zoom
        cx, cy = cam.to_screen(0, 0)
        if self.show_grid:
            self._grid(surf, cx, cy, z)
        if orbits:
            self._orbits(surf, cam, t, fx, cx, cy, z)
        for r, th0, om, s, b in self.belt:
            th = th0 + om * t
            x, y = cx + r * math.cos(th) * z, cy + r * TILT * math.sin(th) * z
            if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                surf.fill((b, b, int(b * 0.9)), (int(x), int(y), s, s))
        back, front = [], []
        for p in self.planets:
            pos = p.pos(t)
            (back if pos.y < 0 else front).append((p, pos))   # planets behind the Sun first
        for p, pos in back:
            self._planet(surf, cam, p, pos, t, rt, selected, hover)
        self._sun(surf, cx, cy, z, rt, fx, selected is self.sun, hover is self.sun)
        for p, pos in front:
            self._planet(surf, cam, p, pos, t, rt, selected, hover)
        self._comet(surf, cam, rt, selected, hover)
        self._rogues(surf, cam, rt)

    def update(self, dt):
        """Advance the physics. Small fixed sub-steps keep orbits accurate even at 8x speed."""
        msgs = []
        if dt <= 0:
            return msgs
        n = max(1, min(40, math.ceil(dt / 0.02)))
        h = dt / n
        for _ in range(n):
            for st in ROGUES:
                st.p += st.v * h                                  # rogue stars drift in a straight line
            for p in self.orbiters:
                p.step(h)
                ang = math.atan2(p.p.y, p.p.x)
                if abs((ang - p.last_ang + math.pi) % math.tau - math.pi) >= 0.05:
                    p.trail.append((p.p.x, p.p.y))                # record the real path travelled
                    p.last_ang = ang
        for p in self.orbiters:
            r = p.p.length()
            if r < SUN_R + 2:
                p.reset()
                msgs.append(f"{p.name} fell into the Sun - orbit reset")
            elif r > 2500:
                p.reset()
                msgs.append(f"{p.name} escaped the solar system - orbit reset")
        for st in ROGUES[:]:
            if st.p.length() > 2600:
                ROGUES.remove(st)
        self.comet.update_tail(dt)
        return msgs

    def reset_all(self):
        for p in self.orbiters:
            p.reset()
        ROGUES.clear()

    def drop_rogue(self, wx, wy):
        """Drop a heavy star at a world position, drifting roughly towards the Sun."""
        p = Vector2(wx, wy / TILT)
        d = -p.normalize() if p.length() > 1 else Vector2(1, 0)
        ROGUES.append(RogueStar(p, d * ROGUE_SPEED + Vector2(-d.y, d.x) * ROGUE_SPEED * 0.4))
        if len(ROGUES) > ROGUE_MAX:
            ROGUES.pop(0)

    def _grid(self, surf, cx, cy, z):
        """Gravity-well grid: a flat grid is bent downwards around every mass (Sun and rogue stars)."""
        n, m, span = GRID_LINES, GRID_POINTS, 620.0
        masses = [(0.0, 0.0, 1.0)] + [(st.p.x, st.p.y, st.gm / GM_SUN) for st in ROGUES]

        def pt(x, y):
            depth, wx, wy = 0.0, x, y
            for mx, my, mm in masses:
                dx, dy = x - mx, y - my
                d2 = dx * dx + dy * dy
                depth += mm * GRID_DEPTH / math.sqrt(1 + d2 / 6400.0)      # funnel: deeper closer to the mass
                k = 0.45 * mm / (1 + d2 / 25000.0)
                wx -= dx * k                                                  # grid lines are pulled towards the mass
                wy -= dy * k
            return (cx + wx * z, cy + (wy * TILT + depth - GRID_DEPTH) * z), depth
        for axis in (0, 1):
            for i in range(n):
                c = -span + 2 * span * i / (n - 1)
                prev = None
                for j in range(m):
                    u = -span + 2 * span * j / (m - 1)
                    cur, depth = pt(u, c) if axis == 0 else pt(c, u)
                    if prev:
                        col = mix((22, 36, 74), (100, 160, 255), clamp(depth / GRID_DEPTH, 0, 1) ** 0.8)
                        pygame.draw.line(surf, col, prev, cur)
                    prev = cur

    def _comet(self, surf, cam, rt, selected, hover):
        c, z, add = self.comet, cam.zoom, pygame.BLEND_RGB_ADD
        for x, y, vx, vy, life, mx, kind in c.tail:
            f = life / mx
            sx, sy = cam.to_screen(x, y * TILT)
            if 0 <= sx < WIDTH and 0 <= sy < HEIGHT:
                col = shade((120, 195, 255) if kind == 0 else (255, 215, 160), f * (0.9 if kind == 0 else 0.7))
                sz = 2 if f > 0.5 else 1
                surf.fill(col, (int(sx), int(sy), sz, sz), special_flags=add)
        pos = c.pos()
        x, y = cam.to_screen(pos.x, pos.y)
        blit_glow(surf, (x, y), 16 * z + 10, (170, 215, 255), 2.0, 0.9)
        pygame.draw.circle(surf, (240, 248, 255), (int(x), int(y)), max(2, int(c.radius * 0.6 * z)))
        if c is selected or c is hover:
            self._ring(surf, x, y, max(c.radius * z, 6) + 8, rt, c is selected)

    def _rogues(self, surf, cam, rt):
        for st in ROGUES:
            x, y = cam.to_screen(st.p.x, st.p.y * TILT)
            blit_glow(surf, (x, y), 70 * cam.zoom + 20, (110, 160, 255), 2.2, 0.9)
            blit_glow(surf, (x, y), 22 * cam.zoom + 8, (220, 235, 255), 1.8, 1.0)
            ln = 26 + 4 * math.sin(rt * 3)
            pygame.draw.line(surf, (170, 200, 255), (x - ln, y), (x + ln, y))
            pygame.draw.line(surf, (170, 200, 255), (x, y - ln), (x, y + ln))
            pygame.draw.circle(surf, (255, 255, 255), (int(x), int(y)), 5)

    def _orbits(self, surf, cam, t, fx, cx, cy, z):
        for p in self.orbiters:
            el = p.elements()                                  # orbit ellipse computed from the live state
            if el:
                a, e, w = el
                semi = a * (1 - e * e)
                if a * (1 + e) * z < 9000:
                    pts = []
                    for i in range(120):
                        f = i * math.tau / 120
                        rr = semi / (1 + e * math.cos(f))
                        pts.append((cx + rr * math.cos(w + f) * z, cy + rr * math.sin(w + f) * TILT * z))
                    pygame.draw.aalines(surf, ORBIT_COL, True, pts)
            if fx > 0.5 and p.trail and p is not self.comet:                           # glowing trail = the actual trajectory
                n = len(p.trail)
                prev = None
                for k, (x, y) in enumerate(p.trail):
                    cur = (cx + x * z, cy + y * TILT * z)
                    if prev:
                        f = k / n
                        pygame.draw.line(surf, mix(ORBIT_COL, p.color, f * 0.85), prev, cur, 2 if f > 0.5 else 1)
                    prev = cur
                pygame.draw.line(surf, mix(ORBIT_COL, p.color, 0.9), prev,
                                 (cx + p.p.x * z, cy + p.p.y * TILT * z), 2)

    def draw_vectors(self, surf, cam, pl, font):
        """Arrows for the selected planet: gravity (towards the Sun) and velocity."""
        pos = pl.pos()
        x, y = cam.to_screen(pos.x, pos.y)
        start = Vector2(x, y)
        r = pl.radius * cam.zoom * (2.1 if pl.rings else 1) + 8
        vcirc = math.sqrt(GM_SUN / max(pl.p.length(), 1.0))
        vd = Vector2(pl.v.x, pl.v.y * TILT)
        specs = []
        if pos.length() > 0:
            specs.append((-pos.normalize(), (255, 210, 90), "Gravity", 50))
        if vd.length() > 0:
            specs.append((vd.normalize(), (110, 185, 255), "Velocity", 50 * clamp(pl.v.length() / vcirc, 0.3, 2.2)))
        for d, col, name, length in specs:
            a0 = start + d * r
            a1 = a0 + d * length
            pygame.draw.line(surf, col, a0, a1, 2)
            for sg in (-1, 1):
                pygame.draw.line(surf, col, a1, a1 + (-d).rotate(sg * 28) * 9, 2)
            img = font.render(name, True, col)
            surf.blit(img, img.get_rect(center=a1 + d * 22))

    def _sun(self, surf, cx, cy, z, rt, fx, sel, hov):
        R = SUN_DATA["radius"] * z
        if fx > 0.01:
            pulse = 1 + 0.025 * math.sin(rt * 1.7) + 0.015 * math.sin(rt * 3.1 + 1)
            blit_glow(surf, (cx, cy), R * 7.5 * pulse, (255, 140, 40), 2.4, 0.85 * fx)
            blit_glow(surf, (cx, cy), R * 3.0 * pulse, (255, 200, 110), 1.8, 0.9 * fx)
        spr = pygame.transform.rotozoom(self.sun_sprite, -rt * 4, max(0.02, 2 * R / 128))
        surf.blit(spr, spr.get_rect(center=(cx, cy)))
        if fx > 0.01:
            blit_glow(surf, (cx, cy), R * 1.35, (255, 225, 160), 2.0, 0.55 * fx)
        if sel or hov:
            self._ring(surf, cx, cy, R + 8, rt, sel)

    def _ring(self, surf, x, y, r, rt, selected):
        r = int(r)
        if selected:
            rect = pygame.Rect(int(x) - r, int(y) - r, 2 * r, 2 * r)
            for k in range(8):
                a0 = rt * 1.2 + k * math.pi / 4
                pygame.draw.arc(surf, ACCENT, rect, a0, a0 + 0.45, 2)
        else:
            pygame.draw.circle(surf, (90, 130, 190), (int(x), int(y)), r, 1)

    def _planet(self, surf, cam, p, pos, t, rt, selected, hover):
        x, y = cam.to_screen(pos.x, pos.y)
        z = cam.zoom
        d = p.radius * 2 * z
        ext = d * (2.3 if p.rings else 1)
        if x < -ext or x > WIDTH + ext or y < -ext or y > HEIGHT + ext:
            return
        draw_planet(surf, p, (x, y), d, math.atan2(-pos.y, -pos.x))   # light comes from the Sun
        if p.name == "Earth":                                         # the Moon
            m = t * 3.2
            mx, my = cam.to_screen(pos.x + 14 * math.cos(m), pos.y + 14 * TILT * math.sin(m))
            pygame.draw.circle(surf, (190, 190, 196), (int(mx), int(my)), max(1, int(1.9 * z)))
        if p is selected or p is hover:
            self._ring(surf, x, y, max(d, 6) / 2 * (2.1 if p.rings else 1) + 7, rt, p is selected)

    def draw_labels(self, surf, cam, t, font, selected, hover):
        z = cam.zoom
        for b in self.bodies():
            pos = b.pos(t)
            x, y = cam.to_screen(pos.x, pos.y)
            if not (-60 < x < WIDTH + 60 and -30 < y < HEIGHT + 30):
                continue
            r = b.radius * z * (2.1 if b.rings else 1)
            col = (255, 255, 255) if b is selected or b is hover else (176, 194, 228)
            img = font.render(b.name, True, col)
            surf.blit(img, (x - img.get_width() / 2, y + max(r, 3) + 6))
        for st in ROGUES:
            x, y = cam.to_screen(st.p.x, st.p.y * TILT)
            img = font.render("Rogue star", True, (150, 190, 255))
            surf.blit(img, (x - img.get_width() / 2, y + 24))


# =============================================================================
# 7. DEEP SPACE  (Stage 3)
# =============================================================================
class DeepSpace:
    def __init__(self, rng):
        specs = [(2, 4.2, (255, 226, 170), (110, 150, 255)), (3, 3.4, (255, 238, 210), (255, 140, 190)),
                 (2, 5.2, (255, 214, 160), (120, 255, 215)), (4, 2.8, (240, 240, 255), (190, 150, 255))]
        self.flats = [build_galaxy(rng, *s) for s in specs]
        pals = [[(160, 60, 220), (60, 90, 255), (220, 60, 150)], [(255, 90, 60), (255, 170, 80), (200, 50, 90)],
                [(50, 200, 210), (60, 120, 255), (120, 230, 170)], [(120, 80, 255), (230, 90, 200), (70, 160, 255)]]
        self.neb_imgs = [build_nebula(rng, p) for p in pals]
        near = [(-430, -150), (430, -190), (-330, 230), (470, 200)]
        self.nebulae = [dict(x=x, y=y, par=0.45, scale=rng.uniform(0.9, 1.15), img=i, ph=rng.uniform(0, 6.28))
                        for i, (x, y) in enumerate(near)]
        for i in range(FAR_NEBULAE):
            self.nebulae.append(dict(x=rng.uniform(-1100, 1100), y=rng.uniform(-600, 600), par=0.45,
                                     scale=rng.uniform(1.0, 1.6), img=rng.randrange(4), ph=rng.uniform(0, 6.28)))
        gnear = [(-560, -250), (540, -290), (-130, 300), (590, 60), (-620, 120)]
        pts = gnear + [(rng.uniform(-1100, 1100), rng.uniform(-600, 600)) for _ in range(FAR_GALAXIES)]
        self.galaxies = [dict(x=x, y=y, par=rng.uniform(0.25, 0.35), size=rng.uniform(150, 250), tilt=rng.uniform(0.35, 0.7),
                              orient=rng.uniform(-60, 60), spin=rng.uniform(1.5, 4) * rng.choice((-1, 1)),
                              a0=rng.uniform(0, 360), flat=rng.randrange(4), ph=rng.uniform(0, 6.28))
                          for x, y in pts]

    def draw(self, surf, cam, t, fade):
        """Scaled / rotated images are cached and only rebuilt when something visibly changes."""
        if fade < 0.01:
            return
        add, mult = pygame.BLEND_RGB_ADD, pygame.BLEND_RGB_MULT
        for n in self.nebulae:
            s = cam.scale(n["par"]) * n["scale"]
            w, h = int(480 * s) // 4 * 4, int(340 * s) // 4 * 4
            x, y = cam.to_screen(n["x"], n["y"], n["par"])
            if w < 8 or x + w / 2 < 0 or x - w / 2 > WIDTH or y + h / 2 < 0 or y - h / 2 > HEIGHT:
                continue
            lvl = round(8 * clamp(fade * (0.82 + 0.18 * math.sin(t * 0.5 + n["ph"])), 0, 1))   # gentle brightness pulse
            key = (w, h, lvl)
            if n.get("key") != key:
                img = pygame.transform.smoothscale(self.neb_imgs[n["img"]], (w, h))
                v = lvl * 255 // 8
                img.fill((v, v, v), special_flags=mult)
                n["key"], n["img_c"] = key, img
            surf.blit(n["img_c"], (int(x - w / 2), int(y - h / 2)), special_flags=add)
        for g in self.galaxies:
            size = g["size"] * cam.scale(g["par"])
            x, y = cam.to_screen(g["x"], g["y"], g["par"])
            if size < 16 or x + size < 0 or x - size > WIDTH or y + size < 0 or y - size > HEIGHT:
                continue
            lvl = round(8 * clamp(fade * (0.88 + 0.12 * math.sin(t * 0.6 + g["ph"])), 0, 1))
            key = (int(size) // 4, int((g["a0"] + g["spin"] * t) / 1.5), lvl)
            if g.get("key") != key:
                img = pygame.transform.rotozoom(self.flats[g["flat"]], g["a0"] + g["spin"] * t, size / 256)
                img = pygame.transform.smoothscale(img, (img.get_width(), max(2, int(img.get_height() * g["tilt"]))))
                img = pygame.transform.rotate(img, g["orient"])
                v = lvl * 255 // 8
                img.fill((v, v, v), special_flags=mult)
                g["key"], g["img_c"] = key, img
            surf.blit(g["img_c"], g["img_c"].get_rect(center=(x, y)), special_flags=add)


# =============================================================================
# 8. BLACK HOLE  (Stage 4)
# =============================================================================
class BlackHole:
    POS = Vector2(*BH_POS)
    RS = BH_RS                     # event-horizon radius (world units)
    RIN, ROUT = RS * 1.75, RS * 4.3
    TD = 0.30                      # vertical squash of the disk plane
    GM = BH_GM                     # gravitational parameter  (a = GM / r^2)
    JET_LEN = ROUT * 3.4
    DEBRIS_COLS = [(255, 255, 255), (190, 210, 255), (255, 235, 190), (255, 190, 150), (160, 190, 255)]

    def __init__(self, rng):
        self.rng, self.vis = rng, 0.0
        self.jet_sprite = self.build_jet()
        self.knots = [[rng.uniform(0, self.JET_LEN), rng.uniform(170, 260), rng.uniform(-4, 4)] for _ in range(10)]
        stops = [(0, (255, 250, 235)), (0.25, (255, 205, 120)), (0.6, (235, 110, 45)), (1, (120, 40, 30))]
        self.lut = []
        for i in range(32):
            t = i / 31
            for (t0, c0), (t1, c1) in zip(stops, stops[1:]):
                if t0 <= t <= t1:
                    self.lut.append(mix(c0, c1, (t - t0) / (t1 - t0)))
                    break
        self.disk = []                # [radius, angle, brightness, size, colour index, angular speed]
        for _ in range(BH_DISK_PARTICLES):
            r = self.RIN + (self.ROUT - self.RIN) * rng.random() ** 1.4
            u = (r - self.RIN) / (self.ROUT - self.RIN)
            self.disk.append([r, rng.uniform(0, math.tau), rng.uniform(0.6, 1.0), rng.choice((1, 2, 2)),
                              int(u * 31), 2.2 * (self.RIN / r) ** 1.5])   # inner matter orbits faster
        self.debris = [self.spawn(initial=True) for _ in range(BH_DEBRIS)]
        self.last_user, self.tgt = None, self.debris[0]

    def spawn(self, initial=False, pos=None, user=False):
        r = self.rng
        if pos is None:
            d = r.uniform(3.0 if initial else 5.5, 11) * self.RS
            a = r.uniform(0, math.tau)
            x, y = d * math.cos(a), d * math.sin(a)
        else:
            x, y = pos
        d = max(math.hypot(x, y), 1.0)
        vc, k = math.sqrt(self.GM / d), r.uniform(0.35, 0.8)
        return [x, y, -y / d * vc * k + r.uniform(-6, 6), x / d * vc * k + r.uniform(-6, 6), r.uniform(-45, 45),
                (255, 240, 170) if user else r.choice(self.DEBRIS_COLS), 3 if user else r.choice((1, 1, 2, 2, 3)),
                0.0 if not initial else 9.0, user]

    @staticmethod
    def build_jet(w=32, h=256):
        """A glowing beam, bright at the bottom (next to the hole) and fading towards the top."""
        s = pygame.Surface((w, h))
        for y in range(h):
            fy = (y / h) ** 1.6
            for x in range(w):
                fx = (1 - abs((x + 0.5) / w * 2 - 1)) ** 2.0
                s.set_at((x, y), shade(mix((90, 150, 255), (230, 245, 255), fx), fy * fx * 1.1))
        return s

    def feed(self, plane_pos):
        if len(self.debris) >= 480:
            del self.debris[0]
        self.debris.append(self.spawn(pos=plane_pos, user=True))
        self.last_user = self.debris[-1]

    def telemetry(self):
        """Numbers for the on-screen readout (a BH_MASS_SUN solar-mass black hole is assumed)."""
        d = self.tgt
        r = max(math.hypot(d[0], d[1]), self.RS * 1.001)
        ratio = self.RS / r
        km = BH_MASS_SUN * 2.953 / self.RS                  # 1 world unit in km (Schwarzschild radius = 2.953 km per solar mass)
        g = 1.327e20 * BH_MASS_SUN / (r * km * 1000) ** 2 / 9.81
        return dict(user=d is self.last_user, rs=r / self.RS, km=r * km, g=g,
                    esc=math.sqrt(ratio) * 100, dil=1 / math.sqrt(1 - ratio))

    def update(self, dt):
        for k in self.knots:                            # glowing knots travelling along the jets
            k[0] += k[1] * dt
            if k[0] > self.JET_LEN:
                k[0], k[1], k[2] = 0.0, self.rng.uniform(170, 260), self.rng.uniform(-4, 4)
        self.tgt = self.last_user or min(self.debris, key=lambda d: d[0] * d[0] + d[1] * d[1])
        for p in self.disk:
            p[1] += p[5] * dt
        sub = 2
        h = dt / sub
        for i, d in enumerate(self.debris):
            for _ in range(sub):                        # semi-implicit Euler integration of gravity
                r2 = d[0] * d[0] + d[1] * d[1] + 400.0
                a = self.GM / (r2 * math.sqrt(r2))
                d[2] -= d[0] * a * h
                d[3] -= d[1] * a * h
                d[0] += d[2] * h
                d[1] += d[3] * h
            d[4] -= d[4] * 0.35 * dt
            d[7] += dt
            r = math.hypot(d[0], d[1])
            if r < self.RS * 0.92 or r > 2200:          # crossed the horizon -> respawn far away
                if d is self.last_user:
                    self.last_user = None
                self.debris[i] = self.spawn()

    def draw(self, surf, cam, rt):
        vis = self.vis
        if vis < 0.01:
            return
        z = cam.zoom
        bx, by = cam.to_screen(self.POS.x, self.POS.y)
        if not (-self.ROUT * z * 3 < bx < WIDTH + self.ROUT * z * 3 and -self.ROUT * z * 3 < by < HEIGHT + self.ROUT * z * 3):
            return
        rs = self.RS * z * ease(vis)
        tilt, add = self.TD, pygame.BLEND_RGB_ADD
        blit_glow(surf, (bx, by), self.ROUT * z * 2.2, (255, 110, 40), 2.6, 0.38 * vis)
        blit_glow(surf, (bx, by), self.ROUT * z * 1.1, (255, 170, 80), 2.2, 0.35 * vis)
        span = self.ROUT - self.RIN
        px = 1 if z < 1.6 else 2
        # --- relativistic jets shot out along the poles ---
        if BH_JETS:
            jl, jw = int(self.JET_LEN * z * ease(vis)), int(max(10, rs * 1.6))
            if jl > 8:
                v = int(255 * vis * (0.8 + 0.2 * math.sin(rt * 9)))
                up = pygame.transform.smoothscale(self.jet_sprite, (jw, min(jl, 1400)))
                up.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
                surf.blit(up, (int(bx - jw / 2), int(by - up.get_height())), special_flags=add)
                surf.blit(pygame.transform.flip(up, False, True), (int(bx - jw / 2), int(by)), special_flags=add)
                for dist, _, lat in self.knots:
                    fk = round((1 - dist / self.JET_LEN) * 6) / 6
                    if fk > 0.05:
                        spr = glow_sprite(8, shade((170, 210, 255), fk * vis), 2.0)
                        for sign in (-1, 1):
                            surf.blit(spr, (int(bx + lat * z - 8), int(by + sign * dist * z - 8)), special_flags=add)
        # --- far side of the disk + its light bent over/under the hole (lensing) ---
        for r, th, br, sz, idx, om in self.disk:
            s = math.sin(th)
            if s >= 0:
                continue
            c = math.cos(th)
            col = shade(self.lut[idx], br * vis * (0.75 - 0.5 * c))       # Doppler beaming: left side brighter
            surf.fill(col, (int(bx + r * c * z), int(by + r * s * tilt * z), sz * px, sz * px), special_flags=add)
            rl = rs * (1.18 + 0.55 * (r - self.RIN) / span)
            surf.fill(shade(col, 0.9), (int(bx + rl * c), int(by + rl * s), sz * px, sz * px), special_flags=add)
            surf.fill(shade(col, 0.25), (int(bx + rl * c), int(by - rl * s * 0.85), sz * px, sz * px), special_flags=add)
        # --- event horizon + photon ring ---
        pygame.draw.circle(surf, (0, 0, 0), (int(bx), int(by)), int(rs))
        f = 0.8 + 0.2 * math.sin(rt * 2) 
        for i, col in enumerate(((255, 235, 200), (255, 170, 90), (150, 80, 40), (70, 35, 20))):
            pygame.draw.circle(surf, shade(col, f * vis), (int(bx), int(by)), int(rs) + i + 1, 1)
        # --- near side of the disk, in front of the hole ---
        for r, th, br, sz, idx, om in self.disk:
            s = math.sin(th)
            if s < 0:
                continue
            c = math.cos(th)
            surf.fill(shade(self.lut[idx], br * vis * (0.75 - 0.5 * c)),
                      (int(bx + r * c * z), int(by + r * s * tilt * z), sz * px, sz * px), special_flags=add)
        # --- infalling stars and gas, stretched along their velocity ---
        for d in self.debris:
            x, y, vx, vy, zz, col, size, age, user = d
            r = math.hypot(x, y)
            f = clamp((r - self.RS * 0.9) / (self.RS * 2.6), 0, 1) * clamp(age * 1.5, 0, 1) * vis
            if f < 0.02:
                continue
            near = 1 - clamp((r - self.RS) / (self.RS * 6), 0, 1)
            c = shade(mix(col, (255, 110, 50), near * 0.8), f)              # redshift + fade near the horizon
            sx, sy = bx + x * z, by + (y * tilt + zz) * z
            L = (0.03 + 0.14 * near) * z
            pygame.draw.line(surf, c, (sx, sy), (sx - vx * L, sy - vy * tilt * L), 1 if size < 3 else 2)
            surf.fill(shade((255, 255, 255), f), (int(sx), int(sy), 2, 2))
            if d is self.tgt:                                            # marks the object shown in the readout
                pygame.draw.circle(surf, ACCENT, (int(sx), int(sy)), 11, 1)
            if user:
                blit_glow(surf, (sx, sy), 12 * z, col, 2.0, f)


# =============================================================================
# 9. USER INTERFACE
# =============================================================================
class Button:
    cache = {}

    def __init__(self, rect, label, action, icon=None, active=None, enabled=None):
        self.rect, self.label, self.action = pygame.Rect(rect), label, action
        self.icon, self.active, self.enabled = icon, active, enabled

    def is_enabled(self):
        return self.enabled() if self.enabled else True

    def draw(self, surf, font, mouse):
        en = self.is_enabled()
        act = self.active() if self.active else False
        st = 2 if act else 1 if (en and self.rect.collidepoint(mouse)) else 0
        key = (self.rect.size, st)
        bg = Button.cache.get(key)
        if bg is None:
            bg = pygame.Surface(self.rect.size, pygame.SRCALPHA)
            pygame.draw.rect(bg, [(20, 28, 54, 205), (38, 56, 104, 230), (36, 92, 176, 235)][st], bg.get_rect(), border_radius=10)
            pygame.draw.rect(bg, [(60, 80, 130), (120, 160, 235), (140, 200, 255)][st], bg.get_rect(), 1, border_radius=10)
            Button.cache[key] = bg
        surf.blit(bg, self.rect)
        col = TEXT if en else (80, 90, 116)
        cx, cy = self.rect.center
        icon = self.icon() if callable(self.icon) else self.icon
        if icon == "pause":
            pygame.draw.rect(surf, col, (cx - 7, cy - 8, 5, 16))
            pygame.draw.rect(surf, col, (cx + 2, cy - 8, 5, 16))
        elif icon == "play":
            pygame.draw.polygon(surf, col, [(cx - 6, cy - 9), (cx - 6, cy + 9), (cx + 8, cy)])
        elif icon in ("minus", "plus"):
            pygame.draw.line(surf, col, (cx - 7, cy), (cx + 7, cy), 2)
            if icon == "plus":
                pygame.draw.line(surf, col, (cx, cy - 7), (cx, cy + 7), 2)
        else:
            img = font.render(self.label, True, col)
            surf.blit(img, img.get_rect(center=(cx, cy)))


def wrap(text, font, width):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if font.size(trial)[0] <= width:
            cur = trial
        else:
            lines.append(cur)
            cur = word
    return lines + [cur]


def load_font(size, bold=False):
    return pygame.font.SysFont("segoeui,helveticaneue,helvetica,arial,dejavusans,liberationsans", size, bold=bold)


# =============================================================================
# 10. APPLICATION
# =============================================================================
class App:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption(TITLE)
        flags = pygame.SCALED | pygame.RESIZABLE
        try:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags, vsync=1)
        except pygame.error:
            self.screen = pygame.display.set_mode((WIDTH, HEIGHT), flags)
        self.clock = pygame.time.Clock()
        rng = random.Random(7)
        self.f_title, self.f_h, self.f_m, self.f_s = load_font(62, True), load_font(26, True), load_font(16), load_font(14)
        self.f_b = load_font(15, True)

        self.bg = pygame.Surface((WIDTH, HEIGHT))
        for y in range(HEIGHT):
            pygame.draw.line(self.bg, mix((3, 5, 16), (8, 7, 24), y / HEIGHT), (0, y), (WIDTH, y))
        small = pygame.Surface((64, 36), pygame.SRCALPHA)
        for y in range(36):
            for x in range(64):
                d = math.sqrt(((x / 63 - 0.5) * 2) ** 2 * 0.8 + ((y / 35 - 0.5) * 2) ** 2 * 1.1)
                small.set_at((x, y), (0, 0, 4, int(clamp((d - 0.55) / 0.9, 0, 1) ** 1.6 * 190)))
        self.vignette = pygame.transform.smoothscale(small, (WIDTH, HEIGHT))
        self.veil = pygame.Surface((WIDTH, HEIGHT))
        self.panels = {}

        self.stars, self.shooting = Starfield(rng), ShootingStars(rng)
        self.solar, self.deep, self.bh = SolarSystem(rng), DeepSpace(rng), BlackHole(rng)
        self.cam, self.menu_cam = Camera(), Camera()

        self.state, self.fade, self.fade_dir = "menu", 255.0, -1
        self.rt = self.sim_t = 0.0                 # real-time clock, simulation clock
        self.stage, self.paused, self.speed_i = 1, False, 2
        self.show_orbits = self.show_labels = True
        self.show_grid = False
        self.show_help = self.show_fps = False
        self.selected = self.hover = None
        self.follow = False
        self.fx = self.deep_fade = 0.0
        self.info_t = 0.0
        self.banner, self.toast = None, None
        self.drag = self.moved = False
        self.press = (0, 0)
        self.cursor = None
        self.build_ui()

    # ------------------------------------------------------------------ UI setup
    def build_ui(self):
        self.start_btn = Button((WIDTH // 2 - 160, 586, 320, 58), "BEGIN EXPLORATION", self.begin)
        self.tabs = []
        for i, (name, _) in enumerate(STAGES):
            self.tabs.append(Button((228 + i * 208, 14, 200, 38), f"{i + 1}   {name}", lambda n=i + 1: self.set_stage(n),
                                    active=lambda n=i + 1: self.stage == n))
        is_pl = lambda: self.stage >= 2 and self.selected is not None and hasattr(self.selected, 'trail')
        self.info_btns = [Button((0, 0, 82, 34), 'Boost', lambda: self.nudge(1.1), enabled=is_pl),
                          Button((0, 0, 82, 34), 'Brake', lambda: self.nudge(0.9), enabled=is_pl),
                          Button((0, 0, 82, 34), 'Reset', self.reset_selected, enabled=is_pl)]
        x0, y, h = 268, HEIGHT - 63, 42
        anim = lambda: self.stage >= 2
        self.bar_rect = pygame.Rect(x0, HEIGHT - 74, 744, 64)
        x = x0 + 14
        self.bar = [Button((x, y, 46, h), "", self.toggle_pause, lambda: "play" if self.paused else "pause", enabled=anim)]
        x += 54
        self.bar.append(Button((x, y, 40, h), "", lambda: self.change_speed(-1), "minus", enabled=anim))
        self.speed_x = x + 46 + 39
        x += 46 + 78 + 6
        self.bar.append(Button((x, y, 40, h), "", lambda: self.change_speed(1), "plus", enabled=anim))
        x += 58
        for label, act, state in (("Orbits", self.toggle_orbits, lambda: self.show_orbits),
                                  ("Labels", self.toggle_labels, lambda: self.show_labels),
                                  ("Grid", self.toggle_grid, lambda: self.show_grid),
                                  ("Home", self.home, None), ("Capture", self.screenshot, None)):
            w = {"Capture": 100, "Home": 82, "Grid": 76}.get(label, 92)
            self.bar.append(Button((x, y, w, h), label, act, active=state))
            x += w + 8

    def panel(self, w, h, alpha=165):
        key = (w, h, alpha)
        s = self.panels.get(key)
        if s is None:
            s = pygame.Surface((w, h), pygame.SRCALPHA)
            pygame.draw.rect(s, (8, 12, 28, alpha), (0, 0, w, h), border_radius=14)
            pygame.draw.rect(s, (90, 130, 200, 70), (0, 0, w, h), 1, border_radius=14)
            self.panels[key] = s
        return s

    # ------------------------------------------------------------------ actions
    def begin(self):
        if self.state == "menu":
            self.state, self.fade, self.fade_dir = "starting", 0.0, 1
            self.rt_start = self.rt

    def set_stage(self, n):
        self.stage, self.follow, self.selected = n, False, None
        if n == 4:
            self.cam.target, self.cam.tzoom = Vector2(BlackHole.POS), 0.9
        else:
            self.cam.target, self.cam.tzoom = Vector2(0, 0), 0.8 if n == 3 else 1.0
        self.banner = (f"STAGE {n}  -  {STAGES[n - 1][0].upper()}", STAGES[n - 1][1], self.rt)

    def home(self):
        self.selected, self.follow = None, False
        self.cam.target, self.cam.tzoom = Vector2(0, 0), 0.8 if self.stage == 3 else 1.0

    def nudge(self, f):
        """Change the planet's speed; gravity then bends it onto a new orbit."""
        if self.selected and hasattr(self.selected, "trail"):
            self.selected.v *= f

    def reset_selected(self):
        if self.selected and hasattr(self.selected, "trail"):
            self.selected.reset()

    def toggle_pause(self):
        if self.stage >= 2:
            self.paused = not self.paused

    def change_speed(self, d):
        if self.stage >= 2:
            self.speed_i = int(clamp(self.speed_i + d, 0, len(SPEEDS) - 1))

    def toggle_orbits(self):
        self.show_orbits = not self.show_orbits

    def toggle_labels(self):
        self.show_labels = not self.show_labels

    def toggle_grid(self):
        self.show_grid = not self.show_grid
        self.solar.show_grid = self.show_grid

    def screenshot(self):
        name = datetime.datetime.now().strftime("universe_explorer_%Y%m%d_%H%M%S.png")
        pygame.image.save(self.screen, name)
        self.toast = (f"Saved {name}", self.rt)

    def select(self, body):
        self.selected, self.follow = body, True
        self.cam.tzoom = 1.8 if body.name == "Sun" else 1.4 if body.name == "Comet" else clamp(26 / body.radius, 1.8, 5.0)

    def pick(self, mouse):
        best, bd, z = None, 1e9, self.cam.zoom
        for b in self.solar.bodies():
            p = b.pos(self.sim_t)
            x, y = self.cam.to_screen(p.x, p.y)
            d = math.hypot(x - mouse[0], y - mouse[1])
            if d < max(10, b.radius * z * (2.0 if b.rings else 1) + 5) and d < bd:
                best, bd = b, d
        return best

    def info_rect(self):
        return pygame.Rect(WIDTH - 318 + int((1 - ease(self.info_t)) * 340), 76, 298, 500)

    def over_ui(self, pos):
        if pygame.Rect(216, 6, 848, 54).collidepoint(pos) or self.bar_rect.collidepoint(pos):
            return True
        return self.selected is not None and self.info_rect().collidepoint(pos)

    # ------------------------------------------------------------------ events
    def handle(self, e):
        if e.type == pygame.QUIT:
            pygame.quit()
            sys.exit()
        if self.state != "sim":
            if e.type == pygame.KEYDOWN:
                if e.key in (pygame.K_RETURN, pygame.K_SPACE):
                    self.begin()
                elif e.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
            elif e.type == pygame.MOUSEBUTTONDOWN and e.button == 1 and self.start_btn.rect.collidepoint(e.pos):
                self.begin()
            return
        if e.type == pygame.KEYDOWN:
            k = e.key
            if k == pygame.K_ESCAPE:
                if self.selected or self.show_help:
                    self.selected, self.follow, self.show_help = None, False, False
                else:
                    self.state, self.fade, self.fade_dir = "menu", 0.0, -1
            elif k == pygame.K_SPACE:
                self.toggle_pause()
            elif k in (pygame.K_LEFTBRACKET, pygame.K_MINUS, pygame.K_KP_MINUS):
                self.change_speed(-1)
            elif k in (pygame.K_RIGHTBRACKET, pygame.K_EQUALS, pygame.K_PLUS, pygame.K_KP_PLUS):
                self.change_speed(1)
            elif k in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
                self.set_stage(k - pygame.K_0)
            elif k == pygame.K_o:
                self.toggle_orbits()
            elif k == pygame.K_l:
                self.toggle_labels()
            elif k == pygame.K_g:
                self.toggle_grid()
            elif k == pygame.K_h:
                self.home()
            elif k == pygame.K_r:
                self.solar.reset_all()
                self.toast = ("All orbits reset", self.rt)
            elif k == pygame.K_p:
                self.screenshot()
            elif k == pygame.K_F1:
                self.show_help = not self.show_help
            elif k == pygame.K_F3:
                self.show_fps = not self.show_fps
            elif k == pygame.K_F11:
                pygame.display.toggle_fullscreen()
        elif e.type == pygame.MOUSEWHEEL:
            self.cam.zoom_at(pygame.mouse.get_pos(), 1.15 ** e.y)
        elif e.type == pygame.MOUSEBUTTONDOWN:
            if e.button == 1:
                extra = self.info_btns if (self.selected and self.info_t > 0.9) else []
                for b in self.tabs + self.bar + extra:
                    if b.rect.collidepoint(e.pos):
                        if b.is_enabled():
                            b.action()
                        return
                if not self.over_ui(e.pos):
                    self.drag, self.moved, self.press = True, False, e.pos
            elif e.button == 3 and not self.over_ui(e.pos):
                if self.stage >= 4:                       # feed a star to the black hole
                    w = self.cam.to_screen(BlackHole.POS.x, BlackHole.POS.y)
                    dx, dy = (e.pos[0] - w[0]) / self.cam.zoom, (e.pos[1] - w[1]) / self.cam.zoom
                    self.bh.feed((dx, clamp(dy / BlackHole.TD, -900, 900)))
                elif self.stage >= 2:                     # drop a rogue star into the solar system
                    wx = (e.pos[0] - WIDTH / 2) / self.cam.zoom + self.cam.pos.x
                    wy = (e.pos[1] - HEIGHT / 2) / self.cam.zoom + self.cam.pos.y
                    self.solar.drop_rogue(wx, wy)
                    self.toast = ("Rogue star dropped - watch the orbits bend (R resets)", self.rt)
                else:
                    self.toast = ("Press 2 to start the animation first", self.rt)
        elif e.type == pygame.MOUSEMOTION and self.drag:
            if not self.moved and math.hypot(e.pos[0] - self.press[0], e.pos[1] - self.press[1]) > 5:
                self.moved, self.follow = True, False
            if self.moved:
                self.cam.target -= Vector2(e.rel) / self.cam.zoom
                self.cam.pos = self.cam.target.copy()
        elif e.type == pygame.MOUSEBUTTONUP and e.button == 1 and self.drag:
            self.drag = False
            if not self.moved:
                body = self.pick(e.pos)
                if body:
                    self.select(body)
                else:
                    self.selected, self.follow = None, False

    # ------------------------------------------------------------------ update
    def update(self, dt):
        self.rt += dt
        mouse = pygame.mouse.get_pos()
        if self.fade_dir:
            self.fade += self.fade_dir * dt * 380
            if self.state == "starting" and self.fade >= 255:
                self.state, self.fade_dir, self.fade = "sim", -1, 255.0
                self.set_stage(1)
            elif self.fade <= 0:
                self.fade, self.fade_dir = 0.0, 0
        if self.state == "menu":
            return
        sdt = 0.0 if self.paused else dt * SPEEDS[self.speed_i]
        if self.stage >= 2:
            self.sim_t += sdt
            for msg in self.solar.update(sdt):
                self.toast = (msg, self.rt)
        self.fx = approach(self.fx, 1.0 if self.stage >= 2 else 0.0, 3, dt)
        self.deep_fade = approach(self.deep_fade, 1.0 if self.stage >= 3 else 0.0, 1.2, dt)
        self.bh.vis = approach(self.bh.vis, 1.0 if self.stage >= 4 else 0.0, 1.4, dt)
        if self.bh.vis > 0.01:
            self.bh.update(min(sdt, 0.05))
        self.shooting.update(dt, self.stage >= 2 and SHOOTING_STARS)

        keys = pygame.key.get_pressed()
        mv = Vector2(keys[pygame.K_d] or keys[pygame.K_RIGHT], keys[pygame.K_s] or keys[pygame.K_DOWN]) - \
            Vector2(keys[pygame.K_a] or keys[pygame.K_LEFT], keys[pygame.K_w] or keys[pygame.K_UP])
        if mv.length_squared() > 0:
            self.cam.target += mv.normalize() * 520 * dt / self.cam.zoom
            self.follow = False
        self.cam.target.x = clamp(self.cam.target.x, -1800, 2200)
        self.cam.target.y = clamp(self.cam.target.y, -1200, 1000)
        follow = self.selected.pos(self.sim_t) if (self.selected and self.follow) else None
        self.cam.update(dt, follow)

        self.info_t = approach(self.info_t, 1.0 if self.selected else 0.0, 8, dt)
        self.hover = None if (self.over_ui(mouse) or self.drag and self.moved) else self.pick(mouse)
        hand = self.hover is not None or any(b.rect.collidepoint(mouse) and b.is_enabled() for b in self.tabs + self.bar)
        want = pygame.SYSTEM_CURSOR_HAND if hand else pygame.SYSTEM_CURSOR_ARROW
        if want != self.cursor:
            try:
                pygame.mouse.set_cursor(want)
                self.cursor = want
            except pygame.error:
                pass

    # ------------------------------------------------------------------ drawing helpers
    def text(self, s, font, color, pos, anchor="topleft", alpha=255):
        img = font.render(s, True, color)
        if alpha < 255:
            img.set_alpha(int(alpha))
        r = img.get_rect(**{anchor: pos})
        self.screen.blit(img, r)
        return r

    def spaced(self, s, font, color, center, spacing, alpha=255):
        imgs = [font.render(ch, True, color) for ch in s]
        x = center[0] - (sum(i.get_width() for i in imgs) + spacing * (len(s) - 1)) / 2
        for im in imgs:
            if alpha < 255:
                im.set_alpha(int(alpha))
            self.screen.blit(im, (x, center[1] - im.get_height() / 2))
            x += im.get_width() + spacing

    # ------------------------------------------------------------------ menu screen
    def draw_menu(self):
        s, t = self.screen, self.rt
        s.blit(self.bg, (0, 0))
        self.menu_cam.pos.update(math.cos(t * 0.05) * 500, math.sin(t * 0.04) * 400)
        self.stars.draw(s, self.menu_cam, t, 1.0)
        cx, cy = WIDTH // 2, 440
        blit_glow(s, (cx, cy), 190, (255, 140, 40), 2.4, 0.8)
        blit_glow(s, (cx, cy), 80, (255, 215, 130), 1.8, 0.9)
        spr = pygame.transform.rotozoom(self.solar.sun_sprite, -t * 5, 0.42)
        s.blit(spr, spr.get_rect(center=(cx, cy)))
        for i, (sp, col, rad) in enumerate(((0.9, (170, 162, 152), 4), (0.6, (226, 190, 120), 6), (0.45, (48, 108, 208), 7),
                                            (0.3, (198, 96, 62), 5), (0.17, (206, 166, 126), 11))):
            rx = 110 + i * 85
            pygame.draw.aalines(s, (30, 42, 78), True, [(cx + rx * COS[k], cy + rx * 0.3 * SIN[k]) for k in range(120)])
            a = t * sp + i * 1.9
            px, py = cx + rx * math.cos(a), cy + rx * 0.3 * math.sin(a)
            blit_glow(s, (px, py), rad * 3, col, 2.0, 0.8)
            pygame.draw.circle(s, col, (int(px), int(py)), rad)
        self.spaced(TITLE, self.f_title, TEXT, (WIDTH // 2, 170), 8)
        pygame.draw.line(s, (70, 110, 190), (WIDTH // 2 - 170, 218), (WIDTH // 2 + 170, 218), 1)
        self.text("An interactive 2D space simulation", self.f_h, MUTED, (WIDTH // 2, 252), "center")
        hov = self.start_btn.rect.collidepoint(pygame.mouse.get_pos())
        blit_glow(s, self.start_btn.rect.center, 190 + 20 * math.sin(t * 3), ACCENT, 2.4, 0.35 + 0.25 * hov)
        self.start_btn.draw(s, self.f_h, pygame.mouse.get_pos())
        self.text("Python  |  Pygame  |  Computer Graphics Project" + (f"  |  {AUTHOR}" if AUTHOR else ""),
                  self.f_s, MUTED, (WIDTH // 2, HEIGHT - 34), "center")
        s.blit(self.vignette, (0, 0))

    # ------------------------------------------------------------------ simulation screen
    def draw_scene(self):
        s, cam, t = self.screen, self.cam, self.sim_t
        s.blit(self.bg, (0, 0))
        self.deep.draw(s, cam, t, self.deep_fade)
        lens = None
        if self.bh.vis > 0.01:
            bx, by = cam.to_screen(BlackHole.POS.x, BlackHole.POS.y)
            lens = (bx, by, BlackHole.RS * cam.zoom * ease(self.bh.vis))
        self.stars.draw(s, cam, self.rt, self.fx, lens)
        self.shooting.draw(s)
        self.solar.draw(s, cam, t, self.rt, self.fx, self.show_orbits, self.selected, self.hover)
        if self.selected is not None and hasattr(self.selected, "trail"):
            self.solar.draw_vectors(s, cam, self.selected, self.f_s)
        self.bh.draw(s, cam, self.rt)
        if self.show_labels:
            self.solar.draw_labels(s, cam, t, self.f_s, self.selected, self.hover)
        s.blit(self.vignette, (0, 0))

    def draw_info(self):
        if self.info_t < 0.01 or not self.selected:
            return
        b, r, s = self.selected, self.info_rect(), self.screen
        is_pl = hasattr(b, "trail")
        s.blit(self.panel(r.w, r.h, 190), r.topleft)
        self.text(b.name, self.f_h, ACCENT, (r.x + 20, r.y + 16))
        if b.name == "Sun":
            spr = pygame.transform.rotozoom(self.solar.sun_sprite, -self.rt * 4, 0.55)
            s.blit(spr, spr.get_rect(center=(r.right - 56, r.y + 52)))
        elif b.name == "Comet":
            blit_glow(s, (r.right - 56, r.y + 52), 40, (170, 215, 255), 2.0, 1.0)
            pygame.draw.circle(s, (240, 248, 255), (r.right - 56, r.y + 52), 6)
        else:
            ring = b.rings is not None
            draw_planet(s, b, (r.right - (78 if ring else 56), r.y + 52), 48 if ring else 70, 0.0)
        if is_pl:                                     # live values from the running simulation
            au = b.spec["au_n"] * b.p.length() / b.orbit
            dist = f"{au:.2f} AU"
            pull = f"{5.93 / au ** 2:.3g} mm/s²"
            spd = f"{29.78 / math.sqrt(b.spec['au_n']) * b.v.length() / math.sqrt(GM_SUN / b.orbit):.1f} km/s"
        else:
            dist, pull, spd = b.spec["au"], "-", "-"
        y = r.y + 96
        for label, val in (("Distance from Sun", dist), ("Orbital period", b.spec["period"]),
                           ("Diameter", b.spec["diameter"]), ("Moons", b.spec["moons"])):
            self.text(label, self.f_s, MUTED, (r.x + 20, y))
            self.text(val, self.f_m, TEXT, (r.right - 20, y - 1), "topright")
            y += 26
        pygame.draw.line(s, (60, 80, 130), (r.x + 20, y + 2), (r.right - 20, y + 2))
        self.text("GRAVITY", self.f_s, ACCENT, (r.x + 20, y + 10))
        y += 34
        for label, val in (("Surface gravity", b.spec["g"]), ("Escape velocity", b.spec["esc"]),
                           ("Sun's pull here", pull), ("Orbital speed", spd)):
            self.text(label, self.f_s, MUTED, (r.x + 20, y))
            self.text(val, self.f_m, TEXT, (r.right - 20, y - 1), "topright")
            y += 26
        pygame.draw.line(s, (60, 80, 130), (r.x + 20, y + 2), (r.right - 20, y + 2))
        y += 8
        for line in wrap(b.spec["fact"], self.f_s, r.w - 40):
            self.text(line, self.f_s, (200, 212, 236), (r.x + 20, y + 4))
            y += 20
        if is_pl:
            self.text("Try changing the orbit:", self.f_s, MUTED, (r.x + 20, r.bottom - 84))
            for i, btn in enumerate(self.info_btns):
                btn.rect.topleft = (r.x + 16 + i * 92, r.bottom - 54)
                btn.draw(s, self.f_s, pygame.mouse.get_pos())

    def draw_bh_panel(self):
        """Stage 4 readout: gravity data for the star being pulled in."""
        if self.stage < 4 or self.bh.vis < 0.5:
            return
        t, s = self.bh.telemetry(), self.screen
        r = pygame.Rect(20, HEIGHT - 214, 232, 196)
        s.blit(self.panel(r.w, r.h, 190), r.topleft)
        self.text("BLACK HOLE DATA", self.f_s, ACCENT, (r.x + 16, r.y + 12))
        self.text(f"{BH_MASS_SUN:g} solar masses  |  Rs {BH_MASS_SUN * 2.953:.1f} km", self.f_s, MUTED, (r.x + 16, r.y + 32))
        exp = int(math.floor(math.log10(t["g"])))
        rows = (("Tracking", "Your star" if t["user"] else "Nearest object"), ("Distance", f"{t['rs']:.1f} Rs"),
                ("Gravity", f"{t['g'] / 10 ** exp:.1f} x 10^{exp} g"), ("Escape speed", f"{t['esc']:.0f}% of light"),
                ("Time dilation", f"1 s = {t['dil']:.2f} s"))
        for i, (label, val) in enumerate(rows):
            y = r.y + 62 + i * 26
            self.text(label, self.f_s, MUTED, (r.x + 16, y))
            self.text(val, self.f_m, TEXT, (r.right - 16, y - 1), "topright")

    def draw_hud(self):
        s, mouse = self.screen, pygame.mouse.get_pos()
        s.blit(self.panel(848, 54), (216, 6))
        self.spaced(TITLE, self.f_b, MUTED, (112, 33), 2)
        for b in self.tabs:
            b.draw(s, self.f_b, mouse)
        s.blit(self.panel(self.bar_rect.w, self.bar_rect.h), self.bar_rect.topleft)
        for b in self.bar:
            b.draw(s, self.f_b, mouse)
        if self.stage < 2:
            lab, col = "STATIC", MUTED
        elif self.paused:
            lab, col = "PAUSED", ACCENT
        else:
            lab, col = f"{SPEEDS[self.speed_i]:g}x", TEXT
        self.text(lab, self.f_b, col, (self.speed_x, self.bar_rect.centery), "center")
        self.draw_info()
        self.draw_bh_panel()
        if self.rt - getattr(self, "rt_start", 0) < 16 or self.hover:
            a = 255 if self.rt - getattr(self, "rt_start", 0) < 12 else max(0, 255 - (self.rt - self.rt_start - 12) * 64)
            self.text("Drag to pan  |  Scroll to zoom  |  Click a planet to inspect  |  Right-click: rogue star (2-3) or feed black hole (4)  |  G gravity grid  |  F1 help",
                      self.f_s, MUTED, (WIDTH // 2, HEIGHT - 90), "center", a)
        if self.banner:
            title, sub, t0 = self.banner
            age = self.rt - t0
            if age < 3.6:
                a = 255 * min(clamp(age / 0.5, 0, 1), clamp((3.6 - age) / 0.8, 0, 1))
                self.text(title, self.f_h, TEXT, (WIDTH // 2, 92), "center", a)
                self.text(sub, self.f_m, MUTED, (WIDTH // 2, 122), "center", a)
        if self.toast and self.rt - self.toast[1] < 2.5:
            self.text(self.toast[0], self.f_m, TEXT, (24, HEIGHT - 30), "midleft")
        if self.show_fps:
            self.text(f"{self.clock.get_fps():.0f} FPS", self.f_s, MUTED, (WIDTH - 20, 20), "topright")
        if self.show_help:
            lines = ["SPACE  Pause / resume", "[  ]  or  -  +   Animation speed", "1 - 4  Switch stage (4 flies to the black hole)",
                     "Drag, WASD or arrows  Pan", "Scroll  Zoom at cursor", "Click  Inspect and follow a planet",
                     "Right-click  Rogue star (stages 2-3) / feed black hole (4)", "O Orbits  L Labels  G Grid  H Home  R Reset",
                     "P Screenshot   F11 Fullscreen   F3 FPS", "ESC  Deselect / back to title"]
            r = pygame.Rect(WIDTH // 2 - 230, 170, 460, 40 + 26 * len(lines))
            s.blit(self.panel(r.w, r.h, 215), r.topleft)
            self.text("Controls", self.f_h, ACCENT, (r.x + 24, r.y + 14))
            for i, ln in enumerate(lines):
                self.text(ln, self.f_m, TEXT, (r.x + 24, r.y + 56 + i * 26))

    # ------------------------------------------------------------------ frame
    def step(self, dt):
        self.update(dt)
        if self.state == "menu" or (self.state == "starting"):
            self.draw_menu()
        else:
            self.draw_scene()
            self.draw_hud()
        if self.fade > 0:
            self.veil.set_alpha(int(clamp(self.fade, 0, 255)))
            self.screen.blit(self.veil, (0, 0))

    def run(self):
        while True:
            for e in pygame.event.get():
                self.handle(e)
            self.step(min(self.clock.tick(FPS) / 1000.0, 0.05))
            pygame.display.flip()


if __name__ == "__main__":
    App().run()
