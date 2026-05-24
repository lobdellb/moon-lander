from random import Random

from moon_lander.app import normalized_window_size
from moon_lander.audio import generate_rocket_samples, throttle_volume
from moon_lander.game import Controls, FlightStatus, GameState, Lander
from moon_lander.terrain import LandingPad, Terrain, generate_terrain


def test_rocket_audio_samples_are_16_bit_and_non_silent() -> None:
    samples = generate_rocket_samples(sample_rate=1_000, seconds=0.1, seed=1)

    assert len(samples) == 100
    assert min(samples) >= -32767
    assert max(samples) <= 32767
    assert len(set(samples)) > 20


def test_throttle_volume_is_clamped_and_nonlinear() -> None:
    assert throttle_volume(-10) == 0.0
    assert throttle_volume(0) == 0.0
    assert 0.0 < throttle_volume(50) < 0.5
    assert throttle_volume(100) == 1.0
    assert throttle_volume(120) == 1.0


def test_generated_terrain_has_flat_landing_pads() -> None:
    terrain = generate_terrain(800, 600, rng=Random(7), pad_count=3)

    assert len(terrain.landing_pads) == 3
    for pad in terrain.landing_pads:
        assert pad.end_x > pad.start_x
        assert terrain.y_at(pad.start_x) == pad.y
        assert terrain.y_at((pad.start_x + pad.end_x) / 2) == pad.y
        assert terrain.y_at(pad.end_x) == pad.y


def test_normalized_window_size_enforces_minimums() -> None:
    assert normalized_window_size(200, 100) == (480, 360)
    assert normalized_window_size(900, 700) == (900, 700)


def test_new_game_uses_requested_dimensions() -> None:
    game = GameState.new(Random(3), width=1024, height=720)

    assert game.width == 1024
    assert game.height == 720
    assert game.terrain.points[-1][0] == 1024
    assert 0 < game.lander.x < 1024
    assert 0 < game.lander.y < 720


def test_reset_can_rebuild_for_new_dimensions() -> None:
    game = GameState.new(Random(3), width=800, height=600)

    game.reset(Random(4), width=640, height=480)

    assert game.width == 640
    assert game.height == 480
    assert game.terrain.points[-1][0] == 640


def test_thrust_level_changes_are_clamped() -> None:
    game = GameState.new(Random(5), width=800, height=600)

    game.change_thrust_level(4)
    assert game.thrust_level == 4
    assert game.thrust_percent == 40

    game.change_thrust_level(20)
    assert game.thrust_level == 10
    assert game.thrust_percent == 100

    game.change_thrust_level(-99)
    assert game.thrust_level == 0
    assert game.thrust_percent == 0


def test_thrust_level_applies_continuous_thrust_without_thrust_button() -> None:
    terrain = Terrain(points=((0.0, 500.0), (800.0, 500.0)), landing_pads=())
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=100.0, vx=0.0, vy=0.0, angle_deg=0.0, fuel=100.0),
    )

    game.set_thrust_level(10)
    game.update(Controls(), 1 / 20)

    assert game.thrust_percent == 100
    assert game.lander.vy < 0.0
    assert game.lander.fuel < 100.0


def test_partial_thrust_burns_less_fuel_than_full_thrust() -> None:
    terrain = Terrain(points=((0.0, 500.0), (800.0, 500.0)), landing_pads=())
    full = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=100.0, vx=0.0, vy=0.0, angle_deg=0.0, fuel=100.0),
    )
    partial = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=100.0, vx=0.0, vy=0.0, angle_deg=0.0, fuel=100.0),
    )

    full.set_thrust_level(10)
    partial.set_thrust_level(5)
    full.update(Controls(), 1 / 20)
    partial.update(Controls(), 1 / 20)

    assert partial.lander.fuel > full.lander.fuel
    assert partial.thrust_percent == 50


def test_slow_level_contact_on_pad_lands_successfully() -> None:
    terrain = Terrain(
        points=((0.0, 500.0), (300.0, 500.0), (420.0, 500.0), (800.0, 500.0)),
        landing_pads=(LandingPad(300.0, 420.0, 500.0),),
    )
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=360.0, y=480.5, vx=6.0, vy=8.0, angle_deg=1.0, fuel=50.0),
    )

    game.update(Controls(), 1 / 30)

    assert game.status is FlightStatus.LANDED
    assert game.report is not None
    assert game.report.message == "Landing successful"


def test_fast_contact_crashes_even_on_pad() -> None:
    terrain = Terrain(
        points=((0.0, 500.0), (300.0, 500.0), (420.0, 500.0), (800.0, 500.0)),
        landing_pads=(LandingPad(300.0, 420.0, 500.0),),
    )
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=360.0, y=480.5, vx=6.0, vy=55.0, angle_deg=0.0, fuel=50.0),
    )

    game.update(Controls(), 1 / 30)

    assert game.status is FlightStatus.CRASHED
    assert game.report is not None
    assert game.report.vertical_speed > 20


def test_tilted_contact_crashes_on_pad() -> None:
    terrain = Terrain(
        points=((0.0, 500.0), (300.0, 500.0), (420.0, 500.0), (800.0, 500.0)),
        landing_pads=(LandingPad(300.0, 420.0, 500.0),),
    )
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=360.0, y=480.5, vx=1.0, vy=4.0, angle_deg=16.0, fuel=50.0),
    )

    game.update(Controls(), 1 / 30)

    assert game.status is FlightStatus.CRASHED


def test_crash_creates_and_advances_explosion() -> None:
    terrain = Terrain(points=((0.0, 500.0), (800.0, 500.0)), landing_pads=())
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=660.0, vx=10.0, vy=80.0, angle_deg=20.0, fuel=50.0),
    )

    game.update(Controls(), 1 / 20)

    assert game.status is FlightStatus.CRASHED
    assert game.explosion is not None
    assert game.explosion.x == game.lander.x
    assert game.explosion.y == game.lander.y
    assert game.explosion.intensity > 0
    assert len(game.explosion.debris) >= 10
    assert game.explosion.debris[0].speed > 0

    game.update(Controls(), 1 / 20)

    assert game.explosion is not None
    assert game.explosion.elapsed > 0


def test_reset_clears_explosion() -> None:
    terrain = Terrain(points=((0.0, 500.0), (800.0, 500.0)), landing_pads=())
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=660.0, vx=10.0, vy=80.0, angle_deg=20.0, fuel=50.0),
    )
    game.update(Controls(), 1 / 20)

    assert game.explosion is not None

    game.reset(Random(9), width=800, height=600)

    assert game.status is FlightStatus.FLYING
    assert game.explosion is None


def test_full_rotation_is_allowed() -> None:
    terrain = Terrain(points=((0.0, 500.0), (800.0, 500.0)), landing_pads=())
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=100.0, vx=0.0, vy=0.0, angle_deg=358.0, fuel=100.0),
    )

    game.update(Controls(rotate_right=True), 1 / 20)

    assert 0.0 <= game.lander.angle_deg < 360.0
    assert game.lander.angle_deg < 10.0


def test_horizontal_position_wraps_across_screen_edges() -> None:
    terrain = Terrain(points=((0.0, 500.0), (800.0, 500.0)), landing_pads=())
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=799.0, y=100.0, vx=100.0, vy=0.0, angle_deg=0.0, fuel=100.0),
    )

    game.update(Controls(), 1 / 20)

    assert 0.0 <= game.lander.x < 10.0
    assert game.status is FlightStatus.FLYING

    game.lander = Lander(x=1.0, y=100.0, vx=-100.0, vy=0.0, angle_deg=0.0, fuel=100.0)
    game.update(Controls(), 1 / 20)

    assert 790.0 < game.lander.x <= 800.0
    assert game.status is FlightStatus.FLYING


def test_fuel_exhaustion_stops_thrust_but_does_not_end_game() -> None:
    terrain = Terrain(
        points=((0.0, 500.0), (800.0, 500.0)),
        landing_pads=(LandingPad(300.0, 420.0, 500.0),),
    )
    game = GameState(
        width=800,
        height=600,
        terrain=terrain,
        lander=Lander(x=100.0, y=100.0, vx=0.0, vy=0.0, angle_deg=0.0, fuel=0.1),
    )

    game.set_thrust_level(10)
    game.update(Controls(), 1 / 10)

    assert game.status is FlightStatus.FLYING
    assert game.thrust_level == 0
    assert game.thrust_percent == 0
    assert game.report is None
