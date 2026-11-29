import math
import pygame


class Track:
    def __init__(self, waypoints, road_width=170):
        self.waypoints = waypoints
        self.road_width = road_width

    def get_surface_type(self, x, y):
        """Mengembalikan 'road' jika dekat segmen lintasan, selain itu 'grass'."""
        min_dist = float("inf")
        n = len(self.waypoints)

        for i in range(n):
            x1, y1 = self.waypoints[i]
            x2, y2 = self.waypoints[(i + 1) % n]
            dist = self._point_to_segment_dist(x, y, x1, y1, x2, y2)
            if dist < min_dist:
                min_dist = dist

        return "road" if min_dist <= self.road_width * 0.5 else "grass"

    def get_nearest_point(self, x, y):
        """Mengembalikan titik terdekat pada garis tengah lintasan."""
        nearest_point = self.waypoints[0]
        min_dist = float("inf")
        n = len(self.waypoints)

        for i in range(n):
            x1, y1 = self.waypoints[i]
            x2, y2 = self.waypoints[(i + 1) % n]
            dx, dy = x2 - x1, y2 - y1
            if dx == 0 and dy == 0:
                point = (x1, y1)
            else:
                t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
                point = (x1 + t * dx, y1 + t * dy)

            dist = math.hypot(x - point[0], y - point[1])
            if dist < min_dist:
                min_dist = dist
                nearest_point = point

        return nearest_point

    @staticmethod
    def _point_to_segment_dist(px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        proj_x = x1 + t * dx
        proj_y = y1 + t * dy
        return math.hypot(px - proj_x, py - proj_y)

    def draw(self, screen, cam_x, cam_y):
        # Latar belakang rumput
        screen.fill((58, 145, 58))

        # Gambar petak rumput sederhana agar terasa seperti grid top-down
        tile_size = 64
        start_x = -(int(cam_x) % tile_size)
        start_y = -(int(cam_y) % tile_size)
        for gx in range(start_x, screen.get_width(), tile_size):
            for gy in range(start_y, screen.get_height(), tile_size):
                pygame.draw.rect(
                    screen, (50, 130, 50), (gx, gy, tile_size, tile_size), 1
                )

        # Gambar aspal lintasan & curb
        pts = [(wx - cam_x, wy - cam_y) for wx, wy in self.waypoints]
        if len(pts) >= 2:
            pygame.draw.lines(
                screen, (210, 55, 55), True, pts, self.road_width + 16
            )
            pygame.draw.lines(
                screen, (85, 90, 98), True, pts, self.road_width
            )
            pygame.draw.lines(
                screen, (220, 220, 220), True, pts, 3
            )

        # Gambar garis start/finish di waypoint 0
        sx, sy = self.waypoints[0]
        pygame.draw.circle(screen, (255, 255, 255), (int(sx - cam_x), int(sy - cam_y)), 10, 2)

    def draw_minimap(self, screen, cars, top_left=(20, 75), size=140):
        xs = [p[0] for p in self.waypoints]
        ys = [p[1] for p in self.waypoints]
        min_x, max_x = min(xs) - 200, max(xs) + 200
        min_y, max_y = min(ys) - 200, max(ys) + 200
        span = max(max_x - min_x, max_y - min_y, 1)
        scale = (size - 20) / span

        ox, oy = top_left
        pygame.draw.rect(screen, (20, 24, 28), (ox, oy, size, size), border_radius=8)
        pygame.draw.rect(screen, (120, 130, 140), (ox, oy, size, size), 2, border_radius=8)

        def to_mini(x, y):
            return (
                ox + 10 + (x - min_x) * scale,
                oy + 10 + (y - min_y) * scale,
            )

        mini_pts = [to_mini(x, y) for x, y in self.waypoints]
        if len(mini_pts) >= 2:
            pygame.draw.lines(screen, (160, 165, 170), True, mini_pts, 4)

        for car in cars:
            mx, my = to_mini(car.x, car.y)
            pygame.draw.circle(screen, car.color, (int(mx), int(my)), 4)