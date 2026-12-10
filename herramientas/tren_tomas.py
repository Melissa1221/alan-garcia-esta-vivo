"""Dibuja el frente del tren Tomas (tren con cara) y lo guarda como sprite."""
import pygame

pygame.init()
img = pygame.Surface((430, 446), pygame.SRCALPHA)
AZUL, NEGRO, GRIS, ROJO = (40, 90, 200), (30, 30, 35), (205, 205, 210), (210, 40, 40)
pygame.draw.rect(img, AZUL, (15, 20, 400, 330), border_radius=40)              # cuerpo
pygame.draw.rect(img, NEGRO, (55, 40, 320, 290), border_radius=150)            # caldera
pygame.draw.circle(img, GRIS, (215, 185), 125)                                 # cara
for x in (170, 260):                                                           # ojos
    pygame.draw.ellipse(img, (255, 255, 255), (x - 24, 135, 48, 56))
    pygame.draw.circle(img, NEGRO, (x + 6, 165), 13)
    pygame.draw.line(img, NEGRO, (x - 26, 122), (x + 22, 116), 7)              # cejas
pygame.draw.arc(img, NEGRO, (150, 170, 130, 90), 3.5, 5.9, 8)                  # sonrisa
pygame.draw.rect(img, ROJO, (0, 350, 430, 50), border_radius=8)               # parachoques
pygame.draw.rect(img, (250, 210, 40), (150, 358, 130, 34), border_radius=6)    # placa
fuente = pygame.font.SysFont("arial", 28, bold=True)
texto = fuente.render("TOMÁS", True, NEGRO)
img.blit(texto, texto.get_rect(center=(215, 376)))
for x in (40, 390):
    pygame.draw.circle(img, (60, 60, 65), (x, 375), 22)                        # topes
pygame.draw.rect(img, (60, 60, 65), (40, 400, 350, 46))                        # ruedas
pygame.image.save(img, "arte/sprites/tren_tomas.png")
