"""Draws the map's own tileable surfaces (grey, tinted by each material).  python3 Tools/make_textures.py"""
import os
import numpy as np
from PIL import Image

N = 512
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "map_textures")
Y, X = np.mgrid[0:N, 0:N]


def noise(seed, cells, octaves=5):
    r, out, amp, tot = np.random.default_rng(seed), np.zeros((N, N)), 1.0, 0
    for _ in range(octaves):
        g = r.random((cells, cells))
        u, v = X * cells / N, Y * cells / N
        i, j = u.astype(int), v.astype(int)
        f, k = u - i, v - j
        f, k = f * f * (3 - 2 * f), k * k * (3 - 2 * k)
        a, b = g[j % cells, i % cells], g[j % cells, (i + 1) % cells]
        c, d = g[(j + 1) % cells, i % cells], g[(j + 1) % cells, (i + 1) % cells]
        out += amp * ((a * (1 - f) + b * f) * (1 - k) + (c * (1 - f) + d * f) * k)
        tot += amp
        amp *= .55
        cells = min(cells * 2, N)
    return out / tot


def grid(px, line):
    return ((X % px) < line) | ((Y % px) < line)


def cell_value(px, py, seed):
    r = np.random.default_rng(seed).random((N // py, N // px))
    return r[Y // py, X // px]


def save(name, v):
    Image.fromarray((np.clip(v, 0, 1) * 255).astype("uint8"), "L").convert("RGB").save(os.path.join(OUT, name + ".png"))


crack = np.abs(noise(9, 4) - .5) < .006
save("concrete", .55 + .5 * (noise(1, 6) - .2) - .35 * crack - .12 * (noise(2, 128, 2) > .72))
stain = np.clip((noise(4, 3) - .52) * 5, 0, 1)
save("plaster", .92 - .4 * stain - .10 * noise(5, 64, 2) - .3 * (np.abs(noise(6, 5) - .5) < .004))
g = grid(64, 4)
save("tile", np.where(g, .28, .80 + .16 * cell_value(64, 64, 7)) - .45 * np.clip((noise(8, 4) - .5) * 3, 0, 1))
save("wood", np.where((X % 128) < 4, .15, .55 + .28 * cell_value(128, N, 3) + .35 * (noise(11, 4)[Y // 8 % N, X] - .5)) - .12 * noise(12, 128, 2))
rivet = ((X % 128 - 14) ** 2 + (Y % 128 - 14) ** 2) < 14
save("metal", np.where(grid(256, 5), .3, .75) + .22 * rivet - .45 * np.clip((noise(13, 5) - .52) * 5, 0, 1) - .1 * noise(14, 64, 2))
check = ((X // 128 + Y // 128) % 2) == 0
save("checker", np.where(check, .95, .33) - .30 * noise(15, 6))
save("cloth", .45 + .5 * (.5 + .5 * np.sin(X * 2 * np.pi * 8 / N)) - .15 * noise(16, 32, 3))
save("plain", .90 - .16 * noise(17, 8))
save("hazard", np.where(((X + Y) // 64) % 2 == 0, 1.0, .05) - .2 * noise(18, 16))
