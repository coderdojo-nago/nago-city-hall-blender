"""blender -b nago_city_hall.blend --python render.py -- 出力先 幅 サンプル数 [カメラ番号,...]"""
import bpy, sys, os, time
out, w, s, *rest = sys.argv[sys.argv.index('--') + 1:]
sc = bpy.context.scene
p = bpy.context.preferences.addons['cycles'].preferences
p.compute_device_type = 'METAL'; p.get_devices()
for d in p.devices: d.use = d.type == 'METAL'
sc.cycles.device = 'GPU'; sc.cycles.samples = int(s)
sc.render.resolution_x = int(w); sc.render.resolution_y = int(w) * 9 // 16
sc.render.use_persistent_data = True
for c in sorted((o for o in sc.objects if o.type == 'CAMERA'), key=lambda o: o.name):
    if rest and c.name[0] not in rest[0].split(','): continue
    t = time.time(); sc.camera = c
    sc.render.filepath = os.path.join(out, f'view_{c.name[0]}.png'); bpy.ops.render.render(write_still=True)
    print('RENDERED', c.name, round(time.time() - t, 1), 's', flush=True)
