# Moon Lander Design

## Purpose

Moon Lander is a small 2D lunar landing game implemented in Python with pygame. The project is intentionally structured like normal application code rather than a single throwaway script. The pygame-specific UI layer is separated from deterministic game state and simulation logic so core behavior can be tested without a display.

## Goals

- Provide an executable Python package with a clear entry point.
- Use `uv` for dependency management and reproducible environment setup.
- Keep gameplay rules deterministic and unit-testable where practical.
- Render a simple but readable lunar landing scene with multiple colors, stars, terrain, landing pads, a LEM-inspired craft, flame feedback, HUD text, and end-state overlays.
- Support randomly generated terrain sized to the current window.
- Allow resizing by rebuilding the world at the new dimensions.
- Preserve straightforward controls suitable for keyboard play.

## Non-Goals

- Pixel-perfect Apollo LEM simulation.
- Physically exact orbital mechanics.
- Sophisticated asset pipelines, sprites, animation systems, or sound.
- Persisted scores, menus, levels, or configuration files.
- Networked or multiplayer behavior.

## Architecture

The codebase is split into four main runtime modules.

### `app.py`

`app.py` owns pygame integration:

- Initializes pygame and the display.
- Creates the game window with `pygame.RESIZABLE`.
- Polls events.
- Converts keyboard input into either immediate game commands or per-frame controls.
- Handles resize events by recording a pending size and committing the resize after mouse release or short idle delay.
- Draws sky, stars, terrain, landing pads, lander, flame, HUD, and status overlay.
- Calls `GameState.update(...)` once per frame.

This module imports pygame and should be considered the presentation/input layer. Tests avoid depending heavily on it except for small pure helper behavior such as window size normalization.

### `game.py`

`game.py` owns simulation and rules:

- `GameState` stores screen dimensions, terrain, lander state, status, throttle level, displayed thrust percentage, and optional impact report.
- `Lander` stores position, velocity, pitch angle, and fuel.
- `Controls` stores per-frame roll controls.
- `FlightStatus` models terminal/non-terminal game state: flying, landed, or crashed.
- `update(...)` applies rotation, thrust, gravity, velocity, position integration, horizontal wrapping, world-bounds checks, terrain contact checks, and landing/crash resolution.

This module does not import pygame. That keeps it usable from tests and allows most gameplay behavior to be validated headlessly.

### `terrain.py`

`terrain.py` owns generated lunar terrain:

- `generate_terrain(...)` creates a jagged polyline across the width of the screen.
- Terrain height is constrained to a lower portion of the screen so the sky remains playable.
- Several flat landing pads are inserted by flattening adjacent terrain vertices.
- `Terrain.y_at(...)` linearly interpolates the terrain height for arbitrary x coordinates.
- `Terrain.pad_containing_span(...)` checks whether both lander feet fit within the same landing pad.

The terrain generator accepts a `random.Random` instance so tests can use deterministic seeds.

### `constants.py`

`constants.py` contains tunable values:

- Default and minimum window dimensions.
- Gravity, thrust acceleration, rotation rate, fuel capacity, fuel burn rate, and throttle levels.
- Lander foot geometry.
- Safe landing thresholds.

These values are intentionally centralized because the feel of the game is highly sensitive to gravity, thrust, fuel burn, and landing tolerances.

## Game Loop

Each frame follows this sequence:

1. Pygame events are processed.
2. Resize events update a pending resize request but do not immediately rebuild the display during drag.
3. Keydown events change persistent throttle level or trigger restart/quit behavior.
4. Current key state is sampled for roll-left/roll-right controls.
5. `GameState.update(...)` advances the simulation using a clamped timestep.
6. The scene is redrawn.
7. `pygame.display.flip()` presents the frame.

The timestep is clamped to avoid very large physics jumps after stalls or window interactions.

## Input Model

There are two input categories.

Immediate commands:

- `Up`, `W`, and `Space` increment throttle.
- `Down` and `S` decrement throttle.
- `R` restarts after landing or crash.
- `Esc` exits.

Continuous controls:

- `Left` and `A` roll counter-clockwise while held.
- `Right` and `D` roll clockwise while held.

Pygame key repeat is enabled so holding throttle keys steps through thrust levels without requiring repeated key taps.

## Physics Model

The simulation is intentionally simple Newtonian motion in screen coordinates:

- Positive x moves right.
- Positive y moves down.
- Gravity adds positive vertical acceleration every frame.
- Thrust is applied opposite the lander's local downward axis.
- Pitch angle is stored in degrees and wrapped into `[0, 360)`.
- Velocity is integrated from acceleration.
- Position is integrated from velocity.

The lander can rotate through a full 360 degrees. This means thrust can be directed upward, sideways, downward, or any intermediate direction depending on craft orientation.

## Throttle And Fuel

Throttle has 11 discrete states: `0` through `10`.

- `0` means no thrust.
- `10` means full thrust.
- HUD percentage is computed as `level / 10 * 100`.
- Fuel burn is proportional to throttle level.
- Thrust acceleration is proportional to throttle level.
- Flame length and width are proportional to displayed thrust percentage.

When fuel reaches zero, the game does not enter a terminal state. Instead:

- Fuel remains at zero.
- Throttle is reset to zero.
- Displayed thrust percentage becomes zero.
- The craft continues moving under gravity and existing velocity until it lands or crashes.

## Terrain And Landing Pads

Terrain is represented as ordered `(x, y)` points. Drawing fills the polygon below those points to the bottom of the screen. Collision and landing use interpolation via `Terrain.y_at(x)` rather than a pixel mask.

Landing pads are flat spans on the generated terrain. They are represented separately as `LandingPad` objects so the simulation can distinguish safe flat landing areas from ordinary terrain.

A successful landing requires the feet span to be fully contained within a landing pad. This prevents body contact or partial pad contact from counting as success.

## Collision And Landing

Collision is sampled at several points on the craft:

- Left foot.
- Right foot.
- Lower body points.
- Upper body point.

If any sampled point reaches or crosses the terrain height, contact is resolved as either landing or crash.

A landing succeeds only when:

- Both feet are inside the same landing pad.
- Horizontal speed is below `SAFE_HORIZONTAL_SPEED`.
- Vertical speed is below `SAFE_VERTICAL_SPEED`.
- Pitch is within `SAFE_PITCH_DEG` of level.
- The two feet are close to level with each other.
- Feet are close to pad height.

Any other terrain contact crashes.

One implementation caveat: pitch safety currently uses `abs(angle_deg) <= SAFE_PITCH_DEG`. Since angles are stored in `[0, 360)`, an angle near `359` visually represents almost-level but is not currently treated as safe. If the game should consider both `0` and `360` as level for landing, this should be changed to use the shortest angular distance to zero.

## Screen Bounds And Wrapping

Horizontal movement wraps:

- If the lander crosses left of x `0`, it is shifted right by the screen width.
- If it crosses right of the screen width, it is shifted left by the screen width.

Vertical movement does not wrap. Falling below the bottom of the playable area by a margin crashes the craft.

## Resizing

The game supports resizable windows. The chosen behavior is to restart and regenerate the world at the new size rather than scaling the current game state.

Resize events can fire rapidly while the user drags the window border. Calling `pygame.display.set_mode(...)` on every resize event can fight the window manager and make resizing feel locked. To avoid that:

- Resize events only update `pending_resize`.
- Resize is committed on mouse-button release when available.
- A short idle fallback commits resize after resize events stop and no mouse button is pressed.

On resize commit:

- The display mode is set to the new normalized size.
- The game state resets.
- Terrain is regenerated for the new dimensions.
- Stars are regenerated for the new dimensions.

## Rendering

Rendering is immediate-mode pygame drawing, not sprite based.

- The background is a vertical gradient plus random stars.
- Terrain is a filled polygon with darker outline.
- Landing pads are highlighted green.
- The lander is drawn from local points transformed through `GameState.local_to_world(...)` so body, feet, window, legs, and flame rotate together.
- Flame size scales with thrust percentage.
- HUD text is rendered with pygame fonts each frame.
- Terminal states draw a centered overlay panel.

## Testing Strategy

Tests focus on deterministic logic:

- Terrain generation creates flat landing pads.
- Game creation and reset honor requested dimensions.
- Window size normalization enforces minimums.
- Throttle level changes clamp to valid bounds.
- Throttle applies continuous thrust without a momentary thrust button.
- Partial thrust burns less fuel than full thrust.
- Safe pad contact lands successfully.
- Excessive speed crashes.
- Excessive tilt crashes.
- Full rotation wraps through 360 degrees.
- Horizontal screen exits wrap to the opposite side.
- Fuel exhaustion disables thrust without ending the game.

Tests are run with:

```bash
uv run python -B -m pytest
```

## Known Tradeoffs And Future Improvements

- Landing pitch should probably use angular distance from level so `359` degrees is treated like `-1` degree.
- Collision uses a handful of sample points instead of polygon intersection, which is simple but approximate.
- Horizontal wrapping can move the lander across the screen even if some visual parts are still near the edge; this is acceptable for the current simple arcade behavior.
- Terrain generation is procedural but not difficulty-balanced.
- There is no pause menu, title screen, scoring system, sound, or persistent high score.
- Pygame rendering is simple immediate drawing; sprites or vector assets could improve polish later.
- The HUD is functional but not layout-aware beyond fixed top-left placement.
