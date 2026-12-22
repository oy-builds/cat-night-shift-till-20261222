"""Cat working the night shift at a convenience store.

Pure-stdlib deterministic renderer: draws the scene on a 2x supersampled
raster with analytic shapes, downsamples, and writes a 1024x1024 PNG.
"""
import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S
buf = bytearray(W * H * 3)


def put(x, y, c):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i], buf[i + 1], buf[i + 2] = c


def blend(x, y, c, a):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        buf[i] = int(buf[i] * (1 - a) + c[0] * a)
        buf[i + 1] = int(buf[i + 1] * (1 - a) + c[1] * a)
        buf[i + 2] = int(buf[i + 2] * (1 - a) + c[2] * a)


def rect(x0, y0, x1, y1, c):
    x0, y0, x1, y1 = int(x0 * S), int(y0 * S), int(x1 * S), int(y1 * S)
    row = bytes(c) * max(0, x1 - x0)
    for y in range(max(0, y0), min(H, y1)):
        i = (y * W + max(0, x0)) * 3
        buf[i:i + len(row)] = row


def ellipse(cx, cy, rx, ry, c, a=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        for x in range(int(cx - dx), int(cx + dx) + 1):
            if a >= 1:
                put(x, y, c)
            else:
                blend(x, y, c, a)


def poly(pts, c, a=1.0):
    pts = [(x * S, y * S) for x, y in pts]
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(int(nodes[i]), int(nodes[i + 1]) + 1):
                if a >= 1:
                    put(x, y, c)
                else:
                    blend(x, y, c, a)


def line(x1, y1, x2, y2, w, c, a=1.0):
    x1, y1, x2, y2, w = x1 * S, y1 * S, x2 * S, y2 * S, w * S
    pad = w / 2 + 2
    for y in range(int(min(y1, y2) - pad), int(max(y1, y2) + pad) + 1):
        for x in range(int(min(x1, x2) - pad), int(max(x1, x2) + pad) + 1):
            dx, dy = x2 - x1, y2 - y1
            t = max(0.0, min(1.0, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy or 1)))
            if math.hypot(x - (x1 + t * dx), y - (y1 + t * dy)) <= w / 2:
                if a >= 1:
                    put(x, y, c)
                else:
                    blend(x, y, c, a)


def rrect(x0, y0, x1, y1, r, c):
    rect(x0 + r, y0, x1 - r, y1, c)
    rect(x0, y0 + r, x1, y1 - r, c)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        ellipse(cx, cy, r, r, c)


# tiny 5x7 bitmap font for the few signs
FONT = {
    'A': "01110 10001 10001 11111 10001 10001 10001", 'C': "01110 10001 10000 10000 10000 10001 01110",
    'E': "11111 10000 10000 11110 10000 10000 11111",
    'F': "11111 10000 10000 11110 10000 10000 10000",
    'G': "01110 10001 10000 10111 10001 10001 01111", 'H': "10001 10001 10001 11111 10001 10001 10001",
    'I': "01110 00100 00100 00100 00100 00100 01110", 'M': "10001 11011 10101 10101 10001 10001 10001",
    'N': "10001 11001 10101 10011 10001 10001 10001", 'O': "01110 10001 10001 10001 10001 10001 01110",
    'P': "11110 10001 10001 11110 10000 10000 10000", 'R': "11110 10001 10001 11110 10100 10010 10001",
    'S': "01111 10000 10000 01110 00001 00001 11110", 'T': "11111 00100 00100 00100 00100 00100 00100",
    'U': "10001 10001 10001 10001 10001 10001 01110", '2': "01110 10001 00001 00010 00100 01000 11111",
    '4': "00010 00110 01010 10010 11111 00010 00010", '3': "11110 00001 00001 01110 00001 00001 11110",
    ' ': "00000 00000 00000 00000 00000 00000 00000", '!': "00100 00100 00100 00100 00100 00000 00100",
}


def text(s, cx, cy, size, c):
    w = len(s) * 6 * size - size
    x = cx - w / 2
    for ch in s:
        glyph = FONT[ch].split()
        for gy, row in enumerate(glyph):
            for gx, bit in enumerate(row):
                if bit == '1':
                    rect(x + gx * size, cy + gy * size, x + (gx + 1) * size, cy + (gy + 1) * size, c)
        x += 6 * size


# palette
WALL = (23, 52, 66); WALL2 = (17, 40, 53); TEAL = (16, 122, 116); TEALD = (11, 84, 84)
CREAM = (255, 241, 214); ORANGE = (244, 150, 62); ORANGED = (214, 110, 38)
PINK = (250, 170, 160); DARK = (38, 32, 40); RED = (226, 62, 66); YELLOW = (255, 205, 74)
MINT = (140, 230, 200); BLUE = (84, 156, 214); PURPLE = (138, 110, 200)

# ---- room ----
rect(0, 0, 1024, 1024, WALL)
rect(0, 0, 1024, 120, WALL2)
for x in range(0, 1024, 128):                      # ceiling light panels
    rrect(x + 18, 34, x + 112, 62, 10, (255, 246, 205))
    ellipse(x + 65, 130, 90, 60, (255, 240, 190), 0.10)
rect(0, 880, 1024, 1024, (28, 34, 48))             # floor strip

# window with night sky, left
rrect(36, 150, 300, 470, 18, (10, 26, 48))
rect(36, 150, 300, 168, TEALD); rect(36, 452, 300, 470, TEALD)
rect(160, 150, 176, 470, TEALD)
ellipse(238, 225, 34, 34, (250, 240, 200))
ellipse(222, 214, 30, 30, (10, 26, 48))
for sx, sy in ((80, 200), (120, 300), (90, 390), (250, 360), (210, 420), (70, 260)):
    ellipse(sx, sy, 4, 4, CREAM)
rrect(56, 392, 282, 440, 10, RED)
text("OPEN 24H", 169, 403, 4, (255, 255, 255))

# shelves of snacks, right background
for shelf_y in (210, 330, 450):
    rect(640, shelf_y + 78, 992, shelf_y + 92, (90, 60, 44))
    cols = [RED, YELLOW, MINT, BLUE, PURPLE, ORANGE, PINK, TEAL]
    for i in range(8):
        x = 652 + i * 42
        rrect(x, shelf_y + (i % 3) * 6, x + 34, shelf_y + 78, 5, cols[(i + shelf_y // 10) % 8])
        ellipse(x + 17, shelf_y + 34 + (i % 3) * 6, 9, 9, CREAM)

# clock showing 3:00
ellipse(520, 196, 58, 58, CREAM)
ellipse(520, 196, 58, 58, CREAM)
for ang in range(0, 360, 30):
    a = math.radians(ang)
    ellipse(520 + 46 * math.sin(a), 196 - 46 * math.cos(a), 4, 4, DARK)
line(520, 196, 520, 158, 7, DARK)                  # minute hand up
line(520, 196, 552, 196, 9, RED)                   # hour hand at 3
ellipse(520, 196, 8, 8, DARK)

# ---- cat (behind counter) ----
# ears
poly([(318, 330), (352, 208), (436, 292)], ORANGE)
poly([(612, 330), (578, 208), (494, 292)], ORANGE)
poly([(340, 310), (358, 244), (408, 292)], PINK)
poly([(590, 310), (572, 244), (522, 292)], PINK)
# head + cheeks
ellipse(465, 430, 185, 165, ORANGE)
ellipse(465, 500, 130, 95, (255, 214, 165))
# tabby stripes
for dx, dy, ln in ((-70, -128, 44), (0, -142, 52), (70, -128, 44)):
    line(465 + dx, 430 + dy, 465 + dx, 430 + dy + ln, 15, ORANGED)
for sx, sy, ex, ey in ((292, 430, 340, 438), (298, 478, 346, 474), (638, 430, 590, 438), (632, 478, 584, 474)):
    line(sx, sy, ex, ey, 13, ORANGED)
# sleepy half-lidded eyes looking sideways at the scanner
for ex in (392, 538):
    ellipse(ex, 428, 34, 30, (255, 255, 255))
    ellipse(ex + 12, 434, 15, 17, DARK)
    ellipse(ex + 17, 427, 5, 5, (255, 255, 255))
    poly([(ex - 38, 402), (ex + 38, 402), (ex + 38, 430), (ex - 38, 424)], ORANGE)  # heavy lid
    line(ex - 36, 426, ex + 36, 432, 7, ORANGED)
# brows, nose, flat tired mouth, whiskers
line(356, 384, 424, 396, 9, ORANGED)
line(574, 384, 506, 396, 9, ORANGED)
poly([(450, 492), (480, 492), (465, 508)], (232, 110, 120))
line(465, 508, 465, 522, 6, DARK)
line(438, 530, 492, 530, 7, DARK)
for sx, sy, ex, ey in ((330, 500, 238, 484), (332, 528, 244, 532), (600, 500, 692, 484), (598, 528, 686, 532)):
    line(sx, sy, ex, ey, 5, CREAM)
# body in a tiny uniform vest
ellipse(465, 700, 175, 150, ORANGE)
poly([(372, 590), (558, 590), (610, 800), (320, 800)], TEAL)
poly([(430, 590), (500, 590), (465, 690)], CREAM)
line(465, 690, 465, 800, 8, TEALD)
for by in (716, 756):
    ellipse(465, by, 9, 9, YELLOW)
# name tag on the left chest, clear of the scanning arm
rrect(352, 632, 446, 674, 8, CREAM)
text("MOCHI", 399, 642, 3, TEALD)
# tiny tilted uniform cap between the ears
ellipse(470, 300, 78, 52, TEAL)
rect(392, 296, 548, 314, TEAL)
ellipse(470, 314, 84, 15, TEALD)
ellipse(470, 262, 15, 11, YELLOW)
# under-eye bags: hour six of the shift
line(366, 462, 418, 468, 6, ORANGED)
line(512, 468, 564, 462, 6, ORANGED)
ellipse(330, 492, 26, 14, PINK, 0.55)
ellipse(600, 492, 26, 14, PINK, 0.55)

# ---- counter ----
rect(0, 760, 1024, 1024, TEALD)
rect(0, 760, 1024, 796, (240, 220, 180))
rect(0, 796, 1024, 812, (200, 170, 130))
for x in range(60, 1024, 150):
    rect(x, 850, x + 90, 940, (13, 66, 70))

# till / register, right of cat
rrect(700, 560, 920, 772, 16, (52, 58, 74))
rrect(724, 584, 896, 668, 10, (170, 240, 210))
text("3 AM", 810, 606, 6, TEALD)
for r in range(3):
    for cix in range(5):
        rrect(730 + cix * 34, 684 + r * 26, 756 + cix * 34, 704 + r * 26, 5,
              [RED, YELLOW, MINT, BLUE, CREAM][(r + cix) % 5])
rect(742, 520, 878, 566, CREAM)                    # receipt
for i in range(4):
    rect(758, 530 + i * 9, 862 - i * 18, 535 + i * 9, (170, 170, 170))

# scanner plate with the tuna can in front of the paw, label readable
rrect(588, 722, 724, 780, 14, DARK)
rrect(606, 736, 706, 764, 8, RED)
ellipse(668, 706, 50, 26, (175, 186, 200))         # tuna can
rect(618, 706, 718, 748, (150, 160, 175))
ellipse(668, 748, 50, 15, (120, 130, 145))
rrect(630, 714, 706, 740, 6, BLUE)
text("TUNA", 668, 718, 3, (255, 255, 255))
for i in range(5):                                  # scanner beams under the can
    line(630 + i * 18, 762, 636 + i * 16, 742, 4, (255, 110, 110), 0.85)
# cat's arm reaching over, paw resting on the scanner beside the can
line(566, 690, 600, 698, 56, ORANGE)
ellipse(592, 700, 40, 26, ORANGE)
for tx in (572, 592, 612):
    line(tx, 686, tx, 706, 6, ORANGED)
ellipse(592, 712, 15, 9, PINK)                      # toe bean
# other paw propping up the chin / holding coffee on counter
line(350, 710, 300, 760, 58, ORANGE)
ellipse(296, 766, 40, 24, ORANGE)
rrect(196, 668, 268, 768, 10, CREAM)               # coffee cup
rect(196, 700, 268, 736, RED)
rect(190, 656, 274, 674, (90, 60, 44))
text("COFFEE", 232, 710, 2, (255, 255, 255))
for sx in (218, 246):                               # steam wisps
    line(sx, 640, sx - 8, 618, 6, (210, 225, 225), 0.55)
    line(sx - 8, 618, sx + 6, 596, 6, (210, 225, 225), 0.4)
    line(sx + 6, 596, sx - 4, 574, 6, (210, 225, 225), 0.28)

# tiny mouse customer with a coin, far left of counter
ellipse(96, 726, 34, 28, (170, 175, 190))
ellipse(72, 700, 16, 16, (170, 175, 190))
ellipse(72, 700, 8, 8, PINK)
ellipse(122, 722, 5, 5, DARK)
line(64, 740, 24, 756, 6, PINK)
ellipse(150, 748, 17, 17, YELLOW)
text("3", 150, 738, 3, (170, 120, 20))

# hanging sign
line(820, 120, 820, 160, 5, DARK); line(950, 120, 950, 160, 5, DARK)
rrect(742, 160, 1024 - 6, 214, 12, YELLOW)
text("NIGHT MART", 880, 176, 4, TEALD)


def write_png(path):
    # downsample 2x box filter
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        for x in range(1024):
            r = g = b = 0
            for dy in (0, 1):
                base = ((2 * y + dy) * W + 2 * x) * 3
                r += buf[base] + buf[base + 3]
                g += buf[base + 1] + buf[base + 4]
                b += buf[base + 2] + buf[base + 5]
            i = (y * 1024 + x) * 3
            out[i], out[i + 1], out[i + 2] = r // 4, g // 4, b // 4
    raw = b''.join(b'\x00' + bytes(out[y * 3072:(y + 1) * 3072]) for y in range(1024))

    def chunk(tag, data):
        return struct.pack('>I', len(data)) + tag + data + struct.pack('>I', zlib.crc32(tag + data) & 0xffffffff)

    png = (b'\x89PNG\r\n\x1a\n'
           + chunk(b'IHDR', struct.pack('>IIBBBBB', 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b'IDAT', zlib.compress(raw, 9))
           + chunk(b'IEND', b''))
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'wb') as f:
        f.write(png)
    print(path, len(png))


if __name__ == '__main__':
    write_png('/output/entry.png')
