"""
Dashboard.py — Pantalla principal del proyecto TDS115
Simulación de Procesos Simbólicos Determinísticos
"""

import pygame
import sys
import subprocess
import random
import math
import os

from tema import C, BTN_COLORS, cargar_fuentes, draw_bg, draw_panel

# ══════════════════════════════════════════════
#  CONFIGURACIÓN
# ══════════════════════════════════════════════
W, H = 1100, 650
pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("TDS115 · Simulación de Procesos Físicos")
clock = pygame.time.Clock()
F = cargar_fuentes()

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

# ══════════════════════════════════════════════
#  PARTÍCULAS DE FONDO
# ══════════════════════════════════════════════
class Particle:
    def __init__(self):
        self.reset()

    def reset(self):
        self.x     = random.randint(0, W)
        self.y     = random.randint(0, H)
        self.vx    = random.uniform(-0.4, 0.4)
        self.vy    = random.uniform(-0.8, -0.2)
        self.r     = random.randint(1, 3)
        self.life  = random.uniform(0.4, 1.0)
        self.color = random.choice([C["accent"], C["accent4"], C["accent2"]])

    def update(self, dt):
        self.x    += self.vx
        self.y    += self.vy
        self.life -= dt * 0.3
        if self.y < -10 or self.life <= 0:
            self.reset(); self.y = H + 5

    def draw(self, surf):
        a = int(self.life * 180)
        s = pygame.Surface((self.r*2+1, self.r*2+1), pygame.SRCALPHA)
        pygame.draw.circle(s, (*self.color, a), (self.r, self.r), self.r)
        surf.blit(s, (int(self.x)-self.r, int(self.y)-self.r))

particles = [Particle() for _ in range(90)]

# ══════════════════════════════════════════════
#  BOTONES DE SIMULACIÓN
# ══════════════════════════════════════════════
class SimButton:
    def __init__(self, x, y, w, h, title, subtitle, icon, color, script):
        self.rect     = pygame.Rect(x, y, w, h)
        self.title    = title
        self.subtitle = subtitle
        self.icon     = icon
        self.color    = color
        self.script   = os.path.join(BASE_DIR, script)
        self.hovered  = False
        self.pressed  = False
        self.anim     = 0.0

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.pressed = True
        if event.type == pygame.MOUSEBUTTONUP:
            if self.pressed and self.rect.collidepoint(event.pos):
                try:
                    subprocess.Popen([sys.executable, self.script])
                except Exception as e:
                    print(f"[ERROR] {self.script}: {e}")
            self.pressed = False

    def update(self, dt):
        self.anim = min(1.0, self.anim + dt*6) if self.hovered else max(0.0, self.anim - dt*6)

    def draw(self, surf):
        t = self.anim
        r, g, b = self.color

        # Sombra
        sh = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
        pygame.draw.rect(sh, (0,0,0,70), sh.get_rect(), border_radius=16)
        surf.blit(sh, (self.rect.x+4, self.rect.y+5))

        # Fondo
        bg = tuple(int(C["bg2"][i] + (self.color[i]-C["bg2"][i]) * t * 0.22) for i in range(3))
        pygame.draw.rect(surf, bg, self.rect, border_radius=16)

        # Borde
        bc = tuple(int(C["border"][i] + (self.color[i]-C["border"][i]) * t) for i in range(3))
        pygame.draw.rect(surf, bc, self.rect, 2, border_radius=16)

        # Barra lateral de color
        pygame.draw.rect(surf, self.color,
                         pygame.Rect(self.rect.x, self.rect.y+16, 5, self.rect.h-32),
                         border_radius=4)

        # Ícono
        ico = F["xl"].render(self.icon, True, self.color)
        surf.blit(ico, (self.rect.x+26, self.rect.centery - ico.get_height()//2))

        # Textos
        tx = self.rect.x + 96
        ti = F["lg"].render(self.title, True, C["text"])
        sb = F["sm"].render(self.subtitle, True, C["text2"])
        surf.blit(ti, (tx, self.rect.centery - 22))
        surf.blit(sb, (tx, self.rect.centery +  8))

        # Flecha
        ar = F["lg"].render("→", True, bc)
        surf.blit(ar, (self.rect.right - 48, self.rect.centery - ar.get_height()//2))

        if self.pressed:
            ov = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
            pygame.draw.rect(ov, (0,0,0,60), ov.get_rect(), border_radius=16)
            surf.blit(ov, self.rect.topleft)


BW, BH = 560, 100
CX = W//2 - BW//2

buttons = [
    SimButton(CX, 220, BW, BH,
              "Movimiento Rectilíneo Uniforme",
              "x(t) = x\u2080 + v\u00b7t   |   velocidad constante",
              "\u2192", BTN_COLORS["mru"], "mru.py"),
    SimButton(CX, 345, BW, BH,
              "Ca\u00edda Libre",
              "y(t) = h\u2080 \u2212 \u00bd\u00b7g\u00b7t\u00b2   |   acel. gravitacional",
              "\u2193", BTN_COLORS["caida"], "caida_libre.py"),
    SimButton(CX, 470, BW, BH,
              "Tiro Parab\u00f3lico",
              "x = v\u2080cos\u03b8\u00b7t     y = v\u2080sin\u03b8\u00b7t \u2212 \u00bd\u00b7g\u00b7t\u00b2",
              "\u2192", BTN_COLORS["parabolico"], "tiro_parabolico.py"),
]

# ══════════════════════════════════════════════
#  ENCABEZADO Y PIE DE PÁGINA
# ══════════════════════════════════════════════
title_time = 0.0

def draw_header(surf, t):
    badge = F["xs"].render("T\u00c9CNICAS DE SIMULACI\u00d3N  \u00b7  TDS115", True, C["text2"])
    bx = W//2 - badge.get_width()//2
    pygame.draw.rect(surf, C["bg3"],
                     pygame.Rect(bx-14, 28, badge.get_width()+28, 22), border_radius=11)
    pygame.draw.rect(surf, C["border"],
                     pygame.Rect(bx-14, 28, badge.get_width()+28, 22), 1, border_radius=11)
    surf.blit(badge, (bx, 33))

    l1 = F["xxl"].render("Simulaci\u00f3n de Procesos", True, C["text"])
    l2 = F["xxl"].render("F\u00edsicos Determin\u00edsticos", True, C["accent"])
    surf.blit(l1, (W//2 - l1.get_width()//2, 62))
    surf.blit(l2, (W//2 - l2.get_width()//2, 108))

    a = int(150 + 70 * math.sin(t * 2.0))
    sub = F["sm"].render("Selecciona una simulaci\u00f3n para comenzar", True,
                         (C["text2"][0], C["text2"][1], min(255, C["text2"][2]+40)))
    surf.blit(sub, (W//2 - sub.get_width()//2, 168))


def draw_footer(surf):
    ft = F["xs"].render("Universidad  \u00b7  F\u00edsica Computacional  \u00b7  Pygame", True, C["text3"])
    surf.blit(ft, (W//2 - ft.get_width()//2, H-26))
    for i, col in enumerate([BTN_COLORS["mru"], BTN_COLORS["caida"], BTN_COLORS["parabolico"]]):
        pygame.draw.circle(surf, col, (W//2 - 18 + i*18, H-12), 4)


# ══════════════════════════════════════════════
#  LOOP PRINCIPAL
# ══════════════════════════════════════════════
running = True
while running:
    dt = clock.tick(60) / 1000.0
    title_time += dt

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False
        for b in buttons:
            b.handle_event(event)

    for p in particles: p.update(dt)
    for b in buttons:   b.update(dt)

    draw_bg(screen, W, H)
    for p in particles: p.draw(screen)
    draw_header(screen, title_time)
    for b in buttons:   b.draw(screen)
    draw_footer(screen)

    pygame.display.flip()

pygame.quit()
sys.exit()
