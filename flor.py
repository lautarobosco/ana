"""
Lirios luminosos - arte generativo en Python.

Instalar:   python3 -m pip install numpy pygame-ce
Ejecutar:   python3 flor.py

Controles:
  arrastrar mouse  girar la planta
  ESPACIO          volver a florecer
  C                cambiar colores
  A                puntos finos / letras ASCII
  T                mostrar / ocultar el texto
  S                guardar captura PNG
  ESC              salir

Como funciona: cada petalo es una superficie 3D hecha de miles de puntos.
En cada cuadro se giran, se proyectan a una grilla y cada celda de la grilla
se dibuja como un caracter: cuanto mas luz, mas "lleno" el caracter.
"""
import math
import textwrap
import time
import unicodedata

import numpy as np
import pygame

# ---------------------------------------------------------------- ajustes
ANCHO, ALTO = 720, 840
FPS = 30
CELDA_FINA = (4, 5)      # tamano de cada celda en pixeles (modo puntos)
CELDA_TEXTO = (3, 4)     # idem para las letras de la frase
CELDA_ASCII = (7, 10)    # idem en modo letras
SEG_CRECER = 4.5         # cuanto tarda en crecer el tallo
SEG_ABRIR = 8.0          # cuanto tarda en abrirse cada flor
BRILLO = 150             # intensidad del resplandor (0 a 255)
HUMO = 1.10              # intensidad del humo (0 = sin humo)
HUMO_AL_NACER = 3.0      # cuantas veces mas humo hay mientras nacen las flores
DESTELLOS = 85           # cantidad de estrellitas
LETRAS = " .:-=+*#%@"
MOVIMIENTO = 1.0         # movimiento de los petalos (0 = quietos, 2 = mucho)
BICHOS = ("mariposa", "abeja")   # borra uno (o los dos) si no lo queres

# Texto de abajo: escribi tu frase entre las comillas. Se acomoda sola en
# renglones de hasta 39 letras y entran 4 renglones a la vez (\n = cortar renglon).
FRASES = [
    "Escribí acá tu frase.",
]
SEG_FRASE = 12.0         # solo si hay mas de una pantalla de texto: cuanto dura cada una

# centro del petalo, cuerpo, borde, humo, alas de la mariposa
PALETAS = [
    ("rosa",    (255, 238, 215), (200, 52, 118), (255, 200, 235), (120, 38, 74),  (60, 190, 255)),
    ("azul",    (225, 245, 255), (45, 85, 215),  (170, 215, 255), (35, 55, 125),  (255, 150, 50)),
    ("dorado",  (255, 250, 205), (225, 110, 20), (255, 222, 140), (115, 60, 25),  (90, 160, 255)),
    ("violeta", (250, 230, 255), (120, 45, 205), (218, 180, 255), (75, 35, 120),  (255, 190, 70)),
]
VERDE_OSCURO = np.array((38, 92, 44), np.float32)
VERDE_CLARO = np.array((190, 205, 120), np.float32)

# Flores: posicion, hacia donde miran, largo de petalo, giro, demora (seg)
FLORES = [
    dict(pos=(-0.08, 0.36, 0.05), mira=(-0.12, 0.42, 0.90), largo=0.66, giro=0.25, demora=0.0),
    dict(pos=(0.33, -0.20, 0.22), mira=(0.42, 0.24, 0.87), largo=0.56, giro=0.75, demora=0.7),
    # las de atras: se ven al girar con el mouse
    dict(pos=(0.16, 0.20, -0.34), mira=(0.30, 0.42, -0.86), largo=0.58, giro=0.45, demora=0.4),
    dict(pos=(-0.36, -0.12, -0.30), mira=(-0.55, 0.30, -0.78), largo=0.52, giro=0.95, demora=1.0),
    # las de los costados
    dict(pos=(0.34, 0.08, -0.12), mira=(0.90, 0.42, -0.10), largo=0.44, giro=0.15, demora=1.2),
    dict(pos=(-0.32, 0.12, -0.08), mira=(-0.90, 0.42, 0.05), largo=0.44, giro=0.60, demora=0.9),
]
# Margaritas: posicion, hacia donde miran, radio
MARGARITAS = [
    ((-0.20, -0.30, 0.42), (-0.20, 0.45, 0.87), 0.125),
    ((0.06, -0.52, 0.46), (0.10, 0.40, 0.90), 0.110),
    ((-0.56, -0.52, 0.22), (-0.50, 0.50, 0.70), 0.115),
    ((0.52, -0.62, 0.16), (0.50, 0.45, 0.74), 0.105),
    ((-0.60, -0.24, -0.08), (-0.75, 0.50, 0.30), 0.110),
    ((0.46, 0.34, -0.06), (0.55, 0.50, 0.66), 0.115),
    ((0.52, -0.22, -0.30), (0.70, 0.40, -0.60), 0.120),
    ((0.20, -0.38, -0.46), (0.20, 0.45, -0.87), 0.125),
    ((-0.12, -0.56, -0.44), (-0.15, 0.40, -0.90), 0.110),
    ((-0.10, 0.42, -0.34), (-0.25, 0.60, -0.75), 0.110),
]
PIE = np.array((-0.06, -1.12, 0.0))
FIN_NACER = SEG_CRECER * 0.75 + 2 * max(f["demora"] for f in FLORES) + 1 + SEG_ABRIR
ESCALA, CENTRO_Y = 314, 324      # tamano del ramo y altura; deja lugar para el texto


# ---------------------------------------------------------------- utilidades
def suave(a, b, x):
    x = np.clip((x - a) / (b - a), 0, 1)
    return x * x * (3 - 2 * x)


def normalizar(v):
    return v / (np.linalg.norm(v, axis=-1, keepdims=True) + 1e-9)


def base_de(direccion):
    """Matriz cuyas filas son los ejes de la flor; la tercera es 'mira'."""
    w = normalizar(np.array(direccion, float))
    u = normalizar(np.cross((0, 1, 0), w))
    return np.stack([u, np.cross(w, u), w])


def bezier(p0, p1, p2, p3, t):
    t = np.asarray(t)[:, None]
    return ((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * p1
            + 3 * (1 - t) * t ** 2 * p2 + t ** 3 * p3)


def mezclar(a, b, k):
    return a + (b - a) * k[..., None]


# ---------------------------------------------------------------- planta
class Flor:
    """Seis petalos (3 anchos y 3 finos) + estambres."""
    NT, NS = 90, 45

    def __init__(self, pos, mira, largo, giro, demora):
        self.pos = np.array(pos, np.float32)
        self.base = base_de(mira).astype(np.float32)
        self.largo, self.demora = largo, demora
        self.pal_lista = None
        t = np.linspace(0, 1, self.NT, dtype=np.float32)
        s = np.linspace(-1, 1, self.NS, dtype=np.float32)
        self.t, self.s = t, s
        self.T, self.S = np.meshgrid(t, s, indexing="ij")
        self.ang = giro + np.arange(6) * math.pi / 3
        self.fino = np.arange(6) % 2
        # perfil de ancho: angosto en la base, panzon, y con punta
        perfil = np.clip(np.sin(math.pi * t ** 0.95), 0, 1) ** 0.72
        self.ancho = perfil * (1 - 0.18 * t) + 0.05 * (1 - t)
        azar = np.random.default_rng(int(giro * 100) + 5)
        self.fase = azar.uniform(0, 6.28, 6)
        self.caida = azar.uniform(-0.16, 0.16, 6)
        self.grano = azar.uniform(0.86, 1.10, (6, self.NT, self.NS)).astype(np.float32)
        self.pecas = azar.random((6, self.NT, self.NS)) < 0.05

    def puntos(self, abierta, seg):
        """abierta: 0 = pimpollo, 1 = flor abierta."""
        T, S, t = self.T, self.S, self.t
        dt = t[1] - t[0]
        capas = []
        for i in range(6):
            fino = self.fino[i]
            respira = MOVIMIENTO * 0.075 * math.sin(seg * 1.1 + self.fase[i])
            final = 0.10 + abierta * (1.72 + 0.16 * fino + self.caida[i] + respira)
            # angulo del petalo respecto del eje: sube como trompeta y se abre
            a = 0.10 + (final - 0.10) * suave(0.02, 0.95, t)
            # ondita que viaja desde la base hasta la punta
            a = a + (MOVIMIENTO * 0.11 * abierta * t
                     * np.sin(seg * 1.6 + self.fase[i] * 2 - t * 3.0))
            r = np.cumsum(np.sin(a)) * dt + 0.035
            h = np.cumsum(np.cos(a)) * dt
            medio = self.ancho * (0.255 - 0.055 * fino) * (0.45 + 0.55 * abierta)
            # acanalado + ondas en los bordes
            canal = 0.45 * medio[:, None] * S ** 2
            onda = (0.030 * abierta * np.sin(T * 17 + self.fase[i] + np.sign(S) * 1.3
                                             + seg * 1.2) * np.abs(S) ** 3 * suave(.15, .5, T))
            alto = canal + onda - 0.018 * fino - 0.02 * np.exp(-(S / 0.10) ** 2)
            R = r[:, None] - np.cos(a)[:, None] * alto
            Z = h[:, None] + np.sin(a)[:, None] * alto
            L = medio[:, None] * S
            L = L + MOVIMIENTO * 0.022 * np.sin(seg * 0.9 + self.fase[i]) * T ** 2   # vaiven
            c, q = math.cos(self.ang[i]), math.sin(self.ang[i])
            capas.append(np.stack([R * c - L * q, R * q + L * c, Z], -1))
        return np.stack(capas).astype(np.float32) * self.largo

    def _colores(self, pal):
        """Color de cada punto; solo se recalcula al cambiar de paleta."""
        centro, cuerpo, borde = pal[:3]
        T, S = self.T[None], np.abs(self.S)[None]
        garganta = 1 - suave(0.12, 0.72, T + 0.20 * S)
        filo = suave(0.86, 0.97, S) * suave(0.10, 0.3, T)
        punta = suave(0.965, 0.99, T)
        nervio = np.exp(-(S / 0.07) ** 2) * (1 - T) * 0.9
        estrias = 0.90 + 0.12 * np.cos(self.S * 26)[None]
        col = np.broadcast_to(cuerpo, self.grano.shape + (3,)) * (estrias * self.grano)[..., None]
        col = mezclar(col, centro, np.clip(garganta * 0.92 + nervio, 0, 1))
        col = np.where((self.pecas & (T > .22) & (T < .55) & (S < .6))[..., None],
                       cuerpo * 0.75, col)
        k = (np.clip(np.maximum(filo, punta), 0, 1) * 0.92)[..., None]
        self.col_luz = (col * (1 - k)).astype(np.float32)        # parte que depende de la luz
        self.col_fija = (borde * k).astype(np.float32)           # borde brillante
        self.pal_lista = pal

    def dibujar(self, abierta, seg, pal, lote):
        P = self.puntos(abierta, seg)
        if self.pal_lista is not pal:
            self._colores(pal)
        # normales para la luz
        a, b = np.empty_like(P), np.empty_like(P)
        a[:, 1:-1], a[:, 0], a[:, -1] = P[:, 2:] - P[:, :-2], P[:, 1] - P[:, 0], P[:, -1] - P[:, -2]
        b[:, :, 1:-1], b[:, :, 0], b[:, :, -1] = (P[:, :, 2:] - P[:, :, :-2],
                                                  P[:, :, 1] - P[:, :, 0], P[:, :, -1] - P[:, :, -2])
        n = np.stack([a[..., 1] * b[..., 2] - a[..., 2] * b[..., 1],
                      a[..., 2] * b[..., 0] - a[..., 0] * b[..., 2],
                      a[..., 0] * b[..., 1] - a[..., 1] * b[..., 0]], -1)
        n /= np.sqrt(np.einsum("...i,...i", n, n))[..., None] + 1e-12
        mundo = P @ self.base + self.pos
        n = n @ self.base
        luz = np.abs(n @ normalizar(np.array((-0.35, 0.65, 0.68), np.float32)))
        luz = 0.30 + 0.78 * luz ** 1.4

        col = self.col_luz * luz[..., None] + self.col_fija
        lote.append((mundo.reshape(-1, 3), col.reshape(-1, 3)))
        if abierta > 0.25:
            self._estambres(suave(0.25, 0.9, abierta), seg, pal, lote)

    def _estambres(self, k, seg, pal, lote):
        t = np.linspace(0, 1, 90)
        for i in range(7):
            pistilo = i == 6
            a = self.ang[i % 6] + 0.5
            abre = 0.05 if pistilo else 0.30
            largo = (0.74 if pistilo else 0.62) * k
            r = abre * t ** 1.7 * k + 0.01
            r = r + 0.008 * math.sin(seg * 1.7 + i) * t
            eje = np.stack([r * math.cos(a), r * math.sin(a), t * largo], -1)
            col = mezclar(np.broadcast_to(pal[0] * 0.80, eje.shape),
                          np.array((200, 225, 150.)), 0.5 * (1 - t))
            lote.append(self._mundo(eje, col))
            # antera: capsula naranja en la punta (el pistilo lleva una clara)
            u = np.linspace(-1, 1, 26)
            tang = np.array((-math.sin(a), math.cos(a), 0.25))
            for d in (-0.008, 0.0, 0.008):
                cap = eje[-1] + u[:, None] * tang * (0.02 if pistilo else 0.055)
                cap[:, 2] += d
                tono = (225, 245, 190.) if pistilo else (255, 150, 50.)
                lote.append(self._mundo(cap, np.broadcast_to(tono, cap.shape)))

    def _mundo(self, p, col):
        return (p * self.largo) @ self.base + self.pos, col


def tubo(curva, radio, claro=0.0):
    """Tallo: cilindro de puntos alrededor de una curva."""
    n = len(curva)
    tang = normalizar(np.gradient(curva, axis=0))
    u = normalizar(np.cross(tang, (0, 0, 1)))
    v = np.cross(tang, u)
    a = np.linspace(0, 2 * math.pi, 18, endpoint=False)
    r = np.broadcast_to(radio, n)[:, None, None]
    normal = np.cos(a)[None, :, None] * u[:, None] + np.sin(a)[None, :, None] * v[:, None]
    luz = 0.45 + 0.75 * np.clip(normal @ np.array((-0.5, 0.35, 0.79)), 0, 1)
    k = np.clip(claro + 0.35 * np.linspace(1, 0, n), 0, 1)[:, None]
    col = mezclar(VERDE_OSCURO, VERDE_CLARO, np.broadcast_to(k, luz.shape)) * luz[..., None]
    alt = np.broadcast_to(np.linspace(0, 1, n)[:, None], luz.shape)
    return (curva[:, None] + r * normal).reshape(-1, 3), col.reshape(-1, 3), alt.ravel()


def hoja(p0, p1, p2, p3, ancho, giro):
    """Hoja larga: cinta que sigue una curva, con nervadura y borde claro."""
    t = np.linspace(0, 1, 170)
    s = np.linspace(-1, 1, 27)
    c = bezier(*map(np.array, (p0, p1, p2, p3)), t)
    tang = normalizar(np.gradient(c, axis=0))
    lado = normalizar(np.cross(tang, (math.sin(giro), 0.1, math.cos(giro))))
    prof = np.cross(tang, lado)
    w = ancho * np.sin(math.pi * t ** 0.75) ** 0.8
    p = (c[:, None] + (w[:, None] * s)[..., None] * lado[:, None]
         + (0.35 * w[:, None] * s ** 2)[..., None] * prof[:, None])
    T, S = np.meshgrid(t, s, indexing="ij")
    k = 0.10 + 0.35 * np.exp(-(S / 0.12) ** 2) + 0.55 * suave(0.80, 1.0, np.abs(S))
    k = np.clip(k + 0.35 * (1 - T) ** 3, 0, 1)
    luz = 0.65 + 0.25 * S + 0.12 * np.cos(S * 20)
    col = mezclar(VERDE_OSCURO, VERDE_CLARO, k) * luz[..., None]
    return p.reshape(-1, 3), col.reshape(-1, 3), T.ravel() * 0.8


def pimpollo(pos, mira, largo, radio):
    """Pimpollo cerrado. El color se calcula luego segun la paleta."""
    t = np.linspace(0, 1, 120)
    a = np.linspace(0, 2 * math.pi, 110, endpoint=False)
    T, A = np.meshgrid(t, a, indexing="ij")
    costura = np.abs(np.cos(1.5 * A + 0.5))          # 3 petalos cerrados
    r = radio * np.sin(math.pi * T ** 0.85) ** 0.75 * (0.86 + 0.14 * costura) + 0.004
    p = np.stack([r * np.cos(A), r * np.sin(A), T * largo], -1)
    B = base_de(mira)
    n = np.stack([np.cos(A), np.sin(A), 0 * A], -1) @ B
    luz = 0.42 + 0.68 * np.clip(n @ np.array((-0.4, 0.4, 0.82)), 0, 1)
    contorno = 1 - np.abs(n[..., 2])
    k_borde = np.maximum(1 - suave(0.0, 0.16, costura), suave(0.72, 0.92, contorno))
    return ((p @ B + np.array(pos)).reshape(-1, 3), luz.ravel(),
            k_borde.ravel(), T.ravel())


class Margarita:
    """Florcita blanca de centro amarillo."""
    N = 13

    def __init__(self, i, pos, mira, radio):
        self.pos, self.base, self.radio = np.array(pos), base_de(mira), radio
        self.fase, self.demora = i * 1.7, 0.25 * i
        t = np.linspace(0, 1, 20)
        s = np.linspace(-1, 1, 7)
        self.T, self.S, self.A = np.meshgrid(t, s, np.arange(self.N) * 2 * math.pi / self.N + i,
                                             indexing="ij")
        # boton amarillo: semiesfera con espiral de semillas
        k = np.arange(260)
        rr, th = np.sqrt(k / 260), k * 2.39996
        self.boton = np.stack([rr * np.cos(th) * .32, rr * np.sin(th) * .32,
                               0.05 + 0.17 * np.sqrt(1 - rr ** 2)], -1)
        luz = 0.72 + 0.28 * np.sqrt(1 - rr ** 2) - 0.14 * (k % 3 == 0)
        self.col_boton = np.array((255, 200, 40.)) * luz[:, None]
        tono = mezclar(np.array((205, 200, 170.)), np.array((250, 250, 255.)),
                       suave(0.1, 0.6, self.T))
        self.col = (tono * (0.94 - 0.22 * np.abs(self.S))[..., None]).reshape(-1, 3)

    def dibujar(self, abierta, tam, seg, lote):
        T, A = self.T, self.A
        mov = MOVIMIENTO * 0.10 * np.sin(seg * 1.5 + self.fase + A * 2)
        a = 1.35 * (1 - abierta) + 0.12 + mov * T           # cerrada -> abierta
        r = 0.24 + 0.76 * T * np.cos(a)
        z = 0.76 * T * np.sin(a) - 0.10 * T ** 2
        w = 0.155 * np.clip(np.sin(math.pi * (0.12 + 0.80 * T)), 0, 1) ** 0.6 * self.S
        p = np.stack([r * np.cos(A) - w * np.sin(A), r * np.sin(A) + w * np.cos(A), z], -1)
        for q, col in ((p.reshape(-1, 3), self.col), (self.boton, self.col_boton)):
            lote.append((q * self.radio * tam @ self.base + self.pos, col))


# ---------------------------------------------------------------- bichos
def _ala(radio_fn, a0, a1, n=60, m=34):
    """Ala plana: puntos (afuera, adelante) entre los angulos a0 y a1."""
    a, k = np.meshgrid(np.linspace(a0, a1, n), np.linspace(0.05, 1, m), indexing="ij")
    u = (a - a0) / (a1 - a0)
    r = radio_fn(u) * k
    return np.stack([r * np.cos(a), r * np.sin(a)], -1).reshape(-1, 2), k.ravel(), u.ravel()


class Bicho:
    """Vuela alrededor del ramo; pasa por delante y por detras."""

    def __init__(self, tipo):
        self.tipo = tipo
        if tipo == "mariposa":
            forma = lambda u: 0.45 + 0.55 * np.sin(math.pi * np.clip(u, 0, 1)) ** 0.7
            sup, k1, u1 = _ala(lambda u: 0.275 * forma(u), 0.02, 1.22)
            inf, k2, u2 = _ala(lambda u: 0.205 * forma(u), -1.30, -0.05)
            self.alas = np.concatenate([sup, inf])
            self.k, self.u = np.concatenate([k1, k2]), np.concatenate([u1, u2])
        else:
            self.alas, self.k, self.u = _ala(lambda u: 0.105 * np.sin(math.pi * u) ** 0.5 + .01,
                                             0.0, 0.9, 16, 9)

    def lugar(self, seg):
        if self.tipo == "mariposa":
            a = seg * 0.42 + 0.5 * math.sin(seg * 0.31)
            return np.array((0.70 * math.sin(a), 0.22 + 0.34 * math.sin(seg * 0.53)
                             + 0.035 * math.sin(seg * 3.1), 0.74 * math.cos(a)))
        a = -seg * 0.60 + 2.0 + 0.7 * math.sin(seg * 0.47)
        return np.array((0.66 * math.sin(a) + 0.03 * math.sin(seg * 4.3),
                         -0.12 + 0.30 * math.sin(seg * 0.71 + 1) + 0.03 * math.sin(seg * 5.9),
                         0.70 * math.cos(a)))

    def dibujar(self, seg, pal, lote, giro=0.0):
        pos = self.lugar(seg)
        adelante = normalizar(self.lugar(seg + 0.12) - pos)
        es_mariposa = self.tipo == "mariposa"
        if es_mariposa:
            # vuela de tres cuartos: gira segun hacia donde va y se inclina
            va = adelante @ np.array((math.cos(giro), 0, math.sin(giro)))
            yaw = giro + 0.75 * va + 0.25 * math.sin(seg * 0.8)
            lado = np.array((math.cos(yaw), 0, math.sin(yaw)))
            frente = np.array((-math.sin(yaw), 0, math.cos(yaw)))
            adelante = normalizar(np.array((0, 0.82, 0)) - frente * 0.50 + lado * 0.30 * va)
            lado = normalizar(lado - adelante * (lado @ adelante))
        else:
            adelante = normalizar(adelante + (0, 0.15, 0))
            lado = normalizar(np.cross(adelante, (0, 1, 0)))
        arriba = np.cross(lado, adelante)
        ejes = np.stack([lado, adelante, arriba])
        if es_mariposa:
            aleteo = 0.50 + 0.62 * math.sin(seg * 7.0)
            borde = np.maximum(suave(0.80, 0.93, self.k), 0)
            venas = 0.80 + 0.20 * np.cos(self.u * 30)
            col = pal[4] * (venas * (0.38 + 0.62 * self.k))[:, None]
            col = mezclar(col, np.array((255, 250, 240.)), borde * 0.80)
        else:
            aleteo = 0.45 + 0.6 * math.sin(seg * 47)
            col = np.broadcast_to((190, 215, 235.), (len(self.k), 3)) * (0.5 + 0.5 * self.k)[:, None]
        for signo in (1, -1):
            x = self.alas[:, 0]
            q = np.stack([signo * (x * math.cos(aleteo) + 0.006), self.alas[:, 1],
                          x * math.sin(aleteo)], -1)
            luz = 1.0
            if es_mariposa:
                # cada ala recibe distinta luz segun su inclinacion: da volumen
                n = np.array((-signo * math.sin(aleteo), 0, math.cos(aleteo))) @ ejes
                luz = 0.38 + 0.72 * abs(n @ normalizar(np.array((-0.45, 0.45, 0.77))))
            lote.append((q @ ejes + pos, col * luz))
        # cuerpo
        t, a = np.meshgrid(np.linspace(-1, 1, 48), np.linspace(0, 6.28, 40), indexing="ij")
        largo, gordo = (0.092, 0.013) if es_mariposa else (0.078, 0.044)
        r = gordo * np.sqrt(np.clip(1 - t ** 2, 0, 1))
        q = np.stack([r * np.cos(a), t * largo, r * np.sin(a)], -1).reshape(-1, 3)
        if es_mariposa:
            c = np.broadcast_to((235, 215, 190.), q.shape)
            u = np.linspace(0, 1, 14)
            for signo in (1, -1):
                ant = np.stack([signo * 0.050 * u, largo + 0.075 * u, 0.02 * u], -1)
                lote.append((ant @ ejes + pos, np.broadcast_to((235, 215, 190.), ant.shape)))
        else:
            raya = np.sin(t.ravel() * 8.0 + 0.6) > 0.1
            c = np.where(raya[:, None], (75, 45, 20.), (255, 200, 45.))
        lote.append((q @ ejes + pos, c))


class Planta:
    def __init__(self):
        self.flores = [Flor(**f) for f in FLORES]
        t = np.linspace(0, 1, 230)
        self.verdes = []
        for f in self.flores:
            fin = f.pos
            atras = fin - f.base[2] * 0.22 - np.array((0, 0.18, 0))
            self.verdes.append(tubo(bezier(PIE, PIE + (0.02, 0.5, 0), atras, fin, t),
                                    np.linspace(0.034, 0.020, 230)))
        # dos pimpollos con su tallo
        self.pimpollos = []
        for pos, mira, largo, radio in [((-0.44, -0.28, 0.10), (-0.24, 0.95, 0.2), 0.50, 0.098),
                                        ((0.17, 0.02, -0.25), (0.35, 0.92, -0.1), 0.27, 0.050)]:
            pos = np.array(pos)
            self.verdes.append(tubo(bezier(PIE, PIE + (0, .35, 0), pos - np.array(mira) * .3, pos, t),
                                    np.linspace(0.028, 0.015, 230)))
            self.pimpollos.append(pimpollo(pos, mira, largo, radio))
        self.margaritas = [Margarita(i, *m) for i, m in enumerate(MARGARITAS)]
        for m in self.margaritas:
            atras = m.pos - m.base[2] * 0.12 - np.array((0, 0.16, 0))
            self.verdes.append(tubo(bezier(PIE, PIE + (0, .3, 0), atras, m.pos, t),
                                    np.linspace(0.014, 0.008, 230), 0.15))
        self.bichos = [Bicho(b) for b in BICHOS]
        P = PIE
        for args in [
            (P, P + (-.12, .32, .08), (-.42, -.62, .15), (-.74, -.50, .12), .055, .5),
            (P, P + (.10, .34, .10), (.32, -.70, .22), (.72, -.62, .18), .058, -.5),
            (P, P + (.10, .55, -.1), (.30, -.10, -.22), (.62, .30, -.24), .048, -.3),
            (P, P + (-.05, .60, -.1), (-.26, .02, -.2), (-.60, .22, -.2), .045, .4),
            (P, P + (.02, .32, -.12), (.14, -.62, -.42), (.20, -.52, -.74), .055, 1.4),
            (P, P + (-.06, .30, -.12), (-.30, -.70, -.36), (-.52, -.60, -.56), .052, 1.0),
        ]:
            self.verdes.append(hoja(*args))

        # tallos y hojas en un solo bloque; el pie se funde con el fondo
        p, col, alt = (np.concatenate(k).astype(np.float32) for k in zip(*self.verdes))
        col *= suave(PIE[1] - 0.02, PIE[1] + 0.20, p[:, 1])[:, None]
        self.verde = p, col, alt

    def lote(self, seg, pal, giro=0.0):
        """Todos los puntos (posicion, color) en el instante seg."""
        lote = []
        crecer = float(suave(0, SEG_CRECER, seg)) * 1.02
        p, col, alt = self.verde
        if crecer < 1:
            ver = alt <= crecer
            p, col = p[ver], col[ver]
        lote.append((p, col))
        for f in self.flores:
            nace = SEG_CRECER * 0.75 + f.demora * 2
            if seg > nace:
                tam = float(suave(nace, nace + 2.5, seg))
                abre = float(suave(nace + 1, nace + 1 + SEG_ABRIR, seg))
                largo, f.largo = f.largo, f.largo * tam
                f.dibujar(abre, seg, pal, lote)
                f.largo = largo
        for p, luz, borde, t in self.pimpollos:
            ver = t <= float(suave(SEG_CRECER * .8, SEG_CRECER * .8 + 3.5, seg)) * 1.01
            k = 1 - suave(0.0, 0.30, t)
            col = mezclar(np.broadcast_to(pal[1], p.shape), VERDE_CLARO, k * 0.85)
            col = mezclar(col * luz[:, None], pal[2], borde * 0.85)
            lote.append((p[ver], col[ver]))
        for m in self.margaritas:
            nace = SEG_CRECER * 0.9 + m.demora * 2
            if seg > nace:
                m.dibujar(float(suave(nace + .6, nace + 5.0, seg)),
                          float(suave(nace, nace + 2.0, seg)), seg, lote)
        p = np.concatenate([a for a, _ in lote]).astype(np.float32)
        c = np.concatenate([b for _, b in lote]).astype(np.float32)
        # viento: se mueve mas cuanto mas arriba
        alto = np.clip(p[:, 1] - PIE[1], 0, None)
        p[:, 0] += 0.012 * alto ** 2 * np.sin(seg * 0.9 + p[:, 1] * 1.3)
        # los bichos llegan cuando las flores ya se abrieron
        llegan = FIN_NACER
        if seg > llegan and self.bichos:
            vuelo = []
            for b in self.bichos:
                b.dibujar(seg, pal, vuelo, giro)
            q = np.concatenate([a for a, _ in vuelo]).astype(np.float32)
            baja = 1.6 * (1 - float(suave(llegan, llegan + 3, seg)))        # bajan desde arriba
            q[:, 1] += baja
            p = np.concatenate([p, q])
            c = np.concatenate([c, np.concatenate([b for _, b in vuelo]).astype(np.float32)])
        return p, c


# ---------------------------------------------------------------- texto
# Tipografia de 5x7 pixeles: 5 columnas por letra, del espacio a la ~
TIPOGRAFIA = bytes.fromhex(
    "0000000000" "00005F0000" "0007000700" "147F147F14" "242A7F2A12" "2313086462"
    "3649552250" "0005030000" "001C224100" "0041221C00" "14083E0814" "08083E0808"
    "0050300000" "0808080808" "0060600000" "2010080402" "3E5149453E" "00427F4000"
    "4261514946" "2141454B31" "1814127F10" "2745454539" "3C4A494930" "0171090503"
    "3649494936" "064949291E" "0036360000" "0056360000" "0814224100" "1414141414"
    "0041221408" "0201510906" "324979413E" "7E1111117E" "7F49494936" "3E41414122"
    "7F4141221C" "7F49494941" "7F09090901" "3E4149497A" "7F0808087F" "00417F4100"
    "2040413F01" "7F08142241" "7F40404040" "7F020C027F" "7F0408107F" "3E4141413E"
    "7F09090906" "3E4151215E" "7F09192946" "4649494931" "01017F0101" "3F4040403F"
    "1F2040201F" "3F4038403F" "6314081463" "0708700807" "6151494543" "007F414100"
    "0204081020" "0041417F00" "0402010204" "4040404040" "0001020400" "2054545478"
    "7F48444438" "3844444420" "384444487F" "3854545418" "087E090102" "0C5252523E"
    "7F08040478" "00447D4000" "2040443D00" "7F10284400" "00417F4000" "7C04180478"
    "7C08040478" "3844444438" "7C14141408" "081414187C" "7C08040408" "4854545420"
    "043F444020" "3C4040207C" "1C2040201C" "3C4030403C" "4428102844" "0C5050503C"
    "4464544C44" "0008364100" "00007F0000" "0041360800" "0804081008")
RUIDO = "#%@&*+=<>/?$01xXzZ{}[]"      # letras que aparecen mientras se descifra


def letra_pixel(ch):
    """Devuelve la letra como matriz de 5 x 8 celdas (True = encendida)."""
    if ch in "\u00bf\u00a1":                                   # signos de apertura
        g = letra_pixel("?" if ch == "\u00bf" else "!")
        return np.concatenate([g[::-1, 6::-1], g[:, 7:]], 1)
    partes = unicodedata.normalize("NFD", ch)
    n = ord(partes[0]) - 32
    n = n if 0 <= n < 95 else ord("?") - 32
    cols = np.frombuffer(TIPOGRAFIA, np.uint8)[n * 5:n * 5 + 5]
    g = (cols[:, None] >> np.arange(8) & 1).astype(bool)
    if partes[0] in "gjpqy" or (len(partes) > 1 and partes[0].isupper()):
        g = np.roll(g, 1, axis=1)                             # baja un pixel
    if len(partes) > 1:
        if partes[0] == "i":
            g[:, 0] = False                                   # la i pierde el punto
        for x, y in {"\u0301": ((3, 0), (2, 1)), "\u0303": ((1, 1), (2, 0), (3, 1), (4, 0)),
                     "\u0308": ((1, 0), (3, 0))}.get(partes[1], ()):
            g[x, y] = True
    return g


class Texto:
    """Frases que se arman desde caracteres ASCII al azar."""
    ALTO = 48        # celdas
    RENGLONES = 4    # por pantalla
    PASO = 10        # celdas entre renglones

    def __init__(self):
        self.cw, self.ch = CELDA_TEXTO
        self.w = ANCHO // self.cw
        # comillas y puntos suspensivos que la Mac cambia sola
        cambios = str.maketrans({"\u2026": "...", "\u201c": '"', "\u201d": '"', "\u2018": "'", "\u2019": "'"})
        renglones = [sum((textwrap.wrap(x, 39) for x in f.translate(cambios).split("\n")), [])
                     for f in FRASES]
        self.paginas = [r[i:i + self.RENGLONES] for r in renglones
                        for i in range(0, len(r), self.RENGLONES)]
        self.letras = {}
        # celda mas llena que la de las flores, para que se lea bien
        self.celda = np.zeros((self.cw, self.ch), np.float32)
        self.celda[:, :self.ch - 1] = 1
        self.celda[-1] *= 0.55

    def _letra(self, ch):
        if ch not in self.letras:
            self.letras[ch] = letra_pixel(ch)
        return self.letras[ch]

    def dibujar(self, destino, seg, pal):
        seg -= SEG_CRECER + SEG_ABRIR       # espera a que abran las flores
        if seg < 0 or not self.paginas:
            return
        if len(self.paginas) == 1:                # una sola: se arma y queda fija
            num, t, fin = 0, seg, math.inf
        else:
            num, t, fin = int(seg // SEG_FRASE), seg % SEG_FRASE, SEG_FRASE
        lineas = self.paginas[num % len(self.paginas)]
        largo = max(1, sum(map(len, lineas)))
        buf = np.zeros((self.w, self.ALTO, 3), np.float32)
        dura = max(1.3, largo * 0.025)            # cuanto tarda en descifrarse
        arriba = 6 + (self.RENGLONES - len(lineas)) * self.PASO // 2
        paso = int(seg * 16)                      # el ruido cambia 16 veces por segundo
        k = 0
        for j, linea in enumerate(lineas):
            x0 = (self.w - len(linea) * 6 + 1) // 2
            y0 = arriba + self.PASO * j
            for i, ch in enumerate(linea):
                k += 1
                if ch == " ":
                    continue
                azar = np.random.default_rng((num, k, paso))
                orden = k / largo
                aparece, lista = orden * dura, orden * dura + 0.7
                se_va = fin - 1.2 + orden * 0.7
                if t < aparece or t > se_va + 0.35:
                    continue
                falla = np.random.default_rng((num, k, int(seg * 5))).random() < 0.012
                fija = lista < t < se_va and not falla
                g = self._letra(ch if fija else RUIDO[azar.integers(len(RUIDO))])
                y = y0 + round(0.9 * math.sin(seg * 2.2 - i * 0.22))      # olita
                if fija:
                    brillo = 0.5 + 0.5 * math.sin(seg * 2.6 - i * 0.30 - j)
                    color = pal[2] + (np.array((255, 255, 255)) - pal[2]) * brillo
                else:
                    color = pal[1] * azar.uniform(0.7, 1.2)
                x = x0 + i * 6
                buf[x:x + 5, y:y + 8][g] = color
        buf = np.clip(buf, 0, 255)
        tam = (self.w * self.cw, self.ALTO * self.ch)
        masc = (np.tile(self.celda, (self.w, self.ALTO)) * 255).astype(np.uint8)
        color = pygame.surfarray.make_surface(buf.astype(np.uint8))
        img = pygame.transform.scale(color, tam)
        img.blit(pygame.surfarray.make_surface(np.repeat(masc[..., None], 3, 2)), (0, 0),
                 special_flags=pygame.BLEND_MULT)
        halo = pygame.transform.smoothscale(
            pygame.transform.smoothscale(color, (self.w // 4, self.ALTO // 4)), tam)
        halo.fill((BRILLO,) * 3, special_flags=pygame.BLEND_MULT)
        img.blit(halo, (0, 0), special_flags=pygame.BLEND_ADD)
        destino.blit(img, ((ANCHO - tam[0]) // 2, ALTO - tam[1]), special_flags=pygame.BLEND_ADD)


# ---------------------------------------------------------------- pantalla
class Lienzo:
    """Grilla de celdas -> caracteres con resplandor."""

    def __init__(self, ascii_):
        self.cw, self.ch = CELDA_ASCII if ascii_ else CELDA_FINA
        self.w, self.h = ANCHO // self.cw, ALTO // self.ch
        self.tam = (self.w * self.cw, self.h * self.ch)
        self.atlas = self._letras() if ascii_ else self._puntos()
        x = (np.arange(self.w) + 0.5) / self.w * 2 - 1
        y = (np.arange(self.h) + 0.5) / self.h * 2 - 1
        self.X, self.Y = np.meshgrid(x.astype(np.float32), y.astype(np.float32), indexing="ij")
        azar = np.random.default_rng(3)
        self.estrellas = np.stack([azar.integers(5, self.w - 5, DESTELLOS),
                                   azar.integers(5, int(self.h * 0.79), DESTELLOS)], 1)
        self.est_grande = azar.random(DESTELLOS) < 0.22     # algunas son mas grandes
        self.est_fase = azar.uniform(0, 6.28, DESTELLOS)
        self.est_vel = azar.uniform(0.7, 1.9, DESTELLOS)

    def _puntos(self):
        """Guiones que se rellenan: con brillo alto casi tapan la celda."""
        n = 10
        atlas = np.zeros((n, self.cw, self.ch), np.uint8)
        for i in range(1, n):
            k = i / (n - 1)
            atlas[i, :self.cw - 1, 1:3] = int(90 + 165 * k)
            atlas[i, :self.cw - 1, 3] = int(200 * k ** 2)
            atlas[i, self.cw - 1, 1:3] = int(150 * k ** 2)
        return atlas

    def _letras(self):
        pygame.font.init()
        fuente = pygame.font.SysFont("menlo,consolas,dejavusansmono,couriernew", self.ch + 1, bold=True)
        atlas = np.zeros((len(LETRAS), self.cw, self.ch), np.uint8)
        for i, letra in enumerate(LETRAS):
            sup = pygame.Surface((self.cw, self.ch))
            img = fuente.render(letra, True, (255, 255, 255))
            sup.blit(img, img.get_rect(center=(self.cw // 2, self.ch // 2)))
            atlas[i] = pygame.surfarray.array3d(sup)[..., 0]
        return atlas

    def _humo(self, seg, color):
        x, y = self.X * 1.5, self.Y * 1.8 + seg * 0.10
        a = x + 0.55 * np.sin(y * 2.1 + seg * 0.23) + 0.30 * np.sin(y * 4.7 - x * 2.2 + seg * .31)
        b = y + 0.50 * np.sin(x * 2.7 - seg * 0.19) + 0.25 * np.sin(x * 5.3 + a * 2.0)
        campo = np.sin(a * 2.6 + 1.7 * np.sin(b * 1.9)) * np.cos(b * 2.2 - a)
        hebra = np.exp(-(campo / 0.10) ** 2)              # filamentos finos
        velo = np.clip(campo, 0, 1) ** 2
        zonas = 0.5 + 0.5 * np.sin(a * 1.3 - b * 0.9 + seg * 0.15)
        # sube al empezar y se disipa cuando terminan de abrirse
        nacer = float(suave(0, 2.0, seg) * (1 - suave(FIN_NACER - 4, FIN_NACER + 1, seg)))
        extra = 1 + 1.6 * (HUMO_AL_NACER - 1) * nacer
        lejos = suave(0.25, 1.0, np.abs(self.X))          # deja limpio el centro
        fuerza = (0.75 * hebra * (1 - 0.25 * nacer) + 0.45 * velo * extra) * zonas ** (2 - 0.7 * nacer) * (0.25 + 0.75 * lejos + 0.35 * nacer)
        return (HUMO * fuerza)[..., None] * color

    def _destellos(self, buf, seg):
        brillo = np.clip(np.sin(seg * self.est_vel + self.est_fase), 0, 1) ** 6
        for (x, y), k, grande in zip(self.estrellas, brillo, self.est_grande):
            if k > 0.05:
                rayos = ((0, 1.0), (1, 0.8), (2, 0.55), (3, 0.3), (4, 0.15)) if grande else \
                    ((0, 1.0), (1, 0.6), (2, 0.25))
                for d, f in rayos:
                    for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d)):
                        buf[x + dx, y + dy] = np.maximum(buf[x + dx, y + dy], 245 * k * f)

    @staticmethod
    def _proyectar(p, giro, inclina):
        c, s = math.cos(giro), math.sin(giro)
        ci, si = math.cos(inclina), math.sin(inclina)
        x = p[:, 0] * c + p[:, 2] * s
        z = p[:, 2] * c - p[:, 0] * s
        y = p[:, 1] * ci - z * si
        z = z * ci + p[:, 1] * si
        esc = 4.0 / (4.0 - z) * ESCALA
        return ANCHO / 2 + x * esc, CENTRO_Y - y * esc, z

    def cuadro(self, destino, p, col, giro, inclina, seg, pal):
        x, y, z = self._proyectar(p, giro, inclina)
        ix, iy = (x / self.cw).astype(np.int32), (y / self.ch).astype(np.int32)
        ok = (ix >= 0) & (ix < self.w) & (iy >= 0) & (iy < self.h)
        celda = ix[ok] * self.h + iy[ok]
        z, col = z[ok], col[ok]
        # lo mas cercano tapa a lo de atras: se pinta de lejos a cerca
        # (profundidad en enteros de 16 bits: se ordena mucho mas rapido)
        orden = np.argsort(np.clip((z + 2) * 16000, 0, 65535).astype(np.uint16), kind="stable")
        buf = self._humo(seg, pal[3])
        prof = np.clip(0.80 + 0.45 * z, 0.45, 1.08)
        buf.reshape(-1, 3)[celda[orden]] = np.take(col * prof[:, None], orden, axis=0)
        self._destellos(buf, seg)
        buf = np.clip(buf, 0, 255)

        lum = buf.max(-1) / 255
        nivel = np.clip(lum ** 0.8 * len(self.atlas), 0, len(self.atlas) - 1).astype(np.int32)
        mascara = self.atlas[nivel].transpose(0, 2, 1, 3).reshape(self.tam)
        color = pygame.surfarray.make_surface(np.clip(buf * 1.15, 0, 255).astype(np.uint8))
        img = pygame.transform.scale(color, self.tam)
        gris = pygame.surfarray.make_surface(np.repeat(mascara[..., None], 3, 2))
        img.blit(gris, (0, 0), special_flags=pygame.BLEND_MULT)
        # resplandor: la misma imagen achicada y agrandada queda desenfocada
        for div, fuerza in ((2, BRILLO * 0.45), (7, BRILLO * 0.55)):
            chico = pygame.transform.smoothscale(color, (max(1, self.w // div), max(1, self.h // div)))
            halo = pygame.transform.smoothscale(chico, self.tam)
            halo.fill((int(fuerza),) * 3, special_flags=pygame.BLEND_MULT)
            img.blit(halo, (0, 0), special_flags=pygame.BLEND_ADD)
        destino.fill((0, 0, 0))
        destino.blit(img, ((ANCHO - self.tam[0]) // 2, (ALTO - self.tam[1]) // 2))


def paleta(i):
    return [np.array(c, np.float32) for c in PALETAS[i % len(PALETAS)][1:]]


def main():
    pygame.init()
    pantalla = pygame.display.set_mode((ANCHO, ALTO))
    pygame.display.set_caption("Lirios luminosos")
    reloj = pygame.time.Clock()
    planta = Planta()
    ascii_, n_pal = False, 0
    lienzo, pal = Lienzo(ascii_), paleta(n_pal)
    texto, ver_texto = Texto(), True
    inicio = time.perf_counter()
    giro_mouse = inclina_mouse = 0.0

    while True:
        for e in pygame.event.get():
            if e.type == pygame.QUIT or (e.type == pygame.KEYDOWN and e.key == pygame.K_ESCAPE):
                pygame.quit()
                return
            if e.type == pygame.MOUSEMOTION and e.buttons[0]:
                giro_mouse += e.rel[0] * 0.008
                inclina_mouse = max(-0.9, min(0.9, inclina_mouse + e.rel[1] * 0.006))
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_SPACE:
                    inicio = time.perf_counter()
                elif e.key == pygame.K_c:
                    n_pal += 1
                    pal = paleta(n_pal)
                elif e.key == pygame.K_a:
                    ascii_ = not ascii_
                    lienzo = Lienzo(ascii_)
                elif e.key == pygame.K_t:
                    ver_texto = not ver_texto
                elif e.key == pygame.K_s:
                    nombre = time.strftime("flor_%Y%m%d_%H%M%S.png")
                    pygame.image.save(pantalla, nombre)
                    print("Captura guardada:", nombre)
        seg = time.perf_counter() - inicio
        giro = giro_mouse + 0.22 * math.sin(seg * 0.45)
        p, col = planta.lote(seg, pal, giro)
        lienzo.cuadro(pantalla, p, col, giro, inclina_mouse, seg, pal)
        if ver_texto:
            texto.dibujar(pantalla, seg, pal)
        pygame.display.flip()
        reloj.tick(FPS)


if __name__ == "__main__":
    main()
