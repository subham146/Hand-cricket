import pygame
import math

pygame.init()
screen = pygame.display.set_mode((600, 400))
clock = pygame.time.Clock()

# Load high-quality images
bat_img = pygame.image.load("bat.png").convert_alpha()
ball_img = pygame.image.load("ball.png").convert_alpha()

# Resize if needed
bat_img = pygame.transform.smoothscale(bat_img, (120, 120))
ball_img = pygame.transform.smoothscale(ball_img, (40, 40))

angle = 0
ball_y = 100
up = True

running = True
while running:
    screen.fill((240, 240, 240))

    # Rotate bat
    rotated_bat = pygame.transform.rotate(bat_img, angle)
    bat_rect = rotated_bat.get_rect(center=(200, 250))
    screen.blit(rotated_bat, bat_rect)

    # Animate ball up and down
    if up:
        ball_y -= 1
        if ball_y <= 70:
            up = False
    else:
        ball_y += 1
        if ball_y >= 100:
            up = True

    screen.blit(ball_img, (400, ball_y))

    # Bat swing logic
    angle = (angle + 1) % 45  # swinging effect

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False

    pygame.display.flip()
    clock.tick(60)

pygame.quit()
