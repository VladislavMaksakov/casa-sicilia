import bpy, bmesh, math, sys
from mathutils import Vector

OUT = sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else '/tmp/bl'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
H = 3.0  # wall height

def col(name):
    c = bpy.data.collections.new(name); sc.collection.children.link(c); return c
C_WALL, C_FLOOR, C_CEIL, C_KIT, C_CUT, C_ENV, C_TXT = [col(n) for n in
    ['Стіни', 'Підлога', 'Стеля', 'Кухня', 'Вирізи', 'Оточення', 'Підписи']]

def box(name, x0, y0, z0, x1, y1, z1, mat=None, c=None, bevel=0.0):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co = Vector((v.co.x*abs(x1-x0), v.co.y*abs(y1-y0), v.co.z*abs(z1-z0)))
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me)
    o.location = ((x0+x1)/2, (y0+y1)/2, (z0+z1)/2)
    (c or sc.collection).objects.link(o)
    if mat: me.materials.append(mat)
    if bevel:
        m = o.modifiers.new('bev', 'BEVEL'); m.width = bevel; m.segments = 2
    return o

def cyl(name, loc, r, depth, rot=(0, 0, 0), mat=None, c=None, verts=32):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r, depth=depth)
    bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = loc; o.rotation_euler = rot
    (c or sc.collection).objects.link(o)
    if mat: me.materials.append(mat)
    for p in me.polygons: p.use_smooth = True
    return o

# ---------- materials ----------
def mat(name, rgb, rough=0.5, metal=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    return m

def noisy(m, scale=6, strength=0.15, c2=None):
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = 8
    nt.links.new(tc.outputs['Object'], n.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = strength
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if c2:
        mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
        mix.inputs[6].default_value = (*c2[0], 1); mix.inputs[7].default_value = (*c2[1], 1)
        nt.links.new(n.outputs['Fac'], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    return m

def tiles(name, c1, c2, mortar, scale, rough=0.7):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeNewGeometry')
    br = nt.nodes.new('ShaderNodeTexBrick'); br.offset = 0.5
    br.inputs['Color1'].default_value = (*c1, 1); br.inputs['Color2'].default_value = (*c2, 1)
    br.inputs['Mortar'].default_value = (*mortar, 1); br.inputs['Scale'].default_value = scale
    br.inputs['Mortar Size'].default_value = 0.012; br.inputs['Brick Width'].default_value = 1.0
    br.inputs['Row Height'].default_value = 1.0
    nt.links.new(tc.outputs['Position'], br.inputs['Vector'])
    nt.links.new(br.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.3
    nt.links.new(br.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def wood(name, base, dark, rough=0.45, scale=2.0):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (scale, scale*12, scale)
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 3; w.inputs['Distortion'].default_value = 6
    w.inputs['Detail'].default_value = 4
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    mix = nt.nodes.new('ShaderNodeMix'); mix.data_type = 'RGBA'
    mix.inputs[6].default_value = (*base, 1); mix.inputs[7].default_value = (*dark, 1)
    nt.links.new(w.outputs['Fac'], mix.inputs[0]); nt.links.new(mix.outputs[2], b.inputs['Base Color'])
    return m

M_PLASTER = noisy(mat('Вапняна штукатурка', (0.86, 0.82, 0.74), 0.9), 4, 0.08, ((0.84, 0.79, 0.70), (0.90, 0.87, 0.80)))
M_TERRA = tiles('Теракота', (0.55, 0.25, 0.13), (0.62, 0.31, 0.17), (0.6, 0.55, 0.48), 2.8)
M_CONC = noisy(mat('Бетон', (0.5, 0.5, 0.48), 0.8), 3, 0.05)
M_WCTILE = tiles('Зелений зелліж', (0.16, 0.33, 0.27), (0.20, 0.40, 0.32), (0.85, 0.83, 0.78), 10, 0.25)
M_CAB = mat('Фасади кремові', (0.80, 0.76, 0.66), 0.45)
def travertine(name, c1, c2, rough=0.38):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = rough
    g = nt.nodes.new('ShaderNodeNewGeometry')
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.2, 1.2, 9)   # bands
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 3; n.inputs['Detail'].default_value = 12; n.inputs['Distortion'].default_value = 1.5
    nt.links.new(g.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (*c1, 1); cr.color_ramp.elements[1].color = (*c2, 1)
    cr.color_ramp.elements[0].position = 0.35; cr.color_ramp.elements[1].position = 0.65
    nt.links.new(n.outputs['Fac'], cr.inputs['Fac'])
    vo = nt.nodes.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 140
    nt.links.new(g.outputs['Position'], vo.inputs['Vector'])
    pr = nt.nodes.new('ShaderNodeMapRange'); pr.inputs['From Min'].default_value = 0.0; pr.inputs['From Max'].default_value = 0.08
    nt.links.new(vo.outputs['Distance'], pr.inputs['Value'])
    mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.25
    nt.links.new(cr.outputs['Color'], mx.inputs[6]); nt.links.new(pr.outputs['Result'], mx.inputs[7])
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.12; bp.inputs['Distance'].default_value = 0.002
    nt.links.new(pr.outputs['Result'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M_STONE = travertine('Травертин', (0.74, 0.66, 0.54), (0.86, 0.80, 0.70))
def marble(name):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Roughness'].default_value = 0.22
    g = nt.nodes.new('ShaderNodeNewGeometry')
    w = nt.nodes.new('ShaderNodeTexWave'); w.inputs['Scale'].default_value = 9; w.inputs['Distortion'].default_value = 14; w.inputs['Detail'].default_value = 8; w.inputs['Detail Scale'].default_value = 2
    nt.links.new(g.outputs['Position'], w.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.52, 0.47, 0.40, 1); cr.color_ramp.elements[1].color = (0.88, 0.85, 0.79, 1)
    cr.color_ramp.elements[0].position = 0.0; cr.color_ramp.elements[1].position = 0.12
    nt.links.new(w.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    return m
M_MARBLE = travertine('Вапняк аксесуари', (0.80, 0.75, 0.66), (0.90, 0.86, 0.78), 0.85)
M_SPONGE = noisy(mat('Губка', (0.78, 0.62, 0.30), 0.95), 300, 0.6)
M_BRASS = mat('Латунь', (0.80, 0.62, 0.32), 0.3, 1.0)
M_OAK = wood('Дуб', (0.50, 0.33, 0.18), (0.36, 0.22, 0.11))
M_BEAM = wood('Балки', (0.26, 0.16, 0.08), (0.14, 0.08, 0.04), 0.7, 1.0)
M_STEEL = mat('Нержавійка', (0.7, 0.7, 0.7), 0.25, 1.0)
M_BLACKGL = mat('Чорне скло', (0.02, 0.02, 0.02), 0.08)
M_FRAME = wood('Рами дуб', (0.38, 0.22, 0.11), (0.28, 0.15, 0.07), 0.5)
M_GLASS = bpy.data.materials.new('Скло'); M_GLASS.use_nodes = True
gb = M_GLASS.node_tree.nodes['Principled BSDF']; gb.inputs['Transmission Weight'].default_value = 1.0
gb.inputs['Roughness'].default_value = 0.0; gb.inputs['IOR'].default_value = 1.05
M_LINEN = noisy(mat('Льон', (0.78, 0.73, 0.63), 0.95), 60, 0.2)
M_LEMON = mat('Лимон', (0.85, 0.62, 0.05), 0.45)
M_BOWL = mat('Кераміка', (0.72, 0.55, 0.36), 0.6)
M_SEA = mat('Море', (0.005, 0.05, 0.16), 0.08)
M_HILL = noisy(mat('Схил', (0.10, 0.14, 0.05), 0.9), 2, 0.6, ((0.07, 0.11, 0.04), (0.20, 0.19, 0.09)))
M_BOTTLE = mat('Пляшки', (0.05, 0.12, 0.04), 0.1)
M_LED = bpy.data.materials.new('LED'); M_LED.use_nodes = True
_e = M_LED.node_tree.nodes['Principled BSDF']; _e.inputs['Emission Color'].default_value = (1, 0.72, 0.42, 1); _e.inputs['Emission Strength'].default_value = 8
M_TREE = noisy(mat('Крона', (0.12, 0.17, 0.07), 0.9), 3, 0.8, ((0.08, 0.13, 0.05), (0.20, 0.24, 0.10)))
M_PASTA = mat('Паста', (0.85, 0.62, 0.25), 0.7); M_RICE = mat('Рис', (0.9, 0.88, 0.82), 0.8)
M_LENTIL = mat('Сочевиця', (0.45, 0.22, 0.1), 0.8); M_BEANS = mat('Квасоля', (0.85, 0.8, 0.68), 0.7)
M_COFFEEB = mat('Кава зерна', (0.16, 0.08, 0.04), 0.6); M_FLOUR = mat('Борошно', (0.95, 0.93, 0.88), 0.9)
M_TOMATO = mat('Томати', (0.45, 0.04, 0.02), 0.3); M_APRICOT = mat('Абрикос', (0.85, 0.42, 0.05), 0.3)
M_PICKLE = mat('Огірки', (0.25, 0.32, 0.08), 0.3); M_OIL = mat('Олія', (0.55, 0.45, 0.06), 0.1)
M_CREAM = mat('Кремовий пластик', (0.85, 0.8, 0.68), 0.3)
M_WICKER = noisy(mat('Лоза', (0.55, 0.38, 0.2), 0.8), 80, 0.6, ((0.45, 0.3, 0.15), (0.65, 0.48, 0.28)))
import os
TEX = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'tex')
def imgmat(name, file, period_x, period_y, rough=0.5, bump=0.1):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough
    g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1/period_x, 1/period_x, 1/period_y)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, file))
    t.projection = 'BOX'; t.projection_blend = 0.0
    nt.links.new(g.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump; bp.invert = True
    nt.links.new(t.outputs['Color'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M_FLOORK = imgmat('Підлога кухні (октагон з синіми вставками)', 'pidloga.jpg', 0.90, 0.90, 0.55, 0.15)
M_FART = imgmat('Фартух (синя майоліка)', 'fartuh-synii.jpg', 0.15, 0.15, 0.2, 0.05)
M_OLIVE = mat('Фасади оливкові', (0.29, 0.31, 0.19), 0.42)
M_BUTCHER = wood('Торцева дошка', (0.52, 0.36, 0.20), (0.40, 0.26, 0.13), 0.55, 6.0)
def oakfront():
    m = bpy.data.materials.new('Фасади дуб'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.5
    g = nt.nodes.new('ShaderNodeNewGeometry'); mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (55, 55, 2.5)
    n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = 10; n.inputs['Distortion'].default_value = 0.4
    nt.links.new(g.outputs['Position'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], n.inputs['Vector'])
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].color = (0.30, 0.19, 0.10, 1); cr.color_ramp.elements[1].color = (0.50, 0.34, 0.19, 1)
    cr.color_ramp.elements[0].position = 0.3; cr.color_ramp.elements[1].position = 0.7
    nt.links.new(n.outputs['Fac'], cr.inputs['Fac']); nt.links.new(cr.outputs['Color'], b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.05
    nt.links.new(n.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
M_OAKF = oakfront()
M_ISLAND = mat('Острів синій', (0.16, 0.24, 0.33), 0.45)
M_COPPER = mat('Мідь', (0.80, 0.40, 0.22), 0.28, 1.0)
M_OLIVEWOOD = wood('Оливкове дерево', (0.55, 0.40, 0.24), (0.30, 0.19, 0.09), 0.4, 3.0)
M_LEAF = noisy(mat('Листя', (0.08, 0.20, 0.05), 0.6), 40, 0.4, ((0.05, 0.15, 0.03), (0.16, 0.30, 0.08)))
M_POT = noisy(mat('Теракотовий горщик', (0.55, 0.26, 0.14), 0.8), 20, 0.2)
M_BREAD = noisy(mat('Хліб', (0.55, 0.32, 0.12), 0.7), 15, 0.6)
M_OLIVELEAF = noisy(mat('Листя оливи', (0.22, 0.27, 0.15), 0.55), 30, 0.2, ((0.16, 0.22, 0.10), (0.36, 0.40, 0.28)))
M_BLUECER = mat('Синя кераміка', (0.12, 0.2, 0.45), 0.25)
M_EMIT = bpy.data.materials.new('Лампа'); M_EMIT.use_nodes = True
_e2 = M_EMIT.node_tree.nodes['Principled BSDF']; _e2.inputs['Emission Color'].default_value = (1, 0.78, 0.5, 1); _e2.inputs['Emission Strength'].default_value = 15
def platemat():
    m = bpy.data.materials.new('Тарілка майоліка'); m.use_nodes = True; nt = m.node_tree
    b = nt.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = 0.15
    tc = nt.nodes.new('ShaderNodeTexCoord'); mp = nt.nodes.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (0.5, 0.5, 1); mp.inputs['Location'].default_value = (0.5, 0.5, 0)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, 'tarilka.jpg')); t.extension = 'CLIP'
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], t.inputs['Vector'])
    nt.links.new(t.outputs['Color'], b.inputs['Base Color']); return m
M_PLATE = platemat()
M_WCFLOOR = imgmat('Підлога WC (терацо із зірками)', 'terrazzo-star.jpg', 0.45, 0.45, 0.35, 0.05)
M_ZEL = imgmat('Зелений зелліж 10x10', 'zellige-dark.jpg', 0.6, 0.6, 0.08, 0.3)
M_MICRO = travertine('Мікроцемент', (0.80, 0.76, 0.68), (0.86, 0.82, 0.75), 0.7)
M_MIRROR = mat('Дзеркало', (0.92, 0.93, 0.92), 0.02, 1.0)
M_CERAMIC = mat('Санфаянс', (0.95, 0.94, 0.91), 0.12)
M_RUG = noisy(mat('Килимок', (0.80, 0.70, 0.55), 0.95), 120, 0.5)
M_RUGB = mat('Килимок синій', (0.15, 0.24, 0.48), 0.95)
M_TOWEL = noisy(mat('Рушник', (0.90, 0.86, 0.78), 0.95), 200, 0.4)
M_LABEL = mat('Підпис', (0.1, 0.1, 0.1), 0.9)

# ---------- plan (mirrored F1, y=0 south, y=10 north/sea) ----------
EXT, INT = 0.30, 0.12
walls = [  # name, x0,y0,x1,y1 (centre line), thickness
    ('Пд', -0.15, 0, 13.15, 0, EXT), ('Пн', -0.15, 10, 13.15, 10, EXT),
    ('Зх', 0, 0, 0, 10, EXT), ('Сх', 13, 0, 13, 10, EXT),
    ('x6.5', 6.5, 0, 6.5, 10, INT), ('x9.5', 9.5, 0, 9.5, 6.5, INT),
    ('y5', 0, 5, 6.5, 5, INT), ('y6.5', 6.5, 6.5, 13, 6.5, INT),
    ('x11', 11.265, 6.5, 11.265, 10, 0.25), ('x7.7', 7.7, 6.5, 7.7, 10, INT),
]
W = {}
for n, x0, y0, x1, y1, t in walls:
    if x0 == x1: o = box('Стіна ' + n, x0-t/2, y0-t/2 if t == INT else y0, 0, x0+t/2, y1+(t/2 if t == INT else 0), H, M_PLASTER, C_WALL)
    else: o = box('Стіна ' + n, x0, y0-t/2, 0, x1, y0+t/2, H, M_PLASTER, C_WALL)
    W[n] = o

def cut(wall, name, a0, a1, z0, z1, axis):
    """rectangular hole; axis='x' for wall along x (a = x range)"""
    wl = W[wall].location
    if axis == 'x': c = box('Виріз ' + name, a0, wl.y-0.5, z0, a1, wl.y+0.5, z1, None, C_CUT)
    else: c = box('Виріз ' + name, wl.x-0.5, a0, z0, wl.x+0.5, a1, z1, None, C_CUT)
    c.hide_render = True; c.display_type = 'WIRE'
    m = W[wall].modifiers.new(name, 'BOOLEAN'); m.object = c; m.solver = 'EXACT'
    return c

def arch(wall, name, a0, a1, spring):
    r = (a1-a0)/2
    c1 = cut(wall, name, a0, a1, 0, spring, 'x')
    c = cyl('Арка ' + name, ((a0+a1)/2, W[wall].location[1], spring), r, 1.0, (math.pi/2, 0, 0), None, C_CUT, 48)
    c.hide_render = True; c.display_type = 'WIRE'
    m = W[wall].modifiers.new(name + '-арка', 'BOOLEAN'); m.object = c; m.solver = 'EXACT'

# windows: (wall, name, a0, a1, sill, top, axis)
WINDOWS = [('Пн', 'вікно кухні', 2.6, 5.6, 0.95, 2.35, 'x'), ('Пн', 'вікно WC', 7.95, 8.55, 1.45, 2.15, 'x'),
           ('Пн', 'вікно котельні', 11.8, 12.6, 1.5, 2.1, 'x'), ('Зх', 'вікно вітальні', 1.5, 3.5, 0.6, 2.35, 'y'),
           ('Пд', 'двері в сад', 1.2, 5.2, 0, 2.35, 'x')]
for w in WINDOWS: cut(*w)
cut('Пд', 'вхідні двері', 7.5, 8.5, 0, 2.2, 'x')
cut('Пд', 'ворота гаража', 10.0, 12.5, 0, 2.3, 'x')
cut('x6.5', 'хол-вітальня', 1.0, 2.0, 0, 2.1, 'y')
cut('x6.5', 'кухня-сходи', 5.3, 6.3, 0, 2.1, 'y')
cut('x6.5', 'кухня-комора', 8.0, 8.8, 0, 2.1, 'y')
cut('x9.5', 'хол-гараж', 1.0, 1.9, 0, 2.1, 'y')
cut('y6.5', 'двері WC', 8.2, 9.0, 0, 2.1, 'x')
cut('y6.5', 'двері котельні', 11.8, 12.6, 0, 2.1, 'x')
arch('y5', 'арка 1', 0.9, 2.5, 1.85)
arch('y5', 'арка 2', 3.6, 5.6, 1.75)

# window frames + glass
for wall, n, a0, a1, s, t, ax in WINDOWS:
    if n == 'двері в сад': continue
    wy = W[wall].location[1] if ax == 'x' else None
    if ax == 'x':
        th = EXT
        for (xa, xb, za, zb) in [(a0+0.07, a1-0.07, s, s+0.07), (a0+0.07, a1-0.07, t-0.07, t), (a0, a0+0.07, s, t), (a1-0.07, a1, s, t)]:
            box('Рама ' + n, xa, wy-0.04, za, xb, wy+0.04, zb, M_FRAME, C_WALL)
        box('Скло ' + n, a0, wy-0.005, s, a1, wy+0.005, t, M_GLASS, C_WALL)
        box('Підвіконня ' + n, a0, wy-th/2-0.02, s-0.03, a1, wy-0.04, s, M_STONE, C_WALL)

# floors
ROOMS = [('Вітальня', 0, 0, 6.5, 5, M_TERRA), ('Кухня', 0, 5, 6.5, 10, M_FLOORK), ('Хол', 6.5, 0, 9.5, 2.5, M_TERRA),
         ('Сходи', 6.5, 2.5, 9.5, 6.5, M_TERRA), ('Комора', 6.5, 6.5, 7.7, 10, M_FLOORK), ('WC', 7.7, 6.5, 11.39, 10, M_WCFLOOR),
         ('Гараж', 9.5, 0, 13, 6.5, M_CONC), ('Котельня', 11.39, 6.5, 13, 10, M_CONC)]
for n, x0, y0, x1, y1, m in ROOMS:
    box('Підлога ' + n, x0, y0, -0.05, x1, y1, 0, m, C_FLOOR)
    cu = bpy.data.curves.new('t' + n, 'FONT'); cu.body = n; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'; cu.size = 0.45
    t = bpy.data.objects.new('Підпис ' + n, cu); t.location = ((x0+x1)/2, (y0+y1)/2, 0.02); C_TXT.objects.link(t)
    cu.materials.append(M_LABEL)
# ceiling + beams (kitchen & living)
box('Стеля', -0.15, -0.15, H, 13.15, 10.15, H+0.25, M_PLASTER, C_CEIL)
for i in range(3):
    x = 1.6 + i*1.65
    box('Балка кухня %d' % i, x-0.09, 5.0+INT/2, H-0.2, x+0.09, 10-EXT/2, H, M_BEAM, C_CEIL)
    box('Балка вітальня %d' % i, x-0.09, EXT/2, H-0.2, x+0.09, 5.0-INT/2, H, M_BEAM, C_CEIL)

# ---------- kitchen (L along west + north walls, island) ----------
K = C_KIT
D = 0.60; CT = 0.90; TOE = 0.10
x_in = EXT/2; y_n = 10 - EXT/2  # inner wall faces
def pull(face, x, y, z, kind):
    """kind: 'cup' (drawer bin pull), 'knob', 'bar' (tall doors)"""
    if face == 'S':
        if kind == 'cup':
            o = cyl('Ручка', (x, y-0.012, z), 0.024, 0.09, (0, math.pi/2, 0), M_BRASS, K, 24); o.scale = (1, 0.55, 1)
            box('Ручка', x-0.05, y-0.006, z-0.004, x+0.05, y, z+0.026, M_BRASS, K, 0.003)
        elif kind == 'knob':
            cyl('Ручка', (x, y-0.012, z), 0.006, 0.024, (math.pi/2, 0, 0), M_BRASS, K, 12)
            cyl('Ручка', (x, y-0.028, z), 0.016, 0.014, (math.pi/2, 0, 0), M_BRASS, K, 24)
        else: box('Ручка', x-0.006, y-0.05, z-0.2, x+0.006, y-0.035, z+0.2, M_BRASS, K)
    else:
        if kind == 'cup':
            o = cyl('Ручка', (x+0.012, y, z), 0.024, 0.09, (math.pi/2, 0, 0), M_BRASS, K, 24); o.scale = (0.55, 1, 1)
            box('Ручка', x, y-0.05, z-0.004, x+0.006, y+0.05, z+0.026, M_BRASS, K, 0.003)
        elif kind == 'knob':
            cyl('Ручка', (x+0.012, y, z), 0.006, 0.024, (0, math.pi/2, 0), M_BRASS, K, 12)
            cyl('Ручка', (x+0.028, y, z), 0.016, 0.014, (0, math.pi/2, 0), M_BRASS, K, 24)
        else: box('Ручка', x+0.035, y-0.006, z-0.25, x+0.05, y+0.006, z+0.25, M_BRASS, K)

def bead(face, a0, a1, z0, z1, f, w=0.014, t=0.007):
    """decorative bead molding around the panel + raised centre field"""
    if a1-a0 < 0.08 or z1-z0 < 0.08: return
    if face == 'S':
        for (xa, xb, za, zb) in ((a0, a1, z0, z0+w), (a0, a1, z1-w, z1), (a0, a0+w, z0, z1), (a1-w, a1, z0, z1)):
            box('Молдинг', xa, f-t, za, xb, f, zb, M_CAB, K, 0.003)
        box('Молдинг поле', a0+0.04, f-0.004, z0+0.04, a1-0.04, f, z1-0.04, M_CAB, K, 0.006)
    else:
        for (ya, yb, za, zb) in ((a0, a1, z0, z0+w), (a0, a1, z1-w, z1), (a0, a0+w, z0, z1), (a1-w, a1, z0, z1)):
            box('Молдинг', f, ya, za, f+t, yb, zb, M_CAB, K, 0.003)
        box('Молдинг поле', f, a0+0.04, z0+0.04, f+0.004, a1-0.04, z1-0.04, M_CAB, K, 0.006)

def front_grid(x0, y0, x1, y1, z0, z1, face, ndoors, drawers=False):
    """shaker fronts (frame + inset panel) with brass hardware. face: 'E' (faces +x) or 'S' (faces -y)"""
    n = ndoors
    for i in range(n):
        tall = (z1-z0) > 1.0 and z0 < 1.0
        kind = 'cup' if drawers else ('bar' if tall else 'knob')
        if face == 'S':
            a0 = x0 + (x1-x0)*i/n + 0.003; a1 = x0 + (x1-x0)*(i+1)/n - 0.003
            box('Фасад', a0, y0-0.02, z0, a1, y0, z1, M_CAB, K, 0.004)
            box('Філенка', a0+0.06, y0-0.025, z0+0.06, a1-0.06, y0-0.015, z1-0.06, M_CAB, K, 0.003)
            bead('S', a0+0.06, a1-0.06, z0+0.06, z1-0.06, y0-0.025)
            if drawers: pull('S', (a0+a1)/2, y0-0.02, z1-0.09, kind)
            else:
                hx = a1-0.05 if i % 2 == 0 else a0+0.05
                hz = (z1-0.08) if z0 < 1 else z0+0.08
                if tall: hz = 1.05
                pull('S', hx, y0-0.02, hz, kind)
        else:
            a0 = y0 + (y1-y0)*i/n + 0.003; a1 = y0 + (y1-y0)*(i+1)/n - 0.003
            box('Фасад', x1, a0, z0, x1+0.02, a1, z1, M_CAB, K, 0.004)
            box('Філенка', x1+0.015, a0+0.06, z0+0.06, x1+0.025, a1-0.06, z1-0.06, M_CAB, K, 0.003)
            bead('E', a0+0.06, a1-0.06, z0+0.06, z1-0.06, x1+0.025)
            if drawers: pull('E', x1+0.02, (a0+a1)/2, z1-0.09 if z1-z0 < 0.5 else (z0+z1)/2, kind)
            else:
                hy = a1-0.05 if i % 2 == 0 else a0+0.05
                hz = (z1-0.08) if z0 < 1 else z0+0.08
                if tall: hz = 1.1 if z0 < 1 else z0+0.3
                pull('E', x1+0.02, hy, hz, kind)

def socket(name, loc, normal):
    x, y, z = loc
    if normal == 'S': box(name, x-0.04, y-0.008, z-0.04, x+0.04, y, z+0.04, M_BRASS, K, 0.004); [box('гн', x+d-0.004, y-0.01, z-0.004, x+d+0.004, y-0.006, z+0.004, M_BLACKGL, K) for d in (-0.012, 0.012)]
    elif normal == 'E': box(name, x, y-0.04, z-0.04, x+0.008, y+0.04, z+0.04, M_BRASS, K, 0.004); [box('гн', x+0.006, y+d-0.004, z-0.004, x+0.01, y+d+0.004, z+0.004, M_BLACKGL, K) for d in (-0.012, 0.012)]
    elif normal == 'W': box(name, x-0.008, y-0.04, z-0.04, x, y+0.04, z+0.04, M_BRASS, K, 0.004); [box('гн', x-0.01, y+d-0.004, z-0.004, x-0.006, y+d+0.004, z+0.004, M_BLACKGL, K) for d in (-0.012, 0.012)]
# west run: tall columns y 5.15..6.35, base run y 6.35..y_n
yc0, yc1 = 5.0+INT/2, 6.28
box('Колони корпус', x_in, yc0, 0, x_in+D, yc1, H-0.01, M_CAB, K)
front_grid(x_in, yc0, x_in+D, yc0+0.61, 0, 0.72, 'E', 1, True)  # oven column: drawers
ox = x_in+D
box('Духовка', ox, yc0+0.03, 0.75, ox+0.02, yc0+0.58, 1.35, M_BLACKGL, K)
box('Духовка рамка', ox, yc0+0.03, 1.29, ox+0.025, yc0+0.58, 1.35, M_STEEL, K)
box('Мікрохвильовка', ox, yc0+0.03, 1.40, ox+0.02, yc0+0.58, 1.78, M_BLACKGL, K)
box('Мікро рамка', ox, yc0+0.03, 1.40, ox+0.025, yc0+0.58, 1.44, M_STEEL, K)
front_grid(x_in, yc0, x_in+D, yc0+0.61, 1.83, H-0.01, 'E', 1)
# second column: plain tall cabinet (brooms, trays)
wy0, wy1 = yc0+0.61, yc1
front_grid(x_in, wy0, x_in+D, wy1, 0.10, 1.81, 'E', 1)
front_grid(x_in, wy0, x_in+D, wy1, 1.83, H-0.01, 'E', 1)
# base run west
box('Тумби зх', x_in, yc1, TOE, x_in+D, y_n, CT-0.04, M_CAB, K)
box('Цоколь зх', x_in, yc1, 0, x_in+D-0.06, y_n, TOE, M_CAB, K)
BW = (y_n-D-yc1)/5
ZB = CT-0.04-0.06   # 6 cm band under the worktop: board slots / false rails
for k in range(5):
    a0 = yc1 + BW*k; a1 = yc1 + BW*(k+1)
    front_grid(x_in, a0, x_in+D, a1, TOE, ZB-0.004, 'E', 1, True)
    if k in (3, 4):   # chunky 4 cm end-grain boards: meat (left of hob), vegetables (right, pulled out)
        out_ = 0.38 if k == 3 else 0.0
        box('Обробна дошка', x_in+0.04+out_, a0+0.01, ZB+0.006, x_in+D+0.02+out_, a1-0.01, ZB+0.052, M_BUTCHER, K, 0.006)
        box('Дошка паз', x_in+D+0.018+out_, (a0+a1)/2-0.07, ZB+0.02, x_in+D+0.022+out_, (a0+a1)/2+0.07, ZB+0.038, M_BLACKGL, K)
        box('Дошка напрямна', x_in+0.04, a0, ZB, x_in+D, a0+0.01, ZB+0.058, M_CAB, K)
        box('Дошка напрямна', x_in+0.04, a1-0.01, ZB, x_in+D, a1, ZB+0.058, M_CAB, K)
    else:
        box('Фальш-планка', x_in+D, a0+0.003, ZB, x_in+D+0.02, a1-0.003, CT-0.044, M_CAB, K, 0.003)
box('Стільниця зх', x_in, yc1, CT-0.04, x_in+D+0.02, y_n, CT, M_STONE, K)
# hob on west run
hy = 7.6
box('Варильна поверхня', x_in+0.08, hy-0.4, CT, x_in+0.58, hy+0.4, CT+0.006, M_BLACKGL, K)
# north run
box('Тумби пн', x_in+D, y_n-D, TOE, 6.5-INT/2, y_n, CT-0.04, M_CAB, K)
box('Цоколь пн', x_in+D-0.06, y_n-D+0.06, 0, 6.5-INT/2, y_n, TOE, M_CAB, K)
YF = y_n-D
front_grid(x_in+D, YF, 3.7, YF+0.001, TOE, CT-0.04, 'S', 5, True)
front_grid(3.7, YF, 4.5, YF+0.001, TOE, CT-0.04, 'S', 2)
box('Посудомийка панель', 4.503, YF-0.02, TOE, 5.097, YF, CT-0.04, M_CAB, K, 0.004)
box('Посудомийка філенка', 4.56, YF-0.025, TOE+0.06, 5.04, YF-0.015, CT-0.1, M_CAB, K, 0.003)
box('Посудомийка ручка', 4.68, YF-0.05, CT-0.12, 4.92, YF-0.035, CT-0.108, M_BRASS, K)
front_grid(5.1, YF, 6.5-INT/2, YF+0.001, TOE, CT-0.04, 'S', 2)
box('Стільниця пн', x_in+D+0.02, y_n-D-0.02, CT-0.04, 6.5-INT/2, y_n, CT, M_STONE, K)
box('Бортик', x_in+0.02, y_n-0.02, CT, 2.6, y_n, CT+0.10, M_STONE, K)
box('Підвіконня кухня', 2.6, y_n-0.03, CT, 5.6, 10.0, 0.952, M_STONE, K, 0.003)
box('Бортик 2', 5.6, y_n-0.02, CT, 6.5-INT/2, y_n, CT+0.10, M_STONE, K)
box('Фартух зх', x_in, yc1, CT, x_in+0.02, y_n-0.02, 1.45, M_FART, K)
# sink: hole in countertop + stone basin
sx = 4.1; sy0, sy1 = y_n-0.52, y_n-0.10; sw = 0.40
top = bpy.data.objects['Стільниця пн']
hc = box('Виріз мийки', sx-sw-0.004, sy0-0.004, CT-0.3, sx+sw+0.004, sy1+0.004, CT+0.3, None, C_CUT); hc.hide_render = True; hc.display_type = 'WIRE'
bm_ = top.modifiers.new('мийка', 'BOOLEAN'); bm_.object = hc; bm_.solver = 'EXACT'
fl = top.modifiers.get('bev')
bas = box('Мийка', sx-sw-0.015, sy0-0.015, CT-0.22, sx+sw+0.015, sy1+0.015, CT-0.003, M_STONE, K)
cav = box('Виріз чаші', sx-sw, sy0, CT-0.20, sx+sw, sy1, CT+0.1, None, C_CUT); cav.hide_render = True; cav.display_type = 'WIRE'
for cc in (cav, hc):
    bvc = cc.modifiers.new('round', 'BEVEL'); bvc.width = 0.025; bvc.segments = 6
bmb = bas.modifiers.new('чаша', 'BOOLEAN'); bmb.object = cav; bmb.solver = 'EXACT'
cyl('Злив', (sx, (sy0+sy1)/2, CT-0.199), 0.035, 0.004, (0, 0, 0), M_STEEL, K)
# gooseneck faucet as a bevelled curve
cv = bpy.data.curves.new('змішувач', 'CURVE'); cv.dimensions = '3D'; cv.bevel_depth = 0.012; cv.bevel_resolution = 4
sp = cv.splines.new('BEZIER'); sp.bezier_points.add(2)
fy = y_n-0.06
pts = [((sx, fy, CT), (sx, fy, CT-0.1), (sx, fy, CT+0.15)),
       ((sx, fy-0.11, CT+0.38), (sx, fy+0.02, CT+0.38), (sx, fy-0.24, CT+0.38)),
       ((sx, fy-0.22, CT+0.24), (sx, fy-0.22, CT+0.32), (sx, fy-0.22, CT+0.2))]
for p, (co, hl, hr) in zip(sp.bezier_points, pts):
    p.co, p.handle_left, p.handle_right = co, hl, hr
fo = bpy.data.objects.new('Змішувач', cv); K.objects.link(fo); cv.materials.append(M_BRASS)
cyl('Змішувач основа', (sx, fy, CT+0.015), 0.025, 0.03, (0, 0, 0), M_BRASS, K)
cyl('Важіль', (sx+0.04, fy, CT+0.10), 0.006, 0.08, (0, math.pi/2.4, 0), M_BRASS, K)
# stone soap dispenser with brass pump
cyl('Дозатор', (sx+0.62, y_n-0.16, CT+0.075), 0.038, 0.15, (0, 0, 0), M_MARBLE, K, 48)
cyl('Дозатор помпа', (sx+0.62, y_n-0.16, CT+0.17), 0.009, 0.05, (0, 0, 0), M_BRASS, K)
cyl('Дозатор носик', (sx+0.62, y_n-0.185, CT+0.19), 0.006, 0.05, (math.pi/2, 0, 0), M_BRASS, K)
# stone sponge dish + sponge
box('Мильниця', sx-0.59, y_n-0.21, CT, sx-0.45, y_n-0.11, CT+0.022, M_MARBLE, K, 0.008)
for k in range(3): box('Мильниця жолоб', sx-0.585, y_n-0.19+k*0.03, CT+0.018, sx-0.455, y_n-0.182+k*0.03, CT+0.023, M_MARBLE, K)
box('Губка', sx-0.575, y_n-0.195, CT+0.022, sx-0.465, y_n-0.125, CT+0.055, M_SPONGE, K, 0.01)
# uppers west (over base run) to ceiling, leave 0.55 gap above counter, open shelves near the corner
UD = 0.35
# glass-front display cabinet (left uppers)
box('Вітрина корпус', x_in, yc1+0.002, 1.45, x_in+UD, 7.15, H-0.01, M_CAB, K)
box('Вітрина нутро', x_in+UD-0.004, yc1+0.03, 1.48, x_in+UD+0.001, 7.12, H-0.04, M_PLASTER, K)
for (a0, a1) in ((yc1+0.005, (yc1+7.15)/2-0.003), ((yc1+7.15)/2+0.003, 7.147)):
    for (ya, yb, za, zb) in ((a0+0.06, a1-0.06, 1.45, 1.52), (a0+0.06, a1-0.06, H-0.08, H-0.01), (a0, a0+0.06, 1.45, H-0.01), (a1-0.06, a1, 1.45, H-0.01)):
        box('Вітрина рама', x_in+UD, ya, za, x_in+UD+0.02, yb, zb, M_CAB, K, 0.003)
    box('Вітрина скло', x_in+UD+0.008, a0+0.06, 1.52, x_in+UD+0.012, a1-0.06, H-0.08, M_GLASS, K)
    hy2 = a1-0.09 if a0 < 6.6 else a0+0.09
    box('Ручка', x_in+UD+0.03, hy2-0.006, 1.52, x_in+UD+0.045, hy2+0.006, 1.7, M_BRASS, K)
for z in (1.98, 2.48):
    box('Вітрина полиця', x_in+0.02, yc1+0.03, z-0.012, x_in+UD-0.01, 7.12, z, M_GLASS, K)
for zi, z in enumerate((1.47, 1.98, 2.48)):
    for j in range(4):
        yy = yc1+0.16+j*0.2
        if (j+zi) % 2: cyl('Миска', (x_in+0.17, yy, z+0.05), 0.08, 0.09, (0, 0, 0), M_BLUECER if zi == 1 else M_BOWL, K)
        else: cyl('Стос тарілок', (x_in+0.17, yy, z+0.03), 0.09, 0.05, (0, 0, 0), M_CAB, K)
vl = bpy.data.lights.new('Вітрина світло', 'AREA'); vl.shape = 'RECTANGLE'; vl.size = 0.25; vl.size_y = 0.8; vl.energy = 8; vl.color = (1, 0.78, 0.5)
vo = bpy.data.objects.new('Вітрина світло', vl); vo.location = (x_in+0.17, (yc1+7.15)/2, H-0.1); K.objects.link(vo)
# hood housing flush with the uppers
box('Витяжка корпус', x_in, 7.15, 1.45, x_in+UD, 8.05, H-0.01, M_CAB, K)
front_grid(x_in, 7.15, x_in+UD, 8.05, 1.47, H-0.01, 'E', 1)
for o in list(K.objects):
    if o.name.startswith('Ручка') and 7.15 < o.location.y < 8.05 and o.location.z > 1.4 and o.location.x < x_in+UD+0.1:
        bpy.data.objects.remove(o)
box('Витяжка козирок', x_in+0.03, 7.18, 1.44, x_in+UD+0.02, 8.02, 1.47, M_STEEL, K)
box('Витяжка решітка', x_in+0.06, 7.25, 1.435, x_in+UD-0.04, 7.95, 1.44, M_BLACKGL, K)
box('Верхні зх 2', x_in, 8.05, 1.45, x_in+UD, 8.9, H-0.01, M_CAB, K)
front_grid(x_in, 8.05, x_in+UD, 8.9, 1.45, H-0.01, 'E', 1)
# warm LED strips under uppers + lights
for (a, b) in ((yc1+0.05, 7.12), (8.08, 8.88)):
    box('LED', x_in+0.28, a, 1.44, x_in+0.31, b, 1.445, M_LED, K)
    ul = bpy.data.lights.new('Під шафами', 'AREA'); ul.shape = 'RECTANGLE'; ul.size = 0.06; ul.size_y = b-a; ul.energy = 12; ul.color = (1, 0.75, 0.45)
    uo = bpy.data.objects.new('Під шафами', ul); uo.location = (x_in+0.29, (a+b)/2, 1.43); K.objects.link(uo)
hl_ = bpy.data.lights.new('Під витяжкою', 'AREA'); hl_.size = 0.4; hl_.energy = 10; hl_.color = (1, 0.75, 0.45)
ho_ = bpy.data.objects.new('Під витяжкою', hl_); ho_.location = (x_in+0.3, 7.6, 1.5); K.objects.link(ho_)
for z in (1.62, 2.02, 2.42):
    box('Полиця', x_in, 8.9, z, x_in+0.32, y_n, z+0.05, M_OAK, K, 0.004)
    for j in range(3):
        cyl('Банка', (x_in+0.15, 9.12+j*0.22, z+0.12), 0.055, 0.14, (0, 0, 0), M_BOWL, K)
# espresso machine in the corner zone between hob and sink
cx = 2.2; cy = y_n-0.25
box('Кавомашина корпус', cx-0.19, cy-0.2, CT, cx+0.19, cy+0.2, CT+0.40, M_STEEL, K, 0.015)
box('Кавомашина верх', cx-0.19, cy-0.2, CT+0.40, cx+0.19, cy+0.2, CT+0.42, M_CAB, K, 0.008)
box('Кавомашина піддон', cx-0.15, cy-0.27, CT+0.0, cx+0.15, cy-0.2, CT+0.025, M_STEEL, K)
cyl('Холдер', (cx-0.05, cy-0.26, CT+0.26), 0.035, 0.05, (0, 0, 0), M_STEEL, K)
cyl('Холдер ручка', (cx-0.05, cy-0.34, CT+0.26), 0.01, 0.14, (math.pi/2, 0, 0), M_BLACKGL, K)
cyl('Манометр', (cx+0.08, cy-0.201, CT+0.33), 0.035, 0.006, (math.pi/2, 0, 0), M_BLACKGL, K)
for j, dx in enumerate((-0.12, -0.03)):
    cyl('Чашка', (cx+dx, cy-0.04, CT+0.455), 0.03, 0.06, (0, 0, 0), M_CAB, K)
# brass sockets on backsplash
socket('Розетка кава', (1.72, y_n-0.02, CT+0.2), 'S')
socket('Розетка мийка', (5.95, y_n-0.02, CT+0.22), 'S')
socket('Розетка плита', (x_in+0.02, 6.6, CT+0.22), 'E')
socket('Розетка плита 2', (x_in+0.02, 8.6, CT+0.22), 'E')
# fridge + pantry column on the east wall, recessed 0.3 into the pantry
cut('x6.5', 'ніша холодильника', 6.55, 7.95, 0, H-0.01, 'y')
fx1 = 6.5+INT/2+0.24; fx0 = fx1-0.65
box('Холодильник корпус', fx0, 6.55, 0, fx1, 7.95, H-0.01, M_CAB, K)
box('Ніша обшивка', fx1, 6.5, 0, fx1+0.06, 8.0, H, M_PLASTER, C_WALL)
for (a, b, z0, z1, nm) in ((6.553, 7.247, 0.10, 1.81, 'Холодильник двері'), (6.553, 7.247, 1.83, H-0.17, 'Антресоль'),
                          (7.253, 7.947, 0.10, 1.81, 'Шафа-комора'), (7.253, 7.947, 1.83, H-0.17, 'Антресоль 2')):
    box(nm, fx0-0.02, a, z0, fx0, b, z1, M_CAB, K, 0.003)
    box('Філенка', fx0-0.025, a+0.06, z0+0.06, fx0-0.015, b-0.06, z1-0.06, M_CAB, K, 0.003)
    for (ya, yb, za, zb) in ((a+0.06, b-0.06, z0+0.06, z0+0.074), (a+0.06, b-0.06, z1-0.074, z1-0.06), (a+0.06, a+0.074, z0+0.06, z1-0.06), (b-0.074, b-0.06, z0+0.06, z1-0.06)):
        box('Молдинг', fx0-0.032, ya, za, fx0-0.025, yb, zb, M_CAB, K, 0.002)
    box('Молдинг поле', fx0-0.029, a+0.10, z0+0.10, fx0-0.025, b-0.10, z1-0.10, M_CAB, K, 0.004)
    hy_ = b-0.05 if nm.startswith('Холод') or nm == 'Антресоль' else a+0.05
    if z1-z0 > 1: box('Ручка', fx0-0.05, hy_-0.006, 0.85, fx0-0.035, hy_+0.006, 1.35, M_BRASS, K)
    else:
        cyl('Ручка', (fx0-0.032, hy_, z0+0.08), 0.006, 0.024, (0, math.pi/2, 0), M_BRASS, K, 12)
        cyl('Ручка', (fx0-0.048, hy_, z0+0.08), 0.016, 0.014, (0, math.pi/2, 0), M_BRASS, K, 24)
box('Цоколь хол', fx0+0.05, 6.55, 0, fx0+0.06, 7.95, 0.10, M_CAB, K)
# ---------- life: copper, boards, plants, pendants, plates ----------
# utensil crock + oil bottles by the hob
cyl('Глечик для ложок', (x_in+0.11, 8.35, CT+0.09), 0.065, 0.18, (0, 0, 0), M_BLUECER, K)
for k, (dx, dy) in enumerate(((-0.02, -0.01), (0.015, 0.02), (0.02, -0.02), (-0.015, 0.025))):
    sp_ = cyl('Дерев. ложка', (x_in+0.11+dx, 8.35+dy, CT+0.25), 0.008, 0.36, (dx*6, dy*6, 0), M_OLIVEWOOD, K)
# herbs in terracotta pots by the window
def plant(name, x, y, z, rp, hp, rl):
    cyl(name + ' горщик', (x, y, z+hp/2), rp, hp, (0, 0, 0), M_POT, K)
    import random as _rr; _rr.seed(int(x*100+y*10))
    for k in range(9):
        me = bpy.data.meshes.new('л'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=rl); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name + ' листя', me); K.objects.link(o); me.materials.append(M_LEAF)
        o.location = (x+_rr.uniform(-rp, rp)*0.8, y+_rr.uniform(-rp, rp)*0.8, z+hp+rl*0.6+_rr.uniform(0, rl*1.4))
        for p in me.polygons: p.use_smooth = True
plant('Базилік', 5.75, y_n-0.2, CT, 0.07, 0.12, 0.06)
plant('Розмарин', 5.98, y_n-0.2, CT, 0.06, 0.11, 0.05)
plant('Оливка', 6.22, y_n-0.22, CT, 0.09, 0.16, 0.09)
# brass dome pendants on chains
def revolve(name, prof, mat_, thick=0.003):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [bm.verts.new((r, 0, z)) for r, z in prof]
    es = [bm.edges.new((vs[i], vs[i+1])) for i in range(len(vs)-1)]
    bmesh.ops.spin(bm, geom=vs+es, cent=(0, 0, 0), axis=(0, 0, 1), angle=2*math.pi, steps=64, use_merge=True)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(name, me); K.objects.link(o); me.materials.append(mat_)
    for p in me.polygons: p.use_smooth = True
    if thick: sm = o.modifiers.new('товщина', 'SOLIDIFY'); sm.thickness = thick
    return o
DOME = [(0.018, 0.0), (0.03, -0.005), (0.032, -0.04), (0.045, -0.055), (0.06, -0.06), (0.075, -0.075), (0.11, -0.11),
        (0.15, -0.15), (0.185, -0.20), (0.208, -0.25), (0.222, -0.29), (0.23, -0.31), (0.236, -0.315)]
lk = bpy.data.meshes.new('ланка'); bm = bmesh.new()
circ = bmesh.ops.create_circle(bm, cap_ends=False, segments=8, radius=0.0035)
for v in circ['verts']: v.co = Vector((v.co.x + 0.011, 0, v.co.y))
bmesh.ops.spin(bm, geom=bm.verts[:] + bm.edges[:], cent=(0, 0, 0), axis=(0, 0, 1), angle=2*math.pi, steps=16, use_merge=True)
bm.to_mesh(lk); bm.free(); lk.materials.append(M_BRASS)
for p in lk.polygons: p.use_smooth = True
PZ = 1.78   # bottom of the shade
for i, x in enumerate((2.55, 3.95)):
    y = 7.22
    sh = revolve('Світильник латунь', DOME, M_BRASS); sh.location = (x, y, PZ+0.315)
    revolve('Світильник нутро', [(0.02, -0.005), (0.229, -0.312)], M_CREAM, 0).location = (x, y, PZ+0.315)
    cyl('Патрон', (x, y, PZ+0.32+0.03), 0.022, 0.06, (0, 0, 0), M_BRASS, K)
    cyl('Розетка стеля', (x, y, H-0.015), 0.06, 0.03, (0, 0, 0), M_BRASS, K)
    zc = PZ+0.38; j = 0
    while zc < H-0.03:
        o = bpy.data.objects.new('Ланцюг', lk); K.objects.link(o)
        o.location = (x, y, zc); o.scale = (1, 1, 1.7)
        o.rotation_euler = (math.pi/2, 0, (math.pi/2)*(j % 2)); o.scale = (1, 1.7, 1)
        zc += 0.026; j += 1
    me = bpy.data.meshes.new('лампа'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.045); bm.to_mesh(me); bm.free()
    lb = bpy.data.objects.new('Лампочка', me); lb.location = (x, y, PZ+0.07); K.objects.link(lb); me.materials.append(M_EMIT)
    pl_ = bpy.data.lights.new('Підвіс', 'SPOT'); pl_.energy = 70; pl_.spot_size = math.radians(95); pl_.spot_blend = 0.7; pl_.color = (1, 0.76, 0.48); pl_.shadow_soft_size = 0.04
    po_ = bpy.data.objects.new('Підвіс', pl_); po_.location = (x, y, PZ+0.06); K.objects.link(po_)
    gl_ = bpy.data.lights.new('Підвіс тепло', 'POINT'); gl_.energy = 8; gl_.color = (1, 0.7, 0.4); gl_.shadow_soft_size = 0.05
    go_ = bpy.data.objects.new('Підвіс тепло', gl_); go_.location = (x, y, PZ+0.16); K.objects.link(go_)
# majolica plates on the kitchen side of the arch wall (between arches)
def wplate(name, x, z, r):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=64, radius1=0.62, radius2=1.0, depth=0.025); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = (x, 5.0+INT/2+0.016, z); o.rotation_euler = (math.pi/2, 0, math.pi); o.scale = (r, r, 1)
    K.objects.link(o); me.materials.append(M_PLATE)
wplate('Тарілка велика', 3.05, 2.25, 0.16)
def olive_tree(name, x, y):
    import random as R; R.seed(21)
    me = bpy.data.meshes.new(name+' горщик'); bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=40, radius1=0.17, radius2=0.23, depth=0.48); bm.to_mesh(me); bm.free()
    po = bpy.data.objects.new(name+' горщик', me); po.location = (x, y, 0.24); K.objects.link(po); me.materials.append(M_POT)
    for p in me.polygons: p.use_smooth = True
    cyl(name+' земля', (x, y, 0.47), 0.215, 0.01, (0, 0, 0), M_BREAD, K)
    # trunk: 3 leaning stems
    tips = []
    for k, (dx, dy, h) in enumerate(((0.10, 0.06, 1.35), (-0.08, 0.10, 1.55), (0.02, -0.11, 1.45))):
        a_ = Vector((x, y, 0.45)); b_ = Vector((x+dx*2.2, y+dy*2.2, h)); d = b_-a_
        st = cyl(name+' стовбур', tuple((a_+b_)/2), 0.022-k*0.003, d.length, (0, 0, 0), M_BEAM, K, 10)
        st.rotation_euler = d.normalized().to_track_quat('Z', 'Y').to_euler(); tips.append(b_)
    me = bpy.data.meshes.new(name+' крона'); bm = bmesh.new()
    leaf = bmesh.new(); bmesh.ops.create_uvsphere(leaf, u_segments=6, v_segments=4, radius=1.0)
    for t in tips:
        for _ in range(260):
            c = t + Vector((R.gauss(0, 0.17), R.gauss(0, 0.17), R.gauss(0.05, 0.14)))
            from mathutils import Matrix, Euler
            Mx = Matrix.Translation(c) @ Euler((R.uniform(0, 6.3), R.uniform(0, 6.3), R.uniform(0, 6.3))).to_matrix().to_4x4() @ Matrix.Diagonal((0.007, 0.016, 0.04, 1))
            nv = [bm.verts.new(Mx @ v.co) for v in leaf.verts]
            for f in leaf.faces: bm.faces.new([nv[v.index] for v in f.verts])
    leaf.free(); bm.to_mesh(me); bm.free()
    cr_ = bpy.data.objects.new(name+' крона', me); K.objects.link(cr_); me.materials.append(M_OLIVELEAF)
olive_tree('Олива в кутку', 5.95, 5.33)
wplate('Тарілка мала л', 2.70, 2.25, 0.12)
wplate('Тарілка мала п', 3.40, 2.25, 0.12)
# brass towel rail by the window
cyl('Рушникотримач', (x_in+0.06, 9.45, 1.48), 0.008, 0.45, (math.pi/2, 0, 0), M_BRASS, K)
box('Рушник', x_in+0.045, 9.3, 1.12, x_in+0.075, 9.6, 1.48, M_LINEN, K)
# island: carcass 2.3..4.2, oak top overhangs 0.3 on ends and south for knees
ix0, iy0, ix1, iy1 = 2.0, 6.7, 4.5, 7.75
box('Острів', ix0+0.3, iy0+0.3, 0, ix1-0.3, iy1, CT-0.05, M_CAB, K)
box('Острів стільниця', ix0, iy0, CT-0.05, ix1, iy1, CT, M_STONE, K, 0.012)
for i in range(3):
    a0 = ix0+0.3 + (ix1-ix0-0.6)*i/3 + 0.003; a1 = ix0+0.3 + (ix1-ix0-0.6)*(i+1)/3 - 0.003
    box('Фасад острова', a0, iy1, 0.1, a1, iy1+0.02, CT-0.07, M_CAB, K, 0.004)
    box('Філенка острова', a0+0.06, iy1+0.015, 0.16, a1-0.06, iy1+0.025, CT-0.13, M_CAB, K, 0.003)
    cyl('Ручка', ((a0+a1)/2, iy1+0.03, CT-0.16), 0.006, 0.024, (math.pi/2, 0, 0), M_BRASS, K, 12)
    cyl('Ручка', ((a0+a1)/2, iy1+0.046, CT-0.16), 0.016, 0.014, (math.pi/2, 0, 0), M_BRASS, K, 24)
# socket on island end
socket('Розетка острів', (ix1-0.3, (iy0+iy1)/2+0.15, CT-0.2), 'E')

def stool(name, x, y, facing):
    """counter stool, seat 0.65, ladder back, turned legs + footrest. facing: angle the sitter looks at (rad)"""
    objs = []
    for dx in (-0.17, 0.17):
        for dy in (-0.17, 0.17):
            objs.append(cyl('Ніжка', (dx, dy, 0.33), 0.018, 0.66, (0, 0, 0), M_OAK, K, 12))
    for z, rr in ((0.25, 0.012),):
        objs.append(cyl('Підніжка', (0, -0.17, z), rr, 0.34, (0, math.pi/2, 0), M_BRASS, K, 10))
        objs.append(cyl('Підніжка', (0, 0.17, z), rr, 0.34, (0, math.pi/2, 0), M_OAK, K, 10))
        objs.append(cyl('Підніжка', (-0.17, 0, z), rr, 0.34, (math.pi/2, 0, 0), M_OAK, K, 10))
        objs.append(cyl('Підніжка', (0.17, 0, z), rr, 0.34, (math.pi/2, 0, 0), M_OAK, K, 10))
    objs.append(box('Сидіння рама', -0.2, -0.2, 0.62, 0.2, 0.2, 0.65, M_OAK, K, 0.01))
    objs.append(box('Подушка', -0.185, -0.185, 0.65, 0.185, 0.185, 0.69, M_LINEN, K, 0.025))
    for dx in (-0.17, 0.17):
        objs.append(cyl('Спинка стійка', (dx, 0.17, 0.85), 0.017, 0.42, (math.radians(-6), 0, 0), M_OAK, K, 12))
    for z in (0.83, 0.93, 1.03):
        objs.append(box('Спинка ламель', -0.17, 0.165, z-0.022, 0.17, 0.19, z+0.022, M_OAK, K, 0.006))
    root = bpy.data.objects.new(name, None); K.objects.link(root); root.location = (x, y, 0); root.rotation_euler = (0, 0, facing)
    for o in objs: o.parent = root
    return root
# facing: back of stool on local +y; rotation so the sitter looks toward the island
stool('Стілець 1', 2.85, iy0-0.12, math.pi)   # south side, looks north
stool('Стілець 2', 3.65, iy0-0.12, math.pi)
stool('Стілець 3', ix0+0.05, (iy0+iy1)/2-0.08, math.pi/2)   # west end, looks east
stool('Стілець 4', ix1-0.05, (iy0+iy1)/2-0.08, -math.pi/2)  # east end, looks west
# ---------- pantry (Комора) x 6.56..7.64, y 6.56..9.85 ----------
P = K
px0, px1, py0, py1 = 6.5+INT/2, 7.7-INT/2, 6.5+INT/2, 10-EXT/2
SD = 0.40
LEV = (0.42, 0.87, 1.32, 1.77, 2.22, 2.67)
for z in LEV:   # one continuous L of shelves: east wall full length + north wall
    box('Полиця комори сх', px1-SD, py0, z-0.03, px1, py1, z, M_OAK, P)
    box('Полиця комори пн', px0, py1-SD, z-0.03, px1-SD, py1, z, M_OAK, P)
for yy in (py0+0.01, 7.7, 8.85):
    box('Стійка', px1-SD-0.006, yy, 0, px1, yy+0.025, LEV[-1]+0.004, M_OAK, P)
def jar(x, y, z, r, h, fill, lid=M_OAK, lvl=0.8):
    cyl('Банка', (x, y, z+h/2), r, h, (0, 0, 0), M_GLASS, P, 24)
    cyl('Вміст', (x, y, z+h*lvl/2+0.003), r-0.006, h*lvl, (0, 0, 0), fill, P, 20)
    cyl('Кришка', (x, y, z+h+0.008), r+0.003, 0.016, (0, 0, 0), lid, P, 24)
FILL = [M_PASTA, M_RICE, M_LENTIL, M_BEANS, M_COFFEEB, M_PASTA, M_FLOUR, M_LENTIL]
# east wall, level 0.87 + 1.32: rows of clear jars with grains & pasta
for zi, z in enumerate((LEV[1], LEV[2])):
    y = py0 + 0.08; k = zi*3
    while y < py1 - SD - 0.05:
        jar(px1-0.2, y, z, 0.055 if k % 3 else 0.065, 0.26 if k % 2 else 0.20, FILL[k % len(FILL)]); y += 0.155; k += 1
# east wall, level 1.77: preserves (tomato, apricot, pickles) with linen tops
PRES = [M_TOMATO, M_APRICOT, M_PICKLE]
y = py0 + 0.08; k = 0
while y < py1 - SD - 0.05:
    for dx in (-0.1, 0.1):
        jar(px1-0.2+dx, y, LEV[3], 0.045, 0.14, PRES[(k+int(dx*10)) % 3], M_LINEN, 0.85)
    y += 0.12; k += 1
# east wall, level 2.22: woven baskets
y = py0 + 0.05
while y < py1 - SD - 0.3:
    box('Кошик', px1-0.36, y, LEV[4], px1-0.04, y+0.34, LEV[4]+0.22, M_WICKER, P, 0.02); y += 0.4
# east wall, level 0.42 + floor: appliances
def mixer(x, y, z):
    box('Міксер основа', x-0.12, y-0.17, z, x+0.12, y+0.17, z+0.05, M_CREAM, P, 0.02)
    box('Міксер стійка', x-0.07, y+0.06, z+0.05, x+0.07, y+0.16, z+0.30, M_CREAM, P, 0.03)
    box('Міксер голова', x-0.08, y-0.13, z+0.26, x+0.08, y+0.16, z+0.36, M_CREAM, P, 0.04)
    cyl('Міксер чаша', (x, y-0.03, z+0.13), 0.1, 0.15, (0, 0, 0), M_STEEL, P)
mixer(px1-0.2, py0+0.35, LEV[0])
cyl('Мультиварка', (px1-0.2, py0+0.85, LEV[0]+0.13), 0.15, 0.26, (0, 0, 0), M_BLACKGL, P, 32)
cyl('Мультиварка кришка', (px1-0.2, py0+0.85, LEV[0]+0.27), 0.14, 0.03, (0, 0, 0), M_STEEL, P, 32)
box('Гриль', px1-0.37, py0+1.12, LEV[0], px1-0.03, py0+1.52, LEV[0]+0.16, M_BLACKGL, P, 0.02)
box('Гриль ручка', px1-0.39, py0+1.22, LEV[0]+0.13, px1-0.37, py0+1.42, LEV[0]+0.145, M_STEEL, P)
box('Хлібопічка', px1-0.36, py0+1.65, LEV[0], px1-0.04, py0+2.0, LEV[0]+0.3, M_CREAM, P, 0.03)
box('Блендер база', px1-0.28, py0+2.15, LEV[0], px1-0.12, py0+2.31, LEV[0]+0.12, M_STEEL, P, 0.01)
cyl('Блендер колба', (px1-0.2, py0+2.23, LEV[0]+0.27), 0.065, 0.3, (0, 0, 0), M_GLASS, P)
for i in range(3):
    box('Кошик овочі', px1-0.38, py0+0.1+i*0.45, 0, px1-0.04, py0+0.5+i*0.45, 0.3, M_WICKER, P, 0.02)
# north wall: tall jars (pasta, flour) + oils, cookbooks, crates
for zi, z in enumerate(LEV[1:4]):
    x = px0 + 0.09
    k = zi
    while x < px1 - SD - 0.05:
        if zi == 2: cyl('Олія', (x, py1-0.2, z+0.15), 0.035, 0.3, (0, 0, 0), M_OIL, P, 16)
        else: jar(x, py1-0.2, z, 0.06, 0.32, FILL[(k+2) % len(FILL)])
        x += 0.15; k += 1
box('Ящик', px0+0.05, py1-0.38, LEV[0], px1-SD-0.05, py1-0.02, LEV[0]+0.25, M_WICKER, P, 0.02)
box('Ящик 2', px0+0.05, py1-0.38, 0, px1-SD-0.05, py1-0.02, 0.32, M_WICKER, P, 0.02)
for i in range(4):
    box('Книга', px0+0.08+i*0.06, py1-0.3, LEV[4], px0+0.13+i*0.06, py1-0.08, LEV[4]+0.28, [M_TOMATO, M_LINEN, M_PICKLE, M_CREAM][i], P)
pl = bpy.data.lights.new('Світло комори', 'AREA'); pl.size = 0.5; pl.energy = 40; pl.color = (1, 0.85, 0.65)
po = bpy.data.objects.new('Світло комори', pl); po.location = ((px0+px1)/2, 8.6, H-0.05); P.objects.link(po)
# oak architrave around the pantry opening (pocket sliding door hidden in wall)
xw = 6.5-INT/2
box('Наличник л', xw-0.02, 7.95, 0, xw, 8.02, 2.17, M_CAB, K, 0.004)
box('Наличник п', xw-0.02, 8.78, 0, xw, 8.85, 2.17, M_CAB, K, 0.004)
box('Наличник верх', xw-0.025, 7.93, 2.17, xw, 8.87, 2.24, M_CAB, K, 0.004)
dx0 = 6.5 - 0.02
box('Коробка л', 6.43, 7.99, 0, 6.57, 8.025, 2.065, M_CAB, K)
box('Коробка п', 6.43, 8.775, 0, 6.57, 8.81, 2.065, M_CAB, K)
box('Коробка верх', 6.43, 7.99, 2.065, 6.57, 8.81, 2.11, M_CAB, K)
for (ya, yb, za, zb) in ((8.07, 8.73, 0.0, 0.22), (8.07, 8.73, 2.03, 2.1), (8.0, 8.07, 0, 2.1), (8.73, 8.8, 0, 2.1), (8.07, 8.37, 1.02, 1.08), (8.43, 8.73, 1.02, 1.08), (8.37, 8.43, 0.22, 1.02), (8.37, 8.43, 1.02, 1.08), (8.37, 8.43, 1.08, 2.03)):
    box('Двері комори', dx0, ya, za, dx0+0.04, yb, zb, M_CAB, K, 0.003)
for k in range(3):   # 3 horizontal muntins per glass column
    z = 1.08 + (k+1)*0.95/4
    if k < 3: box('Шпрос', dx0+0.01, 8.07, z-0.012, dx0+0.03, 8.73, z+0.012, M_CAB, K, 0.002)
    z2 = 0.22 + (k+1)*0.8/4
    box('Шпрос', dx0+0.01, 8.07, z2-0.012, dx0+0.03, 8.73, z2+0.012, M_CAB, K, 0.002)
box('Скло дверей', dx0+0.018, 8.07, 0.22, dx0+0.022, 8.73, 2.03, M_GLASS, K)
# wooden venetian blind behind the glass (beam-coloured slats), pantry side
bx = dx0+0.065
box('Жалюзі карниз', bx-0.025, 8.04, 1.93, bx+0.025, 8.76, 2.02, M_BEAM, K, 0.004)
zz = 1.90
while zz > 0.26:
    sl = box('Ламель', bx-0.024, 8.06, zz-0.003, bx+0.024, 8.74, zz+0.003, M_BEAM, K, 0.002)
    sl.rotation_euler = (0, math.radians(-25), 0)
    zz -= 0.042
box('Жалюзі низ', bx-0.024, 8.06, zz-0.01, bx+0.024, 8.74, zz+0.012, M_BEAM, K, 0.003)
for yy in (8.2, 8.6):
    cyl('Шнур жалюзі', (bx, yy, (zz+1.93)/2), 0.0012, 1.93-zz, (0, 0, 0), M_LINEN, K, 6)
cyl('Ручка', (dx0-0.012, 8.68, 1.0), 0.006, 0.024, (0, math.pi/2, 0), M_BRASS, K, 12)
cyl('Ручка', (dx0-0.026, 8.68, 1.0), 0.02, 0.012, (0, math.pi/2, 0), M_BRASS, K, 24)
# lemons
cyl('Миска', (3.3, 7.22, CT+0.05), 0.17, 0.09, (0, 0, 0), M_OLIVEWOOD, K)
import random; random.seed(3)
for i in range(7):
    me = bpy.data.meshes.new('l'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=0.045)
    bm.to_mesh(me); bm.free(); o = bpy.data.objects.new('Лимон', me)
    a = i*0.9; r = 0.08 if i else 0
    o.location = (3.3+r*math.cos(a), 7.22+r*math.sin(a), CT+0.13+(0.04 if i == 0 else 0)); o.scale = (1, 1, 1.15)
    me.materials.append(M_LEMON); K.objects.link(o)
    for p in me.polygons: p.use_smooth = True

# ---------- environment: hillside, headland, sea ----------
from mathutils import noise
def terrain(name, x0, x1, y0, y1, nx, ny, f, m):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    vs = [[bm.verts.new((x0+(x1-x0)*i/nx, y0+(y1-y0)*j/ny, 0)) for i in range(nx+1)] for j in range(ny+1)]
    for v in bm.verts: v.co.z = f(v.co.x, v.co.y)
    for j in range(ny):
        for i in range(nx): bm.faces.new((vs[j][i], vs[j][i+1], vs[j+1][i+1], vs[j+1][i]))
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    o = bpy.data.objects.new(name, me); C_ENV.objects.link(o); me.materials.append(m); return o
SEA = -70.0
def land(x, y):
    d = max(y-10, 0)
    z = -0.3 - 0.55*d - 0.0007*d*d                            # slope down to the sea
    hd = 160*math.exp(-((x+520)/260)**2) * math.exp(-max(0, y-950)/120) * min(1, y/250)  # headland on the west
    z = max(z, SEA-15) + hd
    z += 6*noise.noise(Vector((x/90, y/90, 0.3))) + 2*noise.noise(Vector((x/25, y/25, 1.7)))
    if d < 8: z = -0.3 - 0.1*d
    return z
terrain('Схил і мис', -1400, 900, 10.3, 1500, 150, 150, land, M_HILL)
terrain('Гори на сході', 1500, 4500, 1500, 6000, 40, 40, lambda x, y: 350*math.exp(-((y-3500)/1200)**2) + 120*noise.noise(Vector((x/600, y/600, 2))) - 80, M_HILL)
box('Море', -6000, -200, SEA-2, 8000, 15000, SEA, M_SEA, C_ENV)
# scattered olive / pine canopies on the slope
random.seed(11) if 'random' in dir() else None
import random as _r; _r.seed(11)
tm = bpy.data.meshes.new('крона'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1.0); bm.to_mesh(tm); bm.free()
for p in tm.polygons: p.use_smooth = True
tm.materials.append(M_TREE)
for i in range(260):
    x = _r.uniform(-220, 200); y = _r.uniform(18, 170)
    z = land(x, y)
    if z < SEA+3: continue
    o = bpy.data.objects.new('Дерево', tm); C_ENV.objects.link(o)
    s_ = _r.uniform(1.6, 3.2); o.scale = (s_, s_, s_*0.75); o.location = (x, y, z + s_*0.6)
# photo backdrop behind the kitchen window
def backdrop():
    m = bpy.data.materials.new('Вид з вікна (фото)'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    t = nt.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(os.path.join(TEX, 'vyd.jpg')); t.extension = 'EXTEND'
    em = nt.nodes.new('ShaderNodeEmission'); em.inputs['Strength'].default_value = 1.1
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    nt.links.new(t.outputs['Color'], em.inputs['Color']); nt.links.new(em.outputs['Emission'], out.inputs['Surface'])
    W_, H_ = 16.0, 16.0*756/1344
    me = bpy.data.meshes.new('вид'); zc = 1.6 - H_*(0.5-338/756)
    vs = [(5.5-W_/2, 0, zc-H_/2), (5.5+W_/2, 0, zc-H_/2), (5.5+W_/2, 0, zc+H_/2), (5.5-W_/2, 0, zc+H_/2)]
    me.from_pydata(vs, [], [(0, 1, 2, 3)]); uv = me.uv_layers.new()
    for i, l in enumerate(me.loops): uv.data[i].uv = [(0, 0), (1, 0), (1, 1), (0, 1)][l.vertex_index]
    o = bpy.data.objects.new('Вид з вікна', me); o.location = (0, 14.0, 0); C_ENV.objects.link(o); me.materials.append(m)
    o.visible_shadow = False
backdrop()
world = bpy.data.worlds.new('Небо'); sc.world = world; world.use_nodes = True
wn = world.node_tree.nodes; sky = wn.new('ShaderNodeTexSky')
try: sky.sky_type = 'NISHITA'
except Exception: pass
for attr, v in (('sun_elevation', math.radians(28)), ('sun_rotation', math.radians(200)), ('altitude', 300), ('air_density', 1.0), ('dust_density', 1.5)):
    if hasattr(sky, attr): setattr(sky, attr, v)
bg = wn['Background']; bg.inputs['Strength'].default_value = 0.25
world.node_tree.links.new(sky.outputs['Color'], bg.inputs['Color'])

sun = bpy.data.lights.new('Сонце', 'SUN'); sun.energy = 4.0; sun.angle = math.radians(1.5); sun.color = (1, 0.92, 0.8)
so = bpy.data.objects.new('Сонце', sun); so.rotation_euler = (math.radians(55), 0, math.radians(200)); C_ENV.objects.link(so)
# portal-ish fill at the kitchen window
al = bpy.data.lights.new('Світло вікна', 'AREA'); al.shape = 'RECTANGLE'; al.size = 3.0; al.size_y = 1.4; al.energy = 250
al.color = (0.85, 0.9, 1.0)
ao = bpy.data.objects.new('Світло вікна', al); ao.location = (4.1, 10.3, 1.65); ao.rotation_euler = (math.radians(90), 0, 0)
C_ENV.objects.link(ao)
al2 = bpy.data.lights.new('Заповнення', 'AREA'); al2.size = 4; al2.energy = 120; al2.color = (1, 0.9, 0.78)
ao2 = bpy.data.objects.new('Заповнення', al2); ao2.location = (3.3, 6.5, 2.85); C_ENV.objects.link(ao2)
for i, x in enumerate((1.6, 3.3, 5.0)):  # under-cabinet warm strip
    pass

# ---------- cameras ----------
def cam(name, loc, target, lens=18, ortho=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.clip_end = 2000
    if ortho: cd.type = 'ORTHO'; cd.ortho_scale = ortho
    co = bpy.data.objects.new(name, cd); co.location = loc; sc.collection.objects.link(co)
    d = Vector(target) - Vector(loc); co.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return co
CAM_K = cam('Камера кухня', (5.45, 6.05, 1.6), (0.9, 9.4, 1.3), 17)
CAM_K2 = cam('Камера острів', (5.8, 8.2, 1.6), (0.5, 7.0, 1.2), 18)
cam('Камера холодильник', (1.2, 5.6, 1.6), (6.3, 7.8, 1.2), 17)
cam('Камера комора', (6.66, 8.4, 1.6), (7.4, 9.7, 1.05), 14)
cam('Камера комора 2', (6.72, 9.35, 1.65), (7.35, 6.9, 1.0), 14)
cam('Камера вид', (3.4, 7.2, 1.55), (3.0, 40, -6), 24)
cam('Камера на арки', (3.25, 9.25, 1.5), (3.25, 5.0, 1.5), 16)
# ---------- cornices & moldings ----------
def crown_E(xf, y0, y1):   # west-wall units, front faces +x at xf
    for (d, za, zb) in ((0.015, H-0.16, H-0.13), (0.03, H-0.13, H-0.09), (0.045, H-0.09, H-0.05), (0.06, H-0.05, H-0.005)):
        box('Карниз', xf, y0, za, xf+d, y1, zb, M_CAB, K, 0.004)
def base_E(xf, y0, y1):
    box('Плінтус молдинг', xf-0.05, y0, 0, xf+0.012, y1, TOE, M_CAB, K, 0.004)
    box('Плінтус молдинг', xf, y0, TOE-0.02, xf+0.022, y1, TOE, M_CAB, K, 0.004)
crown_E(x_in+D+0.02, yc0, yc1)          # tall columns
crown_E(x_in+UD+0.02, yc1, 8.9)         # uppers + hood
base_E(x_in+D+0.02, yc0, yc1)
base_E(x_in+D+0.02, yc1, y_n-D)
# north run base molding
box('Плінтус молдинг', x_in+D, y_n-D-0.032, 0, 6.5-INT/2, y_n-D+0.03, TOE, M_CAB, K, 0.004)
box('Плінтус молдинг', x_in+D, y_n-D-0.042, TOE-0.02, 6.5-INT/2, y_n-D-0.02, TOE, M_CAB, K, 0.004)
# fridge/pantry wall unit (faces -x)
for (d, za, zb) in ((0.015, H-0.16, H-0.13), (0.03, H-0.13, H-0.09), (0.045, H-0.09, H-0.05), (0.06, H-0.05, H-0.005)):
    box('Карниз', fx0-0.02-d, 6.55, za, fx0-0.02, 7.95, zb, M_CAB, K, 0.004)
box('Плінтус молдинг', fx0-0.042, 6.55, TOE-0.02, fx0, 7.95, TOE, M_CAB, K, 0.004)
# island: corner pilasters + base & top moldings
cx0, cx1, cy0, cy1 = ix0+0.3, ix1-0.3, iy0+0.3, iy1-0.07
for (px, py) in ((cx0, cy0), (cx1, cy0), (cx0, cy1), (cx1, cy1)):
    box('Пілястра острова', px-0.05, py-0.05, 0, px+0.05, py+0.05, CT-0.05, M_CAB, K, 0.006)
    box('Пілястра база', px-0.065, py-0.065, 0, px+0.065, py+0.065, 0.14, M_CAB, K, 0.006)
    box('Пілястра капітель', px-0.065, py-0.065, CT-0.13, px+0.065, py+0.065, CT-0.05, M_CAB, K, 0.006)
box('Острів цоколь', cx0-0.02, cy0-0.02, 0, cx1+0.02, cy1+0.02, 0.12, M_CAB, K, 0.005)
box('Острів пояс', cx0-0.02, cy0-0.02, CT-0.12, cx1+0.02, cy1+0.02, CT-0.05, M_CAB, K, 0.005)
for side_y in (cy0, ):   # seating side: three raised panels
    for k in range(3):
        a0 = cx0+0.08 + (cx1-cx0-0.16)*k/3 + 0.02; a1 = cx0+0.08 + (cx1-cx0-0.16)*(k+1)/3 - 0.02
        box('Острів панель', a0, side_y-0.012, 0.2, a1, side_y, CT-0.18, M_CAB, K, 0.004)
        bead('S', a0+0.03, a1-0.03, 0.23, CT-0.21, side_y-0.012)
for o in K.objects:
    if o.type != 'MESH' or not o.data.materials or o.data.materials[0] != M_CAB: continue
    if any(k in o.name for k in ('Чашка', 'тарілок', 'Кавомашина')): continue
    o.data.materials[0] = M_OLIVE
for o in K.objects:
    if o.type == 'MESH' and not any(m.type == 'BEVEL' for m in o.modifiers) and len(o.data.vertices) == 8:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = 0.0015; bv.segments = 2; bv.limit_method = 'ANGLE'

# =================== САНВУЗОЛ (WC) x 7.76..11.14, y 6.56..9.85 ===================
C_WC = col('Санвузол'); Q = C_WC
xa, xb, ya, yb = 7.7+INT/2, 11.265-0.125, 6.5+INT/2, 10-EXT/2
def to_Q(prefix):
    for o_ in list(K.objects):
        if o_.name.startswith(prefix): K.objects.unlink(o_); Q.objects.link(o_)
# ---------- walk-in shower in the NW corner, behind a glass-block wall ----------
sx0, sx1, sy0 = xa, 9.25, 7.95
T = 0.012
box('Зелліж зх', xa, sy0, 0, xa+T, yb, H, M_ZEL, Q)
# north wall tiles around the window (7.95..8.55) and the niche (8.72..9.12)
for (x0_, x1_, z0_, z1_) in ((sx0+T, sx1, 0, 0.95), (sx0+T, 7.95, 0.95, H), (8.55, 8.72, 0.95, H), (9.12, sx1, 0.95, H),
                            (7.95, 8.55, 0.95, 1.45), (7.95, 8.55, 2.15, H), (8.72, 9.12, 1.79, H)):
    box('Зелліж пн', x0_, yb-T, z0_, x1_, yb, z1_, M_ZEL, Q)
box('Зелліж підвіконня', 7.95, yb-0.16, 1.43, 8.55, yb, 1.45, M_ZEL, Q)
# built-in niche (recessed into the exterior wall): two lit shelves
nc = box('Виріз ніші', 8.72, yb-0.02, 0.95, 9.12, yb+0.12, 1.79, None, C_CUT); nc.hide_render = True; nc.display_type = 'WIRE'
mm = W['Пн'].modifiers.new('ніша', 'BOOLEAN'); mm.object = nc; mm.solver = 'EXACT'
box('Ніша задня', 8.72, yb+0.105, 0.95, 9.12, yb+0.12, 1.79, M_ZEL, Q)
box('Ніша бік л', 8.72, yb, 0.95, 8.73, yb+0.12, 1.79, M_ZEL, Q); box('Ніша бік п', 9.11, yb, 0.95, 9.12, yb+0.12, 1.79, M_ZEL, Q)
for z_ in (0.95, 1.36, 1.775):
    box('Ніша полиця', 8.72, yb, z_, 9.12, yb+0.12, z_+0.015, M_STONE, Q)
for z_ in (1.34, 1.76):
    box('Ніша LED', 8.74, yb+0.01, z_-0.006, 9.10, yb+0.03, z_, M_LED, Q)
    nl = bpy.data.lights.new('Ніша світло', 'AREA'); nl.shape = 'RECTANGLE'; nl.size = 0.34; nl.size_y = 0.05; nl.energy = 4; nl.color = (1, 0.78, 0.5)
    no = bpy.data.objects.new('Ніша світло', nl); no.location = (8.92, yb+0.04, z_-0.01); Q.objects.link(no)
for zi, z_ in enumerate((0.965, 1.375)):
    for k, x in enumerate((8.8, 8.9)):
        cyl('Пляшка WC', (x, yb+0.06, z_+0.1), 0.028, 0.19, (0, 0, 0), M_BOTTLE if (k+zi) % 2 else M_OIL, Q, 16)
        cyl('Помпа', (x, yb+0.06, z_+0.21), 0.007, 0.035, (0, 0, 0), M_BLACKGL, Q, 8)
# shower floor (stone, slight fall), drain, brass rain shower set
box('Піддон', sx0+T, sy0, 0, sx1, yb-T, 0.02, M_STONE, Q, 0.003)
box('Трап', sx0+0.1, sy0+0.06, 0.02, sx1-0.1, sy0+0.1, 0.022, M_STEEL, Q)
cyl('Душ стійка', (8.4, yb-0.05, 1.25), 0.012, 1.9, (0, 0, 0), M_BRASS, Q, 12)
cyl('Душ кронштейн', (8.4, yb-0.2, 2.2), 0.011, 0.3, (math.pi/2, 0, 0), M_BRASS, Q, 12)
cyl('Лійка', (8.4, yb-0.35, 2.17), 0.13, 0.015, (0, 0, 0), M_BRASS, Q, 48)
cyl('Змішувач душ', (8.4, yb-0.05, 1.05), 0.05, 0.05, (math.pi/2, 0, 0), M_BRASS, Q, 32)
cyl('Ручний душ', (8.25, yb-0.06, 1.5), 0.02, 0.24, (0, 0, 0), M_BRASS, Q, 16)
cyl('Шланг', (8.3, yb-0.05, 1.15), 0.006, 0.6, (0, 0, 0), M_BRASS, Q, 8)
def downlight(name, x, y, energy):
    cyl(name+' кільце', (x, y, H-0.004), 0.05, 0.008, (0, 0, 0), M_BRASS, Q, 32)
    cyl(name+' диск', (x, y, H-0.009), 0.035, 0.004, (0, 0, 0), M_EMIT, Q, 32)
    l_ = bpy.data.lights.new(name, 'SPOT'); l_.energy = energy; l_.spot_size = math.radians(70); l_.spot_blend = 0.6; l_.color = (1, 0.8, 0.55); l_.shadow_soft_size = 0.03
    o_ = bpy.data.objects.new(name, l_); o_.location = (x, y, H-0.02); Q.objects.link(o_)
downlight('Душ світло', 8.5, 9.0, 60)

# trailing plant on the window sill
plant_x, plant_y = 8.25, yb-0.1
cyl('Горщик вікно', (plant_x, plant_y, 1.52), 0.07, 0.13, (0, 0, 0), M_POT, Q)
import random as _rq; _rq.seed(4)
lm2 = bpy.data.meshes.new('листок2'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=8, v_segments=6, radius=1.0); bm.to_mesh(lm2); bm.free(); lm2.materials.append(M_LEAF)
for k in range(5):
    L = _rq.uniform(0.4, 0.9); dx = _rq.uniform(-0.25, 0.2)
    for j in range(14):
        t = j/13
        o_ = bpy.data.objects.new('Плющ', lm2); Q.objects.link(o_)
        o_.location = (plant_x+dx*t+_rq.uniform(-0.02, 0.02), plant_y-0.03-0.05*t, 1.6-L*t + 0.05*math.sin(t*6+k))
        o_.scale = (0.035, 0.012, 0.03); o_.rotation_euler = (_rq.uniform(0, 1), _rq.uniform(0, 6.3), _rq.uniform(0, 6.3))
# ---------- glass-block partition (x = 9.25, from the back wall towards the room) ----------
def gblock_mat(name, rgb):
    m = bpy.data.materials.new(name); m.use_nodes = True; nt = m.node_tree; b = nt.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*rgb, 1); b.inputs['Transmission Weight'].default_value = 0.92
    b.inputs['Roughness'].default_value = 0.08; b.inputs['IOR'].default_value = 1.45
    tc = nt.nodes.new('ShaderNodeTexCoord'); w = nt.nodes.new('ShaderNodeTexWave'); w.wave_type = 'RINGS'; w.inputs['Scale'].default_value = 6; w.inputs['Distortion'].default_value = 2
    mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (12, 12, 12)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector']); nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6
    nt.links.new(w.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m
GB = [gblock_mat('Склоблок прозорий', (0.93, 0.95, 0.93)), gblock_mat('Склоблок бурштин', (0.92, 0.6, 0.25)),
      gblock_mat('Склоблок зелений', (0.45, 0.7, 0.4)), gblock_mat('Склоблок коричневий', (0.6, 0.3, 0.16))]
PAT = [0, 1, 0, 3, 0, 2, 1, 0, 3, 0, 0, 2, 1, 3, 0]
BS, BT = 0.19, 0.08
gx = sx1 + BT/2
ny, nz = 8, 15
BZ = (H-0.01)/nz
for i in range(ny):
    for j in range(nz):
        y_ = yb - (i+1)*BS - 0.005; z_ = 0.005 + j*BZ
        box('Склоблок', gx-BT/2, y_+0.004, z_+0.004, gx+BT/2, y_+BS-0.004, z_+BZ-0.004, GB[PAT[(i*5+j*3) % len(PAT)]], Q, 0.006)
gy0 = yb - ny*BS - 0.005
box('Склоблоки торець', gx-BT/2-0.005, gy0-0.01, 0, gx+BT/2+0.005, gy0+0.004, H, M_BRASS, Q)
# ---------- vanity wall: warm terracotta vertical tiles, fluted oak floating vanity ----------
vx0, vx1 = sx1+BT+0.02, xb-0.02
M_TADELAKT = noisy(mat('Таделакт теплий', (0.82, 0.72, 0.60), 0.3), 2.5, 0.05, ((0.76, 0.65, 0.52), (0.88, 0.79, 0.67)))
box('Таделакт за тумбою', vx0, yb-T, 0, vx1+0.02, yb, H, M_TADELAKT, Q)
vy = yb - 0.52; vz0, vz1 = 0.42, 0.84
box('Тумба корпус', vx0+0.1, vy, vz0, vx1-0.1, yb-T, vz1-0.04, M_OAK, Q, 0.005)
nfl = int((vx1-0.1-(vx0+0.1))/0.032)
for k in range(nfl):
    cyl('Ламель тумби', (vx0+0.1+0.016+k*0.032, vy, (vz0+vz1-0.04)/2), 0.016, vz1-0.04-vz0, (0, 0, 0), M_OAK, Q, 12)
box('Тумба стільниця', vx0+0.08, vy-0.02, vz1-0.04, vx1-0.08, yb-T, vz1, M_STONE, Q, 0.006)
for dx in (-0.12, 0.12):
    box('Ручка тумби', (vx0+vx1)/2+dx-0.006, vy-0.04, vz1-0.2, (vx0+vx1)/2+dx+0.006, vy-0.025, vz1-0.08, M_BRASS, Q)
scx, scy = (vx0+vx1)/2, yb-0.26
revolve('Раковина', [(0.0, 0.0), (0.1, 0.0), (0.18, 0.025), (0.22, 0.08), (0.225, 0.13), (0.215, 0.13), (0.17, 0.045), (0.03, 0.03), (0.0, 0.03)], M_MICRO, 0).location = (scx, scy, vz1)
to_Q('Раковина')
cyl('Злив WC', (scx, scy, vz1+0.031), 0.025, 0.003, (0, 0, 0), M_BRASS, Q)
cyl('Змішувач стійка', (scx+0.27, scy+0.05, vz1+0.17), 0.014, 0.34, (0, 0, 0), M_BRASS, Q, 16)
cv2 = bpy.data.curves.new('гусак2', 'CURVE'); cv2.dimensions = '3D'; cv2.bevel_depth = 0.012; cv2.bevel_resolution = 4
sp2 = cv2.splines.new('BEZIER'); sp2.bezier_points.add(1)
for p, (co, hl, hr) in zip(sp2.bezier_points, (((scx+0.27, scy+0.05, vz1+0.33), (scx+0.27, scy+0.05, vz1+0.2), (scx+0.27, scy+0.05, vz1+0.42)),
                                              ((scx+0.12, scy+0.05, vz1+0.3), (scx+0.16, scy+0.05, vz1+0.44), (scx+0.12, scy+0.05, vz1+0.25)))):
    p.co, p.handle_left, p.handle_right = co, hl, hr
og = bpy.data.objects.new('Змішувач гусак', cv2); Q.objects.link(og); cv2.materials.append(M_BRASS)
cyl('Дозатор WC', (vx1-0.25, yb-0.12, vz1+0.08), 0.035, 0.16, (0, 0, 0), M_MICRO, Q, 32)
cyl('Помпа WC', (vx1-0.25, yb-0.12, vz1+0.18), 0.008, 0.04, (0, 0, 0), M_BRASS, Q)
cyl('Тарілочка', (vx1-0.25, yb-0.12, vz1+0.005), 0.08, 0.01, (0, 0, 0), M_OLIVEWOOD, Q, 32)
cyl('Ваза', (vx0+0.3, yb-0.13, vz1+0.12), 0.07, 0.24, (0, 0, 0), M_MICRO, Q, 32)
for k in range(9):
    me = bpy.data.meshes.new('л'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.03); bm.to_mesh(me); bm.free()
    o_ = bpy.data.objects.new('Евкаліпт', me); Q.objects.link(o_); me.materials.append(M_OLIVELEAF)
    a_ = k*0.7; o_.location = (vx0+0.3+0.12*math.cos(a_)*(0.4+0.6*(k % 3)/2), yb-0.13+0.06*math.sin(a_), vz1+0.32+0.04*(k % 4)); o_.scale = (1.4, 0.5, 0.9)
# towel draped on the counter
box('Рушник тумба', vx1-0.55, vy-0.05, vz1-0.25, vx1-0.3, vy+0.25, vz1+0.012, M_TOWEL, Q, 0.02)
for z_ in (vz1-0.22, vz1-0.19):
    box('Бахрома', vx1-0.55, vy-0.06, z_-0.004, vx1-0.3, vy-0.05, z_, M_TOWEL, Q)
# basket under the floating vanity
cyl('Кошик під тумбою', (vx0+0.35, yb-0.3, 0.14), 0.16, 0.28, (0, 0, 0), M_WICKER, Q, 32)
# stadium mirror in a brass frame + two fluted-glass sconces
def stadium(name, w, h, x, y, z0, mat_):
    me = bpy.data.meshes.new(name); bm = bmesh.new(); r = w/2
    top = [(r*math.cos(a), h-r+r*math.sin(a)) for a in [i*math.pi/20 for i in range(21)]]
    bot = [(-r*math.cos(a), r-r*math.sin(a)) for a in [i*math.pi/20 for i in range(21)]]
    vs = [bm.verts.new((p[0], 0, p[1])) for p in top+bot]; bm.faces.new(vs); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(name, me); o.location = (x, y, z0); Q.objects.link(o); me.materials.append(mat_); return o
mzx = scx; mz0 = vz1+0.35; mwid, mh = 0.62, 1.0
stadium('Рама дзеркала', mwid+0.05, mh+0.05, mzx, yb-0.03, mz0-0.025, M_BRASS)
stadium('Дзеркало', mwid, mh, mzx, yb-0.045, mz0, M_MIRROR)
M_FLUTE = bpy.data.materials.new('Рифлене скло'); M_FLUTE.use_nodes = True
_fb = M_FLUTE.node_tree.nodes['Principled BSDF']; _fb.inputs['Emission Color'].default_value = (1, 0.8, 0.55, 1); _fb.inputs['Emission Strength'].default_value = 6; _fb.inputs['Base Color'].default_value = (1, 0.92, 0.8, 1)
for dx in (-0.52, 0.52):
    x_ = mzx+dx
    box('Бра пластина', x_-0.04, yb-0.02, 1.68, x_+0.04, yb-T, 1.8, M_BRASS, Q, 0.003)
    cyl('Бра кронштейн', (x_, yb-0.07, 1.74), 0.007, 0.1, (math.pi/2, 0, 0), M_BRASS, Q, 8)
    cyl('Бра плафон', (x_, yb-0.12, 1.82), 0.045, 0.2, (0, 0, 0), M_FLUTE, Q, 20).modifiers.new('ребра', 'WIREFRAME').thickness = 0.003
    cyl('Бра плафон світло', (x_, yb-0.12, 1.82), 0.04, 0.19, (0, 0, 0), M_FLUTE, Q, 20)
    cyl('Бра кільце', (x_, yb-0.12, 1.72), 0.05, 0.015, (0, 0, 0), M_BRASS, Q, 24)
    pl2 = bpy.data.lights.new('Бра', 'POINT'); pl2.energy = 30; pl2.color = (1, 0.72, 0.42); pl2.shadow_soft_size = 0.04
    po2 = bpy.data.objects.new('Бра', pl2); po2.location = (x_, yb-0.18, 1.82); Q.objects.link(po2)
# ---------- wall-hung WC on the east wall, cistern hidden INSIDE the thick wall ----------
wy = 7.75
me = bpy.data.meshes.new('унітаз'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0); bm.to_mesh(me); bm.free()
for p in me.polygons: p.use_smooth = True
ub = bpy.data.objects.new('Унітаз', me); ub.location = (xb-0.27, wy, 0.33); ub.scale = (0.27, 0.18, 0.11); Q.objects.link(ub); me.materials.append(M_CERAMIC)
box('Унітаз корпус', xb-0.3, wy-0.16, 0.22, xb, wy+0.16, 0.38, M_CERAMIC, Q, 0.05)
box('Сидіння', xb-0.53, wy-0.18, 0.40, xb, wy+0.18, 0.43, M_CERAMIC, Q, 0.03)
box('Кнопка змиву', xb-0.006, wy-0.12, 1.0, xb+0.001, wy+0.12, 1.14, M_BRASS, Q, 0.004)
cyl('Тримач паперу', (xb-0.05, wy-0.42, 0.7), 0.006, 0.12, (math.pi/2, 0, 0), M_BRASS, Q, 8)
cyl('Рулон', (xb-0.1, wy-0.42, 0.66), 0.055, 0.1, (math.pi/2, 0, 0), M_TOWEL, Q, 24)
# ---------- details: towel hook, rug, olive tree, beams, light ----------
cyl('Гачок', (xb-0.03, 6.75, 1.6), 0.01, 0.06, (0, math.pi/2, 0), M_BRASS, Q, 10)
box('Рушник смугастий', xb-0.05, 6.64, 1.0, xb-0.02, 6.86, 1.6, M_TOWEL, Q, 0.01)
for z_ in (1.1, 1.13):
    box('Смужка', xb-0.055, 6.64, z_, xb-0.018, 6.86, z_+0.015, M_RUGB, Q)
box('Килимок', vx0+0.15, yb-1.35, 0, vx1-0.15, yb-0.62, 0.012, M_RUG, Q, 0.003)
olive_tree('Олива WC', 7.98, 6.85)
for o_ in list(K.objects):
    if o_.name.startswith('Олива WC'):
        K.objects.unlink(o_); Q.objects.link(o_)
        f_ = 0.8; o_.location = (7.98 + (o_.location.x-7.98)*f_, 6.85 + (o_.location.y-6.85)*f_, o_.location.z*f_)
        o_.scale = (o_.scale.x*f_, o_.scale.y*f_, o_.scale.z*f_)
downlight('WC світло', 9.4, 7.3, 50)
downlight('WC світло 2', 10.3, 8.4, 40)
for o_ in Q.objects:
    if o_.type == 'MESH' and len(o_.data.vertices) == 8 and not any(m.type == 'BEVEL' for m in o_.modifiers):
        bv = o_.modifiers.new('bev', 'BEVEL'); bv.width = 0.0015; bv.segments = 2; bv.limit_method = 'ANGLE'
M_WAX = mat('Віск', (0.93, 0.88, 0.78), 0.5)
_wx = M_WAX.node_tree.nodes['Principled BSDF']; _wx.inputs['Subsurface Weight'].default_value = 0.4; _wx.inputs['Subsurface Radius'].default_value = (0.01, 0.006, 0.003)
M_FLAME = bpy.data.materials.new('Полум\'я'); M_FLAME.use_nodes = True
_fl = M_FLAME.node_tree.nodes['Principled BSDF']; _fl.inputs['Emission Color'].default_value = (1, 0.6, 0.2, 1); _fl.inputs['Emission Strength'].default_value = 40
def candle(x, y, z, r=0.035, h=0.1, glass=False):
    cyl('Свічка', (x, y, z+h/2), r, h, (0, 0, 0), M_WAX, Q, 24)
    me = bpy.data.meshes.new('fl'); bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=8, radius=0.006); bm.to_mesh(me); bm.free()
    f = bpy.data.objects.new('Полум\'я', me); f.location = (x, y, z+h+0.012); f.scale = (1, 1, 2.2); Q.objects.link(f); me.materials.append(M_FLAME)
    lp = bpy.data.lights.new('Свічка', 'POINT'); lp.energy = 1.6; lp.color = (1, 0.55, 0.22); lp.shadow_soft_size = 0.01
    lo = bpy.data.objects.new('Свічка світло', lp); lo.location = (x, y, z+h+0.03); Q.objects.link(lo)
    if glass: cyl('Склянка', (x, y, z+0.06), r+0.015, 0.12, (0, 0, 0), M_GLASS, Q, 24)
candle(vx0+0.45, yb-0.12, vz1, 0.04, 0.09, True)
candle(vx1-0.12, yb-0.3, vz1, 0.03, 0.14)
candle(8.92, yb+0.06, 1.375+0.015, 0.025, 0.07)
# wooden log stool by the shower with a candle and a small plant
cyl('Табурет', (9.75, 8.0, 0.22), 0.17, 0.44, (0, 0, 0), M_OLIVEWOOD, Q, 40)
cyl('Табурет верх', (9.75, 8.0, 0.445), 0.175, 0.01, (0, 0, 0), M_OAK, Q, 40)
candle(9.68, 7.95, 0.45, 0.04, 0.1, True)
cyl('Горщик табурет', (9.83, 8.07, 0.51), 0.05, 0.12, (0, 0, 0), M_POT, Q)
for k in range(6):
    me = bpy.data.meshes.new('л'); bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=0.025); bm.to_mesh(me); bm.free()
    o_ = bpy.data.objects.new('Рослина табурет', me); Q.objects.link(o_); me.materials.append(M_LEAF)
    o_.location = (9.83+0.04*math.cos(k*1.1), 8.07+0.04*math.sin(k*1.1), 0.6+0.03*(k % 3)); o_.scale = (1.3, 0.6, 1.0)
# hanging planter with trailing pothos in the corner by the glass wall
hx, hy, hz = vx0+0.22, yb-0.25, 2.2
cyl('Підвіс горщик', (hx, hy, hz), 0.1, 0.14, (0, 0, 0), M_POT, Q, 32)
for k in range(3):
    a_ = k*2*math.pi/3
    st = cyl('Підвіс шнур', (hx+0.05*math.cos(a_), hy+0.05*math.sin(a_), (hz+H)/2), 0.003, H-hz, (0, 0, 0), M_LINEN, Q, 6)
    st.rotation_euler = (0.06*math.sin(a_), -0.06*math.cos(a_), 0)
_rq.seed(9)
for k in range(7):
    L = _rq.uniform(0.4, 1.1); ang = k*0.9
    for j in range(15):
        t = j/14
        o_ = bpy.data.objects.new('Плющ', lm2); Q.objects.link(o_)
        o_.location = (hx+(0.09+0.04*t)*math.cos(ang), hy+(0.09+0.04*t)*math.sin(ang), hz+0.05-L*t+0.02*math.sin(t*7+k))
        o_.scale = (0.03, 0.012, 0.03); o_.rotation_euler = (_rq.uniform(0, 1), _rq.uniform(-0.5, 0.5), ang+_rq.uniform(-0.6, 0.6))
cam('Камера WC', (8.6, 6.75, 1.55), (9.5, 9.85, 1.25), 15)
cam('Камера WC тумба', (10.9, 6.9, 1.55), (8.9, 9.6, 1.25), 16)

CAM_P = cam('Камера план', (6.5, 5.0, 30), (6.5, 5.0, 0), ortho=14.5)

# ---------- render settings ----------
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
sc.cycles.use_denoising = True
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/casa.blend')
print('SAVED')
bpy.ops.file.pack_all()
bpy.context.view_layer.layer_collection.children['Вирізи'].hide_viewport = True
bpy.context.view_layer.layer_collection.children['Підписи'].hide_viewport = True
bpy.ops.wm.save_as_mainfile(filepath=OUT + '/casa.blend')
