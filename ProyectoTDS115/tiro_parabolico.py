"""
tiro_parabolico.py — Simulador de Tiro Parabólico
TDS115 · Física Computacional
x = v₀cosθ·t     y = v₀sinθ·t − ½·g·t²
"""

import pygame
import sys
import math

from tema import C, cargar_fuentes, draw_bg, draw_panel, draw_button

# ══════════════════════════════════════════════
#  CONFIGURACIÓN
# ══════════════════════════════════════════════
W, H    = 1060, 640
FPS     = 60
PANEL_W = 290

pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption("TDS115 · Tiro Parabólico")
clock = pygame.time.Clock()
F = cargar_fuentes()

SIM_W   = W - PANEL_W - 6
SIM_X   = 0
PANEL_X = SIM_W + 6
SUELO_Y = H - 52
ESCALA  = 5   # px/m

# ══════════════════════════════════════════════
#  INPUT FIELD
# ══════════════════════════════════════════════
class InputField:
    def __init__(self, x, y, w, h, label, default):
        self.rect   = pygame.Rect(x, y, w, h)
        self.label  = label
        self.text   = default
        self.active = False
        self.error  = False
        self._ct    = 0.0; self._cv = True

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos); self.error = False
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE: self.text = self.text[:-1]
            elif event.unicode in "0123456789.": self.text += event.unicode

    def get_value(self):
        try:    return float(self.text) if self.text else None
        except: return None

    def draw(self, surf, dt):
        self._ct += dt
        if self._ct > 0.5: self._ct = 0; self._cv = not self._cv
        bc  = C["accent4"] if self.active else (C["accent5"] if self.error else C["border"])
        lbl = F["xs"].render(self.label, True, C["text2"])
        surf.blit(lbl, (self.rect.x, self.rect.y-18))
        pygame.draw.rect(surf, C["bg3"],   self.rect, border_radius=7)
        pygame.draw.rect(surf, bc,         self.rect, 1, border_radius=7)
        ts = F["md"].render(self.text, True, C["text"] if self.text else C["text3"])
        surf.blit(ts, (self.rect.x+10, self.rect.centery-ts.get_height()//2))
        if self.active and self._cv:
            cx = self.rect.x+10+ts.get_width()+2
            pygame.draw.line(surf, C["accent4"], (cx, self.rect.y+6), (cx, self.rect.bottom-6), 1)


class Btn:
    def __init__(self, x, y, w, h, text, color):
        self.rect    = pygame.Rect(x, y, w, h)
        self.text    = text; self.color = color
        self.hovered = False; self.pressed = False

    def handle_event(self, event):
        if event.type == pygame.MOUSEMOTION:  self.hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN:
            if self.rect.collidepoint(event.pos): self.pressed = True; return True
        if event.type == pygame.MOUSEBUTTONUP: self.pressed = False
        return False

    def draw(self, surf):
        draw_button(surf, self.rect, self.text, self.color, self.hovered, F, self.pressed)


# ══════════════════════════════════════════════
#  INPUTS Y BOTONES
# ══════════════════════════════════════════════
IX = PANEL_X + 18
IW = PANEL_W - 36
IY = 76

inp_vel  = InputField(IX, IY,      IW, 38, "Velocidad inicial  v₀  (m/s)", "35")
inp_ang  = InputField(IX, IY+86,   IW, 38, "Ángulo de lanzamiento  θ  (°)", "45")
inp_grav = InputField(IX, IY+172,  IW, 38, "Gravedad  g  (m/s²)", "9.8")

btn_lanzar    = Btn(IX,      IY+260, IW//2-4, 44, "LANZAR",    C["accent4"])
btn_pausa     = Btn(IX+IW//2+4, IY+260, IW//2-4, 44, "PAUSA", C["accent3"])
btn_reiniciar = Btn(IX,      IY+312, IW,      44, "REINICIAR", C["accent5"])

# ══════════════════════════════════════════════
#  ESTADO
# ══════════════════════════════════════════════
simulando = False; pausado = False; error_msg = ""
tiempo = v0 = angulo_rad = gravedad = 0.0
pos_x = pos_y = vel_actual = altura_max = alcance_max = 0.0
trayectoria = []


def draw_grid(surf):
    step = 44
    for x in range(SIM_X, SIM_X+SIM_W, step):
        pygame.draw.line(surf, (16, 20, 36), (x, 0), (x, H))
    for y in range(0, H, step):
        pygame.draw.line(surf, (16, 20, 36), (SIM_X, y), (SIM_X+SIM_W, y))


def stat_row(surf, x, y, label, value, color):
    lb = F["xs"].render(label, True, C["text2"])
    vl = F["md"].render(value, True, color)
    surf.blit(lb, (x, y)); surf.blit(vl, (x, y+16))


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

        inp_vel.handle_event(event)
        inp_ang.handle_event(event)
        inp_grav.handle_event(event)

        if btn_lanzar.handle_event(event):
            vv = inp_vel.get_value(); va = inp_ang.get_value(); vg = inp_grav.get_value()
            if vv is None or va is None or vg is None or vg <= 0:
                error_msg = "⚠  Completa todos los campos."
                for i in [inp_vel, inp_ang, inp_grav]:
                    if i.get_value() is None: i.error = True
            else:
                error_msg = ""
                v0 = vv; angulo_rad = math.radians(va); gravedad = vg
                altura_max = (v0**2)*(math.sin(angulo_rad)**2)/(2*gravedad)
                alcance_max= (v0**2)*math.sin(2*angulo_rad)/gravedad
                tiempo = 0.0; pos_x = 0.0; pos_y = 0.0
                trayectoria.clear(); simulando = True; pausado = False

        if btn_pausa.handle_event(event) and simulando:
            pausado = not pausado

        if btn_reiniciar.handle_event(event):
            simulando = False; pausado = False; error_msg = ""
            tiempo = pos_x = pos_y = vel_actual = 0.0
            trayectoria.clear()
            inp_vel.text = ""; inp_ang.text = ""; inp_grav.text = ""

    # Física
    if simulando and not pausado:
        tiempo += dt
        pos_x = v0*math.cos(angulo_rad)*tiempo
        pos_y = (v0*math.sin(angulo_rad)*tiempo) - (0.5*gravedad*tiempo**2)
        vx = v0*math.cos(angulo_rad)
        vy = v0*math.sin(angulo_rad) - gravedad*tiempo
        vel_actual = math.sqrt(vx**2+vy**2)
        if pos_y <= 0:
            pos_y = 0; simulando = False

    # ── Dibujo ──────────────────────────────────
    draw_bg(screen, W, H)

    # Área de simulación
    pygame.draw.rect(screen, C["bg_sim"], pygame.Rect(SIM_X, 0, SIM_W, H))
    draw_grid(screen)

    # Suelo
    pygame.draw.line(screen, C["accent4"],
                     (SIM_X, SUELO_Y), (SIM_X+SIM_W, SUELO_Y), 2)
    gl = F["xs"].render("suelo  y = 0", True, C["text2"])
    screen.blit(gl, (SIM_X+12, SUELO_Y+5))

    # Trayectoria
    px_s = int(SIM_X + 50 + pos_x*ESCALA)
    py_s = int(SUELO_Y - pos_y*ESCALA)

    if simulando: trayectoria.append((px_s, py_s))
    if len(trayectoria) > 1:
        pygame.draw.lines(screen, (*C["accent4"], 160)[:3], False, trayectoria, 2)

    # Proyectil
    if simulando or trayectoria:
        pygame.draw.circle(screen, C["accent4"], (px_s, py_s), 9)
        pygame.draw.circle(screen, C["text"],    (px_s-3, py_s-3), 3)

    # Alcance proyectado (línea punteada)
    if alcance_max > 0:
        ax = int(SIM_X + 50 + alcance_max*ESCALA)
        if ax < SIM_X+SIM_W:
            for yy in range(SUELO_Y, 0, -14):
                pygame.draw.line(screen, C["text3"], (ax, yy), (ax, max(0, yy-8)), 1)
            al = F["xs"].render(f"alcance {alcance_max:.1f}m", True, C["text3"])
            screen.blit(al, (ax-al.get_width()//2, SUELO_Y+8))

    # Altura máxima (línea horizontal)
    if altura_max > 0:
        hm_y = int(SUELO_Y - altura_max*ESCALA)
        if hm_y > 0:
            pygame.draw.line(screen, C["text3"], (SIM_X+8, hm_y), (SIM_X+SIM_W-8, hm_y), 1)
            hl2 = F["xs"].render(f"h_max {altura_max:.1f}m", True, C["text3"])
            screen.blit(hl2, (SIM_X+12, hm_y-16))

    # Encabezado flotante en área sim
    title_s = F["xl"].render("Tiro Parabólico", True, C["accent4"])
    screen.blit(title_s, (SIM_X+SIM_W//2 - title_s.get_width()//2, 10))
    eq_s = F["sm"].render("x = v₀cosθ·t     y = v₀sinθ·t − ½·g·t²", True, C["text2"])
    screen.blit(eq_s, (SIM_X+SIM_W//2 - eq_s.get_width()//2, 44))

    # Panel lateral
    draw_panel(screen, pygame.Rect(PANEL_X, 0, PANEL_W, H), "  PARÁMETROS", F)

    # Campos
    inp_vel.draw(screen, dt)
    inp_ang.draw(screen, dt)
    inp_grav.draw(screen, dt)

    if error_msg:
        em = F["sm"].render(error_msg, True, C["accent5"])
        screen.blit(em, (IX, IY+246))

    btn_lanzar.draw(screen)
    btn_pausa.text = "REANUDAR" if pausado else "PAUSA"
    btn_pausa.draw(screen)
    btn_reiniciar.draw(screen)

    # Datos en tiempo real
    dy = IY + 374
    pygame.draw.line(screen, C["border"], (IX, dy-8), (IX+IW, dy-8))
    screen.blit(F["sm"].render("── Datos en tiempo real ──", True, C["text3"]), (IX, dy))
    dy += 24
    stat_row(screen, IX,       dy,    "Tiempo",    f"{tiempo:.2f} s",        C["accent"])
    stat_row(screen, IX+IW//2, dy,    "Velocidad", f"{vel_actual:.2f} m/s",  C["accent3"])
    dy += 56
    stat_row(screen, IX,       dy,    "Posición X", f"{pos_x:.2f} m",  C["accent4"])
    stat_row(screen, IX+IW//2, dy,    "Posición Y", f"{pos_y:.2f} m",  C["accent2"])
    dy += 56

    pygame.draw.line(screen, C["border"], (IX, dy-4), (IX+IW, dy-4))
    screen.blit(F["sm"].render("── Resultados ──", True, C["text3"]), (IX, dy))
    dy += 24
    stat_row(screen, IX,       dy,    "Altura máx.", f"{altura_max:.2f} m",   C["accent2"])
    stat_row(screen, IX+IW//2, dy,    "Alcance",     f"{alcance_max:.2f} m",  C["accent4"])

    if not simulando and trayectoria:
        done = F["md"].render("✓ Simulación completada", True, C["accent2"])
        screen.blit(done, (IX, H-36))

    pygame.display.flip()

pygame.quit()
sys.exit()
