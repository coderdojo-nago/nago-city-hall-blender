"""名護市庁舎(実物準拠)の動画カメラワーク
blender -b nago_real.blend --python movie_real.py -- 出力先 幅 サンプル数 (all | 0/2 | 1,60,120)   既存フレームは飛ばす"""
import bpy, sys, os, time
from mathutils import Vector
out, W, spp, which = sys.argv[sys.argv.index('--') + 1:][:4]; os.makedirs(out, exist_ok=True); FPS = 24
CX = 28.1; E, Q = CX + 2.42, CX - 2.42
SHOTS = [   # 名前, 秒, レンズ, [(位置, 注視点), ...]
 ('空から全景', 6, 28, [((-24, -46, 30), (36, 10, 4)), ((-10, -52, 27), (38, 10, 5)), ((6, -56, 24), (40, 8, 5))]),
 ('南側の外観', 5, 20, [((92, -24, 2.2), (66, 0, 7)), ((84, -24, 2.4), (60, 0, 7)), ((76, -24, 2.6), (54, 0, 7))]),
 ('南面の柱と持ち送り', 5, 24, [((38.5, -3.3, 8.6), (62, 1.2, 7.2)), ((42, -3.3, 8.5), (65, 1.2, 7.0)), ((46, -3.3, 8.4), (69, 1.2, 6.8))]),
 ('スロープを上って3階へ', 11, 19, [((E, -5, 8.65), (E - .1, -18, 9.3)), ((E, -12.5, 9.65), (E - 2.2, -21, 9.5)), ((CX + 1.5, -16.05, 9.8), (CX - 7, -17.2, 9.5)), ((CX - 1.5, -16.05, 9.8), (CX - 7.5, -8, 9.8)), ((Q, -12.5, 9.9), (Q - .4, 0, 10.6)), ((Q, -5, 10.55), (Q, 8, 11.3)), ((Q, 3, 11.2), (Q + .2, 17, 11.7)), ((Q, 9.5, 11.7), (Q + 2, 23, 11.6)), ((27.0, 14.8, 11.7), (39, 18.5, 11.5)), ((33.5, 14.6, 11.7), (48, 14.6, 11.5))]),
 ('西棟の屋上庭園', 5, 24, [((-11, -9, 20), (14, 10, 10)), ((-11, -1, 19.5), (14, 11, 10)), ((-10, 7, 19), (14, 12, 10))]),
 ('ピロティを抜けて広場へ', 7, 21, [((23.4, -4, 1.7), (26.5, 20, 3.0)), ((23.4, 8, 1.7), (30, 24, 3.0)), ((23.4, 20, 1.7), (29, 44, 3.2)), ((23.4, 33, 1.8), (42, 37, 5.6))]),
 ('アサギテラス', 6, 23, [((23, 52, 1.9), (44, 27, 6.4)), ((27, 53.5, 2.2), (47, 27, 6.4)), ((31.5, 55, 2.6), (50, 27, 6.2))]),
 ('アサギの格子屋根の下', 5, 18, [((37.6, 30.6, 1.7), (49, 43, 4.4)), ((39.6, 32.4, 1.7), (51, 44, 4.3)), ((41.6, 34.2, 1.7), (53, 45, 4.2))]),
 ('東側の棟', 5, 24, [((108, -20, 9), (82, 18, 5)), ((108, -13, 10.5), (82, 22, 5)), ((108, -6, 12), (82, 26, 5))]),
 ('議場の瓦屋根', 5, 30, [((38, -24, 25), (57, 9, 15.5)), ((46, -26, 25), (60, 9, 15.5)), ((54, -27, 25), (63, 9, 15.5))]),
 ('広場側の空から', 6, 28, [((20, 80, 24), (42, 28, 4)), ((6, 86, 30), (40, 26, 4)), ((-8, 90, 38), (40, 24, 3))]),
]
def cr(P, t):
    n = len(P) - 1; x = min(t * n, n - 1e-6); i = int(x); f = x - i; p = [Vector(P[max(0, min(n, i + k))]) for k in (-1, 0, 1, 2)]
    return .5 * (2 * p[1] + (p[2] - p[0]) * f + (2 * p[0] - 5 * p[1] + 4 * p[2] - p[3]) * f * f + (3 * p[1] - p[0] - 3 * p[2] + p[3]) * f ** 3)
ease = lambda t: t + .35 * (t * t * (3 - 2 * t) - t)
sc = bpy.context.scene; cam = bpy.data.cameras.new('動画'); cam.clip_end = 2000; ob = bpy.data.objects.new('動画', cam); sc.collection.objects.link(ob); sc.camera = ob
F = [(sh, k / (sh[1] * FPS - 1)) for sh in SHOTS for k in range(sh[1] * FPS)]
pr = bpy.context.preferences.addons['cycles'].preferences; pr.compute_device_type = 'METAL'; pr.get_devices()
for d in pr.devices: d.use = d.type == 'METAL'
sc.cycles.device = 'GPU'; sc.cycles.samples = int(spp); sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = .03
sc.render.resolution_x = int(W); sc.render.resolution_y = int(W) * 9 // 16; sc.render.resolution_percentage = 100; sc.render.use_persistent_data = True; sc.render.use_motion_blur = False
fr = range(1, len(F) + 1)
if '/' in which: a, b = map(int, which.split('/')); fr = [f for f in fr if f % b == a]
elif which != 'all': fr = [int(x) for x in which.split(',')]
t0 = time.time(); c = 0
for f in fr:
    p = os.path.join(out, f'f{f:04d}.png')
    if os.path.exists(p): continue
    sh, t = F[f - 1]; e = ease(t); ob.location = cr([a for a, _ in sh[3]], e); tg = cr([b for _, b in sh[3]], e); cam.lens = sh[2]; sc.view_settings.exposure = .45 + (.7 * max(0, min(1, (30 - ob.location.y) / 14)) * max(0, min(1, (ob.location.y + 6) / 8)) if sh[0].startswith('ピロティ') else .5 if sh[0] == 'アサギの格子屋根の下' else 0)
    ob.rotation_euler = (tg - ob.location).to_track_quat('-Z', 'Y').to_euler(); sc.render.filepath = p; bpy.ops.render.render(write_still=True); c += 1
print('MOVIE', len(F), 'frames; rendered', c, round(time.time() - t0, 1), 's', flush=True)
