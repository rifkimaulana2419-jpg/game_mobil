import math
import array
import pygame
from car import Car
from track import Track

WIDTH, HEIGHT = 1000, 650
FPS = 60
TOTAL_LAPS = 5


def format_time(seconds):
    mins = int(seconds // 60)
    secs = int(seconds % 60)
    hundredths = int((seconds * 100) % 100)
    return f"{mins:02d}:{secs:02d}:{hundredths:02d}"


def ordinal(n):
    return {1: "1st", 2: "2nd", 3: "3rd"}.get(n, f"{n}th")


def create_background_music():
    sample_rate = 22050
    note_duration = 0.24
    melody = [72, 76, 79, 76, 69, 72, 76, 72, 74, 77, 81, 79, 76, 79, 84, 79]
    samples = array.array("h")

    for note in melody:
        frequency = 440.0 * 2 ** ((note - 69) / 12)
        sample_count = int(sample_rate * note_duration)
        for i in range(sample_count):
            progress = i / sample_count
            envelope = min(1.0, i / (sample_rate * 0.01), (1.0 - progress) / 0.12)
            time = i / sample_rate
            tone = math.sin(2 * math.pi * frequency * time)
            tone += 0.25 * math.sin(4 * math.pi * frequency * time)
            samples.append(int(5000 * envelope * tone))

    return pygame.mixer.Sound(buffer=samples.tobytes())


def main():
    pygame.mixer.pre_init(frequency=22050, size=-16, channels=1, buffer=512)
    pygame.init()
    music = create_background_music()
    pygame.mixer.stop()
    music.play(loops=-1)
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Top-Down Pixel Racer (Pygame)")
    clock = pygame.time.Clock()
    font_lg = pygame.font.SysFont("consolas", 30, bold=True)
    font_md = pygame.font.SysFont("consolas", 20, bold=True)

    # Titik waypoint sirkuit tertutup
    waypoints = [
        (300, 300),
        (950, 300),
        (1250, 500),
        (1250, 950),
        (850, 1150),
        (550, 950),
        (250, 1100),
        (100, 750),
    ]
    track = Track(waypoints, road_width=175)

    start_angle = 0.0
    player = Car("YOU", 260, 275, start_angle, (65, 135, 245), is_ai=False)
    ai_cars = [
        Car("AI-1", 260, 325, start_angle, (240, 195, 45), is_ai=True),
        Car("AI-2", 210, 275, start_angle, (230, 235, 240), is_ai=True),
        Car("AI-3", 210, 325, start_angle, (225, 65, 65), is_ai=True),
    ]
    all_cars = [player] + ai_cars

    race_time = 0.0
    finished = False
    running = True

    while running:
        dt = clock.tick(FPS) / 1000.0
        dt = min(dt, 0.05)  # Cegah lonjakan dt saat window digeser

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
                main()
                return

        if not finished:
            race_time += dt
            for car in all_cars:
                car.update(dt, track, len(waypoints))

            if player.lap > TOTAL_LAPS:
                finished = True

        # Urutkan peringkat berdasarkan progres balap
        ranked = sorted(all_cars, key=lambda c: c.progress_score, reverse=True)
        player_rank = ranked.index(player) + 1

        # Kamera mengikuti pemain
        cam_x = player.x - WIDTH / 2
        cam_y = player.y - HEIGHT / 2

        # Render dunia & mobil
        track.draw(screen, cam_x, cam_y)
        for car in all_cars:
            car.draw(screen, cam_x, cam_y)

        # HUD Atas: Posisi, Timer, Lap
        pygame.draw.rect(screen, (15, 18, 22), (0, 0, WIDTH, 56))
        pos_txt = font_lg.render(ordinal(player_rank), True, (255, 230, 80))
        time_txt = font_lg.render(format_time(race_time), True, (255, 255, 255))
        lap_txt = font_lg.render(
            f"LAP {min(player.lap, TOTAL_LAPS)}/{TOTAL_LAPS}", True, (120, 235, 140)
        )
        screen.blit(pos_txt, (20, 12))
        screen.blit(time_txt, (WIDTH // 2 - time_txt.get_width() // 2, 12))
        screen.blit(lap_txt, (WIDTH - lap_txt.get_width() - 20, 12))

        # Minimap
        track.draw_minimap(screen, all_cars, top_left=(20, 72), size=145)

        # HUD Bawah Kiri: Bar NITRO
        nitro_label = font_md.render("NITRO", True, (255, 255, 255))
        screen.blit(nitro_label, (20, HEIGHT - 55))
        pygame.draw.rect(screen, (40, 45, 52), (20, HEIGHT - 30, 200, 16), border_radius=4)
        nitro_w = int(200 * (player.nitro / 100.0))
        pygame.draw.rect(screen, (235, 55, 55), (20, HEIGHT - 30, nitro_w, 16), border_radius=4)

        # Info kontrol & status finish
        hint = font_md.render("WASD/Arrows: Drive | Space/Shift: Nitro | R: Restart", True, (230, 230, 230))
        screen.blit(hint, (WIDTH - hint.get_width() - 20, HEIGHT - 30))

        if finished:
            banner = font_lg.render(
                f"FINISH! Rank: {ordinal(player_rank)} | Time: {format_time(race_time)} (Press R)",
                True,
                (255, 240, 100),
            )
            bg_rect = banner.get_rect(center=(WIDTH // 2, HEIGHT // 2))
            pygame.draw.rect(screen, (15, 18, 22), bg_rect.inflate(28, 16), border_radius=8)
            screen.blit(banner, bg_rect)

        pygame.display.flip()

    pygame.quit()


if __name__ == "__main__":
    main()