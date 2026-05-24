from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from math import cos, radians, sin
from random import Random

from moon_lander.constants import (
    DEFAULT_SCREEN_HEIGHT,
    DEFAULT_SCREEN_WIDTH,
    FUEL_BURN_RATE,
    GRAVITY,
    LANDER_FOOT_SPAN,
    LANDER_FOOT_Y,
    MAIN_THRUST_ACCEL,
    MAX_FUEL,
    ROTATION_RATE_DEG,
    SAFE_HORIZONTAL_SPEED,
    SAFE_PITCH_DEG,
    SAFE_VERTICAL_SPEED,
    THRUST_LEVELS,
)
from moon_lander.terrain import Terrain, generate_terrain


class FlightStatus(str, Enum):
    FLYING = "flying"
    LANDED = "landed"
    CRASHED = "crashed"


@dataclass(frozen=True)
class Controls:
    rotate_left: bool = False
    rotate_right: bool = False


@dataclass(frozen=True)
class Lander:
    x: float
    y: float
    vx: float
    vy: float
    angle_deg: float
    fuel: float = MAX_FUEL


@dataclass(frozen=True)
class ImpactReport:
    horizontal_speed: float
    vertical_speed: float
    pitch_angle: float
    message: str


@dataclass(frozen=True)
class Debris:
    angle_deg: float
    speed: float
    size: float
    spin_deg: float
    color_index: int


@dataclass(frozen=True)
class Explosion:
    x: float
    y: float
    intensity: float
    debris: tuple[Debris, ...]
    elapsed: float = 0.0


@dataclass
class GameState:
    width: int
    height: int
    terrain: Terrain
    lander: Lander
    status: FlightStatus = FlightStatus.FLYING
    thrust_level: int = 0
    thrust_percent: int = 0
    report: ImpactReport | None = None
    explosion: Explosion | None = None

    @classmethod
    def new(
        cls,
        rng: Random | None = None,
        *,
        width: int = DEFAULT_SCREEN_WIDTH,
        height: int = DEFAULT_SCREEN_HEIGHT,
    ) -> GameState:
        terrain = generate_terrain(width, height, rng=rng)
        return cls(
            width=width,
            height=height,
            terrain=terrain,
            lander=Lander(
                x=max(55.0, width * 0.09),
                y=max(85.0, height * 0.20),
                vx=42.0,
                vy=-2.0,
                angle_deg=0.0,
            ),
        )

    def reset(
        self,
        rng: Random | None = None,
        *,
        width: int | None = None,
        height: int | None = None,
    ) -> None:
        fresh = GameState.new(
            rng,
            width=width or self.width,
            height=height or self.height,
        )
        self.width = fresh.width
        self.height = fresh.height
        self.terrain = fresh.terrain
        self.lander = fresh.lander
        self.status = fresh.status
        self.thrust_level = fresh.thrust_level
        self.thrust_percent = fresh.thrust_percent
        self.report = fresh.report
        self.explosion = fresh.explosion

    def change_thrust_level(self, delta: int) -> None:
        self.set_thrust_level(self.thrust_level + delta)

    def set_thrust_level(self, level: int) -> None:
        self.thrust_level = max(0, min(THRUST_LEVELS, level))
        self.thrust_percent = int(self.thrust_level / THRUST_LEVELS * 100)

    def update(self, controls: Controls, dt: float) -> None:
        dt = min(max(dt, 0.0), 1.0 / 20.0)
        if self.status is not FlightStatus.FLYING:
            self.thrust_percent = 0
            self._update_explosion(dt)
            return

        lander = self.lander
        angle = lander.angle_deg
        if controls.rotate_left:
            angle -= ROTATION_RATE_DEG * dt
        if controls.rotate_right:
            angle += ROTATION_RATE_DEG * dt
        angle %= 360.0

        ax = 0.0
        ay = GRAVITY
        fuel = lander.fuel
        thrust_factor = self.thrust_level / THRUST_LEVELS
        thrusting = thrust_factor > 0.0 and fuel > 0.0
        if thrusting:
            fuel = max(0.0, fuel - FUEL_BURN_RATE * thrust_factor * dt)
            thrust_angle = radians(angle)
            thrust_accel = MAIN_THRUST_ACCEL * thrust_factor
            ax += sin(thrust_angle) * thrust_accel
            ay -= cos(thrust_angle) * thrust_accel

        vx = lander.vx + ax * dt
        vy = lander.vy + ay * dt
        x = lander.x + vx * dt
        y = lander.y + vy * dt

        self.thrust_percent = int(self.thrust_level / THRUST_LEVELS * 100) if thrusting else 0
        self.lander = replace(lander, x=x, y=y, vx=vx, vy=vy, angle_deg=angle, fuel=fuel)

        if fuel <= 0.0:
            self.thrust_level = 0
            self.thrust_percent = 0

        self._wrap_horizontal_position()
        self._resolve_world_bounds()
        if self.status is FlightStatus.FLYING:
            self._resolve_terrain_contact()

    def foot_points(self) -> tuple[tuple[float, float], tuple[float, float]]:
        left = self.local_to_world(-LANDER_FOOT_SPAN / 2.0, LANDER_FOOT_Y)
        right = self.local_to_world(LANDER_FOOT_SPAN / 2.0, LANDER_FOOT_Y)
        return left, right

    def local_to_world(self, local_x: float, local_y: float) -> tuple[float, float]:
        angle = radians(self.lander.angle_deg)
        rotated_x = local_x * cos(angle) - local_y * sin(angle)
        rotated_y = local_x * sin(angle) + local_y * cos(angle)
        return self.lander.x + rotated_x, self.lander.y + rotated_y

    def _wrap_horizontal_position(self) -> None:
        if self.lander.x < 0.0:
            self.lander = replace(self.lander, x=self.lander.x + self.width)
        elif self.lander.x > self.width:
            self.lander = replace(self.lander, x=self.lander.x - self.width)

    def _resolve_world_bounds(self) -> None:
        if self.lander.y > self.height + 50:
            self._crash("Lost contact with the lunar surface")

    def _update_explosion(self, dt: float) -> None:
        if self.explosion is not None:
            self.explosion = replace(self.explosion, elapsed=self.explosion.elapsed + dt)

    def _resolve_terrain_contact(self) -> None:
        left_foot, right_foot = self.foot_points()
        sample_points = (
            left_foot,
            right_foot,
            self.local_to_world(-10.0, 4.0),
            self.local_to_world(10.0, 4.0),
            self.local_to_world(0.0, -16.0),
        )
        if not any(y >= self.terrain.y_at(x) for x, y in sample_points):
            return

        if self._is_successful_landing(left_foot, right_foot):
            self.status = FlightStatus.LANDED
            self.thrust_percent = 0
            self.lander = replace(self.lander, vx=0.0, vy=0.0)
            self.report = ImpactReport(0.0, 0.0, abs(self.lander.angle_deg), "Landing successful")
        else:
            self._crash("Crash")

    def _is_successful_landing(
        self,
        left_foot: tuple[float, float],
        right_foot: tuple[float, float],
    ) -> bool:
        left_x, left_y = left_foot
        right_x, right_y = right_foot
        pad = self.terrain.pad_containing_span(min(left_x, right_x), max(left_x, right_x))
        if pad is None:
            return False

        foot_height_delta = max(abs(left_y - pad.y), abs(right_y - pad.y))
        return (
            abs(self.lander.vx) <= SAFE_HORIZONTAL_SPEED
            and abs(self.lander.vy) <= SAFE_VERTICAL_SPEED
            and abs(self.lander.angle_deg) <= SAFE_PITCH_DEG
            and abs(left_y - right_y) <= 4.0
            and foot_height_delta <= 8.0
        )

    def _crash(self, message: str) -> None:
        self.status = FlightStatus.CRASHED
        self.thrust_level = 0
        self.thrust_percent = 0
        impact_speed = (self.lander.vx**2 + self.lander.vy**2) ** 0.5
        intensity = max(0.6, min(1.8, impact_speed / 55.0))
        self.report = ImpactReport(
            abs(self.lander.vx),
            abs(self.lander.vy),
            abs(self.lander.angle_deg),
            message,
        )
        self.explosion = Explosion(
            self.lander.x,
            self.lander.y,
            intensity,
            self._make_debris(intensity),
        )

    def _make_debris(self, intensity: float) -> tuple[Debris, ...]:
        pieces: list[Debris] = []
        for idx in range(14):
            pieces.append(
                Debris(
                    angle_deg=(self.lander.angle_deg + idx * 137.5) % 360.0,
                    speed=(52.0 + (idx % 5) * 19.0) * intensity,
                    size=3.0 + (idx % 4) * 1.6,
                    spin_deg=(-220.0 + idx * 41.0),
                    color_index=idx % 4,
                )
            )
        return tuple(pieces)
