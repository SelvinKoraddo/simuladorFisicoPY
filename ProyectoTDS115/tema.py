"""
tema.py — Paleta y fuentes unificadas para todo el proyecto TDS115
"""
import pygame

# ══════════════════════════════════════════════
#  PALETA GLOBAL
# ══════════════════════════════════════════════
C = {
    # Fondos
    "bg"         : (8,  10,  18),
    "bg2"        : (14, 18,  30),
    "bg3"        : (20, 26,  44),
    "bg_sim"     : (10, 14,  24),

    # Bordes
    "border"     : (38, 48,  82),
    "border_hi"  : (72, 120, 230),

    # Acentos
    "accent"     : (56,  180, 255),   # azul
    "accent2"    : (0,   210, 140),   # verde  (btn_play)
    "accent3"    : (255, 185,  40),   # ambar  (btn_pause)
    "accent4"    : (220,  80, 255),   # violeta
    "accent5"    : (255,  90,  90),   # rojo   (btn_reset / danger)

    # Texto
    "text"       : (215, 225, 255),
    "text2"      : (105, 120, 170),
    "text3"      : (52,  62, 100),

    # Carretera / coche (MRU)
    "road_dark"  : (18,  24,  38),
    "road_line"  : (255, 215,  55),
    "car_body"   : (56,  180, 255),
    "car_glass"  : (155, 215, 255),
    "car_wheel"  : (25,  32,  52),

    # Gráfica (MRU)
    "graph_bg"   : (11,  14,  24),
    "graph_line" : (56,  180, 255),
    "graph_grid" : (26,  32,  56),
}

# Colores botones del dashboard
BTN_COLORS = {
    "mru"        : (56,  180, 255),
    "caida"      : (0,   210, 140),
    "parabolico" : (220,  80, 255),
}

# ══════════════════════════════════════════════
#  FUENTES
# ══════════════════════════════════════════════
def cargar_fuentes():
    try:
        return {
            "xs"  : pygame.font.SysFont("consolas", 12),
            "sm"  : pygame.font.SysFont("consolas", 14),
            "md"  : pygame.font.SysFont("consolas", 18, bold=True),
            "lg"  : pygame.font.SysFont("consolas", 24, bold=True),
            "xl"  : pygame.font.SysFont("consolas", 32, bold=True),
            "xxl" : pygame.font.SysFont("consolas", 40, bold=True),
        }
    except Exception:
        return {
            "xs"  : pygame.font.SysFont(None, 13),
            "sm"  : pygame.font.SysFont(None, 15),
            "md"  : pygame.font.SysFont(None, 19, bold=True),
            "lg"  : pygame.font.SysFont(None, 25, bold=True),
            "xl"  : pygame.font.SysFont(None, 33, bold=True),
            "xxl" : pygame.font.SysFont(None, 41, bold=True),
        }

# ══════════════════════════════════════════════
#  HELPERS REUTILIZABLES
# ══════════════════════════════════════════════
def draw_bg(surface, W, H):
    surface.fill(C["bg"])
    for x in range(0, W, 44):
        pygame.draw.line(surface, (14, 18, 30), (x, 0), (x, H))
    for y in range(0, H, 44):
        pygame.draw.line(surface, (14, 18, 30), (0, y), (W, y))


def draw_panel(surface, rect, title=None, F=None):
    pygame.draw.rect(surface, C["bg2"],    rect, border_radius=12)
    pygame.draw.rect(surface, C["border"], rect, 1, border_radius=12)
    if title and F:
        t = F["md"].render(title, True, C["accent"])
        surface.blit(t, (rect.x + 16, rect.y + 12))
        pygame.draw.line(surface, C["border"],
                         (rect.x + 10, rect.y + 40),
                         (rect.x + rect.w - 10, rect.y + 40))


def draw_button(surface, rect, text, color, hovered, F, pressed=False):
    r, g, b = color
    if pressed:
        r, g, b = max(r-50, 0), max(g-50, 0), max(b-50, 0)
    elif hovered:
        r, g, b = min(r+35, 255), min(g+35, 255), min(b+35, 255)
    pygame.draw.rect(surface, (r, g, b), rect, border_radius=10)
    hi = (min(r+80, 255), min(g+80, 255), min(b+80, 255))
    pygame.draw.rect(surface, hi, rect, 1, border_radius=10)
    lbl = F["md"].render(text, True, C["bg"])
    surface.blit(lbl, (rect.centerx - lbl.get_width()//2,
                        rect.centery - lbl.get_height()//2))
