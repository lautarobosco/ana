# Flor mariposa

Un ramo de lirios y margaritas que florece en la pantalla, dibujado con código en Python. Cada pétalo es una superficie 3D hecha de puntos, que se proyecta a una grilla de caracteres con brillo.

**[Ver la flor en el navegador](https://lautarobosco.github.io/flor-mariposa/)**

![Animación del ramo floreciendo](flor.gif)

## Instalar y correr

Necesitás Python 3.10 o más nuevo.

```bash
git clone https://github.com/lautarobosco/flor-mariposa.git
cd flor-mariposa
python3 -m pip install -r requirements.txt
python3 flor.py
```

En Windows usá `python` en lugar de `python3`. Si tenés instalado `pygame`, desinstalalo antes: se pisa con `pygame-ce`.

## Controles

| Tecla | Qué hace |
|---|---|
| Arrastrar el mouse | Gira el ramo |
| Espacio | Vuelve a florecer |
| C | Cambia la paleta: rosa, azul, dorado, violeta |
| A | Alterna entre puntos finos y letras ASCII |
| T | Muestra u oculta el texto |
| S | Guarda una captura PNG |
| Esc | Sale |

## Versión web

`index.html` es la misma flor rehecha en WebGL, sin dependencias. Para mandarla con una frase, entrá a [`#editar`](https://lautarobosco.github.io/flor-mariposa/#editar), escribila y copiá el link: la frase viaja dentro del link y no se guarda en ningún lado.

## Personalizar

Los ajustes están al principio de `flor.py`:

- `FRASES`: el texto de abajo. Se corta solo en renglones de hasta 39 letras.
- `SEG_CRECER`, `SEG_ABRIR`: velocidad del nacimiento.
- `HUMO`, `HUMO_AL_NACER`, `BRILLO`, `DESTELLOS`: ambiente.
- `MOVIMIENTO`: cuánto se mueven los pétalos.
- `BICHOS`: mariposa y abeja.
- `PALETAS`, `FLORES`, `MARGARITAS`: colores y posición de cada flor.

## Cómo funciona

1. Cada flor, hoja y bicho genera una nube de puntos 3D con `numpy` (unos 300.000 en total).
2. Los puntos se giran, se proyectan en perspectiva y se ordenan por profundidad, así lo cercano tapa a lo lejano.
3. Cada celda de la grilla toma el color del punto visible y se dibuja como un carácter, más lleno cuanto más brilla.
4. `pygame-ce` suma el resplandor y muestra la ventana.

## Créditos

Inspirado en los lirios ASCII de [@halilcolak.dev](https://www.tiktok.com/@halilcolak.dev/video/7720681918139747602). El código está escrito desde cero, con ayuda de Claude.
