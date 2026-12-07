# UNIVERSE EXPLORER

An interactive 2D space simulation built with Python and Pygame for a Computer Graphics project. Explore a solar system, watch gravity shape planetary motion, and visit deep space and a black hole.

## Features

- Four stages: Solar System, Planetary Motion, Deep Space, and Black Hole.
- Select the Sun, planets, or comet to inspect information and gravity data.
- Pan and zoom through the simulation, adjust simulation speed, and pause motion.
- In Planetary Motion, change a planet's speed and observe its orbit respond to gravity.
- View galaxies, nebulae, a gravity-well grid, and a black hole with an accretion disk, gravitational lensing, and jets.
- Save a screenshot from the program.

## Getting Started

### 1. Install Python

Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). On Windows, select **Add Python to PATH** during installation if the installer offers that option.

Open a terminal and check the installed version:

```text
python --version
```

The result should show Python 3.10 or newer. On some macOS or Linux systems, use `python3 --version` instead.

### 2. Download the project

You can either download the project as a ZIP from its GitHub page and extract it, or clone it with Git. To clone, replace the placeholder with the repository URL shown on GitHub:

```text
git clone <repository-url>
```

### 3. Open a terminal in the project folder

Open the folder containing `universe_explorer.py` in your terminal. In Windows PowerShell, you can enter the folder with `cd` followed by its path, for example:

```powershell
cd path\to\UNIVERSE_EXPLORER
```

On macOS or Linux, use the folder path with `cd` as well:

```text
cd path/to/UNIVERSE_EXPLORER
```

### 4. Install Pygame and run the program

Install the required library using either command:

```text
pip install pygame
```

or, from the project folder:

```text
pip install -r requirements.txt
```

Then start the simulation:

```text
python universe_explorer.py
```

If your system uses `python3` to run Python, use `python3 universe_explorer.py` instead.

### Troubleshooting

- **`python` is not recognized:** Python may not be installed or may not be on your PATH. Reinstall Python and enable **Add Python to PATH**, or try `python3` on macOS or Linux. Close and reopen the terminal after installation.
- **`pip` is not found:** Try `python -m pip install pygame` or `python3 -m pip install pygame`. This runs pip through your Python installation.
- **The program file cannot be found:** The terminal may be in the wrong folder. Use `cd` to enter the folder that contains `universe_explorer.py`, then run the command again.
- **Pygame cannot be imported:** Install it with `python -m pip install -r requirements.txt` (or use `python3` in place of `python`), then try running the program again.

## Controls

| Input | Action |
|---|---|
| Click **Begin Exploration** or press Enter | Start exploring |
| 1 / 2 / 3 / 4 or stage tabs | Switch stages; stage 4 flies to the black hole |
| Space | Pause or resume |
| `[` / `]` | Decrease or increase simulation speed (0.25× to 8×) |
| Drag, WASD, or arrow keys | Pan the view |
| Scroll wheel | Zoom at the cursor |
| Click a planet, the Sun, or the comet | Inspect and follow it |
| **Boost / Brake / Reset** in the info panel | Change a planet's speed or reset it |
| Right-click (stages 2–3) | Drop a heavy rogue star |
| Right-click (stage 4) | Throw a star into the black hole |
| O / L / G | Toggle orbits, labels, or gravity-well grid |
| H / R | Return home or reset all orbits |
| P or **Capture** | Save a screenshot |
| F1 / F3 / F11 / Esc | Help, FPS display, fullscreen, or back |

## Stages

1. **Solar System** — The Sun, eight planets, orbit paths, labels, an asteroid belt, and the Moon.
2. **Planetary Motion** — Planets move under the Sun's gravity. Includes speed controls, gravity data, a gravity-well grid, a comet, and rogue stars.
3. **Deep Space** — Spiral galaxies, nebulae, and a parallax starfield.
4. **Black Hole** — An accretion disk, gravitational lensing, polar jets, infalling stars, and black-hole data.

## Screenshots

### 1. Title Screen

The first screen shown when the program opens. Click **Begin Exploration** to continue to the home page.

![Title screen with the Begin Exploration button](screenshots/Universe%20Eplorer.PNG)

### 2. Home Page — Universe Explorer

The solar system home page. Select an object to view its information.

![Universe Explorer solar system home page](screenshots/1%20Solar%20System.png)

### 3. Sun Data

Selecting the Sun opens its information panel.

![Sun selected with its data panel](screenshots/Sun%20Data.png)

### 4. Earth Data

Earth's information panel shows velocity and gravity arrows. The other planets have similar data panels.

![Earth selected with velocity and gravity arrows](screenshots/Earth%20Data.png)

### 5. Gravity View

The gravity-well grid bends toward the Sun to visualize the inward pull of gravity.

![Gravity-well grid around the solar system](screenshots/Grid%20efffect.png)

### 6. Deep Space — Stage 3

Galaxies and nebulae fill the deep-space view.

![Deep Space stage with galaxies and nebulae](screenshots/3%20Deep%20Space.png)

### 7. Black Hole — Stage 4

The black hole is surrounded by its accretion disk and polar jets.

![Black Hole stage with accretion disk and jets](screenshots/4%20Black%20Hole.png)

## Computer Graphics Concepts

| Concept | Implementation |
|---|---|
| World-to-screen camera, zoom, and pan | `Camera` |
| Circular and elliptical motion | `Orbiter`, `SolarSystem._orbits` |
| Newtonian gravity (`a = GM/r²`) | `Orbiter.accel`, `BlackHole.update` |
| Velocity Verlet integration | `Orbiter.step` |
| Additive light blending | `glow_sprite`, `blit_glow` |
| Pre-rendered sprites and transforms | `build_*` functions |
| Parallax depth layers | `Starfield`, `DeepSpace` |
| Particle systems | Comet tail, accretion disk, jets, and infalling debris |
| Gravitational lensing | `Starfield.draw`, `BlackHole.draw` |
| Curved-space visualization | `SolarSystem._grid` |
| Gravity readouts | `App.draw_info`, `App.draw_bh_panel` |

## Customization

Open `universe_explorer.py`. Its opening guide maps the code sections and points to the main settings. Most tunable values are in section 1, **Configuration**.

| To change | Look for |
|---|---|
| Star count | `STAR_LAYERS`, `HERO_STARS` |
| Window size | `WIDTH`, `HEIGHT` |
| Sun size | `SUN_R`, `SUN_DATA["radius"]` |
| Planet data | `PLANET_DATA` |
| Gravity strength | `GM_SUN`, `BH_GM` |
| Simulation speeds | `SPEEDS` |
| Comet orbit and tail | `COMET_PERIHELION`, `COMET_APHELION`, `COMET_TAIL` |
| Rogue star behavior | `ROGUE_MASS`, `ROGUE_SPEED`, `ROGUE_MAX` |
| Gravity grid | `GRID_DEPTH`, `GRID_LINES` |
| Black hole size and jets | `BH_RS`, `BH_JETS` |

## Suggested Demo

1. **Solar System:** Select Saturn to open its information panel.
2. **Planetary Motion:** Start the simulation, change its speed, press **G** to show the gravity-well grid, and select Earth to try **Boost**. You can also right-click to add a rogue star; press **R** to reset the orbits.
3. **Deep Space:** Pan around to explore the galaxies and nebulae.
4. **Black Hole:** Right-click to throw a star into the black hole, then inspect its data panel and the disk, lensing, and jets.

## Notes and Limitations

- Planet distances are compressed so the system fits on screen. The information panel scales distances, periods, and speeds to real values.
- The Sun and rogue stars affect planetary motion; planet-to-planet gravity is not simulated.
- The black-hole readout assumes a 10-solar-mass black hole (`BH_MASS_SUN`).

## Credits and Disclaimer

This is a school project for the Computer Graphics course at Valley View University, created by **Acquaye Isaiah Leslie** for the **2026/27** academic year. The project idea and direction are mine, as are the customizations I added. AI assistance from **Claude by Anthropic** was used to help build and improve the code, and is credited here. This project is made for educational purposes only.
