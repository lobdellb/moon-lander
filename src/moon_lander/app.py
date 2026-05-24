from __future__ import annotations

from math import cos, pi, radians, sin
from random import Random

import pygame

from moon_lander.audio import RocketAudio
from moon_lander.constants import (
    DEFAULT_SCREEN_HEIGHT,
    DEFAULT_SCREEN_WIDTH,
    MIN_SCREEN_HEIGHT,
    MIN_SCREEN_WIDTH,
)
from moon_lander.game import Controls, Explosion, FlightStatus, GameState

SKY_TOP = (8, 14, 32)
SKY_BOTTOM = (22, 30, 54)
MOON = (112, 111, 116)
MOON_DARK = (72, 72, 78)
PAD = (112, 198, 142)
HUD = (225, 232, 220)
AMBER = (232, 166, 64)
RED = (224, 86, 72)
LEM_GOLD = (202, 165, 82)
LEM_SHADOW = (92, 93, 100)
WINDOW = (128, 204, 220)
FLAME = (255, 114, 46)
RESIZE_COMMIT_DELAY_MS = 180



def main() -> None:
    try:
        pygame.mixer.pre_init(frequency=22_050, size=-16, channels=1, buffer=512)
    except pygame.error:
        pass
    pygame.init()
    pygame.display.set_caption("Moon Lander")
    pygame.key.set_repeat(150, 75)
    screen = pygame.display.set_mode((DEFAULT_SCREEN_WIDTH, DEFAULT_SCREEN_HEIGHT), pygame.RESIZABLE)
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("consolas", 18)
    big_font = pygame.font.SysFont("consolas", 34, bold=True)
    rocket_audio = RocketAudio.create(pygame)
    rng = Random()
    width, height = screen.get_size()
    game = GameState.new(rng, width=width, height=height)
    stars = make_stars(width, height, rng)
    pending_resize: tuple[int, int] | None = None
    last_resize_event_ms = 0

    running = True
    while running:
        dt = clock.tick(60) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    running = False
                elif event.key == pygame.K_r and game.status is not FlightStatus.FLYING:
                    game.reset(rng)
                    stars = make_stars(game.width, game.height, rng)
                elif event.key in (pygame.K_UP, pygame.K_w, pygame.K_SPACE):
                    game.change_thrust_level(1)
                elif event.key in (pygame.K_DOWN, pygame.K_s):
                    game.change_thrust_level(-1)
            elif is_resize_event(event):
                pending_resize = normalized_window_size(*resize_event_size(event))
                last_resize_event_ms = pygame.time.get_ticks()
            elif event.type == pygame.MOUSEBUTTONUP and pending_resize is not None:
                screen, stars = commit_resize(pending_resize, rng, game)
                pending_resize = None

        if should_commit_pending_resize(pending_resize, last_resize_event_ms):
            screen, stars = commit_resize(pending_resize, rng, game)
            pending_resize = None

        keys = pygame.key.get_pressed()
        controls = Controls(
            rotate_left=keys[pygame.K_LEFT] or keys[pygame.K_a],
            rotate_right=keys[pygame.K_RIGHT] or keys[pygame.K_d],
        )
        game.update(controls, dt)
        rocket_audio.update(game.thrust_percent if game.status is FlightStatus.FLYING else 0)

        draw_scene(screen, game, stars, font, big_font)
        pygame.display.flip()

    rocket_audio.stop()
    pygame.quit()


def is_resize_event(event: pygame.event.Event) -> bool:
    return event.type == pygame.VIDEORESIZE or event.type == pygame.WINDOWRESIZED


def resize_event_size(event: pygame.event.Event) -> tuple[int, int]:
    width = getattr(event, "w", getattr(event, "x", DEFAULT_SCREEN_WIDTH))
    height = getattr(event, "h", getattr(event, "y", DEFAULT_SCREEN_HEIGHT))
    return int(width), int(height)


def normalized_window_size(width: int, height: int) -> tuple[int, int]:
    return max(MIN_SCREEN_WIDTH, width), max(MIN_SCREEN_HEIGHT, height)


def should_commit_pending_resize(pending_resize: tuple[int, int] | None, last_resize_event_ms: int) -> bool:
    if pending_resize is None:
        return False
    if any(pygame.mouse.get_pressed()):
        return False
    return pygame.time.get_ticks() - last_resize_event_ms >= RESIZE_COMMIT_DELAY_MS


def commit_resize(
    size: tuple[int, int],
    rng: Random,
    game: GameState,
) -> tuple[pygame.Surface, list[tuple[int, int, int]]]:
    width, height = size
    screen = pygame.display.set_mode((width, height), pygame.RESIZABLE)
    game.reset(rng, width=width, height=height)
    return screen, make_stars(width, height, rng)


def make_stars(width: int, height: int, rng: Random) -> list[tuple[int, int, int]]:
    star_count = max(65, min(180, int(width * height / 4000)))
    sky_height = max(80, int(height * 0.55))
    return [(rng.randrange(0, width), rng.randrange(0, sky_height), rng.randrange(1, 3)) for _ in range(star_count)]


def draw_scene(
    screen: pygame.Surface,
    game: GameState,
    stars: list[tuple[int, int, int]],
    font: pygame.font.Font,
    big_font: pygame.font.Font,
) -> None:
    draw_sky(screen, stars)
    draw_terrain(screen, game)
    draw_lander(screen, game)
    draw_explosion(screen, game)
    draw_hud(screen, game, font)
    draw_status_overlay(screen, game, big_font, font)


def draw_sky(screen: pygame.Surface, stars: list[tuple[int, int, int]]) -> None:
    width, height = screen.get_size()
    for y in range(height):
        amount = y / height
        color = tuple(int(SKY_TOP[i] + (SKY_BOTTOM[i] - SKY_TOP[i]) * amount) for i in range(3))
        pygame.draw.line(screen, color, (0, y), (width, y))
    for x, y, radius in stars:
        shade = 155 + radius * 35
        pygame.draw.circle(screen, (shade, shade, shade), (x, y), radius)


def draw_terrain(screen: pygame.Surface, game: GameState) -> None:
    polygon = list(game.terrain.points) + [(game.width, game.height), (0, game.height)]
    pygame.draw.polygon(screen, MOON, polygon)
    pygame.draw.lines(screen, MOON_DARK, False, game.terrain.points, 3)
    for pad in game.terrain.landing_pads:
        pygame.draw.line(screen, PAD, (pad.start_x, pad.y - 2), (pad.end_x, pad.y - 2), 5)
        pygame.draw.line(screen, (46, 104, 72), (pad.start_x, pad.y + 3), (pad.end_x, pad.y + 3), 2)


def draw_lander(screen: pygame.Surface, game: GameState) -> None:
    def p(local_x: float, local_y: float) -> tuple[int, int]:
        x, y = game.local_to_world(local_x, local_y)
        return int(x), int(y)

    body = [p(-11, -10), p(-4, -20), p(4, -20), p(11, -10), p(8, 8), p(-8, 8)]
    pygame.draw.polygon(screen, LEM_GOLD, body)
    pygame.draw.polygon(screen, (49, 47, 48), body, 2)
    pygame.draw.polygon(screen, WINDOW, [p(-5, -11), p(0, -16), p(5, -11), p(3, -7), p(-3, -7)])
    pygame.draw.line(screen, LEM_SHADOW, p(-8, 6), p(-18, 20), 3)
    pygame.draw.line(screen, LEM_SHADOW, p(8, 6), p(18, 20), 3)
    pygame.draw.line(screen, LEM_SHADOW, p(-18, 20), p(-26, 20), 3)
    pygame.draw.line(screen, LEM_SHADOW, p(18, 20), p(26, 20), 3)
    pygame.draw.line(screen, LEM_SHADOW, p(-9, 2), p(9, 2), 2)

    if game.status is FlightStatus.FLYING and game.thrust_percent:
        flame_scale = game.thrust_percent / 100.0
        flame_length = 8.0 + 22.0 * flame_scale
        flame_width = 3.0 + 4.0 * flame_scale
        flame = [p(-flame_width, 9), p(0, 9 + flame_length), p(flame_width, 9)]
        pygame.draw.polygon(screen, FLAME, flame)
        inner_width = max(1.5, flame_width * 0.55)
        inner_length = max(5.0, flame_length * 0.62)
        pygame.draw.polygon(screen, AMBER, [p(-inner_width, 10), p(0, 10 + inner_length), p(inner_width, 10)])


def draw_explosion(screen: pygame.Surface, game: GameState) -> None:
    explosion = game.explosion
    if explosion is None or explosion.elapsed > 1.6:
        return

    progress = min(1.0, explosion.elapsed / 1.4)
    center = int(explosion.x), int(explosion.y)
    base_radius = int((18 + 54 * progress) * explosion.intensity)
    alpha = max(0, int(220 * (1.0 - progress)))

    surface = pygame.Surface(screen.get_size(), pygame.SRCALPHA)
    pygame.draw.circle(surface, (255, 210, 82, alpha), center, max(4, base_radius // 2), 2)
    pygame.draw.circle(surface, (255, 96, 46, alpha), center, max(7, base_radius), 3)
    pygame.draw.circle(surface, (92, 88, 84, alpha // 2), center, max(10, int(base_radius * 1.25)), 2)

    spark_count = 18
    for idx in range(spark_count):
        angle = (idx / spark_count) * 2.0 * pi + explosion.intensity * 0.7
        reach = (20 + (idx % 5) * 7 + 44 * progress) * explosion.intensity
        start_distance = reach * 0.35
        start = (
            int(explosion.x + cos(angle) * start_distance),
            int(explosion.y + sin(angle) * start_distance),
        )
        end = (
            int(explosion.x + cos(angle) * reach),
            int(explosion.y + sin(angle) * reach),
        )
        color = (255, 180 - (idx % 3) * 35, 58, alpha)
        pygame.draw.line(surface, color, start, end, max(1, int(3 * (1.0 - progress))))

    draw_debris(surface, explosion)
    screen.blit(surface, (0, 0))


def draw_debris(surface: pygame.Surface, explosion: Explosion) -> None:
    colors = (
        (205, 167, 84),
        (116, 118, 126),
        (230, 230, 214),
        (118, 198, 214),
    )
    elapsed = explosion.elapsed
    alpha = max(0, int(255 * (1.0 - min(1.0, elapsed / 1.6))))
    gravity_drop = 70.0 * elapsed * elapsed

    for piece in explosion.debris:
        travel_angle = radians(piece.angle_deg)
        x = explosion.x + cos(travel_angle) * piece.speed * elapsed
        y = explosion.y + sin(travel_angle) * piece.speed * elapsed + gravity_drop
        rotation = radians(piece.angle_deg + piece.spin_deg * elapsed)
        length = piece.size * 2.8
        width = piece.size
        local_points = ((-length, -width), (length * 0.75, -width * 0.45), (length, width), (-length * 0.65, width * 0.55))
        points = []
        for local_x, local_y in local_points:
            rotated_x = local_x * cos(rotation) - local_y * sin(rotation)
            rotated_y = local_x * sin(rotation) + local_y * cos(rotation)
            points.append((int(x + rotated_x), int(y + rotated_y)))

        red, green, blue = colors[piece.color_index]
        pygame.draw.polygon(surface, (red, green, blue, alpha), points)
        pygame.draw.line(surface, (42, 42, 45, alpha), points[0], points[2], 1)


def draw_hud(screen: pygame.Surface, game: GameState, font: pygame.font.Font) -> None:
    lander = game.lander
    lines = [
        f"H speed: {lander.vx:6.1f} px/s",
        f"V speed: {lander.vy:6.1f} px/s",
        f"Thrust:  {game.thrust_percent:3d}%",
        f"Pitch:   {lander.angle_deg:6.1f} deg",
        f"Fuel:    {lander.fuel:6.1f}",
        "",
        "Left/A: roll left",
        "Right/D: roll right",
        "Up/W/Space: thrust +",
        "Down/S: thrust -",
    ]
    if game.status is not FlightStatus.FLYING:
        lines.append("R: restart")

    x, y = 16, 14
    for line in lines:
        color = AMBER if line.startswith("Fuel") and lander.fuel < 25 else HUD
        surface = font.render(line, True, color)
        screen.blit(surface, (x, y))
        y += 22


def draw_status_overlay(
    screen: pygame.Surface,
    game: GameState,
    big_font: pygame.font.Font,
    font: pygame.font.Font,
) -> None:
    if game.status is FlightStatus.FLYING:
        return

    if game.status is FlightStatus.LANDED:
        title = "LANDING SUCCESSFUL"
        title_color = PAD
    else:
        title = "CRASH"
        title_color = RED

    panel = pygame.Rect(0, 0, 380, 145)
    panel.center = (game.width // 2, game.height // 2)
    pygame.draw.rect(screen, (10, 12, 16), panel, border_radius=8)
    pygame.draw.rect(screen, title_color, panel, 2, border_radius=8)
    title_surface = big_font.render(title, True, title_color)
    screen.blit(title_surface, title_surface.get_rect(center=(game.width // 2, panel.top + 35)))

    report = game.report
    if report:
        details = (
            f"H {report.horizontal_speed:.1f}  V {report.vertical_speed:.1f}  Pitch {report.pitch_angle:.1f} deg"
        )
        detail_surface = font.render(details, True, HUD)
        screen.blit(detail_surface, detail_surface.get_rect(center=(game.width // 2, panel.top + 80)))

    restart = font.render("Press R to restart or Esc to quit", True, HUD)
    screen.blit(restart, restart.get_rect(center=(game.width // 2, panel.top + 113)))


def rotated_vector(x: float, y: float, angle_deg: float) -> tuple[float, float]:
    angle = radians(angle_deg)
    return x * cos(angle) - y * sin(angle), x * sin(angle) + y * cos(angle)
