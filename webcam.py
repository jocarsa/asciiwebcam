#!/usr/bin/env python3

import cv2
import shutil
import sys
import time

CARACTERES = " .'`^,:;Il!i~+_-?][}{1)(|\\/tfjrxnuvczXYUJCLQ0OZmwqpdbkhao*#MW&8%B@$"

FPS_OBJETIVO = 30
UMBRAL_CAMBIO_BRILLO = 8
UMBRAL_CAMBIO_COLOR = 18
NIVELES_COLOR = 16


def cuantizar_color(valor):
    paso = 256 // NIVELES_COLOR
    return (int(valor) // paso) * paso


def crear_celdas_ascii(fotograma, columnas, filas):
    alto_objetivo = max(1, filas - 1)
    ancho_objetivo = max(1, columnas)

    fotograma = cv2.resize(
        fotograma,
        (ancho_objetivo, alto_objetivo),
        interpolation=cv2.INTER_AREA
    )

    celdas = []

    for fila in fotograma:
        fila_celdas = []

        for azul, verde, rojo in fila:
            rojo = cuantizar_color(rojo)
            verde = cuantizar_color(verde)
            azul = cuantizar_color(azul)

            brillo = (rojo + verde + azul) // 3
            indice = brillo * (len(CARACTERES) - 1) // 255
            caracter = CARACTERES[indice]

            fila_celdas.append((caracter, rojo, verde, azul, brillo))

        celdas.append(fila_celdas)

    return celdas


def celda_cambia(a, b):
    if a is None:
        return True

    caracter_a, rojo_a, verde_a, azul_a, brillo_a = a
    caracter_b, rojo_b, verde_b, azul_b, brillo_b = b

    if caracter_a != caracter_b:
        return True

    if abs(brillo_a - brillo_b) >= UMBRAL_CAMBIO_BRILLO:
        return True

    diferencia_color = (
        abs(rojo_a - rojo_b) +
        abs(verde_a - verde_b) +
        abs(azul_a - azul_b)
    )

    return diferencia_color >= UMBRAL_CAMBIO_COLOR


def mover_cursor(fila, columna):
    return f"\x1b[{fila + 1};{columna + 1}H"


def pintar_frame_diferencial(celdas, frame_anterior):
    salida = []
    color_actual = None

    for y, fila in enumerate(celdas):
        for x, celda in enumerate(fila):
            anterior = None

            if frame_anterior is not None:
                if y < len(frame_anterior) and x < len(frame_anterior[y]):
                    anterior = frame_anterior[y][x]

            if not celda_cambia(anterior, celda):
                continue

            caracter, rojo, verde, azul, _ = celda
            color = (rojo, verde, azul)

            salida.append(mover_cursor(y, x))

            if color != color_actual:
                salida.append(f"\x1b[38;2;{rojo};{verde};{azul}m")
                color_actual = color

            salida.append(caracter)

    if salida:
        salida.append("\x1b[0m")
        sys.stdout.write("".join(salida))
        sys.stdout.flush()


def main():
    camara = cv2.VideoCapture(0)

    if not camara.isOpened():
        print("No se ha podido abrir la webcam")
        return

    camara.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
    camara.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

    frame_anterior = None
    tamano_anterior = None
    tiempo_frame = 1 / FPS_OBJETIVO

    sys.stdout.write("\x1b[2J")
    sys.stdout.write("\x1b[?25l")
    sys.stdout.flush()

    try:
        while True:
            inicio = time.time()

            correcto, fotograma = camara.read()

            if not correcto:
                break

            fotograma = cv2.flip(fotograma, 1)

            tamano_terminal = shutil.get_terminal_size()
            tamano_actual = (tamano_terminal.columns, tamano_terminal.lines)

            if tamano_actual != tamano_anterior:
                sys.stdout.write("\x1b[2J")
                sys.stdout.flush()
                frame_anterior = None
                tamano_anterior = tamano_actual

            celdas = crear_celdas_ascii(
                fotograma,
                tamano_terminal.columns,
                tamano_terminal.lines
            )

            pintar_frame_diferencial(celdas, frame_anterior)

            frame_anterior = celdas

            transcurrido = time.time() - inicio
            espera = tiempo_frame - transcurrido

            if espera > 0:
                time.sleep(espera)

    except KeyboardInterrupt:
        pass

    finally:
        camara.release()
        sys.stdout.write("\x1b[0m\n")
        sys.stdout.write("\x1b[?25h\n")
        sys.stdout.flush()


if __name__ == "__main__":
    main()
