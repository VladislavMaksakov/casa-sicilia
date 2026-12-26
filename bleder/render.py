import bpy, sys
a = sys.argv[sys.argv.index('--')+1:]
blend, camname, out, w, h, spp = a[0], a[1], a[2], int(a[3]), int(a[4]), int(a[5])
bpy.ops.wm.open_mainfile(filepath=blend)
sc = bpy.context.scene
sc.camera = bpy.data.objects[camname]
plan = 'план' in camname
for c in bpy.data.collections:
    if c.name == 'Стеля': c.hide_render = plan
    if c.name == 'Підписи': c.hide_render = not plan
sc.view_settings.exposure = -1.6 if plan else 0
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.cycles.samples = spp; sc.cycles.max_bounces = 6
sc.render.filepath = out
bpy.ops.render.render(write_still=True)
