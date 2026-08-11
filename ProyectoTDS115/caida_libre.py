"""
caida_libre.py — Simulación de Caída Libre con rebotes
TDS115 · Física Computacional
y(t) = h₀ − ½·g·t²
"""

import pygame
import sys
import math

from tema import C, cargar_fuentes, draw_bg, draw_panel, draw_button

# ══════════════════════════════════════════════
#  CONFIGURACIÓN
# ══════════════════════════════════════════════
W, H = 980, 640
FPS = 60
BOUNCE_COEF = 0.55
MAX_BOUNCES = 6

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("TDS115 · Caída Libre")
clock = pygame.time.Clock()
F = cargar_fuentes()

# Layout
SIM_X, SIM_Y, SIM_W, SIM_H = 18, 58, 570, 566
PANEL_X = SIM_X + SIM_W + 16
PANEL_W = W - PANEL_X - 18
SIM_RECT   = pygame.Rect(SIM_X, SIM_Y, SIM_W, SIM_H)
PANEL_RECT = pygame.Rect(PANEL_X, SIM_Y, PANEL_W, SIM_H)
GROUND_Y   = SIM_RECT.bottom - 22
OBJ_X      = SIM_RECT.centerx

# ══════════════════════════════════════════════
#  INPUT FIELD
# ══════════════════════════════════════════════
class InputField:
    def __init__(self, x, y, w, h, label, default, unit=""):
        self.rect    = pygame.Rect(x, y, w, h)
        self.label   = label
        self.unit    = unit
        self.text    = default
        self.active  = False
        self.error   = False
        self._ct     = 0.0
        self._cv     = True

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            self.error  = False
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.unicode in "0123456789.":
                self.text += event.unicode

    def get_value(self):
        try:
            v = float(self.text)
            self.error = False
            return v
        except ValueError:
            self.error = True
            return None

    def draw(self, surf, dt):
        self._ct += dt
        if self._ct > 0.5:
            self._ct = 0; self._cv = not self._cv

        bc = C["accent"] if self.active else (C["accent5"] if self.error else C["border"])
        lbl = F["xs"].render(self.label, True, C["text2"])
        surf.blit(lbl, (self.rect.x, self.rect.y - 18))
        pygame.draw.rect(surf, C["bg3"],   self.rect, border_radius=7)
        pygame.draw.rect(surf, bc,         self.rect, 1, border_radius=7)
        disp  = self.text if self.text else ""
        color = C["text"] if self.text else C["text3"]
        ts = F["md"].render(disp, True, color)
        surf.blit(ts, (self.rect.x+10, self.rect.centery - ts.get_height()//2))
        if self.active and self._cv:
            cx = self.rect.x + 10 + ts.get_width() + 2
            pygame.draw.line(surf, C["accent"],
                             (cx, self.rect.y+6), (cx, self.rect.bottom-6), 1)
        if self.unit:
            u = F["xs"].render(self.unit, True, C["text2"])
            surf.blit(u, (self.rect.right+6, self.rect.centery - u.get_height()//2))


# ══════════════════════════════════════════════
#  BOTÓN SIMPLE
# ══════════════════════════════════════════════
class Btn:
    def __init__(self, x, y, w, h, text, color):
        self.rect    = pygame.Rect(x, y, w, h)
        self.text    = text
        self.color   = color
        self.hovered = False
        self.pressed = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos):
                self.pressed = True; return True
        if event.type == pygame.MOUSEBUTTONUP:
            self.pressed = False
        return False

    def draw(self, surf):
        draw_button(surf, self.rect, self.text, self.color, self.hovered, F, self.pressed)


# ══════════════════════════════════════════════
#  ESTADO
# ══════════════════════════════════════════════
STATE = "menu"

px_menu   = PANEL_X + 20
py_menu   = SIM_Y + 56

fields = [
    InputField(px_menu, py_menu,      PANEL_W-40, 38, "Altura inicial  h₀", "100", "m"),
    InputField(px_menu, py_menu+90,   PANEL_W-40, 38, "Gravedad  g",        "9.8", "m/s²"),
]

btn_start  = Btn(px_menu, py_menu+200, PANEL_W-40, 44, "INICIAR",    C["accent2"])
btn_reset  = Btn(px_menu, PANEL_RECT.bottom-58, PANEL_W-40, 44, "REINICIAR", C["accent5"])

sim_h0 = 100.0; sim_g = 9.8
sim_t = sim_y = sim_v = 0.0
sim_bounce = 0; sim_running = sim_done = False
sim_trail = []
error_msg = ""


def pixels_y(h, h0):
    usable = GROUND_Y - SIM_RECT.top - 30
    scale  = usable / max(h0, 1)
    return int(GROUND_Y - h * scale)


def start_sim():
    global sim_h0, sim_g, sim_t, sim_y, sim_v
    global sim_bounce, sim_running, sim_done, sim_trail, error_msg, STATE
    h0 = fields[0].get_value()
    g  = fields[1].get_value()
    if h0 is None or g is None or h0 <= 0 or g <= 0:
        error_msg = "⚠  Valores inválidos."
        return
    error_msg = ""
    sim_h0 = h0; sim_g = g
    sim_t = 0.0; sim_y = h0; sim_v = 0.0
    sim_bounce = 0; sim_running = True; sim_done = False
    sim_trail = []; STATE = "sim"


# ══════════════════════════════════════════════
#  DIBUJO AUXILIAR
# ══════════════════════════════════════════════
def draw_grid(surf, rect):
    step = 42
    for x in range(rect.left, rect.right, step):
        pygame.draw.line(surf, (18, 24, 40), (x, rect.top), (x, rect.bottom))
    for y in range(rect.top, rect.bottom, step):
        pygame.draw.line(surf, (18, 24, 40), (rect.left, y), (rect.right, y))


def draw_ball(surf, cx, cy, radius=18):
    sh = pygame.Surface((radius*4, radius*2), pygame.SRCALPHA)
    pygame.draw.ellipse(sh, (0,0,0,60), sh.get_rect())
    surf.blit(sh, (cx-radius*2, cy+radius-6))
    pygame.draw.circle(surf, C["accent2"], (cx, cy), radius)
    pygame.draw.circle(surf, C["text"],    (cx-radius//3, cy-radius//3), radius//4)


def stat_row(surf, x, y, label, value, unit, color):
    lb = F["xs"].render(label, True, C["text2"])
    vl = F["lg"].render(value, True, color)
    un = F["xs"].render(unit,  True, C["text2"])
    surf.blit(lb, (x, y))
    surf.blit(vl, (x, y+16))
    surf.blit(un, (x + vl.get_width() + 5, y+22))


# ══════════════════════════════════════════════
#  LOOP
# ══════════════════════════════════════════════
running = True
while running:
    dt = clock.tick(FPS) / 1000.0

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            pygame.quit(); sys.exit()
        if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            pygame.quit(); sys.exit()

        if STATE == "menu":
            for f in fields: f.handle_event(event)
            if btn_start.handle_event(event): start_sim()
        elif STATE == "sim":
            if btn_reset.handle_event(event):
                STATE = "menu"; sim_running = False

    # Física
    if STATE == "sim" and sim_running and not sim_done:
        sim_t += dt
        sim_v += sim_g * dt
        sim_y -= sim_v * dt
        if sim_y <= 0:
            sim_y = 0; sim_v = -sim_v * BOUNCE_COEF; sim_bounce += 1
            if sim_bounce >= MAX_BOUNCES or abs(sim_v) < 0.4:
                sim_done = True; sim_running = False; sim_v = 0.0

    # ── Dibujo ──────────────────────────────────
    draw_bg(screen, W, H)

    # Encabezado
    title = F["xl"].render("Caída Libre", True, C["accent2"])
    screen.blit(title, (W//2 - title.get_width()//2, 10))
    eq = F["sm"].render("y(t) = h₀ − ½·g·t²     v(t) = g·t", True, C["text2"])
    screen.blit(eq, (W//2 - eq.get_width()//2, 44))

    # Área sim
    pygame.draw.rect(screen, C["bg_sim"], SIM_RECT, border_radius=10)
    draw_grid(screen, SIM_RECT)
    pygame.draw.rect(screen, C["border"], SIM_RECT, 1, border_radius=10)

    if STATE == "menu":
        # Panel de parámetros
        draw_panel(screen, PANEL_RECT, "  PARÁMETROS DE ENTRADA", F)

        for f in fields: f.draw(screen, dt)

        # Ecuaciones decorativas
        eq1 = F["md"].render("v = g · t", True, C["accent3"])
        eq2 = F["md"].render("y = h₀ − ½·g·t²", True, C["accent2"])
        screen.blit(eq1, (px_menu, py_menu + 148))
        screen.blit(eq2, (px_menu, py_menu + 168))

        if error_msg:
            em = F["sm"].render(error_msg, True, C["accent5"])
            screen.blit(em, (px_menu, py_menu + 192))

        btn_start.draw(screen)

        note = F["xs"].render(f"Coef. de restitución = {BOUNCE_COEF}   |   Máx. rebotes = {MAX_BOUNCES}", True, C["text3"])
        screen.blit(note, (px_menu, PANEL_RECT.bottom - 26))

        # Vista previa en área sim
        prev = F["md"].render("Vista previa — configure y presione INICIAR", True, C["text3"])
        screen.blit(prev, (SIM_RECT.centerx - prev.get_width()//2,
                            SIM_RECT.centery - 12))

    elif STATE == "sim":
        # Suelo
        pygame.draw.line(screen, C["accent2"],
                         (SIM_RECT.left+10, GROUND_Y), (SIM_RECT.right-10, GROUND_Y), 2)
        gl = F["xs"].render("suelo  y = 0", True, C["text2"])
        screen.blit(gl, (SIM_RECT.left+14, GROUND_Y+5))

        # Línea altura inicial
        top_y = pixels_y(sim_h0, sim_h0)
        pygame.draw.line(screen, C["border"],
                         (SIM_RECT.left+10, top_y), (SIM_RECT.right-10, top_y), 1)
        hl = F["xs"].render(f"h₀ = {sim_h0:.1f} m", True, C["text3"])
        screen.blit(hl, (SIM_RECT.left+14, top_y-16))

        # Estela
        ball_cy = pixels_y(sim_y, sim_h0)
        sim_trail.append((OBJ_X, ball_cy))
        if len(sim_trail) > 70: sim_trail.pop(0)
        for i, (tx, ty) in enumerate(sim_trail):
            al = int(180 * i / len(sim_trail))
            r2 = max(2, int(6 * i / len(sim_trail)))
            s2 = pygame.Surface((r2*2, r2*2), pygame.SRCALPHA)
            pygame.draw.circle(s2, (*C["accent2"], al), (r2, r2), r2)
            screen.blit(s2, (tx-r2, ty-r2))

        draw_ball(screen, OBJ_X, ball_cy)

        # Regla vertical
        for mark in range(0, int(sim_h0)+1, max(1, int(sim_h0//8))):
            my = pixels_y(mark, sim_h0)
            pygame.draw.line(screen, C["text3"],
                             (SIM_RECT.left+10, my), (SIM_RECT.left+20, my), 1)
            ml = F["xs"].render(f"{mark}m", True, C["text3"])
            screen.blit(ml, (SIM_RECT.left+22, my-7))

        # Panel de telemetría
        draw_panel(screen, PANEL_RECT, "  TELEMETRÍA EN TIEMPO REAL", F)
        px, py2 = PANEL_X+20, SIM_Y+56

        # Params fijos
        screen.blit(F["xs"].render("── Parámetros ──", True, C["text3"]), (px, py2))
        py2 += 22
        stat_row(screen, px,       py2, "Altura inicial", f"{sim_h0:.2f}", "m",     C["text"])
        stat_row(screen, px+140,   py2, "Gravedad",       f"{sim_g:.2f}",  "m/s²",  C["text"])
        py2 += 60

        pygame.draw.line(screen, C["border"], (PANEL_X+10, py2), (PANEL_RECT.right-10, py2))
        py2 += 12
        screen.blit(F["xs"].render("── Variables ──", True, C["text3"]), (px, py2))
        py2 += 22

        stat_row(screen, px, py2, "Tiempo",    f"{sim_t:.2f}", "s",    C["accent"])
        py2 += 60
        stat_row(screen, px, py2, "Velocidad", f"{abs(sim_v):.2f}", "m/s", C["accent3"])
        py2 += 60
        stat_row(screen, px, py2, "Posición y",f"{sim_y:.2f}", "m",   C["accent2"])
        py2 += 60
        stat_row(screen, px, py2, "Rebotes",   str(sim_bounce), "",   C["text2"])
        py2 += 50

        pygame.draw.line(screen, C["border"], (PANEL_X+10, py2), (PANEL_RECT.right-10, py2))
        py2 += 12
        screen.blit(F["xs"].render("── Ecuaciones activas ──", True, C["text3"]), (px, py2))
        py2 += 22
        ev = F["sm"].render(f"v = {sim_g:.1f} × {sim_t:.2f} = {abs(sim_v):.2f} m/s", True, C["accent3"])
        ey = F["sm"].render(f"y = {sim_h0:.1f} − ½·{sim_g:.1f}·{sim_t:.2f}² = {sim_y:.2f} m", True, C["accent2"])
        screen.blit(ev, (px, py2)); py2 += 26
        screen.blit(ey, (px, py2))

        if sim_done:
            done = F["lg"].render("Objeto en reposo", True, C["accent2"])
            screen.blit(done, (PANEL_RECT.centerx - done.get_width()//2,
                                btn_reset.rect.top - 40))

        btn_reset.draw(screen)

    pygame.display.flip()

pygame.quit()
sys.exit()
