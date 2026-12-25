"""X用の静止画(昼の全景とは違う雰囲気の6種)。モデルは保存しない。
blender -b nago_real.blend --python stills_x.py -- 出力先 幅 サンプル数 [1,2,...]"""
import bpy, sys, os, math
from mathutils import Vector
out, W, spp, *rest = sys.argv[sys.argv.index('--') + 1:]; os.makedirs(out, exist_ok=True)
sc = bpy.context.scene; nt = sc.world.node_tree; N = nt.nodes
bg = next(n for n in N if n.type == 'BACKGROUND'); mr = next(n for n in N if n.type == 'MAP_RANGE'); mx = next(n for n in N if n.type == 'MIX'); cs = [s for s in mx.inputs if s.type == 'RGBA']
sky = cs[0].links[0].from_node.color_ramp; so = bpy.data.objects['太陽']; sun = so.data
GL = bpy.data.materials['ガラス']; piloti = [o for o in sc.objects if o.type == 'LIGHT' and o.name.startswith('ピロティ')]; E0 = {o.name: o.data.energy for o in piloti}
def light(e, col, az, el, ang, lo, hi, cloud, kl, kc, ex):
    """az=太陽のある方角(東0, 北90) el=高さ / lo,hi=空の下と上の色 / kl,kc=空の照明と見た目の明るさ"""
    sun.energy, sun.color, sun.angle = e, col, ang; a, h = math.radians(az), math.radians(el)
    so.rotation_euler = Vector((-math.cos(a) * math.cos(h), -math.sin(a) * math.cos(h), -math.sin(h))).to_track_quat('-Z', 'Y').to_euler()
    sky.elements[0].color = (*lo, 1); sky.elements[1].color = (*hi, 1); cs[1].default_value = (*cloud, 1)
    mr.inputs['To Min'].default_value = kl; mr.inputs['To Max'].default_value = kc; sc.view_settings.exposure = ex
def day(): light(5.2, (1, .95, .87), 214, 46, .0095, (.42, .62, .86), (.045, .15, .46), (1, 1, 1), 2.3, 1.15, .45)
def dusk(): light(5.5, (1, .56, .26), 222, 9, .012, (1.0, .50, .24), (.10, .16, .42), (1.0, .55, .42), 1.25, .85, .45)
def night(): light(.32, (.55, .7, 1), 105, 38, .01, (.075, .11, .24), (.010, .02, .075), (.07, .09, .16), 1.5, .8, 1.1)
def glow(k):
    """窓明かり: 窓ごとに点いたり消えたりする"""
    t = GL.node_tree; L = t.links.new; g = t.nodes.new('ShaderNodeNewGeometry'); v = t.nodes.new('ShaderNodeVectorMath'); v.operation = 'SNAP'; v.inputs[1].default_value = (3.4, 3.4, 3.0); L(g.outputs['Position'], v.inputs[0])
    w = t.nodes.new('ShaderNodeTexWhiteNoise'); L(v.outputs[0], w.inputs['Vector']); r = t.nodes.new('ShaderNodeMapRange'); r.inputs['From Min'].default_value = .38; r.inputs['From Max'].default_value = .62; r.inputs['To Min'].default_value = .02 * k; r.inputs['To Max'].default_value = k; L(w.outputs['Value'], r.inputs[0])
    b = next(n for n in t.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Emission Color'].default_value = (1, .66, .33, 1); L(r.outputs[0], b.inputs['Emission Strength'])
    return r
lamps = []
def lamp(x, y, z, e):
    l = bpy.data.lights.new('夜の灯り', 'POINT'); l.energy = e; l.color = (1, .68, .38); l.shadow_soft_size = .25; o = bpy.data.objects.new('夜の灯り', l); o.location = (x, y, z); sc.collection.objects.link(o); lamps.append(o)
cam = bpy.data.cameras.new('X'); cam.clip_end = 2000; co = bpy.data.objects.new('X', cam); sc.collection.objects.link(co); sc.camera = co
def look(p, t, lens=None, ortho=None):
    cam.type = 'ORTHO' if ortho else 'PERSP'
    if ortho: cam.ortho_scale = ortho
    else: cam.lens = lens
    co.location = p; co.rotation_euler = (Vector(t) - Vector(p)).to_track_quat('-Z', 'Y').to_euler()
def s1(): dusk(); look((21.6, -39, 1.6), (32.5, 0, 8.2), 24)
def s2():
    night(); glow(.75)
    for i, j in ((3, 2), (4, 3), (5, 4), (6, 5), (1, 3), (0, 4)): lamp(i * 9 + 5.6, j * 9 + 6.2, 3.3, 170)
    for i, j in ((4, 2), (5, 3), (6, 4), (1, 2)): lamp(i * 9 + 5.6, j * 9 + 6.2, 8.2, 130)
    for x, y in ((38, 50), (47, 58), (29, 45)): lamp(x, y, 2.6, 60)      # 庭園灯
    look((24, 55, 1.8), (46, 27, 6.6), 22)
def s3(): day(); look((45, 26.5, 150), (45, 26.51, 0), ortho=168)
def s4():
    light(4.2, (1, .93, .84), 175, 34, .02, (.42, .50, .62), (.42, .50, .62), (.42, .50, .62), .75, 1.0, .1)
    m = bpy.data.materials.new('白模型'); m.use_nodes = True; b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.62, .61, .59, 1); b.inputs['Roughness'].default_value = 1
    sc.view_layers[0].material_override = m
    for o in sc.objects:
        if o.name.startswith(('街並み', '山', '芝の葉')): o.hide_render = True
    look((46 - 70, 27 - 90, 82), (46, 27, 3), ortho=138)
def s5(): day(); look((23.0, -23.5, .7), (28.6, -9, 9.6), 17)
def s6(): day(); look((33.5, 60.5, 2.2), (45.2, 47.0, 4.3), 60)
S = {1: ('夕景', s1), 3: ('真上', s3), 5: ('見上げ', s5), 6: ('花と柱', s6), 4: ('白模型', s4), 2: ('夜景', s2)}
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'METAL'
sc.cycles.device = 'GPU'; sc.cycles.samples = int(spp); sc.render.resolution_x = int(W); sc.render.resolution_y = int(W) * 9 // 16; sc.render.resolution_percentage = 100; sc.render.use_persistent_data = False
want = [int(x) for x in rest[0].split(',')] if rest else list(S)
for k in S:
    if k not in want: continue
    sc.view_layers[0].material_override = None
    for o in sc.objects: o.hide_render = False
    S[k][1](); sc.render.filepath = os.path.join(out, f'{k}_{S[k][0]}.png'); bpy.ops.render.render(write_still=True); print('STILL', k, S[k][0], flush=True)
