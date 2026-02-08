import pygame
import math
import random
import sys

# Initialize Pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 1000, 800
FPS = 60
GRAVITY = 0.05
THRUST_POWER = 0.15
ROTATION_SPEED = 3
MAX_LANDING_SPEED = 2.0
MAX_LANDING_ANGLE = 15

# Colors
BLACK = (0, 0, 0)
WHITE = (255, 255, 255)
GRAY = (128, 128, 128)
DARK_GRAY = (64, 64, 64)
RED = (255, 0, 0)
ORANGE = (255, 165, 0)
YELLOW = (255, 255, 0)
GREEN = (0, 255, 0)
BLUE = (100, 150, 255)
CYAN = (0, 255, 255)

class Particle:
    def __init__(self, x, y, vx, vy, color, lifetime):
        self.x = x
        self.y = y
        self.vx = vx
        self.vy = vy
        self.color = color
        self.lifetime = lifetime
        self.max_lifetime = lifetime
        
    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += GRAVITY * 0.5
        self.lifetime -= 1
        
    def draw(self, screen):
        alpha = self.lifetime / self.max_lifetime
        size = int(3 * alpha)
        if size > 0:
            pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), size)

class Lander:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.vx = 0
        self.vy = 0
        self.angle = 0
        self.fuel = 1000
        self.thrust = False
        self.rotate_left = False
        self.rotate_right = False
        self.landed = False
        self.crashed = False
        self.particles = []
        
    def update(self):
        if not self.landed and not self.crashed:
            # Rotation
            if self.rotate_left:
                self.angle -= ROTATION_SPEED
            if self.rotate_right:
                self.angle += ROTATION_SPEED
                
            # Thrust
            if self.thrust and self.fuel > 0:
                rad = math.radians(self.angle)
                self.vx -= THRUST_POWER * math.sin(rad)
                self.vy -= THRUST_POWER * math.cos(rad)
                self.fuel -= 2
                
                # Create exhaust particles
                for _ in range(3):
                    particle_x = self.x + 15 * math.sin(rad)
                    particle_y = self.y + 15 * math.cos(rad)
                    particle_vx = self.vx + (math.sin(rad) * 2) + (random.random() * 2 - 1)
                    particle_vy = self.vy + (math.cos(rad) * 2) + (random.random() * 2 - 1)
                    colors = [ORANGE, YELLOW, RED]
                    self.particles.append(Particle(
                        particle_x, particle_y, 
                        particle_vx, particle_vy,
                        colors[_ % 3], 20
                    ))
            
            # Apply gravity
            self.vy += GRAVITY
            
            # Update position
            self.x += self.vx
            self.y += self.vy
            
        # Update particles
        self.particles = [p for p in self.particles if p.lifetime > 0]
        for particle in self.particles:
            particle.update()
            
    def draw(self, screen):
        # Draw particles first (behind lander)
        for particle in self.particles:
            particle.draw(screen)
            
        # Draw lander body
        rad = math.radians(self.angle)
        cos_a = math.cos(rad)
        sin_a = math.sin(rad)
        
        # Main body (capsule)
        points = [
            (-10, -15), (10, -15), (15, 5), (-15, 5)
        ]
        rotated_points = []
        for px, py in points:
            rx = px * cos_a - py * sin_a + self.x
            ry = px * sin_a + py * cos_a + self.y
            rotated_points.append((rx, ry))
        pygame.draw.polygon(screen, GRAY, rotated_points)
        pygame.draw.polygon(screen, WHITE, rotated_points, 2)
        
        # Landing legs
        leg_points = [
            [(-10, 5), (-20, 15)],
            [(10, 5), (20, 15)]
        ]
        for leg in leg_points:
            rotated_leg = []
            for px, py in leg:
                rx = px * cos_a - py * sin_a + self.x
                ry = px * sin_a + py * cos_a + self.y
                rotated_leg.append((rx, ry))
            pygame.draw.line(screen, YELLOW, rotated_leg[0], rotated_leg[1], 3)
        
        # Thrust flame
        if self.thrust and self.fuel > 0 and not self.landed and not self.crashed:
            flame_length = 15 + math.sin(pygame.time.get_ticks() * 0.01) * 5
            flame_points = [
                (-5, 5), (5, 5), (0, 5 + flame_length)
            ]
            rotated_flame = []
            for px, py in flame_points:
                rx = px * cos_a - py * sin_a + self.x
                ry = px * sin_a + py * cos_a + self.y
                rotated_flame.append((rx, ry))
            pygame.draw.polygon(screen, ORANGE, rotated_flame)
            inner_flame = [(rotated_flame[0][0] + rotated_flame[1][0]) / 2,
                          (rotated_flame[0][1] + rotated_flame[1][1]) / 2]
            pygame.draw.polygon(screen, YELLOW, [
                rotated_flame[0], rotated_flame[1], 
                (inner_flame[0], inner_flame[1] + flame_length * 0.6)
            ])

class Terrain:
    def __init__(self):
        self.points = []
        self.landing_zones = []
        self.generate_terrain()
        
    def generate_terrain(self):
        # Start with base height
        base_height = HEIGHT - 150
        
        # Create terrain points
        num_points = 100
        self.points = []
        
        for i in range(num_points + 1):
            x = (WIDTH / num_points) * i
            
            # Create varied terrain with mountains and valleys
            height_variation = 0
            
            # Add multiple sine waves for natural looking terrain
            height_variation += math.sin(i * 0.3) * 40
            height_variation += math.sin(i * 0.15) * 60
            height_variation += math.sin(i * 0.05) * 30
            
            # Add some randomness
            height_variation += random.uniform(-15, 15)
            
            # Create a crater around x = 700
            crater_center = 700
            crater_width = 150
            dist_from_crater = abs(x - crater_center)
            if dist_from_crater < crater_width:
                # Parabolic crater shape
                crater_depth = 80 * (1 - (dist_from_crater / crater_width) ** 2)
                height_variation += crater_depth
            
            y = base_height + height_variation
            self.points.append((x, y))
        
        # Find flat landing zones
        self.find_landing_zones()
    
    def find_landing_zones(self):
        self.landing_zones = []
        min_landing_width = 50
        max_slope = 3  # Maximum height difference for landing zone
        
        i = 0
        while i < len(self.points) - 5:
            # Check if next few points are relatively flat
            start_y = self.points[i][1]
            is_flat = True
            flat_length = 0
            
            for j in range(i, min(i + 10, len(self.points))):
                if abs(self.points[j][1] - start_y) > max_slope:
                    is_flat = False
                    break
                flat_length = self.points[j][0] - self.points[i][0]
            
            if is_flat and flat_length >= min_landing_width:
                # Found a landing zone
                self.landing_zones.append({
                    'start_x': self.points[i][0],
                    'end_x': self.points[i][0] + flat_length,
                    'y': start_y,
                    'points': int(1000 - abs(start_y - (HEIGHT - 150)) * 2)  # Score based on difficulty
                })
                i += 10
            else:
                i += 1
    
    def draw(self, screen):
        # Draw the moon surface
        if len(self.points) > 1:
            pygame.draw.polygon(screen, DARK_GRAY, 
                              self.points + [(WIDTH, HEIGHT), (0, HEIGHT)])
            pygame.draw.lines(screen, GRAY, False, self.points, 2)
        
        # Highlight landing zones
        for zone in self.landing_zones:
            # Draw landing zone in green
            pygame.draw.line(screen, GREEN, 
                           (zone['start_x'], zone['y']), 
                           (zone['end_x'], zone['y']), 4)
            
            # Draw point indicator
            font = pygame.font.Font(None, 20)
            text = font.render(f"{zone['points']} pts", True, CYAN)
            mid_x = (zone['start_x'] + zone['end_x']) / 2
            screen.blit(text, (mid_x - text.get_width() // 2, zone['y'] - 25))
    
    def get_height_at_x(self, x):
        # Get terrain height at specific x coordinate
        if x <= 0:
            return self.points[0][1]
        if x >= WIDTH:
            return self.points[-1][1]
        
        # Find the two points that x is between
        for i in range(len(self.points) - 1):
            if self.points[i][0] <= x <= self.points[i + 1][0]:
                # Linear interpolation
                x1, y1 = self.points[i]
                x2, y2 = self.points[i + 1]
                t = (x - x1) / (x2 - x1)
                return y1 + (y2 - y1) * t
        
        return self.points[-1][1]
    
    def check_landing(self, lander_x, lander_y, lander_angle, lander_speed):
        # Check if lander is on a landing zone
        terrain_height = self.get_height_at_x(lander_x)
        
        # Check if touching terrain
        if lander_y + 15 >= terrain_height:
            # Check if on a designated landing zone
            for zone in self.landing_zones:
                if (zone['start_x'] <= lander_x <= zone['end_x'] and
                    abs(lander_y + 15 - zone['y']) < 5):
                    
                    # Check landing conditions
                    if lander_speed < MAX_LANDING_SPEED and abs(lander_angle) < MAX_LANDING_ANGLE:
                        return 'landed', zone['points']
                    else:
                        return 'crashed', 0
            
            # Not on landing zone = crash
            return 'crashed', 0
        
        return 'flying', 0

class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Lunar Lander")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 36)
        self.small_font = pygame.font.Font(None, 24)
        self.reset_game()
        
    def reset_game(self):
        self.lander = Lander(WIDTH // 2, 50)
        self.terrain = Terrain()
        self.score = 0
        self.game_over = False
        self.message = ""
        self.stars = [(random.random() * WIDTH, random.random() * HEIGHT) 
                     for _ in range(100)]
        
    def check_landing(self):
        speed = math.sqrt(self.lander.vx**2 + self.lander.vy**2)
        status, points = self.terrain.check_landing(
            self.lander.x, self.lander.y, 
            self.lander.angle, speed
        )
        
        if status == 'landed':
            self.lander.landed = True
            self.score += points
            bonus = int((MAX_LANDING_SPEED - speed) * 100)
            self.score += bonus
            fuel_bonus = int(self.lander.fuel)
            self.score += fuel_bonus
            self.message = f"Perfect Landing! +{points + bonus + fuel_bonus} points"
            # Create celebration particles
            for _ in range(30):
                self.lander.particles.append(Particle(
                    self.lander.x + (random.random() * 40 - 20),
                    self.lander.y,
                    random.random() * 4 - 2,
                    -random.random() * 5,
                    [GREEN, CYAN, YELLOW][_ % 3],
                    40
                ))
            self.game_over = True
        elif status == 'crashed':
            self.lander.crashed = True
            self.message = "Crashed! Too fast, wrong angle, or not on landing zone!"
            # Create crash particles
            for _ in range(50):
                self.lander.particles.append(Particle(
                    self.lander.x,
                    self.lander.y,
                    random.random() * 8 - 4,
                    -random.random() * 8,
                    [RED, ORANGE, YELLOW][_ % 3],
                    60
                ))
            self.game_over = True
            
        # Check if out of bounds
        if self.lander.x < 0 or self.lander.x > WIDTH or self.lander.y > HEIGHT:
            if not self.game_over:
                self.lander.crashed = True
                self.message = "Lost in space!"
                self.game_over = True
            
    def run(self):
        running = True
        while running:
            self.clock.tick(FPS)
            
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_SPACE:
                        self.lander.thrust = True
                    elif event.key == pygame.K_LEFT:
                        self.lander.rotate_left = True
                    elif event.key == pygame.K_RIGHT:
                        self.lander.rotate_right = True
                    elif event.key == pygame.K_r and self.game_over:
                        self.reset_game()
                elif event.type == pygame.KEYUP:
                    if event.key == pygame.K_SPACE:
                        self.lander.thrust = False
                    elif event.key == pygame.K_LEFT:
                        self.lander.rotate_left = False
                    elif event.key == pygame.K_RIGHT:
                        self.lander.rotate_right = False
                        
            if not self.game_over:
                self.lander.update()
                self.check_landing()
            else:
                # Still update particles for visual effect
                self.lander.particles = [p for p in self.lander.particles if p.lifetime > 0]
                for particle in self.lander.particles:
                    particle.update()
                
            self.draw()
            
        pygame.quit()
        sys.exit()
        
    def draw(self):
        # Background (space)
        self.screen.fill(BLACK)
        
        # Stars
        for star in self.stars:
            brightness = 150 + int(50 * math.sin(pygame.time.get_ticks() * 0.001 + star[0]))
            pygame.draw.circle(self.screen, (brightness, brightness, brightness), 
                             (int(star[0]), int(star[1])), 1)
        
        # Moon terrain
        self.terrain.draw(self.screen)
            
        # Lander
        self.lander.draw(self.screen)
        
        # HUD
        fuel_text = self.small_font.render(f"Fuel: {int(self.lander.fuel)}", True, WHITE)
        self.screen.blit(fuel_text, (10, 10))
        
        speed = math.sqrt(self.lander.vx**2 + self.lander.vy**2)
        speed_text = self.small_font.render(f"Speed: {speed:.1f}", True, WHITE)
        self.screen.blit(speed_text, (10, 35))
        
        terrain_height = self.terrain.get_height_at_x(self.lander.x)
        altitude = terrain_height - self.lander.y
        alt_text = self.small_font.render(f"Altitude: {int(altitude)}", True, WHITE)
        self.screen.blit(alt_text, (10, 60))
        
        angle_text = self.small_font.render(f"Angle: {int(self.lander.angle)}°", True, WHITE)
        self.screen.blit(angle_text, (10, 85))
        
        score_text = self.font.render(f"Score: {self.score}", True, CYAN)
        self.screen.blit(score_text, (WIDTH - 200, 10))
        
        # Controls
        controls = [
            "SPACE - Thrust",
            "LEFT/RIGHT - Rotate",
        ]
        y_offset = HEIGHT - 100
        for control in controls:
            text = self.small_font.render(control, True, GRAY)
            self.screen.blit(text, (10, y_offset))
            y_offset += 25
            
        # Speed indicator
        color = GREEN if speed < MAX_LANDING_SPEED else RED
        pygame.draw.circle(self.screen, color, (WIDTH - 50, 60), 10)
        
        # Angle indicator
        angle_color = GREEN if abs(self.lander.angle) < MAX_LANDING_ANGLE else RED
        pygame.draw.circle(self.screen, angle_color, (WIDTH - 50, 90), 10)
        
        # Game over message
        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT))
            overlay.set_alpha(128)
            overlay.fill(BLACK)
            self.screen.blit(overlay, (0, 0))
            
            msg_text = self.font.render(self.message, True, 
                                       GREEN if self.lander.landed else RED)
            self.screen.blit(msg_text, 
                           (WIDTH // 2 - msg_text.get_width() // 2, HEIGHT // 2 - 50))
            
            score_msg = self.font.render(f"Final Score: {self.score}", True, CYAN)
            self.screen.blit(score_msg,
                           (WIDTH // 2 - score_msg.get_width() // 2, HEIGHT // 2))
            
            restart_text = self.small_font.render("Press R to restart", True, WHITE)
            self.screen.blit(restart_text,
                           (WIDTH // 2 - restart_text.get_width() // 2, HEIGHT // 2 + 50))
        
        pygame.display.flip()

if __name__ == "__main__":
    game = Game()
    game.run()
