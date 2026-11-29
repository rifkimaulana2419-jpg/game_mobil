import math
import pygame


def normalize_angle(angle):
    """Menormalkan sudut ke rentang [-pi, pi]."""
    while angle > math.pi:
        angle -= 2 * math.pi
    while angle < -math.pi:
        angle += 2 * math.pi
    return angle


class Car:
    def __init__(self, name, x, y, angle, color, is_ai=False):
        self.name = name
        self.x = x
        self.y = y
        self.angle = angle
        self.color = color
        self.is_ai = is_ai

        self.speed = 0.0
        self.base_max_speed = 380.0
        self.boost_max_speed = 540.0
        self.acceleration = 460.0
        self.brake_force = 520.0
        self.drag = 220.0
        self.turn_speed = 3.2

        # Sistem Nitro
        self.nitro = 100.0
        self.is_boosting = False

        # Progres Balap
        self.lap = 1
        self.waypoint_index = 1
        self.passed_halfway = False
        self.recovery_timer = 0.0

    @property
    def progress_score(self):
        return (self.lap * 1000) + self.waypoint_index

    def update(self, dt, track, total_waypoints):
        if self.recovery_timer > 0:
            self.recovery_timer = max(0.0, self.recovery_timer - dt)
            return

        throttle = 0.0
        brake = 0.0
        steer = 0.0
        want_nitro = False

        if self.is_ai:
            throttle, brake, steer, want_nitro = self._compute_ai_controls(track)
        else:
            keys = pygame.key.get_pressed()
            if keys[pygame.K_UP] or keys[pygame.K_w]:
                throttle = 1.0
            if keys[pygame.K_DOWN] or keys[pygame.K_s]:
                brake = 1.0
            if keys[pygame.K_LEFT] or keys[pygame.K_a]:
                steer -= 1.0
            if keys[pygame.K_RIGHT] or keys[pygame.K_d]:
                steer += 1.0
            if keys[pygame.K_SPACE] or keys[pygame.K_LSHIFT]:
                want_nitro = True

        # Logika Nitro
        if want_nitro and self.nitro > 0 and throttle > 0:
            self.is_boosting = True
            self.nitro = max(0.0, self.nitro - 38.0 * dt)
        else:
            self.is_boosting = False
            self.nitro = min(100.0, self.nitro + 12.0 * dt)

        # Penyesuaian permukaan (aspal vs rumput)
        surface = track.get_surface_type(self.x, self.y)
        max_spd = self.boost_max_speed if self.is_boosting else self.base_max_speed
        if surface == "grass":
            max_spd *= 0.52

        # Percepatan & pengereman
        if throttle > 0:
            accel = self.acceleration * (1. if self.is_boosting else 1.0)
            self.speed = min(max_spd, self.speed + accel * throttle * dt)
        elif brake > 0:
            if self.speed > 10:
                self.speed = max(0.0, self.speed - self.brake_force * brake * dt)
            else:
                self.speed = max(-140.0, self.speed - (self.brake_force * 0.5) * brake * dt)
        else:
            # Gesekan alami saat tidak menekan gas/rem
            if abs(self.speed) <= self.drag * dt:
                self.speed = 0.0
            else:
                self.speed -= math.copysign(self.drag * dt, self.speed)

        # Batasi kecepatan bila baru masuk ke rumput
        if self.speed > max_spd:
            self.speed -= 400.0 * dt

        # Belok (lebih responsif saat melaju)
        speed_factor = min(1.0, abs(self.speed) / 120.0)
        direction_sign = 1.0 if self.speed >= -5 else -1.0
        self.angle += steer * self.turn_speed * speed_factor * direction_sign * dt
        self.angle = normalize_angle(self.angle)

        # Update posisi
        self.x += math.cos(self.angle) * self.speed * dt
        self.y += math.sin(self.angle) * self.speed * dt

        if track.get_surface_type(self.x, self.y) == "grass":
            self.x, self.y = track.get_nearest_point(self.x, self.y)
            self.speed = 0.0
            self.recovery_timer = 1
            return

        # Update waypoint & lap
        self._update_race_progress(track.waypoints, total_waypoints)

    def _compute_ai_controls(self, track):
        tx, ty = track.waypoints[self.waypoint_index]
        target_angle = math.atan2(ty - self.y, tx - self.x)
        diff = normalize_angle(target_angle - self.angle)

        steer = max(-1.0, min(1.0, diff * 2.2))
        # Kurangi gas sedikit saat tikungan tajam
        throttle = 0.65 if abs(diff) > 0.65 else 1.0
        want_nitro = abs(diff) < 0.15 and self.nitro > 60
        return throttle, 0.0, steer, want_nitro

    def _update_race_progress(self, waypoints, total_waypoints):
        tx, ty = waypoints[self.waypoint_index]
        dist = math.hypot(tx - self.x, ty - self.y)

        if dist < 115:
            if self.waypoint_index >= total_waypoints // 2:
                self.passed_halfway = True

            next_idx = (self.waypoint_index + 1) % total_waypoints
            # Jika melewati garis start (index 0) setelah melewati separuh lintasan
            if self.waypoint_index == 0 and self.passed_halfway:
                self.lap += 1
                self.passed_halfway = False

            self.waypoint_index = next_idx

    def draw(self, screen, cam_x, cam_y):
        sx = self.x - cam_x
        sy = self.y - cam_y

        # Buat permukaan mobil berukuran 36x20 lalu rotasi
        car_surf = pygame.Surface((36, 20), pygame.SRCALPHA)
        pygame.draw.rect(car_surf, self.color, (0, 0, 36, 20), border_radius=5)
        # Kaca depan / arah hadap
        pygame.draw.rect(car_surf, (235, 245, 255), (22, 3, 9, 14), border_radius=2)

        if self.is_boosting:
            pygame.draw.polygon(car_surf, (255, 165, 0), [(-8, 6), (0, 10), (-8, 14)])

        deg = -math.degrees(self.angle)
        rotated = pygame.transform.rotate(car_surf, deg)
        rect = rotated.get_rect(center=(sx, sy))
        screen.blit(rotated, rect.topleft)