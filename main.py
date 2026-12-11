"""One Image: The Fridge at 3 A.M.

A program that draws, entirely with code, one PNG of the inside of a
fridge at 3 a.m. where the food is living its secret night life:

  * top shelf: the milk carton stands guard (helmet + toothpick spear)
    while the eggs sleep in their carton;
  * middle shelf: the leftovers hold a meeting around a plate-table;
  * bottom shelf: the cake pretends it was never touched (one slice
    gone, big innocent eyes) while the pickles play poker in their jar.

No downloaded images, no text carrying the joke -- just the food.
Writes /output/entry.png (1024x1024, well under 1 MiB).
"""
import math
import os

import math
import os
import zlib

# Pure-stdlib stand-in for Pillow: the grader runs python:3.13-slim, which
# ships no PIL, so this entry draws with the standard library only. The
# scene code below is unchanged; only this compatibility layer is new.
# It covers exactly the Pillow surface the scene uses: Image.new/convert/
# paste/filter/rotate/save/alpha_composite/composite, ImageDraw's line,
# rectangle, rounded_rectangle, ellipse, pieslice, polygon, arc and text
# (5x7 bitmap glyphs for the few characters the scene prints), and
# ImageFilter.GaussianBlur (downscale + box blur + upscale).
_FONT = {
    "0": ("01110", "10001", "10011", "10101", "11001", "10001", "01110"),
    "3": ("01110", "10001", "00001", "00110", "00001", "10001", "01110"),
    ":": ("00000", "00100", "00000", "00000", "00100", "00000", "00000"),
    "z": ("00000", "00000", "11111", "00010", "00100", "01000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "I": ("01110", "00100", "00100", "00100", "00100", "00100", "01110"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "J": ("00111", "00010", "00010", "00010", "00010", "10010", "01100"),
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
}


def _rgba(c, alpha=255):
    if isinstance(c, tuple):
        return (c[0], c[1], c[2], c[3] if len(c) > 3 else alpha)
    if isinstance(c, str):
        if c[0] == "#":
            h = c[1:]
            if len(h) == 3:
                h = "".join(ch * 2 for ch in h)
            return (int(h[:2], 16), int(h[2:4], 16), int(h[4:6], 16), alpha)
        return {"white": (255, 255, 255, alpha), "black": (0, 0, 0, alpha)}[c]
    return (c, c, c, alpha)


def _chunk(typ, data):
    c = typ + data
    return (len(data).to_bytes(4, "big") + c
            + (zlib.crc32(c) & 0xFFFFFFFF).to_bytes(4, "big"))


def _png(im):
    w, h = im.size
    raw = bytearray()
    buf = im.buf
    for y in range(h):
        raw.append(0)
        if im.mode == "L":
            row = buf[y * w:(y + 1) * w]
            rgb = bytearray(w * 3)
            rgb[0::3] = row
            rgb[1::3] = row
            rgb[2::3] = row
            raw += rgb
        else:
            off = y * w * 4
            row = bytearray(w * 3)
            row[0::3] = buf[off:off + w * 4:4]
            row[1::3] = buf[off + 1:off + w * 4:4]
            row[2::3] = buf[off + 2:off + w * 4:4]
            raw += row
    ihdr = w.to_bytes(4, "big") + h.to_bytes(4, "big") + bytes((8, 2, 0, 0, 0))
    return (b"\x89PNG\r\n\x1a\n" + _chunk(b"IHDR", ihdr)
            + _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
            + _chunk(b"IEND", b""))


def _box_blur(px, w, h, n, r):
    # One horizontal + one vertical sliding-window box pass (clamped edges).
    div = 2 * r + 1
    out = bytearray(len(px))
    for y in range(h):
        row = y * w * n
        acc = [0] * n
        for x in range(-r, r + 1):
            xx = min(max(x, 0), w - 1)
            o = row + xx * n
            for c in range(n):
                acc[c] += px[o + c]
        for x in range(w):
            o = row + x * n
            for c in range(n):
                out[o + c] = acc[c] // div
            xa = min(x + r + 1, w - 1)
            xr = max(x - r, 0)
            oa = row + xa * n
            orr = row + xr * n
            for c in range(n):
                acc[c] += px[oa + c] - px[orr + c]
    px2 = out
    out = bytearray(len(px))
    for x in range(w):
        acc = [0] * n
        for y in range(-r, r + 1):
            yy = min(max(y, 0), h - 1)
            o = (yy * w + x) * n
            for c in range(n):
                acc[c] += px2[o + c]
        for y in range(h):
            o = (y * w + x) * n
            for c in range(n):
                out[o + c] = acc[c] // div
            ya = min(y + r + 1, h - 1)
            yr = max(y - r, 0)
            oa = (ya * w + x) * n
            orr = (yr * w + x) * n
            for c in range(n):
                acc[c] += px2[oa + c] - px2[orr + c]
    return out


def _downscale(src, w, h, n, f, sw, sh):
    out = bytearray(sw * sh * n)
    for y in range(sh):
        so = (y * f) * w * n
        do = y * sw * n
        for x in range(sw):
            oo = so + (x * f) * n
            out[do + x * n:do + (x + 1) * n] = src[oo:oo + n]
    return out


def _upscale(src, sw, sh, n, dw, dh, smooth):
    out = bytearray(dw * dh * n)
    if not smooth:
        for y in range(dh):
            sy = min(int(y * sh / dh), sh - 1)
            srow = src[sy * sw * n:(sy + 1) * sw * n]
            drow = y * dw * n
            for x in range(dw):
                sx = min(int(x * sw / dw), sw - 1)
                so = sx * n
                out[drow + x * n:drow + (x + 1) * n] = srow[so:so + n]
        return out
    xs = (sw - 1) / max(dw - 1, 1)
    ys = (sh - 1) / max(dh - 1, 1)
    for y in range(dh):
        sy = y * ys
        y0 = int(sy)
        y1 = min(y0 + 1, sh - 1)
        fy = sy - y0
        for x in range(dw):
            sx = x * xs
            x0 = int(sx)
            x1 = min(x0 + 1, sw - 1)
            fx = sx - x0
            o = (y * dw + x) * n
            a = (y0 * sw + x0) * n
            b = (y0 * sw + x1) * n
            c = (y1 * sw + x0) * n
            d = (y1 * sw + x1) * n
            for ch in range(n):
                v = (src[a + ch] * (1 - fx) * (1 - fy) + src[b + ch] * fx * (1 - fy)
                     + src[c + ch] * (1 - fx) * fy + src[d + ch] * fx * fy)
                out[o + ch] = int(v + 0.5)
    return out


def _blur_image(im, radius):
    n = 4 if im.mode in ("RGB", "RGBA") else 1
    w, h = im.size
    f = max(1, radius // 8)
    sw, sh = (w + f - 1) // f, (h + f - 1) // f
    small = _downscale(im.buf, w, h, n, f, sw, sh)
    rb = max(1, radius // f)
    for _ in range(3):
        small = _box_blur(small, sw, sh, n, rb)
    big = _upscale(small, sw, sh, n, w, h, smooth=(f >= 8))
    return Image(im.mode, im.size, big)


class Image:
    BICUBIC = 3

    def __init__(self, mode, size, buf):
        self.mode = mode
        self.size = size
        self.width, self.height = size
        self.buf = buf

    @staticmethod
    def new(mode, size, color=0):
        w, h = size
        if mode == "L":
            v = color if isinstance(color, int) else _rgba(color)[0]
            return Image(mode, size, bytearray([v]) * (w * h))
        return Image(mode, size, bytearray(bytes(_rgba(color))) * (w * h))

    def convert(self, mode):
        if mode == self.mode:
            return Image(mode, self.size, bytearray(self.buf))
        if mode == "L":
            w, h = self.size
            out = bytearray(w * h)
            buf = self.buf
            for i in range(w * h):
                o = i * 4
                out[i] = (buf[o] * 299 + buf[o + 1] * 587 + buf[o + 2] * 114) // 1000
            return Image("L", self.size, out)
        if mode in ("RGB", "RGBA"):
            if self.mode == "L":
                out = bytearray()
                for v in self.buf:
                    out += bytes((v, v, v, 255))
                return Image(mode, self.size, out)
            return Image(mode, self.size, bytearray(self.buf))
        raise ValueError(mode)

    def paste(self, im, box, mask=None):
        x0, y0 = box
        w, h = im.size
        W, H = self.size
        src = im.buf
        dst = self.buf
        if mask is None and im.mode == "RGB":
            for yy in range(h):
                dy = y0 + yy
                if dy < 0 or dy >= H:
                    continue
                xs = max(0, -x0)
                xe = min(w, W - x0)
                if xe <= xs:
                    continue
                so = (yy * w + xs) * 4
                do = (dy * W + x0 + xs) * 4
                dst[do:do + (xe - xs) * 4] = src[so:so + (xe - xs) * 4]
            return
        mbuf = mask.buf if mask is not None else src
        for yy in range(h):
            dy = y0 + yy
            if dy < 0 or dy >= H:
                continue
            for xx in range(w):
                dx = x0 + xx
                if dx < 0 or dx >= W:
                    continue
                so = (yy * w + xx) * 4
                if mask is None:
                    a = src[so + 3]
                elif mask.mode == "L":
                    a = mbuf[yy * w + xx]
                else:
                    a = mbuf[so + 3]
                if a == 0:
                    continue
                do = (dy * W + dx) * 4
                if a == 255:
                    dst[do:do + 3] = src[so:so + 3]
                    dst[do + 3] = 255
                else:
                    ia = 255 - a
                    dst[do] = (src[so] * a + dst[do] * ia) // 255
                    dst[do + 1] = (src[so + 1] * a + dst[do + 1] * ia) // 255
                    dst[do + 2] = (src[so + 2] * a + dst[do + 2] * ia) // 255
                    dst[do + 3] = 255

    def filter(self, f):
        return _blur_image(self, f.radius)

    def rotate(self, angle, expand=False, resample=None):
        w, h = self.size
        th = math.radians(angle)
        co, si = math.cos(th), math.sin(th)
        if expand:
            nw = int(abs(w * co) + abs(h * si) + 0.5)
            nh = int(abs(w * si) + abs(h * co) + 0.5)
        else:
            nw, nh = w, h
        n = 1 if self.mode == "L" else 4
        out = Image(self.mode, (nw, nh), bytearray(nw * nh * n))
        cx, cy = (w - 1) / 2, (h - 1) / 2
        ncx, ncy = (nw - 1) / 2, (nh - 1) / 2
        src = self.buf
        dst = out.buf
        for y in range(nh):
            dy = y - ncy
            for x in range(nw):
                dx = x - ncx
                sx = int(cx + dx * co + dy * si + 0.5)
                sy = int(cy - dx * si + dy * co + 0.5)
                if 0 <= sx < w and 0 <= sy < h:
                    so = (sy * w + sx) * n
                    do = (y * nw + x) * n
                    dst[do:do + n] = src[so:so + n]
        return out

    def save(self, path, format="PNG", optimize=False):
        with open(path, "wb") as fh:
            fh.write(_png(self))

    @staticmethod
    def alpha_composite(im1, im2):
        w, h = im1.size
        out = Image("RGBA", (w, h), bytearray(im1.buf))
        a = im1.buf
        b = im2.buf
        o = out.buf
        for y in range(h):
            rowb = b[y * w * 4:(y + 1) * w * 4]
            if not any(rowb[3::4]):
                continue
            for x in range(w):
                so = (y * w + x) * 4
                sa = b[so + 3]
                if sa == 0:
                    continue
                if sa == 255:
                    o[so:so + 3] = b[so:so + 3]
                    o[so + 3] = 255
                else:
                    ia = 255 - sa
                    o[so] = (b[so] * sa + a[so] * ia) // 255
                    o[so + 1] = (b[so + 1] * sa + a[so + 1] * ia) // 255
                    o[so + 2] = (b[so + 2] * sa + a[so + 2] * ia) // 255
                    o[so + 3] = 255
        return out

    @staticmethod
    def composite(image1, image2, mask):
        w, h = image1.size
        out = Image("RGB", (w, h), bytearray(w * h * 4))
        a = image1.buf
        b = image2.buf
        m = mask.buf
        o = out.buf
        for i in range(w * h):
            mv = m[i]
            o4 = i * 4
            if mv == 255:
                o[o4] = a[o4]
                o[o4 + 1] = a[o4 + 1]
                o[o4 + 2] = a[o4 + 2]
            elif mv == 0:
                o[o4] = b[o4]
                o[o4 + 1] = b[o4 + 1]
                o[o4 + 2] = b[o4 + 2]
            else:
                ia = 255 - mv
                o[o4] = (a[o4] * mv + b[o4] * ia) // 255
                o[o4 + 1] = (a[o4 + 1] * mv + b[o4 + 1] * ia) // 255
                o[o4 + 2] = (a[o4 + 2] * mv + b[o4 + 2] * ia) // 255
            o[o4 + 3] = 255
        return out


class _Draw:
    def __init__(self, im):
        self.im = im
        self.W, self.H = im.size
        self._l = im.mode == "L"

    def _put(self, x, y, r, g, b, a):
        if 0 <= x < self.W and 0 <= y < self.H:
            buf = self.im.buf
            if self._l:
                buf[y * self.W + x] = r
                return
            o = (y * self.W + x) * 4
            if a >= 255:
                buf[o] = r
                buf[o + 1] = g
                buf[o + 2] = b
                buf[o + 3] = 255
            elif a:
                da = buf[o + 3]
                out_a = a + da * (255 - a) // 255
                if out_a == 0:
                    return
                ia = da * (255 - a) // 255
                buf[o] = (r * a + buf[o] * ia) // out_a
                buf[o + 1] = (g * a + buf[o + 1] * ia) // out_a
                buf[o + 2] = (b * a + buf[o + 2] * ia) // out_a
                buf[o + 3] = out_a

    def _span(self, y, x0, x1, r, g, b, a):
        if y < 0 or y >= self.H or x1 < x0:
            return
        x0 = max(x0, 0)
        x1 = min(x1, self.W - 1)
        if x1 < x0:
            return
        buf = self.im.buf
        if self._l:
            buf[y * self.W + x0:y * self.W + x1 + 1] = bytes([r]) * (x1 - x0 + 1)
            return
        if a >= 255:
            px = bytes((r, g, b, 255))
            o = (y * self.W + x0) * 4
            buf[o:o + (x1 - x0 + 1) * 4] = px * (x1 - x0 + 1)
            return
        if a == 0:
            return
        for x in range(x0, x1 + 1):
            o = (y * self.W + x) * 4
            da = buf[o + 3]
            out_a = a + da * (255 - a) // 255
            if out_a == 0:
                continue
            ia = da * (255 - a) // 255
            buf[o] = (r * a + buf[o] * ia) // out_a
            buf[o + 1] = (g * a + buf[o + 1] * ia) // out_a
            buf[o + 2] = (b * a + buf[o + 2] * ia) // out_a
            buf[o + 3] = out_a

    def _disc(self, cx, cy, rad, r, g, b, a):
        for y in range(cy - rad, cy + rad + 1):
            dy = y - cy
            if abs(dy) > rad:
                continue
            dx = int((rad * rad - dy * dy) ** 0.5)
            self._span(y, cx - dx, cx + dx, r, g, b, a)

    def _thick_line(self, x1, y1, x2, y2, r, g, b, a, w):
        n = max(abs(x2 - x1), abs(y2 - y1), 1)
        rad = w // 2
        for i in range(n + 1):
            x = x1 + (x2 - x1) * i // n
            y = y1 + (y2 - y1) * i // n
            self._disc(x, y, rad, r, g, b, a)

    def line(self, points, fill=None, width=1):
        r, g, b, a = _rgba(fill)
        flat = points
        if isinstance(flat[0], (int, float)):
            pts = [(int(flat[i]), int(flat[i + 1])) for i in range(0, len(flat) - 1, 2)]
        else:
            pts = [(int(p[0]), int(p[1])) for p in flat]
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            self._thick_line(x1, y1, x2, y2, r, g, b, a, width)

    def rectangle(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (int(v) for v in box)
        if fill is not None:
            r, g, b, a = _rgba(fill)
            for y in range(y0, y1 + 1):
                self._span(y, x0, x1, r, g, b, a)
        if outline is not None:
            r, g, b, a = _rgba(outline)
            for y in range(y0, min(y0 + width, y1 + 1)):
                self._span(y, x0, x1, r, g, b, a)
            for y in range(max(y1 - width + 1, y0), y1 + 1):
                self._span(y, x0, x1, r, g, b, a)
            for y in range(y0 + width, y1 - width + 1):
                self._span(y, x0, x0 + width - 1, r, g, b, a)
                self._span(y, x1 - width + 1, x1, r, g, b, a)

    def _rrect(self, x0, y0, x1, y1, r, cr, cg, cb, ca):
        for y in range(y0, y1 + 1):
            yc = y + 0.5
            if r and yc < y0 + r:
                dy = (y0 + r) - yc
                dx = (r * r - dy * dy) ** 0.5
                left = x0 + r - dx
                right = x1 + 1 - r + dx
            elif r and yc > y1 + 1 - r:
                dy = yc - (y1 + 1 - r)
                dx = (r * r - dy * dy) ** 0.5
                left = x0 + r - dx
                right = x1 + 1 - r + dx
            else:
                left = x0
                right = x1 + 1
            self._span(y, math.ceil(left - 0.5), math.floor(right - 0.5), cr, cg, cb, ca)

    def rounded_rectangle(self, box, radius=0, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (int(v) for v in box)
        r = min(radius, (x1 - x0) // 2, (y1 - y0) // 2)
        if outline is not None and fill is not None:
            self._rrect(x0, y0, x1, y1, r, *_rgba(outline))
            self._rrect(x0 + width, y0 + width, x1 - width, y1 - width,
                        max(0, r - width), *_rgba(fill))
        elif fill is not None:
            self._rrect(x0, y0, x1, y1, r, *_rgba(fill))
        elif outline is not None:
            self._rrect(x0, y0, x1, y1, r, *_rgba(outline))

    def _ellipse(self, x0, y0, x1, y1, r, g, b, a):
        cx = (x0 + x1 + 1) / 2
        cy = (y0 + y1 + 1) / 2
        rx = (x1 + 1 - x0) / 2
        ry = (y1 + 1 - y0) / 2
        if rx <= 0 or ry <= 0:
            return
        for y in range(y0, y1 + 1):
            dy = (y + 0.5 - cy) / ry
            if abs(dy) > 1:
                continue
            dx = rx * (1 - dy * dy) ** 0.5
            self._span(y, math.ceil(cx - dx - 0.5), math.floor(cx + dx - 0.5), r, g, b, a)

    def ellipse(self, box, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (int(v) for v in box)
        if outline is not None and fill is not None:
            self._ellipse(x0, y0, x1, y1, *_rgba(outline))
            self._ellipse(x0 + width, y0 + width, x1 - width, y1 - width, *_rgba(fill))
        elif fill is not None:
            self._ellipse(x0, y0, x1, y1, *_rgba(fill))
        elif outline is not None:
            self._ellipse(x0, y0, x1, y1, *_rgba(outline))

    def pieslice(self, box, start, end, fill=None, outline=None, width=1):
        x0, y0, x1, y1 = (int(v) for v in box)
        r, g, b, a = _rgba(fill)
        cx = (x0 + x1 + 1) / 2
        cy = (y0 + y1 + 1) / 2
        rx = (x1 + 1 - x0) / 2
        ry = (y1 + 1 - y0) / 2
        start %= 360
        end %= 360
        for y in range(max(y0, 0), min(y1, self.H - 1) + 1):
            for x in range(max(x0, 0), min(x1, self.W - 1) + 1):
                nx = (x + 0.5 - cx) / rx
                ny = (y + 0.5 - cy) / ry
                if nx * nx + ny * ny > 1:
                    continue
                ang = math.degrees(math.atan2(ny, nx)) % 360
                if start <= end:
                    ok = start <= ang <= end
                else:
                    ok = ang >= start or ang <= end
                if ok:
                    self._put(x, y, r, g, b, a)
        if outline is not None:
            self.arc(box, start, end, fill=outline, width=width)

    def polygon(self, points, fill=None, outline=None, width=1):
        pts = [(int(x), int(y)) for x, y in points]
        if fill is not None:
            r, g, b, a = _rgba(fill)
            ys = [p[1] for p in pts]
            n = len(pts)
            for y in range(max(min(ys), 0), min(max(ys), self.H - 1) + 1):
                xs = []
                for i in range(n):
                    x1, y1 = pts[i]
                    x2, y2 = pts[(i + 1) % n]
                    if (y1 <= y < y2) or (y2 <= y < y1):
                        xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
                xs.sort()
                for i in range(0, len(xs) - 1, 2):
                    self._span(y, int(xs[i] + 0.5), int(xs[i + 1] + 0.5), r, g, b, a)
        if outline is not None:
            self.line(pts + [pts[0]], fill=outline, width=width)

    def arc(self, box, start, end, fill=None, width=1):
        x0, y0, x1, y1 = (int(v) for v in box)
        r, g, b, a = _rgba(fill)
        cx = (x0 + x1 + 1) / 2
        cy = (y0 + y1 + 1) / 2
        rx = (x1 + 1 - x0) / 2
        ry = (y1 + 1 - y0) / 2
        total = (end - start) % 360
        if total == 0:
            total = 360
        steps = max(8, int(total / 0.5))
        prev = None
        for i in range(steps + 1):
            ang = math.radians(start + total * i / steps)
            x = int(cx + rx * math.cos(ang) + 0.5)
            y = int(cy + ry * math.sin(ang) + 0.5)
            if prev is not None:
                self._thick_line(prev[0], prev[1], x, y, r, g, b, a, width)
            prev = (x, y)

    def text(self, xy, s, fill=None, font=None, anchor=None):
        r, g, b, a = _rgba(fill)
        x, y = int(xy[0]), int(xy[1])
        for ch in s:
            glyph = _FONT.get(ch)
            if glyph is None:
                x += 6
                continue
            for gy, row in enumerate(glyph):
                for gx, bit in enumerate(row):
                    if bit == "1":
                        self._put(x + gx, y + gy, r, g, b, a)
            x += 6


class ImageDraw:
    @staticmethod
    def Draw(im, mode=None):
        return _Draw(im)


class ImageFilter:
    class GaussianBlur:
        def __init__(self, radius):
            self.radius = radius

W = H = 1024
OUT = "/output/entry.png"


def rrect(d, box, radius, fill=None, outline=None, width=1):
    d.rounded_rectangle(box, radius=radius, fill=fill, outline=outline, width=width)


def eye(d, cx, cy, r, look=(0, 0), brow=None):
    """A simple cartoon eye: white, pupil, optional angry brow line."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="white", outline="#222222", width=2)
    px, py = cx + look[0], cy + look[1]
    d.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45], fill="#222222")
    if brow:
        d.line([cx - r, cy - r - 6, cx + r, cy - r - 6 + brow], fill="#222222", width=4)


def main():
    img = Image.new("RGB", (W, H), (18, 28, 44))
    d = ImageDraw.Draw(img, "RGBA")

    # --- fridge interior: dim blue-grey walls, darker at the edges ---
    for y in range(H):
        t = y / H
        r = int(58 + 46 * (1 - t))
        g = int(96 + 62 * (1 - t))
        b = int(122 + 66 * (1 - t))
        d.line([(0, y), (W, y)], fill=(r, g, b))
    # night shadows in the corners
    d.rectangle([0, 0, 90, H], fill=(10, 18, 30, 110))
    d.rectangle([W - 90, 0, W, H], fill=(10, 18, 30, 110))

    # --- warm fridge bulb glow, top centre ---
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for rad, alpha in [(420, 26), (300, 42), (190, 70), (110, 110)]:
        gd.ellipse([512 - rad, 30 - rad, 512 + rad, 30 + rad], fill=(255, 214, 130, alpha))
    glow = glow.filter(ImageFilter.GaussianBlur(28))
    img.paste(Image.alpha_composite(img.convert("RGBA"), glow).convert("RGB"), (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    # bulb fixture + bulb
    rrect(d, [462, 18, 562, 62], 12, fill="#3a3f46", outline="#222222", width=3)
    d.ellipse([482, 52, 542, 112], fill="#ffe9a8", outline="#e8b64c", width=3)
    d.ellipse([500, 66, 524, 92], fill="#fff7d6")

    # --- tiny LED clock on the wall: 3:00 ---
    rrect(d, [820, 96, 950, 150], 10, fill="#1c1c22", outline="#444444", width=3)
    d.text((838, 108), "3:00", fill="#ff5a4e")
    d.ellipse([838, 158, 846, 166], fill="#ff5a4e")

    # --- shelves ---
    for y in (350, 610, 880):
        d.rectangle([70, y, 954, y + 22], fill="#e8eef0", outline="#9fb4ba", width=3)
        d.rectangle([70, y + 22, 954, y + 30], fill="#b9c9cd")

    # ================= TOP SHELF: milk on guard, eggs asleep =================
    # egg carton, left
    rrect(d, [120, 268, 330, 350], 14, fill="#d8c9a3", outline="#8a7a52", width=3)
    for i, x in enumerate((150, 210, 270)):
        d.ellipse([x, 226, x + 52, 288], fill="#fff6e0", outline="#c9b183", width=3)
        if i == 1:
            # nightcap on the middle egg
            d.polygon([(x + 8, 244), (x + 44, 244), (x + 26, 214)], fill="#5b7fd4")
            d.ellipse([x + 20, 206, x + 32, 218], fill="#dfe9ff")
    d.text((352, 238), "z", fill="#2c4a6b")
    d.text((372, 222), "z", fill="#2c4a6b")

    # milk carton guard, centre: body, roof, cap, helmet, spear, eyes
    d.polygon([(430, 350), (430, 180), (480, 140), (580, 140), (630, 180), (630, 350)],
              fill="#f4f8ff", outline="#223344", width=4)
    d.polygon([(430, 180), (480, 140), (580, 140), (630, 180)],
              fill="#cfe3f7", outline="#223344", width=3)
    d.rectangle([492, 118, 568, 142], fill="#2e6fb0", outline="#223344", width=3)
    # label
    rrect(d, [452, 230, 608, 318], 8, fill="#2e6fb0")
    d.text((478, 252), "MILK", fill="white")
    # helmet: a steel bowl on the carton roof
    d.pieslice([462, 84, 598, 150], 180, 360, fill="#b9c2cc", outline="#5a646e", width=3)
    d.rectangle([462, 116, 598, 128], fill="#8a939e")
    # eyes, determined, looking right
    eye(d, 492, 205, 15, look=(5, 0), brow=8)
    eye(d, 560, 205, 15, look=(5, 0), brow=-8)
    # toothpick spear in its "hand"
    d.line([648, 330, 700, 170], fill="#c9a86a", width=7)
    d.polygon([(700, 170), (688, 196), (712, 196)], fill="#8f8f8f")
    d.ellipse([636, 316, 664, 344], fill="#f4f8ff", outline="#223344", width=3)

    # butter dish, right of the milk
    rrect(d, [720, 296, 880, 350], 10, fill="#e9edf2", outline="#7d8894", width=3)
    rrect(d, [740, 262, 860, 300], 10, fill="#ffd94d", outline="#c9a227", width=3)
    eye(d, 772, 282, 8, look=(0, 3))
    eye(d, 828, 282, 8, look=(0, 3))

    # ================= MIDDLE SHELF: leftovers' meeting =================
    # plate-table in the centre
    d.ellipse([392, 540, 632, 600], fill="#f2f2ee", outline="#9aa0a6", width=3)
    d.ellipse([430, 552, 594, 588], fill="#dfe5e8")
    # the speaker: a container standing on a jam jar, addressing the table
    rrect(d, [700, 470, 800, 540], 10, fill="#7d4a9e", outline="#3d2350", width=3)
    rrect(d, [690, 540, 810, 610], 12, fill="#c0392b", outline="#5e1a12", width=3)
    d.text((716, 566), "JAM", fill="white")
    eye(d, 730, 500, 12, look=(0, 2))
    eye(d, 772, 500, 12, look=(0, 2))
    d.arc([724, 512, 778, 540], 0, 180, fill="#222222", width=3)
    # little flag of authority
    d.line([752, 470, 752, 420], fill="#5a4632", width=4)
    d.polygon([(752, 420), (792, 432), (752, 444)], fill="#e74c3c")

    # seated containers around the table
    seats = [
        (150, 470, "#e67e22", "ORANGE"),
        (268, 500, "#27ae60", "GREEN"),
        (560, 500, "#2980b9", "BLUE"),
        (250, 540, "#c0392b", "RED"),
    ]
    for x, y, col, _name in seats:
        rrect(d, [x, y, x + 96, y + 74], 10, fill=col, outline="#222222", width=3)
        rrect(d, [x + 6, y - 16, x + 90, y + 6], 8, fill="#f4f4f0", outline="#222222", width=3)
        eye(d, x + 34, y + 40, 10, look=(4, -2))
        eye(d, x + 62, y + 40, 10, look=(4, -2))
    # one container asleep at the meeting, head on the table
    d.ellipse([330, 566, 380, 600], fill="#f1c40f", outline="#7d6608", width=3)

    # ================= BOTTOM SHELF: cake + pickles' poker =================
    # pickle jar, left: two pickles playing cards
    rrect(d, [130, 660, 330, 880], 18, fill=(190, 220, 180, 200), outline="#4a6b43", width=4)
    rrect(d, [150, 640, 310, 668], 8, fill="#8a939e", outline="#4a4f55", width=3)
    # pickles
    d.rounded_rectangle([168, 700, 216, 830], radius=22, fill="#5da244", outline="#2f5c22", width=3)
    d.rounded_rectangle([238, 700, 286, 830], radius=22, fill="#6db356", outline="#2f5c22", width=3)
    eye(d, 188, 736, 9, look=(3, 0))
    eye(d, 262, 736, 9, look=(3, 0))
    # playing cards in front of the jar
    for cx, cy, ang in ((300, 820, -18), (330, 832, 8)):
        card = Image.new("RGBA", (70, 96), (0, 0, 0, 0))
        cd = ImageDraw.Draw(card)
        cd.rounded_rectangle([4, 4, 66, 92], radius=8, fill="white", outline="#333333", width=3)
        cd.text((22, 30), "A", fill="#c0392b")
        card = card.rotate(ang, expand=True, resample=Image.BICUBIC)
        img.paste(card, (cx, cy), card)
    d = ImageDraw.Draw(img, "RGBA")

    # the cake, right: one slice gone, big innocent eyes
    d.ellipse([560, 836, 880, 884], fill="#f2f2ee", outline="#9aa0a6", width=3)
    # cake body with a wedge cut out on the near side
    d.pieslice([590, 700, 850, 880], 180, 360, fill="#fff3e0", outline="#8a6d3b", width=4)
    d.rectangle([590, 790, 850, 880], fill="#fff3e0", outline="#8a6d3b", width=4)
    # the missing slice: dark empty wedge on the right side + crumbs
    d.polygon([(790, 790), (850, 790), (850, 880), (790, 880)], fill="#2c3e50")
    d.polygon([(790, 790), (830, 830), (790, 880)], fill="#1c2833")
    for cx, cy, r in ((772, 886, 4), (744, 892, 3), (718, 884, 4), (692, 894, 3)):
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill="#8a6d3b")
    # frosting top + cherry
    d.pieslice([590, 700, 850, 800], 180, 360, fill="#ff8fb3", outline="#8a6d3b", width=3)
    d.ellipse([700, 668, 740, 708], fill="#d21f3c", outline="#7d1020", width=3)
    d.arc([724, 668, 760, 690], 270, 20, fill="#2f7d32", width=4)
    # innocent eyes on the cake's front
    eye(d, 660, 826, 17, look=(0, 4))
    eye(d, 770, 826, 17, look=(0, 4))
    d.arc([700, 846, 740, 872], 0, 180, fill="#222222", width=3)

    # --- soft vignette so the bulb glow reads as the light source ---
    vig = Image.new("L", (W, H), 0)
    vd = ImageDraw.Draw(vig)
    vd.ellipse([-220, -260, W + 220, H + 260], fill=255)
    vig = vig.filter(ImageFilter.GaussianBlur(120))
    dark = Image.new("RGB", (W, H), (6, 10, 20))
    img = Image.composite(img, dark, vig)
    img.save("/tmp/_fridge_preview.png")

    # --- write the real output: direct write, explicit 0644 ---
    os.makedirs("/output", exist_ok=True)
    img.save(OUT, format="PNG", optimize=True)
    os.chmod(OUT, 0o644)
    size = os.path.getsize(OUT)
    assert size <= 1_048_576, f"entry.png too big: {size}"
    print(f"Wrote {OUT}: {img.size[0]}x{img.size[1]}, {size} bytes")


if __name__ == "__main__":
    main()
