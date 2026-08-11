"""
╔══════════════════════════════════════════════════════════════╗
║         SIMULADOR MRU — Movimiento Rectilíneo Uniforme       ║
║         Técnicas de Simulación · TDS115                      ║
╚══════════════════════════════════════════════════════════════╝

Ecuación fundamental:   x(t) = x₀ + v·t

Requisitos: pip install pygame
"""

import pygame
import sys
import math
from tema import C as TC

# ══════════════════════════════════════════════════════════════
#  CONFIGURACIÓN GLOBAL
# ══════════════════════════════════════════════════════════════

W, H   = 1200, 750
FPS    = 60
TITLE  = "Simulador MRU — TDS115"

# ── Paleta de colores (tema industrial oscuro) ─────────────────
# Paleta importada del tema unificado
C = TC


pygame.init()
screen = pygame.display.set_mode((W, H))
pygame.display.set_caption(TITLE)
clock  = pygame.time.Clock()

# ── Fuentes ────────────────────────────────────────────────────
try:
    F_MONO  = pygame.font.SysFont("consolas",    13)
    F_MONO2 = pygame.font.SysFont("consolas",    16, bold=True)
    F_MONO3 = pygame.font.SysFont("consolas",    22, bold=True)
    F_BIG   = pygame.font.SysFont("consolas",    36, bold=True)
    F_LABEL = pygame.font.SysFont("consolas",    11)
except Exception:
    F_MONO  = pygame.font.SysFont(None, 14)
    F_MONO2 = pygame.font.SysFont(None, 17, bold=True)
    F_MONO3 = pygame.font.SysFont(None, 23, bold=True)
    F_BIG   = pygame.font.SysFont(None, 38, bold=True)
    F_LABEL = pygame.font.SysFont(None, 12)


# ══════════════════════════════════════════════════════════════
#  LÓGICA FÍSICA — completamente separada del renderizado
# ══════════════════════════════════════════════════════════════

class FisicaMRU:
    """
    Modelo físico puro del MRU.
    x(t) = x0 + v * t
    """
    def __init__(self):
        self.v    = 0.0   # velocidad (m/s)
        self.x0   = 0.0   # posición inicial (m)
        self.t_max= 0.0   # tiempo máximo (s)
        self.t    = 0.0   # tiempo transcurrido (s)
        self.x    = 0.0   # posición actual (m)
        self.running = False
        self.finished= False
        self.history = []  # lista de (t, x) para la gráfica

    def configurar(self, v, t_max, x0=0.0):
        self.v     = v
        self.t_max = t_max
        self.x0    = x0
        self.reset()

    def reset(self):
        self.t        = 0.0
        self.x        = self.x0
        self.running  = False
        self.finished = False
        self.history  = [(0.0, self.x0)]

    def update(self, dt_real, sim_speed=1.0):
        """Avanza la simulación dt_real segundos reales * sim_speed."""
        if not self.running or self.finished:
            return
        self.t += dt_real * sim_speed
        if self.t >= self.t_max:
            self.t        = self.t_max
            self.finished = True
            self.running  = False
        self.x = self.x0 + self.v * self.t
        # Guardar punto cada ~0.1 s simulados
        if not self.history or self.t - self.history[-1][0] >= 0.08:
            self.history.append((self.t, self.x))

    @property
    def desplazamiento(self):
        return self.x - self.x0

    @property
    def x_final(self):
        return self.x0 + self.v * self.t_max

    @property
    def progreso(self):
        """0.0 … 1.0"""
        if self.t_max <= 0:
            return 0.0
        return min(self.t / self.t_max, 1.0)


# ══════════════════════════════════════════════════════════════
#  COMPONENTES DE UI
# ══════════════════════════════════════════════════════════════

class InputField:
    """Campo de texto interactivo con validación."""
    def __init__(self, x, y, w, h, label, placeholder, allow_negative=False):
        self.rect        = pygame.Rect(x, y, w, h)
        self.label       = label
        self.placeholder = placeholder
        self.allow_neg   = allow_negative
        self.text        = ""
        self.active      = False
        self.error       = False
        self.error_msg   = ""
        self._cursor_vis = True
        self._cursor_t   = 0

    def handle_event(self, event):
        if event.type == pygame.MOUSEBUTTONDOWN:
            self.active = self.rect.collidepoint(event.pos)
            self.error  = False
        if event.type == pygame.KEYDOWN and self.active:
            if event.key == pygame.K_BACKSPACE:
                self.text = self.text[:-1]
            elif event.key in (pygame.K_RETURN, pygame.K_TAB):
                self.active = False
            else:
                ch = event.unicode
                # Solo dígitos, punto decimal y signo negativo
                if ch.isdigit() or ch == "." or (ch == "-" and self.allow_neg and len(self.text) == 0):
                    if ch == "." and "." in self.text:
                        pass
                    else:
                        self.text += ch

    def get_value(self):
        """Retorna float o None si inválido."""
        try:
            return float(self.text) if self.text and self.text != "-" else None
        except ValueError:
            return None

    def validate(self, min_val=None, max_val=None):
        v = self.get_value()
        if v is None:
            self.error     = True
            self.error_msg = "valor requerido"
            return False
        if min_val is not None and v < min_val:
            self.error     = True
            self.error_msg = f"mín {min_val}"
            return False
        if max_val is not None and v > max_val:
            self.error     = True
            self.error_msg = f"máx {max_val}"
            return False
        self.error = False
        return True

    def draw(self, surface, dt):
        # Cursor parpadeante
        self._cursor_t += dt
        if self._cursor_t > 0.5:
            self._cursor_t  = 0
            self._cursor_vis = not self._cursor_vis

        # Color de borde
        if self.error:
            bc = C["accent5"]
        elif self.active:
            bc = C["border_hi"]
        else:
            bc = C["border"]

        # Fondo
        pygame.draw.rect(surface, C["bg3"], self.rect, border_radius=6)
        pygame.draw.rect(surface, bc,       self.rect, 1, border_radius=6)

        # Label
        lbl = F_LABEL.render(self.label, True, C["text2"])
        surface.blit(lbl, (self.rect.x, self.rect.y - 18))

        # Texto o placeholder
        display = self.text if self.text else self.placeholder
        color   = C["text"] if self.text else C["text3"]
        txt_s   = F_MONO2.render(display, True, color)
        surface.blit(txt_s, (self.rect.x + 10, self.rect.y + self.rect.h // 2 - txt_s.get_height() // 2))

        # Cursor
        if self.active and self._cursor_vis:
            cx = self.rect.x + 10 + (txt_s.get_width() if self.text else 0) + 2
            cy = self.rect.y + 8
            pygame.draw.line(surface, C["accent"], (cx, cy), (cx, self.rect.y + self.rect.h - 8), 1)

        # Mensaje de error
        if self.error and self.error_msg:
            em = F_LABEL.render(self.error_msg, True, C["accent5"])
            surface.blit(em, (self.rect.x, self.rect.y + self.rect.h + 3))


class Button:
    """Botón interactivo con hover y estados."""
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
                self.pressed = True
                return True
        if event.type == pygame.MOUSEBUTTONUP:
            self.pressed = False
        return False

    def draw(self, surface):
        alpha = 255 if self.hovered else 200
        r, g, b = self.color
        if self.pressed:
            r, g, b = max(r-40,0), max(g-40,0), max(b-40,0)
        elif self.hovered:
            r, g, b = min(r+30,255), min(g+30,255), min(b+30,255)

        pygame.draw.rect(surface, (r, g, b), self.rect, border_radius=8)
        pygame.draw.rect(surface, (min(r+60,255),min(g+60,255),min(b+60,255)), self.rect, 1, border_radius=8)

        lbl = F_MONO2.render(self.text, True, C["bg"])
        surface.blit(lbl, (
            self.rect.x + self.rect.w // 2 - lbl.get_width()  // 2,
            self.rect.y + self.rect.h // 2 - lbl.get_height() // 2
        ))


class Slider:
    """Control deslizante para velocidad de simulación."""
    def __init__(self, x, y, w, label, min_v, max_v, value):
        self.x, self.y, self.w = x, y, w
        self.label    = label
        self.min_v    = min_v
        self.max_v    = max_v
        self.value    = value
        self.dragging = False

    def handle_event(self, event):
        track = pygame.Rect(self.x, self.y + 10, self.w, 6)
        if event.type == pygame.MOUSEBUTTONDOWN and track.inflate(0, 20).collidepoint(event.pos):
            self.dragging = True
        if event.type == pygame.MOUSEBUTTONUP:
            self.dragging = False
        if event.type == pygame.MOUSEMOTION and self.dragging:
            rx   = max(self.x, min(self.x + self.w, event.pos[0]))
            self.value = self.min_v + (rx - self.x) / self.w * (self.max_v - self.min_v)
            self.value = round(max(self.min_v, min(self.max_v, self.value)), 2)

    def draw(self, surface):
        ratio = (self.value - self.min_v) / (self.max_v - self.min_v)
        tx    = int(self.x + ratio * self.w)
        ty    = self.y + 13

        lbl = F_LABEL.render(f"{self.label}  {self.value:.1f}×", True, C["text2"])
        surface.blit(lbl, (self.x, self.y - 4))

        pygame.draw.rect(surface, C["bg3"],    (self.x, ty-3, self.w, 6), border_radius=3)
        pygame.draw.rect(surface, C["accent"], (self.x, ty-3, tx-self.x, 6), border_radius=3)
        pygame.draw.circle(surface, C["accent"], (tx, ty), 9)
        pygame.draw.circle(surface, C["bg"],    (tx, ty), 4)


# ══════════════════════════════════════════════════════════════
#  RENDERIZADO DE ESCENA
# ══════════════════════════════════════════════════════════════

def draw_background(surface):
    """Fondo con rejilla sutil."""
    surface.fill(C["bg"])
    for x in range(0, W, 40):
        pygame.draw.line(surface, (18, 22, 36), (x, 0), (x, H))
    for y in range(0, H, 40):
        pygame.draw.line(surface, (18, 22, 36), (0, y), (W, y))


def draw_road(surface, road_rect):
    """Carretera animada con franjas discontinuas."""
    rx, ry, rw, rh = road_rect
    # Asfalto
    pygame.draw.rect(surface, C["road_dark"], road_rect, border_radius=6)
    pygame.draw.rect(surface, C["border"],   road_rect, 1, border_radius=6)

    # Líneas laterales blancas
    pygame.draw.line(surface, (180, 190, 220), (rx+10, ry+8),       (rx+rw-10, ry+8),       2)
    pygame.draw.line(surface, (180, 190, 220), (rx+10, ry+rh-8),    (rx+rw-10, ry+rh-8),    2)

    # Franjas centrales discontinuas
    stripe_w, gap = 40, 30
    cy = ry + rh // 2
    for sx in range(rx + 20, rx + rw - 20, stripe_w + gap):
        pygame.draw.line(surface, C["road_line"], (sx, cy), (min(sx+stripe_w, rx+rw-20), cy), 3)


def draw_car(surface, cx, cy, scale=1.0):
    """
    Dibuja un vehículo estilizado centrado en (cx, cy).
    scale: factor de tamaño
    """
    s = scale
    # Carrocería principal
    body = pygame.Rect(int(cx - 40*s), int(cy - 14*s), int(80*s), int(28*s))
    pygame.draw.rect(surface, C["car_body"], body, border_radius=int(8*s))

    # Techo
    roof = pygame.Rect(int(cx - 22*s), int(cy - 26*s), int(44*s), int(14*s))
    pygame.draw.rect(surface, C["car_body"], roof, border_radius=int(6*s))

    # Ventana delantera
    win_f = pygame.Rect(int(cx + 4*s), int(cy - 24*s), int(16*s), int(12*s))
    pygame.draw.rect(surface, C["car_glass"], win_f, border_radius=int(3*s))

    # Ventana trasera
    win_r = pygame.Rect(int(cx - 20*s), int(cy - 24*s), int(14*s), int(12*s))
    pygame.draw.rect(surface, C["car_glass"], win_r, border_radius=int(3*s))

    # Faros delanteros
    pygame.draw.rect(surface, (255, 255, 180),
                     pygame.Rect(int(cx+36*s), int(cy-6*s), int(8*s), int(6*s)),
                     border_radius=2)

    # Faros traseros
    pygame.draw.rect(surface, C["accent5"],
                     pygame.Rect(int(cx-44*s), int(cy-6*s), int(6*s), int(6*s)),
                     border_radius=2)

    # Ruedas con rotación visual
    wheel_y = int(cy + 12*s)
    for wx in [int(cx - 24*s), int(cx + 20*s)]:
        pygame.draw.circle(surface, C["car_wheel"], (wx, wheel_y), int(10*s))
        pygame.draw.circle(surface, C["border"],    (wx, wheel_y), int(10*s), 1)
        pygame.draw.circle(surface, C["text2"],     (wx, wheel_y), int(4*s))

    # Brillo en carrocería
    pygame.draw.line(surface,
                     tuple(min(c+60,255) for c in C["car_body"]),
                     (int(cx-30*s), int(cy-10*s)),
                     (int(cx+30*s), int(cy-10*s)), 1)


def draw_graph(surface, rect, historia, v, x0, t_max):
    """
    Gráfica de posición vs tiempo en el rect dado.
    """
    rx, ry, rw, rh = rect
    margin = 36

    pygame.draw.rect(surface, C["graph_bg"], rect, border_radius=8)
    pygame.draw.rect(surface, C["border"],   rect, 1, border_radius=8)

    # Título
    tit = F_LABEL.render("POSICIÓN vs TIEMPO", True, C["text2"])
    surface.blit(tit, (rx + margin, ry + 6))

    # Grilla
    gx = rx + margin
    gy = ry + 18
    gw = rw - margin - 10
    gh = rh - 28

    for i in range(5):
        px = gx + int(gw * i / 4)
        pygame.draw.line(surface, C["graph_grid"], (px, gy), (px, gy+gh))
    for i in range(4):
        py = gy + int(gh * i / 3)
        pygame.draw.line(surface, C["graph_grid"], (gx, py), (gx+gw, py))

    # Ejes
    pygame.draw.line(surface, C["border"], (gx, gy),    (gx,    gy+gh), 1)
    pygame.draw.line(surface, C["border"], (gx, gy+gh), (gx+gw, gy+gh), 1)

    if t_max <= 0:
        return

    x_final = x0 + v * t_max
    x_range = max(abs(x_final - x0), 1)
    x_min   = min(x0, x_final)

    # Etiquetas eje X
    for i in range(5):
        tv = t_max * i / 4
        px = gx + int(gw * i / 4)
        lbl = F_LABEL.render(f"{tv:.1f}s", True, C["text3"])
        surface.blit(lbl, (px - lbl.get_width()//2, gy + gh + 4))

    # Etiquetas eje Y
    for i in range(4):
        xv = x_min + x_range * (3-i) / 3
        py = gy + int(gh * i / 3)
        lbl = F_LABEL.render(f"{xv:.0f}m", True, C["text3"])
        surface.blit(lbl, (rx + 2, py - 5))

    # Línea teórica (completa)
    pts_teor = []
    steps = 60
    for i in range(steps+1):
        tt = t_max * i / steps
        xx = x0 + v * tt
        px = gx + int(gw * tt / t_max)
        py = gy + int(gh * (1 - (xx - x_min) / x_range))
        pts_teor.append((px, max(gy, min(gy+gh, py))))
    if len(pts_teor) > 1:
        pygame.draw.lines(surface, C["border"], False, pts_teor, 1)

    # Línea real (historia)
    if len(historia) > 1:
        pts = []
        for (tt, xx) in historia:
            px = gx + int(gw * tt / t_max)
            py = gy + int(gh * (1 - (xx - x_min) / x_range))
            pts.append((px, max(gy, min(gy+gh, py))))
        if len(pts) > 1:
            pygame.draw.lines(surface, C["graph_line"], False, pts, 2)
        # Punto actual
        if pts:
            pygame.draw.circle(surface, C["accent2"], pts[-1], 4)


def draw_stats_panel(surface, rect, fisica, sim_speed):
    """Panel lateral de estadísticas."""
    rx, ry, rw, rh = rect
    pygame.draw.rect(surface, C["bg2"], rect, border_radius=10)
    pygame.draw.rect(surface, C["border"], rect, 1, border_radius=10)

    # Título del panel
    tit = F_MONO3.render("TELEMETRÍA", True, C["accent"])
    surface.blit(tit, (rx + 16, ry + 14))

    # Línea separadora
    pygame.draw.line(surface, C["border"], (rx+12, ry+44), (rx+rw-12, ry+44))

    def stat_row(label, value, color, y_off):
        lb = F_LABEL.render(label, True, C["text2"])
        vl = F_MONO3.render(value, True, color)
        surface.blit(lb, (rx + 16, ry + 52 + y_off))
        surface.blit(vl, (rx + 16, ry + 66 + y_off))

    stat_row("POSICIÓN ACTUAL",  f"{fisica.x:>8.2f} m",   C["accent"],  0)
    stat_row("VELOCIDAD",        f"{fisica.v:>8.2f} m/s",  C["accent2"], 80)
    stat_row("TIEMPO",           f"{fisica.t:>8.2f} s",    C["accent3"], 160)
    stat_row("DESPLAZAMIENTO",   f"{fisica.desplazamiento:>7.2f} m",  C["text"], 240)

    # Barra de progreso
    py = ry + rh - 80
    pygame.draw.rect(surface, C["bg3"],   (rx+16, py, rw-32, 16), border_radius=8)
    bw = int((rw-32) * fisica.progreso)
    if bw > 0:
        color_p = C["accent2"] if not fisica.finished else C["accent3"]
        pygame.draw.rect(surface, color_p, (rx+16, py, bw, 16), border_radius=8)
    pygame.draw.rect(surface, C["border"], (rx+16, py, rw-32, 16), 1, border_radius=8)
    pct = F_LABEL.render(f"PROGRESO  {fisica.progreso*100:.0f}%", True, C["text2"])
    surface.blit(pct, (rx + 16, py - 16))

    # Estado
    estado_txt = "EN REPOSO"
    estado_col = C["text2"]
    if fisica.running:
        estado_txt = "EN MOVIMIENTO"
        estado_col = C["accent2"]
    elif fisica.finished:
        estado_txt = "COMPLETADO"
        estado_col = C["accent3"]

    es = F_MONO2.render(f"● {estado_txt}", True, estado_col)
    surface.blit(es, (rx + 16, ry + rh - 30))


def draw_input_panel(surface, rect, fields, btns, slider, error_global):
    """Panel izquierdo de ingreso de datos."""
    rx, ry, rw, rh = rect
    pygame.draw.rect(surface, C["bg2"], rect, border_radius=10)
    pygame.draw.rect(surface, C["border"], rect, 1, border_radius=10)

    tit = F_MONO3.render("PARÁMETROS", True, C["accent"])
    surface.blit(tit, (rx + 16, ry + 14))
    pygame.draw.line(surface, C["border"], (rx+12, ry+44), (rx+rw-12, ry+44))

    # Ecuación
    eq = F_MONO2.render("x(t) = x₀ + v·t", True, C["text2"])
    surface.blit(eq, (rx + 16, ry + 52))

    if error_global:
        em = F_LABEL.render(error_global, True, C["accent5"])
        surface.blit(em, (rx + 16, ry + rh - 20))


def draw_ruler(surface, rect, fisica):
    """Regla con marcas de posición."""
    rx, ry, rw, rh = rect
    if fisica.t_max <= 0:
        return
    x_final = fisica.x0 + fisica.v * fisica.t_max
    x_min   = min(fisica.x0, x_final)
    x_range = max(abs(x_final - fisica.x0), 1)

    # Línea base de la regla
    pygame.draw.line(surface, C["border"], (rx, ry + rh//2), (rx+rw, ry+rh//2), 1)

    ticks = 10
    for i in range(ticks+1):
        px  = rx + int(rw * i / ticks)
        xv  = x_min + x_range * i / ticks
        pygame.draw.line(surface, C["text3"], (px, ry+rh//2-5), (px, ry+rh//2+5), 1)
        lbl = F_LABEL.render(f"{xv:.0f}", True, C["text3"])
        surface.blit(lbl, (px - lbl.get_width()//2, ry+rh//2+8))


# ══════════════════════════════════════════════════════════════
#  APLICACIÓN PRINCIPAL
# ══════════════════════════════════════════════════════════════

class App:
    def __init__(self):
        self.fisica     = FisicaMRU()
        self.sim_speed  = 1.0
        self.error_msg  = ""

        # Layout
        LEFT_W  = 240
        RIGHT_W = 240
        MID_W   = W - LEFT_W - RIGHT_W - 30

        # Zonas
        self.zone_left   = (10,  10, LEFT_W,  H-20)
        self.zone_mid    = (LEFT_W+20, 10, MID_W, H-20)
        self.zone_right  = (LEFT_W+MID_W+30, 10, RIGHT_W, H-20)

        # Campos de entrada (dentro del panel izquierdo)
        fx = 26
        fy = 110
        fw = LEFT_W - 32

        self.f_vel = InputField(fx, fy,       fw, 36, "VELOCIDAD (m/s) *", "ej: 20.0")
        self.f_tmax= InputField(fx, fy+80,    fw, 36, "TIEMPO MÁX (s) *",  "ej: 10.0")
        self.f_x0  = InputField(fx, fy+160,   fw, 36, "POS. INICIAL (m)",  "0  (opc.)", allow_negative=True)
        self.fields = [self.f_vel, self.f_tmax, self.f_x0]

        # Botones
        bw, bh = fw, 38
        self.btn_play  = Button(fx, fy+240, bw, bh, "INICIAR",   C["accent2"])
        self.btn_pause = Button(fx, fy+288, bw, bh, "PAUSAR",    C["accent3"])
        self.btn_reset = Button(fx, fy+336, bw, bh, "REINICIAR", C["accent5"])
        self.buttons   = [self.btn_play, self.btn_pause, self.btn_reset]

        # Slider velocidad simulación
        self.slider = Slider(fx, fy+410, fw, "VEL. SIMULACIÓN", 0.25, 5.0, 1.0)

        # Posición del auto en píxeles (dentro de la zona media)
        mx, my, mw, mh = self.zone_mid
        self.road_rect  = (mx, my+120, mw, 80)
        self.car_y      = my + 160    # centro vertical de la carretera
        self.car_x_min  = mx + 50
        self.car_x_max  = mx + mw - 50
        self.car_x      = self.car_x_min

        # Gráfica (parte inferior de la zona media)
        self.graph_rect = (mx, my+240, mw, H-my-260)

        # Partículas de velocidad
        self.particles  = []

    def car_pixel_x(self):
        """Convierte progreso de la física → posición x en píxeles del auto."""
        return int(self.car_x_min + self.fisica.progreso * (self.car_x_max - self.car_x_min))

    def spawn_particles(self, cx, cy):
        """Genera pequeñas partículas de escape detrás del auto."""
        import random
        if len(self.particles) < 40 and self.fisica.running:
            self.particles.append({
                "x": cx - 42, "y": cy + 10,
                "vx": -random.uniform(30, 80),
                "vy": random.uniform(-10, 10),
                "life": 1.0,
                "size": random.uniform(2, 5)
            })

    def update_particles(self, dt):
        for p in self.particles:
            p["x"]   += p["vx"] * dt
            p["y"]   += p["vy"] * dt
            p["life"] -= dt * 1.5
        self.particles = [p for p in self.particles if p["life"] > 0]

    def draw_particles(self, surface):
        for p in self.particles:
            alpha = int(p["life"] * 140)
            r = int(p["size"] * p["life"])
            if r < 1: continue
            col = tuple(min(255, c + 30) for c in C["accent"])
            pygame.draw.circle(surface, col + (alpha,), (int(p["x"]), int(p["y"])), r)

    def handle_play(self):
        ok_v  = self.f_vel.validate(min_val=-1000, max_val=1000)
        ok_t  = self.f_tmax.validate(min_val=0.1, max_val=3600)
        if not ok_v or not ok_t:
            self.error_msg = "Corrige los campos marcados."
            return
        self.error_msg = ""
        v    = self.f_vel.get_value()
        tmax = self.f_tmax.get_value()
        x0v  = self.f_x0.get_value()
        x0   = x0v if x0v is not None else 0.0
        self.fisica.configurar(v, tmax, x0)
        self.fisica.running = True
        self.particles      = []

    def handle_pause(self):
        if self.fisica.running:
            self.fisica.running = False
        elif not self.fisica.finished:
            self.fisica.running = True

    def handle_reset(self):
        self.fisica.reset()
        self.particles  = []
        self.error_msg  = ""

    def run(self):
        dt = 0.0
        while True:
            dt = clock.tick(FPS) / 1000.0

            # ── Eventos ────────────────────────────────────────
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    pygame.quit(); sys.exit()
                if event.type == pygame.KEYDOWN:
                    if event.key == pygame.K_ESCAPE:
                        pygame.quit(); sys.exit()
                    if event.key == pygame.K_SPACE:
                        self.handle_pause()
                    if event.key == pygame.K_r:
                        self.handle_reset()

                for f in self.fields:   f.handle_event(event)
                self.slider.handle_event(event)

                if self.btn_play.handle_event(event):
                    self.handle_play()
                if self.btn_pause.handle_event(event):
                    self.handle_pause()
                if self.btn_reset.handle_event(event):
                    self.handle_reset()

            # ── Update ─────────────────────────────────────────
            self.sim_speed = self.slider.value
            self.fisica.update(dt, self.sim_speed)
            car_x = self.car_pixel_x()
            self.spawn_particles(car_x, self.car_y)
            self.update_particles(dt)

            # ── Render ─────────────────────────────────────────
            draw_background(screen)

            # Panel izquierdo
            lx, ly, lw, lh = self.zone_left
            draw_input_panel(screen, (lx, ly, lw, lh),
                             self.fields, self.buttons,
                             self.slider, self.error_msg)

            for f in self.fields:   f.draw(screen, dt)
            for b in self.buttons:  b.draw(screen)
            self.slider.draw(screen)

            # Zona media — carretera
            mx, my, mw, mh = self.zone_mid

            # Encabezado con ecuación grande
            eq_big = F_BIG.render(f"x = {self.fisica.x0:.1f} + {self.fisica.v:.1f}·t", True, C["accent"])
            screen.blit(eq_big, (mx + mw//2 - eq_big.get_width()//2, my + 14))

            # Línea indicadora de tiempo
            t_lbl = F_MONO2.render(f"t = {self.fisica.t:.2f} s", True, C["text2"])
            screen.blit(t_lbl, (mx + mw//2 - t_lbl.get_width()//2, my + 68))

            # Carretera
            draw_road(screen, self.road_rect)

            # Regla de posición
            draw_ruler(screen, (mx, my+200, mw, 30), self.fisica)

            # Partículas
            self.draw_particles(screen)

            # Auto
            draw_car(screen, car_x, self.car_y, scale=1.0)

            # Posición encima del auto
            pos_lbl = F_MONO2.render(f"{self.fisica.x:.1f} m", True, C["accent2"])
            screen.blit(pos_lbl, (car_x - pos_lbl.get_width()//2, self.car_y - 50))
            pygame.draw.line(screen, C["accent2"],
                             (car_x, self.car_y - 38), (car_x, self.car_y - 28), 1)

            # Gráfica
            draw_graph(screen, self.graph_rect,
                       self.fisica.history, self.fisica.v,
                       self.fisica.x0, self.fisica.t_max)

            # Panel derecho
            draw_stats_panel(screen, self.zone_right, self.fisica, self.sim_speed)

            # Mensaje de fin
            if self.fisica.finished:
                fin = F_MONO3.render(
                    f"LLEGÓ A  {self.fisica.x:.2f} m  en  {self.fisica.t:.2f} s",
                    True, C["accent3"])
                screen.blit(fin, (mx + mw//2 - fin.get_width()//2, my + mh - 30))

            pygame.display.flip()


# ══════════════════════════════════════════════════════════════
#  PUNTO DE ENTRADA
# ══════════════════════════════════════════════════════════════

if __name__ == "__main__":
    App().run()