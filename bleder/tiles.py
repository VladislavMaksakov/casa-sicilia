import cairocffi as cairo, math, random
from PIL import Image, ImageFilter
import numpy as np
CREAM = (0.89, 0.84, 0.74); BLUE = (0.16, 0.27, 0.58); BLUE2 = (0.33, 0.45, 0.72); OCHRE = (0.76, 0.56, 0.24)

def petal(cr, cx, cy, ang, r0, r1, w):
    cr.save(); cr.translate(cx, cy); cr.rotate(ang)
    cr.move_to(r0, 0); cr.curve_to(r0+(r1-r0)*0.3, -w, r0+(r1-r0)*0.8, -w*0.8, r1, 0)
    cr.curve_to(r0+(r1-r0)*0.8, w*0.8, r0+(r1-r0)*0.3, w, r0, 0); cr.close_path(); cr.restore()

def tile(N=512):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, N, N); cr = cairo.Context(s)
    cr.set_source_rgb(*CREAM); cr.paint()
    c = N/2
    # corner quarter-rings -> full rings across 4 tiles
    for (x, y) in ((0, 0), (N, 0), (0, N), (N, N)):
        cr.set_source_rgb(*BLUE); cr.set_line_width(N*0.035); cr.arc(x, y, N*0.30, 0, 2*math.pi); cr.stroke()
        cr.set_line_width(N*0.012); cr.arc(x, y, N*0.36, 0, 2*math.pi); cr.stroke()
        for k in range(8):
            petal(cr, x, y, k*math.pi/4+math.pi/8, N*0.02, N*0.25, N*0.05); cr.set_source_rgb(*BLUE2); cr.fill()
        cr.set_source_rgb(*OCHRE); cr.arc(x, y, N*0.05, 0, 2*math.pi); cr.fill()
    # mid-edge leaves
    for (x, y, a) in ((c, 0, math.pi/2), (c, N, -math.pi/2), (0, c, 0), (N, c, math.pi)):
        for d in (-0.5, 0.5):
            petal(cr, x, y, a+d, N*0.02, N*0.2, N*0.045); cr.set_source_rgb(*BLUE); cr.fill()
    # central rosette
    cr.set_source_rgb(*BLUE); cr.set_line_width(N*0.02); cr.arc(c, c, N*0.22, 0, 2*math.pi); cr.stroke()
    for k in range(8):
        petal(cr, c, c, k*math.pi/4, N*0.04, N*0.2, N*0.06); cr.set_source_rgb(*BLUE); cr.fill()
        petal(cr, c, c, k*math.pi/4+math.pi/8, N*0.05, N*0.13, N*0.03); cr.set_source_rgb(*OCHRE); cr.fill()
    cr.set_source_rgb(*CREAM); cr.arc(c, c, N*0.045, 0, 2*math.pi); cr.fill()
    cr.set_source_rgb(*BLUE); cr.arc(c, c, N*0.025, 0, 2*math.pi); cr.fill()
    # grout
    cr.set_source_rgb(0.72, 0.68, 0.6); cr.set_line_width(N*0.012); cr.rectangle(0, 0, N, N); cr.stroke()
    buf = np.ndarray((N, N, 4), np.uint8, s.get_data())[..., [2, 1, 0]].copy()
    im = Image.fromarray(buf)
    # hand-made glaze unevenness
    rng = np.random.default_rng(2); nz = rng.normal(0, 1, (N//16, N//16)).astype(np.float32)
    nz = np.asarray(Image.fromarray(((nz+3)*40).clip(0, 255).astype(np.uint8)).resize((N, N), Image.BICUBIC)).astype(np.float32)/255
    a = np.asarray(im).astype(np.float32)*(0.92+0.1*nz[..., None])
    return Image.fromarray(a.clip(0, 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.6))
tile().save('tex/fartuh-synii.jpg', quality=93)

def plate(N=1024):
    s = cairo.ImageSurface(cairo.FORMAT_RGB24, N, N); cr = cairo.Context(s)
    cr.set_source_rgb(*CREAM); cr.paint(); c = N/2
    BEIGE = (0.80, 0.72, 0.58)
    cr.set_source_rgb(*BLUE); cr.arc(c, c, N*0.49, 0, 2*math.pi); cr.set_line_width(N*0.02); cr.stroke()
    cr.set_source_rgb(*OCHRE); cr.arc(c, c, N*0.455, 0, 2*math.pi); cr.set_line_width(N*0.03); cr.stroke()
    for k in range(24):  # rim scallops
        a = k*2*math.pi/24
        petal(cr, c, c, a, N*0.36, N*0.44, N*0.035); cr.set_source_rgb(*BLUE); cr.fill()
        cr.set_source_rgb(*BLUE2); cr.arc(c+math.cos(a+math.pi/24)*N*0.41, c+math.sin(a+math.pi/24)*N*0.41, N*0.01, 0, 2*math.pi); cr.fill()
    cr.set_source_rgb(*BLUE); cr.set_line_width(N*0.012); cr.arc(c, c, N*0.34, 0, 2*math.pi); cr.stroke()
    cr.set_source_rgb(*BEIGE); cr.arc(c, c, N*0.32, 0, 2*math.pi); cr.fill()
    for k in range(12):
        petal(cr, c, c, k*math.pi/6, N*0.06, N*0.31, N*0.07); cr.set_source_rgb(*BLUE); cr.fill()
        petal(cr, c, c, k*math.pi/6, N*0.09, N*0.25, N*0.03); cr.set_source_rgb(*CREAM); cr.fill()
        petal(cr, c, c, k*math.pi/6+math.pi/12, N*0.08, N*0.2, N*0.035); cr.set_source_rgb(*OCHRE); cr.fill()
    cr.set_source_rgb(*BLUE); cr.arc(c, c, N*0.07, 0, 2*math.pi); cr.fill()
    cr.set_source_rgb(*OCHRE); cr.arc(c, c, N*0.035, 0, 2*math.pi); cr.fill()
    buf = np.ndarray((N, N, 4), np.uint8, s.get_data())[..., [2, 1, 0]].copy()
    return Image.fromarray(buf).filter(ImageFilter.GaussianBlur(0.8))
plate().save('tex/tarilka.jpg', quality=93)
