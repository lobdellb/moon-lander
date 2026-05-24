from __future__ import annotations

from dataclasses import dataclass
from random import Random


@dataclass(frozen=True)
class LandingPad:
    start_x: float
    end_x: float
    y: float

    def contains(self, x: float) -> bool:
        return self.start_x <= x <= self.end_x

    @property
    def center_x(self) -> float:
        return (self.start_x + self.end_x) / 2.0


@dataclass(frozen=True)
class Terrain:
    points: tuple[tuple[float, float], ...]
    landing_pads: tuple[LandingPad, ...]

    def y_at(self, x: float) -> float:
        if x <= self.points[0][0]:
            return self.points[0][1]
        if x >= self.points[-1][0]:
            return self.points[-1][1]

        for left, right in zip(self.points, self.points[1:]):
            lx, ly = left
            rx, ry = right
            if lx <= x <= rx:
                if rx == lx:
                    return ly
                amount = (x - lx) / (rx - lx)
                return ly + (ry - ly) * amount

        return self.points[-1][1]

    def pad_containing_span(self, left_x: float, right_x: float) -> LandingPad | None:
        for pad in self.landing_pads:
            if pad.contains(left_x) and pad.contains(right_x):
                return pad
        return None


def generate_terrain(
    width: int,
    height: int,
    *,
    rng: Random | None = None,
    pad_count: int = 3,
) -> Terrain:
    rng = rng or Random()
    step = 32
    min_y = int(height * 0.58)
    max_y = int(height * 0.90)

    xs = list(range(0, width + 1, step))
    if xs[-1] != width:
        xs.append(width)

    y = rng.randint(min_y + 20, max_y - 20)
    points: list[tuple[float, float]] = []
    for x in xs:
        y += rng.randint(-38, 38)
        y = max(min_y, min(max_y, y))
        points.append((float(x), float(y)))

    pads: list[LandingPad] = []
    used_ranges: list[tuple[int, int]] = []
    candidates = list(range(5, max(6, len(points) - 5)))
    rng.shuffle(candidates)

    for start_idx in candidates:
        pad_segments = rng.choice((3, 4))
        end_idx = min(start_idx + pad_segments, len(points) - 2)
        if end_idx <= start_idx:
            continue
        if any(not (end_idx + 1 < used_start or start_idx - 1 > used_end) for used_start, used_end in used_ranges):
            continue

        pad_y = float(rng.randint(int(height * 0.68), int(height * 0.84)))
        for idx in range(start_idx, end_idx + 1):
            x, _ = points[idx]
            points[idx] = (x, pad_y)

        pads.append(LandingPad(points[start_idx][0], points[end_idx][0], pad_y))
        used_ranges.append((start_idx, end_idx))
        if len(pads) >= pad_count:
            break

    pads.sort(key=lambda pad: pad.start_x)
    return Terrain(tuple(points), tuple(pads))
