# Moon Lander

A Python/pygame lunar lander game built as a small but ordinary software project: it has package metadata, a command-line entry point, dependency management through `uv`, and tests for the deterministic simulation logic.

The current game is a 2D lunar landing challenge. The lander starts near the left side of the screen with horizontal velocity, falls under gravity, and can rotate freely through 360 degrees. Thrust is controlled with a persistent throttle from `0` through `10`, where `0` is no thrust and `10` is full thrust. The craft continues thrusting at the selected level until the throttle is changed or fuel runs out. Running out of fuel does not immediately end the game; it disables thrust and the game continues until the craft lands or crashes.

## Original Ask

The initial request was for a moon lander game in Python, probably using pygame, that felt like a normal software project rather than a one-off script. The requested baseline included:

- A real entry point for running the game.
- Tests for the game logic.
- Dependency management with `uv`.
- A roughly 2D platformer-style play area.
- A screen around `800x600`, later changed to a larger default and resizable window.
- Randomly generated lunar terrain with flat landing spots.
- A small Apollo LEM-like lander with feet.
- Horizontal starting velocity from the left side of the screen.
- Keyboard controls to rotate the craft and vector thrust.
- Collision detection against the lunar surface.
- Successful landing only when horizontal speed, vertical speed, and pitch are within safe limits and both feet are on a landing pad.
- HUD readouts for horizontal speed, vertical speed, thrust percentage, pitch angle, fuel, and keyboard controls.
- Visible success or crash feedback.

The implementation has evolved from that baseline based on later asks. The current behavior is documented below.

## Setup

```bash
uv sync
```

## Run

```bash
uv run moon-lander
```

The package also supports Python module execution:

```bash
uv run python -m moon_lander
```

## Test

```bash
uv run python -B -m pytest
```

The `-B` flag avoids writing Python bytecode while running tests.

## Controls

- `Left` / `A`: roll counter-clockwise.
- `Right` / `D`: roll clockwise.
- `Up` / `W` / `Space`: increase thrust level by one step.
- `Down` / `S`: decrease thrust level by one step.
- `R`: restart after landing or crash.
- `Esc`: quit.

## Current Gameplay

- The craft starts near the left side of the screen with rightward velocity.
- The lander can rotate through a full 360 degrees.
- Thrust is persistent and throttle-based, not a momentary button.
- Thrust has 10 levels: `0` through `10`.
- The HUD displays thrust as a percentage.
- The flame grows and shrinks based on current thrust percentage.
- Rocket audio is generated procedurally and its volume follows the current thrust percentage.
- Fuel is finite.
- When fuel reaches zero, the throttle is set to zero and the craft keeps moving under gravity.
- The game ends only on successful landing or crash.
- Leaving the screen horizontally wraps the lander to the opposite side.
- Falling below the playable vertical area crashes the craft.
- Resizing the window restarts the game and regenerates terrain for the new dimensions.
- Resize commit is deferred until mouse release, with a short idle fallback for platforms that do not emit the expected mouse event.

## Landing Rules

A landing succeeds only when the craft contacts a flat landing pad and all of these are true:

- Both landing feet are within the same landing pad span.
- Horizontal speed is at or below the configured safe threshold.
- Vertical speed is at or below the configured safe threshold.
- Pitch angle is near level.
- The feet are approximately level with each other and close to the pad height.

Any other terrain contact is a crash.

## Prompt History

The current result came from this rough sequence of asks:

1. Build a Python moon lander game using pygame or a reasonable alternative, with an entry point, tests, `uv` dependency management, random terrain, landing pads, a LEM-like craft, fuel, collision detection, safe landing rules, and HUD indicators.
2. Make the window resizable and rebuild/restart the game based on the new dimensions.
3. Change resizing so it does not lock the window size during dragging; defer the restart/rebuild until mouse release or resize idle.
4. Remove tracked `__pycache__` artifacts from git and ignore future `__pycache__/` directories.
5. Replace momentary thrust with a persistent 10-level throttle, including HUD percentage and flame-size feedback.
6. Allow full 360-degree rotation.
7. Do not end the game immediately when fuel runs out; keep the craft moving until it lands or crashes.
8. Wrap horizontal screen exits so the craft leaving right re-enters from the left and vice versa.
9. Add the GitHub remote, merge unrelated remote history safely, and push the project.
10. Expand the README and add a more complete `DESIGN.md` describing the architecture, rules, and prompt history.
11. Add a crash explosion animation with expanding rings and sparks.
12. Make crashes look more like the spacecraft splatters by adding flying debris fragments.
13. Add procedural rocket audio whose volume scales with throttle.
14. Update this README prompt history with the most recent asks.

## Repository Layout

- `pyproject.toml`: package metadata, dependencies, console script, and pytest configuration.
- `src/moon_lander/app.py`: pygame window, input handling, drawing, resize behavior, audio updates, and app loop.
- `src/moon_lander/audio.py`: procedural rocket sound generation and throttle-linked playback control.
- `src/moon_lander/game.py`: deterministic game state, physics, fuel, collision, landing, crash, and wrap rules.
- `src/moon_lander/terrain.py`: generated lunar terrain and landing pads.
- `src/moon_lander/constants.py`: tunable simulation and screen constants.
- `tests/test_game.py`: tests for terrain, game state, landing/crash rules, thrust behavior, wrapping, and resizing helpers.
- `DESIGN.md`: more detailed design notes.
