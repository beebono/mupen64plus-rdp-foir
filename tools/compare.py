#!/usr/bin/env python3
"""compare.py dump.fdump foir.rdram angry.rdram out_prefix: decodes both framebuffers, writes out_prefix_{foir,angry,diff}.png and prints statistics.
The first line is the buffer the VI shows. A capture of a double-buffered game draws into another one (the shown buffer is then the snapshot's, equal on both sides
whatever was drawn), so every other 16 / 32-bit colour image the dump's commands set is compared too (out_prefix_<address>_{foir,angry}.png), and the last line counts
the RDRAM bytes that differ anywhere."""
import struct
import sys

import numpy as np
from PIL import Image


def read_hdr(path):
    with open(path, 'rb') as f:
        h = f.read(8 + 4 + 28 + 8)
    magic, size = h[:8], struct.unpack('<I', h[8:12])[0]
    vi = struct.unpack('<7I', h[12:40])
    return size, vi


def fb_region(vi):
    status, origin, width, hs, vs, xs, ys = vi
    typ = status & 3
    hstart, hend = (hs >> 16) & 0x3FF, hs & 0x3FF
    vstart, vend = (vs >> 16) & 0x3FF, vs & 0x3FF
    w = ((hend - hstart) * (xs & 0xFFF)) >> 10
    h = (((vend - vstart) >> 1) * (ys & 0xFFF)) >> 10
    return typ, origin & 0xFFFFFF, width & 0xFFF, w, h


def decode(rdram, typ, origin, stride, w, h):
    """rdram is host-word order: byte address a lives at index a^3"""
    words = np.frombuffer(rdram, dtype='<u4')
    img = np.zeros((h, w, 3), np.uint8)
    cvg = np.zeros((h, w), np.uint8)
    if typ == 2:
        h16 = np.frombuffer(rdram, dtype='<u2')
        idx = ((origin >> 1) + np.arange(h)[:, None] * stride + np.arange(w)[None, :]) ^ 1
        p = h16[idx % len(h16)].astype(np.uint32)
        r, g, b = (p >> 11) & 31, (p >> 6) & 31, (p >> 1) & 31
        img[..., 0] = (r << 3) | (r >> 2)
        img[..., 1] = (g << 3) | (g >> 2)
        img[..., 2] = (b << 3) | (b >> 2)
    elif typ == 3:
        idx = (origin >> 2) + np.arange(h)[:, None] * stride + np.arange(w)[None, :]
        p = words[idx % len(words)]
        img[..., 0] = (p >> 24) & 255
        img[..., 1] = (p >> 16) & 255
        img[..., 2] = (p >> 8) & 255
    return img


def color_images(dump, size):
    """(address, 16 / 32-bit type, width) of the colour images the dump's commands set, in order, each once"""
    with open(dump, 'rb') as f:
        f.seek(40)
        ncmds = struct.unpack('<I', f.read(4))[0]
        f.seek(48 + size)
        data = f.read()
    out, o = [], 0
    for _ in range(ncmds):
        if o + 4 > len(data):
            break
        nw = struct.unpack_from('<I', data, o)[0]
        if nw >= 2:
            w0, w1 = struct.unpack_from('<2I', data, o + 4)
            if (w0 >> 24) & 0x3F == 0x3F and (w0 >> 19) & 3 >= 2:
                e = (w1 & 0xFFFFFF, (w0 >> 19) & 3, (w0 & 0x3FF) + 1)
                if e not in out:
                    out.append(e)
        o += 4 + 4 * nw
    return out


def stats(A, B, label, diff_path=None):
    d = np.abs(A.astype(int) - B.astype(int))
    dm = d.max(axis=2)
    if diff_path:
        Image.fromarray(np.clip(dm * 4, 0, 255).astype(np.uint8)).save(diff_path)
    n = dm.size
    bad = int((dm > 0).sum())
    bad8 = int((dm > 8).sum())
    bad32 = int((dm > 32).sum())
    print("%s  differing pixels: %d (%.2f%%)  >8: %d (%.2f%%)  >32: %d (%.2f%%)  max diff %d  mean %.3f" % (
        label, bad, 100.0 * bad / n, bad8, 100.0 * bad8 / n, bad32, 100.0 * bad32 / n, int(dm.max()), d.mean()))


def main():
    dump, a_path, b_path, prefix = sys.argv[1:5]
    size, vi = read_hdr(dump)
    typ, origin, stride, w, h = fb_region(vi)
    ra, rb = open(a_path, 'rb').read(), open(b_path, 'rb').read()
    shown = typ >= 2 and w > 0 and h > 0
    if shown:
        A = decode(ra, typ, origin, stride, w, h)
        B = decode(rb, typ, origin, stride, w, h)
        Image.fromarray(A).save(prefix + '_foir.png')
        Image.fromarray(B).save(prefix + '_angry.png')
        stats(A, B, "%dx%d" % (w, h), prefix + '_diff.png')
    else:
        print("blank VI")
    for addr, t, cw in color_images(dump, size):
        bpp = 2 if t == 2 else 4
        if shown and t == typ and addr <= origin < addr + 16 * cw * bpp:      # the buffer the first line compared (the VI origin is a line or two into it)
            continue
        ch = h if shown and h > 0 else 240
        A = decode(ra, t, addr, cw, cw, ch)
        B = decode(rb, t, addr, cw, cw, ch)
        Image.fromarray(A).save('%s_%06x_foir.png' % (prefix, addr))
        Image.fromarray(B).save('%s_%06x_angry.png' % (prefix, addr))
        stats(A, B, "drawn buffer %06x %dx%d (not the shown one)" % (addr, cw, ch))
    x = np.frombuffer(ra, np.uint8)
    y = np.frombuffer(rb, np.uint8)
    n = min(len(x), len(y))
    ne = np.nonzero(x[:n] != y[:n])[0]
    if len(ne):
        print("RDRAM: %d differing bytes in all, the first at %06x" % (len(ne), int(ne[0]) ^ 3))
    return 0


if __name__ == '__main__':
    sys.exit(main())
