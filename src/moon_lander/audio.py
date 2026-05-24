from __future__ import annotations

from array import array
from math import pi, sin
from random import Random
from typing import Protocol

SAMPLE_RATE = 22_050
BUFFER_SECONDS = 0.75
MAX_16_BIT = 32_767


class SoundLike(Protocol):
    def set_volume(self, volume: float) -> None: ...
    def play(self, loops: int = 0, fade_ms: int = 0) -> None: ...
    def stop(self) -> None: ...


class MixerLike(Protocol):
    def get_init(self) -> object: ...

    class Sound(Protocol):
        def __call__(self, *, buffer: bytes) -> SoundLike: ...


def generate_rocket_samples(
    *,
    sample_rate: int = SAMPLE_RATE,
    seconds: float = BUFFER_SECONDS,
    seed: int = 12_347,
) -> array:
    rng = Random(seed)
    sample_count = int(sample_rate * seconds)
    samples = array("h")
    low_noise = 0.0

    for idx in range(sample_count):
        t = idx / sample_rate
        white = rng.uniform(-1.0, 1.0)
        low_noise = low_noise * 0.94 + white * 0.06
        rumble = sin(2.0 * pi * 54.0 * t) * 0.34
        growl = sin(2.0 * pi * 91.0 * t + sin(2.0 * pi * 7.0 * t) * 0.8) * 0.18
        hiss = white * 0.22
        value = max(-1.0, min(1.0, low_noise * 0.75 + rumble + growl + hiss))
        samples.append(int(value * MAX_16_BIT * 0.62))

    return samples


def generate_rocket_buffer(
    *,
    sample_rate: int = SAMPLE_RATE,
    seconds: float = BUFFER_SECONDS,
    seed: int = 12_347,
) -> bytes:
    return generate_rocket_samples(sample_rate=sample_rate, seconds=seconds, seed=seed).tobytes()


def throttle_volume(thrust_percent: int) -> float:
    normalized = max(0.0, min(1.0, thrust_percent / 100.0))
    return normalized**1.35


class RocketAudio:
    def __init__(self, sound: SoundLike | None) -> None:
        self.sound = sound
        self.playing = False

    @classmethod
    def create(cls, pygame_module) -> RocketAudio:
        try:
            if pygame_module.mixer.get_init() is None:
                return cls(None)
            sound = pygame_module.mixer.Sound(buffer=generate_rocket_buffer())
            sound.set_volume(0.0)
            return cls(sound)
        except pygame_module.error:
            return cls(None)

    def update(self, thrust_percent: int) -> None:
        if self.sound is None:
            return

        volume = throttle_volume(thrust_percent)
        if volume <= 0.0:
            if self.playing:
                self.sound.stop()
                self.playing = False
            return

        self.sound.set_volume(volume)
        if not self.playing:
            self.sound.play(loops=-1, fade_ms=80)
            self.playing = True

    def stop(self) -> None:
        if self.sound is not None and self.playing:
            self.sound.stop()
        self.playing = False
