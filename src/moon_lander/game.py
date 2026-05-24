from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum
from math import cos, radians, sin
from random import Random

from moon_lander.constants import (
    FUEL_BURN_RATE,
    GRAVITY,
    LANDER_FOOT_SPAN,
    LANDER_FOOT_Y,
    MAIN_THRUST_ACCEL,
    MAX_FUEL,
    MAX_PITCH_DEG,
    ROTATION_RATE_DEG,
    SAFE_HORIZONTAL_SPEED,
    SAFE_PITCH_DEG,
    SAFE_VERTICAL_SPEED,
    SCREEN_HEIGHT,
    SCREEN_WIDTH,
)
from moon_lander.terrain import Terrain, generate_terrain


class FlightStatus(str, Enum):
    FLYING = "flying"
    LANDED = "landed"
    CRASHED = "crashed"
    OUT_OF_FUEL = "out_of_fuel"


@dataclass(frozen=True)
class Controls:
    rotate_left: bool = False
    rotate_right: bool = False
    thrust: bool = False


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


@dataclass
class GameState:
    terrain: Terrain
    lander: Lander
    status: FlightStatus = FlightStatus.FLYING
    thrust_percent: int = 0
    report: ImpactReport | None = None

    @classmethod
    def new(cls, rng: Random | None = None) -> GameState:
        terrain = generate_terrain(SCREEN_WIDTH, SCREEN_HEIGHT, rng=rng)
        return cls(
            terrain=terrain,
            lander=Lander(x=70.0, y=120.0, vx=42.0, vy=-2.0, angle_deg=0.0),
        )

    def reset(self, rng: Random | None = None) -> None:
        fresh = GameState.new(rng)
        self.terrain = fresh.terrain
        self.lander = fresh.lander
        self.status = fresh.status
        self.thrust_percent = fresh.thrust_percent
        self.report = fresh.report

    def update(self, controls: Controls, dt: float) -> None:
        if self.status is not FlightStatus.FLYING:
            self.thrust_percent = 0
            return

        dt = min(max(dt, 0.0), 1.0 / 20.0)
        lander = self.lander
        angle = lander.angle_deg
        if controls.rotate_left:
            angle -= ROTATION_RATE_DEG * dt
        if controls.rotate_right:
            angle += ROTATION_RATE_DEG * dt
        angle = max(-MAX_PITCH_DEG, min(MAX_PITCH_DEG, angle))

        ax = 0.0
        ay = GRAVITY
        fuel = lander.fuel
        thrusting = controls.thrust and fuel > 0.0
        if thrusting:
            fuel = max(0.0, fuel - FUEL_BURN_RATE * dt)
            thrust_angle = radians(angle)
            ax += sin(thrust_angle) * MAIN_THRUST_ACCEL
            ay -= cos(thrust_angle) * MAIN_THRUST_ACCEL

        vx = lander.vx + ax * dt
        vy = lander.vy + ay * dt
        x = lander.x + vx * dt
        y = lander.y + vy * dt

        self.thrust_percent = 100 if thrusting else 0
        self.lander = replace(lander, x=x, y=y, vx=vx, vy=vy, angle_deg=angle, fuel=fuel)

        if fuel <= 0.0:
            self.status = FlightStatus.OUT_OF_FUEL
            self.report = ImpactReport(abs(vx), abs(vy), abs(angle), "Fuel exhausted")
            return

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

    def _resolve_world_bounds(self) -> None:
        if self.lander.x < -30 or self.lander.x > SCREEN_WIDTH + 30 or self.lander.y > SCREEN_HEIGHT + 50:
            self._crash("Lost contact with the lunar surface")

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
        self.thrust_percent = 0
        self.report = ImpactReport(
            abs(self.lander.vx),
            abs(self.lander.vy),
            abs(self.lander.angle_deg),
            message,
        )
