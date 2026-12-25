"""名護市庁舎 実物準拠モデル (図面の柱割りと写真から作り直した版 / シーサー撤去後の現状)
blender -b --factory-startup --python build_real.py  → nago_real.blend
単位 m, +X=東, +Y=北(広場側), y=0 が南面の柱列。
根拠: 柱は 9.0m 間隔の「対」(2.2m)、階高は断面図から約5.0/5.0/4.4m、軒高14.6m。"""
import bpy, math, os, random
import numpy as np
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(7); rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True); scene = bpy.context.scene
SRC = open(os.path.join(HERE, 'build_nago.py'), encoding='utf-8').read()
def use(a, b): i = SRC.index(a); exec(SRC[i:SRC.index(b, i)], globals())       # 旧版の材質・部品関数を流用
use('def mat(', "M_STR = striped()")
use('def coll(', "C_S, C_N, C_B")

P, G2 = 9.0, 2.2                                   # 柱対の間隔 / 対の内側の間隔
Z = [.15, 5.0, 10.0, 14.4]; CW = .8                # 各階の床と屋根 / 柱幅
X = lambda u: (u // 2) * P + (u % 2) * G2          # 細かい格子の番号 → 座標

# ================================================================ 材質
def block_mat():
    """20cmごとに白/桃が替わるブロック積み。柱中央に縦目地、雨だれと黒ずみ"""
    m = bpy.data.materials.new('縞ブロック'); m.use_nodes = True; m.diffuse_color = (.5, .38, .37, 1); nt = m.node_tree; L = nt.links.new
    N_ = nt.nodes.new; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .93
    def M(op, a, c=None):
        n = N_('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, c)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, c, bl='MIX'):
        n = N_('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = bl; cs = [s for s in n.inputs if s.type == 'RGBA']
        if isinstance(f, (int, float)): n.inputs[0].default_value = f
        else: L(f, n.inputs[0])
        for s, v in zip(cs, (a, c)):
            if isinstance(v, tuple): s.default_value = (*v, 1)
            else: L(v, s)
        return next(s for s in n.outputs if s.type == 'RGBA')
    geo = N_('ShaderNodeNewGeometry'); sp = N_('ShaderNodeSeparateXYZ'); L(geo.outputs['Position'], sp.inputs[0])
    ct = N_('ShaderNodeAttribute'); ct.attribute_name = 'ctr'; sc = N_('ShaderNodeSeparateXYZ'); L(ct.outputs['Vector'], sc.inputs[0])
    row = M('DIVIDE', M('ADD', sp.outputs[2], 10), .2); fl = M('FLOOR', row); odd = M('GREATER_THAN', M('MODULO', fl, 2), .5)
    jx = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', sp.outputs[0], sc.outputs[0])), .007); jy = M('LESS_THAN', M('ABSOLUTE', M('SUBTRACT', sp.outputs[1], sc.outputs[1])), .007)
    joint = M('MAXIMUM', M('LESS_THAN', M('FRACT', row), .06), M('MAXIMUM', jx, jy))
    # ブロック1個ごとの色むら
    cv = N_('ShaderNodeCombineXYZ'); L(M('FLOOR', M('MULTIPLY', M('ADD', sp.outputs[0], .003), 2.5)), cv.inputs[0]); L(M('FLOOR', M('MULTIPLY', M('ADD', sp.outputs[1], .003), 2.5)), cv.inputs[1]); L(fl, cv.inputs[2])
    wn = N_('ShaderNodeTexWhiteNoise'); L(cv.outputs[0], wn.inputs['Vector']); vr = N_('ShaderNodeMapRange'); vr.inputs['To Min'].default_value = .74; vr.inputs['To Max'].default_value = 1.12; L(wn.outputs['Value'], vr.inputs[0])
    col = mix(odd, (.47, .45, .42), (.365, .215, .205)); vc = N_('ShaderNodeCombineXYZ'); [L(vr.outputs[0], vc.inputs[i]) for i in range(3)]; col = mix(1.0, col, vc.outputs[0], 'MULTIPLY')
    mp = N_('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1.4, 1.4, .5); L(geo.outputs['Position'], mp.inputs[0])
    nz = N_('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.5; nz.inputs['Detail'].default_value = 10; L(mp.outputs[0], nz.inputs['Vector'])
    r = N_('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .34; r.color_ramp.elements[1].position = .56; r.color_ramp.elements[0].color = (.27, .26, .25, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1); L(nz.outputs['Fac'], r.inputs[0])
    col = mix(1.0, col, r.outputs[0], 'MULTIPLY'); col = mix(joint, col, (.17, .155, .15)); L(col, b.inputs['Base Color'])
    bp = N_('ShaderNodeBump'); bp.inputs['Strength'].default_value = .6; bp.inputs['Distance'].default_value = .02; L(M('SUBTRACT', 1, joint), bp.inputs['Height']); L(bp.outputs[0], b.inputs['Normal'])
    return m
def tile_mat():
    """赤瓦(風化): 流れ方向の丸瓦の筋"""
    m = mat('赤瓦', (.36, .20, .165), .85, color2=(.20, .14, .125), scale=.8); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    g = nt.nodes.new('ShaderNodeNewGeometry'); a = nt.nodes.new('ShaderNodeVectorMath'); a.operation = 'CROSS_PRODUCT'; a.inputs[1].default_value = (0, 0, 1); nt.links.new(g.outputs['True Normal'], a.inputs[0])
    n = nt.nodes.new('ShaderNodeVectorMath'); n.operation = 'NORMALIZE'; nt.links.new(a.outputs[0], n.inputs[0]); d = nt.nodes.new('ShaderNodeVectorMath'); d.operation = 'DOT_PRODUCT'; nt.links.new(n.outputs[0], d.inputs[0]); nt.links.new(g.outputs['Position'], d.inputs[1])
    s = nt.nodes.new('ShaderNodeMath'); s.operation = 'MULTIPLY'; s.inputs[1].default_value = 22; nt.links.new(d.outputs['Value'], s.inputs[0]); q = nt.nodes.new('ShaderNodeMath'); q.operation = 'SINE'; nt.links.new(s.outputs[0], q.inputs[0])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = 1; bp.inputs['Distance'].default_value = .07; nt.links.new(q.outputs[0], bp.inputs['Height']); nt.links.new(bp.outputs[0], b.inputs['Normal']); return m
def paver_mat():
    """赤レンガ敷き"""
    m = mat('赤レンガ舗装', (.36, .085, .06), .8); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); g = nt.nodes.new('ShaderNodeNewGeometry')
    t = nt.nodes.new('ShaderNodeTexBrick'); nt.links.new(g.outputs['Position'], t.inputs['Vector']); t.inputs['Scale'].default_value = 1; t.inputs['Brick Width'].default_value = .24; t.inputs['Row Height'].default_value = .12; t.inputs['Mortar Size'].default_value = .007
    t.inputs['Color1'].default_value = (.36, .085, .06, 1); t.inputs['Color2'].default_value = (.27, .07, .055, 1); t.inputs['Mortar'].default_value = (.14, .07, .06, 1)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = .5; nz.inputs['Detail'].default_value = 8; nt.links.new(g.outputs['Position'], nz.inputs['Vector']); r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .6
    r.color_ramp.elements[0].color = (.62, .6, .58, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1); nt.links.new(nz.outputs['Fac'], r.inputs[0]); mx = nt.nodes.new('ShaderNodeVectorMath'); mx.operation = 'MULTIPLY'; nt.links.new(t.outputs['Color'], mx.inputs[0]); nt.links.new(r.outputs[0], mx.inputs[1]); nt.links.new(mx.outputs[0], b.inputs['Base Color']); return m
M_STR, M_TILE, M_PAV = block_mat(), tile_mat(), paver_mat()
def conc_mat():
    """打放しコンクリート: 大きな汚れ × 縦の雨だれ × 細かなざらつき"""
    m = mat('コンクリート', (.37, .35, .315), .93, color2=(.175, .168, .155), scale=.8, bump=.2); nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = b.inputs['Base Color'].links[0].from_socket
    g = nt.nodes.new('ShaderNodeNewGeometry')
    for sc_, lo, a, z in (((5, 5, .35), .45, .38, .6), ((14, 14, 14), .8, .3, .7)):
        q = nt.nodes.new('ShaderNodeMapping'); q.inputs['Scale'].default_value = sc_; nt.links.new(g.outputs['Position'], q.inputs[0]); n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = 1; n.inputs['Detail'].default_value = 5; nt.links.new(q.outputs[0], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB'); r.color_ramp.elements[0].position = a; r.color_ramp.elements[1].position = z; r.color_ramp.elements[0].color = (lo, lo, lo, 1); r.color_ramp.elements[1].color = (1, 1, 1, 1); nt.links.new(n.outputs['Fac'], r.inputs[0])
        v = nt.nodes.new('ShaderNodeVectorMath'); v.operation = 'MULTIPLY'; nt.links.new(src, v.inputs[0]); nt.links.new(r.outputs[0], v.inputs[1]); src = v.outputs[0]
    nt.links.new(src, b.inputs['Base Color']); return m
M_CON = conc_mat()
M_PNK = mat('桃色花ブロック', (.31, .18, .18), .92, color2=(.19, .12, .122), scale=1.3)
M_PWL = mat('桃色壁', (.56, .32, .29), .9, noise=.2); M_WHT = mat('白壁', (.62, .60, .55), .9, noise=.22); M_FRM = mat('サッシ', (.6, .61, .59), .4, .3)
M_GLS = mat('ガラス', (.075, .11, .10), .04); M_NET = mat('緑のネット', (.02, .13, .085), .9); M_DRK = mat('暗がり', (.02, .02, .02), 1)
M_GRS = mat('芝生', (.115, .165, .04), 1, color2=(.085, .125, .03), scale=.9, bump=.5); M_RGR = mat('屋上の芝', (.17, .16, .07), 1, color2=(.10, .115, .04), scale=.5, bump=.5)
M_ASP = mat('アスファルト', (.12, .12, .12), .95, noise=.35); M_LIN = mat('白線', (.7, .7, .67), .8); M_YEL = mat('点字ブロック', (.55, .42, .10), .8)
M_LEF = mat('葉', (.085, .175, .03), .6, color2=(.04, .10, .018), scale=.9); M_BOU = mat('ブーゲンビリア', (.50, .05, .27), .6); M_BRK = mat('幹', (.17, .13, .095), .95, noise=.4)
M_CAR = [mat('車_白', (.75, .75, .75), .25), mat('車_銀', (.35, .37, .4), .25, .5)]; M_MTN = mat('山', (.10, .17, .13), 1, color2=(.07, .125, .10), scale=.03)

C_S, C_N, C_B, C_R, C_T, C_G, C_P, C_X = [coll(n) for n in ('01_柱と持ち送り', '02_アサギテラス', '03_床・梁・花ブロック・窓', '04_スロープ', '05_屋根', '06_外構', '07_植栽', '08_カメラと光')]
parts = []
def part(n, m, c): p = Part(n, m, c); parts.append(p); return p
col, cap = part('縞柱', M_STR, C_S), part('持ち送り', M_CON, C_S)
slab, beam, fb, pc = part('床', M_CON, C_B), part('梁', M_CON, C_B), part('花ブロック', M_PNK, C_B), part('手すり笠木', M_CON, C_B)
gls, frm, net, pwl, dark = part('ガラス', M_GLS, C_B), part('サッシ', M_FRM, C_B), part('風のミチ_緑のネット', M_NET, C_B), part('桃色の壁', M_PWL, C_B), part('風のミチ_奥', M_DRK, C_B)
lou, lin = part('アサギ屋根', M_CON, C_N), part('段々の十字飾り', M_WHT, C_N)

# ================================================================ 部品
done = set()
def column(x, y, z0, z1, w=CW):
    k = (round(x, 1), round(y, 1), round(z0, 1))
    if k in done: return
    done.add(k); col.box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1)
def flower(a, b, rows=2, u=.48, Pt=None, post=True, capz=True):
    """a→b (高さが変わってもよい) に沿う花ブロック帯。1マスごとに斜め材が入る"""
    Pt = Pt or fb; a, b = Vector(a), Vector(b); d = b - a; h = Vector((d.x, d.y, 0)).length; n = max(1, round(h / u)); s = d / n; up = Vector((0, 0, u)); e = d.normalized()
    for r in range(rows + 1): Pt.beam(a + up * r, b + up * r, .16, .1)
    for i in range(n + 1):
        p = a + s * i; w = Vector((d.y, -d.x, 0)).normalized() * .075; t = Vector((d.x, d.y, 0)).normalized() * .05; q = p + up * rows
        Pt.hexa([p - w - t, p + w - t, p + w + t, p - w + t, q - w - t, q + w - t, q + w + t, q - w + t])
    for r in range(rows):
        for i in range(n):
            p = a + s * i + up * r
            if (i + r) % 2: Pt.beam(p, p + s + up, .13, .1)
            else: Pt.beam(p + up, p + s, .13, .1)
    if capz: t = up * rows + Vector((0, 0, .1)); pc.beam(a + t, b + t, .26, .16)
def window(axis, a0, a1, c, z0, z1, sill=.85):
    if a1 - a0 < .4: return
    def bx(Q, p0, p1, za, zb, d):
        if axis == 'x': Q.box(p0, p1, c - d, c + d, za, zb)
        else: Q.box(c - d, c + d, p0, p1, za, zb)
    bx(pwl, a0, a1, z0, z0 + sill, .08); bx(gls, a0, a1, z0 + sill, z1, .02); n = max(1, round((a1 - a0) / 1.15))
    for i in range(n + 1): x = a0 + (a1 - a0) * i / n; bx(frm, x - .035, x + .035, z0 + sill, z1, .06)
    for z in (z0 + sill, z0 + 2.35, z1 - .03): bx(frm, a0, a1, z - .035, z + .035, .06)
def entry(a, b, c, z0, z1):
    """西向きの壁の入口: 中央に床までのガラス両開き戸、両脇は窓"""
    m = (a + b) / 2; window('y', a, m - 1.1, c, z0, z1); window('y', m + 1.1, b, c, z0, z1); gls.box(c - .02, c + .02, m - 1.1, m + 1.1, z0, z1)
    for y in (m - 1.1, m, m + 1.1): frm.box(c - .07, c + .07, y - .05, y + .05, z0, z1)
    for z in (z0 + .06, z0 + 2.35, z1 - .04): frm.box(c - .07, c + .07, m - 1.1, m + 1.1, z - .05, z + .05)
    for y in (m - .16, m + .16): frm.box(c - .16, c - .11, y - .025, y + .025, z0 + .8, z0 + 1.5)
def capital(x, z, y=0):
    """南へ段々にせり出す持ち送り(かつてのシーサーの台座)"""
    for k, o in enumerate((.35, .7, 1.1)): cap.box(x - CW / 2 - .02, x + CW / 2 + .02, y - CW / 2 - o, y + CW / 2 + .02, z - .78 + k * .26, z - .52 + k * .26)

# ================================================================ 平面 (図面の柱割り: i=東西 0〜9, j=南北 0〜7)
def cells(d): return {(i, j) for i, n in d.items() for j in range(n)}
MID = {(2, 1), (3, 1)}
E1 = cells({0: 4, 1: 3, 4: 3, 5: 4, 6: 5, 7: 6})                       # 室内
E2 = cells({0: 3, 1: 2, 4: 2, 5: 3, 6: 4, 7: 5, 8: 2}); E3 = cells({4: 1, 5: 2, 6: 3, 7: 4, 8: 2})
S = {1: E1 | MID | {(8, 0), (8, 1)}, 2: cells({0: 3, 1: 2, 4: 2, 5: 3, 6: 4, 7: 5, 8: 2}) | MID, 3: E3}      # 2階床, 3階床, 屋根
ASAGI = {0: [(0, 4), (1, 3), (3, 2), (4, 3), (5, 4), (6, 5), (7, 6)], 1: [(0, 3), (1, 2), (4, 2), (5, 3), (6, 4), (7, 5)], 2: [(0, 2), (3, 0), (4, 1), (5, 2), (6, 3), (7, 4)]}
fine = lambda C: {(2 * i + a, 2 * j + b) for i, j in C for a in range(3) for b in range(3)}
def inner(C):
    F = {(2 * i + 1, 2 * j + 1) for i, j in C}
    F |= {(2 * i, 2 * j + 1) for i, j in C if (i - 1, j) in C} | {(2 * i + 1, 2 * j) for i, j in C if (i, j - 1) in C}
    return F | {(2 * i, 2 * j) for i, j in C if {(i - 1, j), (i, j - 1), (i - 1, j - 1)} <= C}
def edges(F):
    """外周の1スパンごとに (向き, 始点, 終点, 位置) を返す"""
    for u, v in F:
        if (u, v - 1) not in F: yield 'S', X(u), X(u + 1), X(v)
        if (u, v + 1) not in F: yield 'N', X(u), X(u + 1), X(v + 1)
        if (u - 1, v) not in F: yield 'W', X(v), X(v + 1), X(u)
        if (u + 1, v) not in F: yield 'E', X(v), X(v + 1), X(u + 1)
seg = lambda s, a, b, c, z: ((a, c, z), (b, c, z)) if s in 'SN' else ((c, a, z), (c, b, z))
H = CW / 2; RX = (3 * P + G2 / 2 - 3.4, 3 * P + G2 / 2 + 3.4)              # RX=斜路の外側の縁
FS = {k: fine(C) for k, C in S.items()}
for k, F in FS.items():
    zt = Z[k]; zb = Z[k - 1] if k > 1 else 0
    for u, v in F:
        slab.box(X(u), X(u + 1), X(v), X(v + 1), zt - .3, zt - (.002 if k == 3 else 0))
        for x in (X(u), X(u + 1)):
            for y in (X(v), X(v + 1)): column(x, y, zb, zt - .3)
    for s, a, b, c in edges(F):
        p, q = seg(s, a, b, c, zt - .33); beam.beam(p, q, .5, .66)
        south = s == 'S' and c == 0
        if south:                                                      # 南面: 梁下の花ブロック帯 / 対の間は風のミチの吸気口
            narrow = b - a < 3; pr = round(a / P)
            if narrow and k < 3 and pr in (1, 5, 7, 8):
                net.box(a + H, b - H, -.02, .02, zt - 1.75, zt - .66); dark.box(a + H, b - H, .1, 1.5, zt - 1.75, zt - .66)
            else: flower((a + H, 0, zt - 1.66), (b - H, 0, zt - 1.66), 2, capz=False)
        if k < 3:                                                      # 手すり
            if s == 'S' and c == P and 2 * P + 1 < a < 4 * P - 1:         # スロープの取り付き: 斜路の幅だけ手すりを開ける
                if a < 3 * P - 1: b = RX[0] + H - .1                    # 西側の斜路 (2階・3階とも着く)
                elif a > 3 * P + 1 and k == 1: a = RX[1] - H + .1       # 東側の斜路 (2階から出発)
            sg = 1 if s in 'SW' else -1; p, q = seg(s, a + H, b - H, c, zt + .06); flower(p, q, 2)
    for x in {round(X(u + a), 2) for u, v in F if v == 0 for a in (0, 1)}: capital(x, zt + .03)
for k, C in ((0, E1), (1, E2), (2, E3)):
    F = inner(C); zt = Z[k + 1] - .3
    for s, a, b, c in edges(F):
        if s == 'W' and k and abs(a - P - G2) < .1 and abs(c - (4 * P + G2 if k == 1 else 5 * P + G2)) < .1: entry(a, b, c, Z[k], zt); continue      # スロープを上った先の入口
        window('x' if s in 'SN' else 'y', a, b, c + (.0 if s in 'SW' else 0), Z[k] - (.15 if k == 0 else 0), zt, .85 if s != 'E' or k else .5)
    for u, v in F: dark.box(X(u) + .3, X(u + 1) - .3, X(v) + .3, X(v + 1) - .3, Z[k] + .02, Z[k] + .05)

# --- 西棟3階: 柱と梁だけの骨組み + 屋上庭園。中央の通路の上も梁だけが渡る
fr = [(X(u), y) for u in range(0, 6) for y in (0, G2)] + [(x, y) for x in (0, G2) for y in (P, P + G2, 2 * P, 2 * P + G2)] + [(x, y) for x in (2 * P, 2 * P + G2) for y in (P, P + G2)]
for x, y in fr: column(x, y, Z[2], Z[3] - .1)
for y in (0, G2): beam.box(-.4, 4 * P, y - .3, y + .3, Z[3] - .55, Z[3] + .1)
for x in (0, G2, 2 * P, 2 * P + G2): beam.box(x - .3, x + .3, 0, (3 if x < 5 else 2) * P + G2 - (0 if x < 5 else P), Z[3] - .55, Z[3] + .1)
for x in [X(u) for u in range(6)]: capital(x, Z[3] + .03)
gard = part('屋上庭園の芝', M_RGR, C_T); curb = part('屋上の立ち上がり', M_CON, C_T)
def garden(x0, x1, y0, y1, z, h=.55): curb.box(x0, x1, y0, y1, z, z + h); gard.box(x0 + .25, x1 - .25, y0 + .25, y1 - .25, z + h, z + h + .06)
garden(G2 + 1, 2 * P - .8, G2 + 1, 2 * P - .8, Z[2], .9)

# ================================================================ アサギテラス: 建物側の角が高い 1/4 寄棟の格子屋根
green = []
def asagi(i, j, k, west):
    y0, y1 = j * P + G2, (j + 1) * P + G2; ox = i * P + (P + G2 if west else 0); sx = -1 if west else 1      # ox=外側の辺, 内側へ sx
    zb = Z[k + 1] - .75 if k < 2 else Z[3] - .45; rise = 1.75; HOLE = 6.5
    f = lambda dx, dy: (ox + sx * dx, y1 - dy, zb + .38 + rise * min(dx, dy) / P)
    for x in (i * P, i * P + G2, (i + 1) * P, (i + 1) * P + G2):
        for y in (j * P, j * P + G2, (j + 1) * P, (j + 1) * P + G2):
            if j == 0 and y < P and i == 3 and x > 4 * P - 1: continue
            column(x, y, Z[k] if k else 0, zb - .3)
    for y in (y1, y1 - G2): beam.box(min(ox, ox + sx * P), max(ox, ox + sx * P), y - .25, y + .25, zb - .35, zb + (.38 if y == y1 else -.05))
    for x in (ox, ox + sx * G2): beam.box(x - .25, x + .25, y0 - G2, y1, zb - .35, zb + (.38 if x == ox else -.05))
    beam.box(min(ox + sx * P, ox + sx * (P + .3)), max(ox + sx * P, ox + sx * (P + .3)), y0, y1, zb - .35, zb + .1)
    n = 12
    for t in range(1, n):                                              # 流れ方向の垂木
        d = P * t / n; e = min(d, HOLE)
        for A, B in ((f(0, d), f(e, d)), (f(d, 0), f(d, e))): lou.beam(A, B, .1, .34)
        for A in (f(0, d), f(d, 0)): lou.box(A[0] - .12, A[0] + .12, A[1] - .12, A[1] + .12, zb + .3, zb + .62)      # 梁上の突起
    c = G2 + .3
    while c <= HOLE + .01:                                             # 水平の羽板
        lou.beam(f(c, c), f(c, P), .2, .09); lou.beam(f(c, c), f(P, c), .2, .09); c += .62
    lou.beam(f(0, 0), f(HOLE, HOLE), .22, .4); lou.beam(f(HOLE, HOLE), f(HOLE, P), .2, .36); lou.beam(f(HOLE, HOLE), f(P, HOLE), .2, .36)
    for d in range(3):                                                 # 外角の柱の間: 段々の十字の抜き
        w = .22 * (3 - d); z = zb - .35 - .32 * (d + 1)
        for a in (0, G2):
            s_ = 1 if a == 0 else -1; x = ox + sx * a + sx * s_ * H; lin.box(min(x, x + sx * s_ * w), max(x, x + sx * s_ * w), y1 - .12, y1 + .12, z, z + .32)
            y = y1 - a - s_ * H; lin.box(ox - .12, ox + .12, min(y, y - s_ * w), max(y, y - s_ * w), z, z + .32)
    if k == 0 and i != 3: green.append((min(ox, ox + sx * 4.6), max(ox, ox + sx * 4.6), y1 - 4.6, y1, zb + .75, sx, ox, y1))
for k, C in ASAGI.items():
    for i, j in C: asagi(i, j, k, i < 2)
for x in np.arange(2 * P + 3, 4 * P, .8): lou.box(x - .06, x + .06, 2 * P - .4, 2 * P + G2 + .5, Z[3] - .3, Z[3] + .05)      # 中央通路上のルーバー
for x in (2 * P + G2, 3 * P, 3 * P + G2): [column(x, y, Z[2], Z[3] - .6) for y in (2 * P, 2 * P + G2)]
for y in (2 * P, 2 * P + G2): beam.box(2 * P, 4 * P, y - .25, y + .25, Z[3] - .75, Z[3] - .3)

# ================================================================ 中央スロープ: 約28mを2往復して3階へ
rs, ru, rf, rt = part('スロープ_床', M_CON, C_R), part('スロープ_縞柱は01', M_STR, C_R), part('スロープ_花ブロック', M_PNK, C_R), part('塔の瓦屋根', M_TILE, C_R)
CX = 3 * P + G2 / 2; YS, YN = -14.0, P; TY = (-17.1, -14.9); LW = 1.95; L1, L2 = 3.3, 8.2          # 踊り場の高さ
def lane(side, ya, za, yb, zb):
    """side=-1 西側 / +1 東側。(ya,za)→(yb,zb)"""
    xc = CX + side * (1.45 + LW / 2); rs.beam((xc, ya, za - .17), (xc, yb, zb - .17), LW, .34)
    for x, inn in ((xc + side * LW / 2, 0), (xc - side * LW / 2, 1)):
        rs.beam((x, ya, za - .3), (x, yb, zb - .3), .22, .72); flower((x, ya, za + .1), (x, yb, zb + .1), 2, .44, rf)
lane(1, YN + 2.0, .05, YS, L1); lane(-1, YS, L1, YN, Z[1]); lane(1, YN, Z[1], YS, L2); lane(-1, YS, L2, YN, Z[2])
for z in (L1, L2):                                                     # 南端の踊り場
    x0, x1 = CX - 1.45 - LW, CX + 1.45 + LW; y0 = TY[0] - .15; rs.box(x0, x1, y0, YS + .02, z - .34, z)
    rs.box(x0, x1, y0 - .1, y0 + .12, z - .62, z + .08)
    for a, b in ((x0, 3 * P - H), (3 * P + H, 3 * P + G2 - H), (3 * P + G2 + H, x1)): flower((a, y0, z + .1), (b, y0, z + .1), 2, .44, rf)
    for x in (x0, x1): flower((x, y0, z + .1), (x, YS, z + .1), 2, .44, rf); rs.box(x - .11, x + .11, y0, YS, z - .62, z + .08)
    rs.box(3 * P + H, 3 * P + G2 - H, TY[0] - .3, TY[0] - .05, z - .95, z + .06); rs.box(CX - .12, CX + .12, TY[0] - .55, TY[0] - .28, z - .5, z - .28)
    for y in TY: rs.box(x0, x1, y - .2, y + .2, z - .75, z - .3)
TT = 11.6
for x in (3 * P, 3 * P + G2):
    for y in TY: column(x, y, 0, TT)
    for y in (0, G2): column(x, y, 0, Z[3] - .5)
    for y in (P, P + G2, 2 * P, 2 * P + G2): column(x, y, 0, Z[1] - .3)
for y in (0, G2):                                                      # 南面の柱列でスロープを受ける梁(各斜路の床下)
    for sd, z in ((1, .05 + (L1 - .05) * (11 - y) / 25), (-1, L1 + (Z[1] - L1) * (y + 14) / 23), (1, Z[1] + (L2 - Z[1]) * (9 - y) / 23), (-1, L2 + (Z[2] - L2) * (y + 14) / 23)):
        a, b = sorted((CX + sd * .7, CX + sd * 3.4)); rs.box(a, b, y - .2, y + .2, z - .75, z - .3)
for y in TY: rs.box(3 * P - 2.6, 3 * P + G2 + 2.6, y - .22, y + .22, TT - .1, TT + .35)
def hiproof(Pt, x0, x1, y0, y1, z, rise, ridge, th=.16):
    """寄棟: ridge=棟の半長さ(東西)"""
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    Pt.hexa([(x0, y0, z), (x1, y0, z), (x1, y1, z), (x0, y1, z), (x0, y0, z + th), (x1, y0, z + th), (x1, y1, z + th), (x0, y1, z + th)])
    Pt.hexa([(x0, y0, z + th), (x1, y0, z + th), (x1, y1, z + th), (x0, y1, z + th), (cx - ridge, cy - .05, z + rise), (cx + ridge, cy - .05, z + rise), (cx + ridge, cy + .05, z + rise), (cx - ridge, cy + .05, z + rise)])
    for a, b in (((x0, y0), -ridge), ((x0, y1), -ridge), ((x1, y0), ridge), ((x1, y1), ridge)): Pt.beam((*a, z + th + .05), (cx + b, cy, z + rise + .05), .3, .22)
ty = sum(TY) / 2; rs.box(CX - 4.0, CX + 4.0, ty - 3.1, ty + 3.1, TT + .3, TT + .5); hiproof(rt, CX - 4.05, CX + 4.05, ty - 3.15, ty + 3.15, TT + .5, 1.55, 1.6)

# ================================================================ 屋根
tl, sm = part('議場などの瓦屋根', M_TILE, C_T), part('越屋根の桃色壁', M_PWL, C_T)
for s, a, b, c in edges(FS[3]): p, q = seg(s, a, b, c, Z[3] + .1); curb.beam(p, q, .5, .22)
garden(4 * P + 1, 5 * P - .3, 1, P - .5, Z[3], .35); garden(7 * P + G2, 8 * P - .3, 1, 2 * P, Z[3], .35); garden(7 * P + G2, 8 * P - .3, 2 * P + 1.5, 4 * P, Z[3], .35); garden(8 * P + G2, 9 * P + 1, 1, 2 * P, Z[3], .35); garden(6 * P + G2, 7 * P - .3, 2 * P + G2, 3 * P, Z[3], .35)
def lantern(cx, cy, z, w=1.75, h=2.0):
    sm.box(cx - w, cx + w, cy - w, cy + w, z - 1, z + h)
    for s in (-1, 1): gls.box(cx - w * .6, cx + w * .6, cy + s * (w + .02) - .02, cy + s * (w + .02) + .02, z + .7, z + 1.5); gls.box(cx + s * (w + .02) - .02, cx + s * (w + .02) + .02, cy - w * .6, cy + w * .6, z + .7, z + 1.5)
    hiproof(tl, cx - w - .7, cx + w + .7, cy - w - .7, cy + w + .7, z + h, 1.05, .9)
hx, hy = 6 * P + G2 / 2, P + G2 / 2; hiproof(tl, hx - 9.6, hx + 9.6, hy - 9.2, hy + 9.2, Z[3] + .15, 3.4, .6); lantern(hx, hy, Z[3] + 2.9)          # 議場の大屋根
hiproof(tl, 6 * P + .8, 7 * P + .4, 3 * P + .8, 4 * P + 1.6, Z[3] + .3, 2.0, .5)
tw = part('高架水槽の塔', M_CON, C_T); tx, tyy = 8 * P + .6, P - 1.0                                   # 灰色の花ブロックの塔
for x in (tx, tx + 3.4):
    for y in (tyy, tyy + 3): tw.box(x - .25, x + .25, y - .25, y + .25, Z[3], Z[3] + 5.6)
for y in (tyy, tyy + 3): flower((tx + .25, y, Z[3] + 1), (tx + 3.15, y, Z[3] + 1), 9, .48, tw, capz=False)
for x in (tx, tx + 3.4): flower((x, tyy + .25, Z[3] + 1), (x, tyy + 2.75, Z[3] + 1), 9, .48, tw, capz=False)
dark.box(tx + .5, tx + 2.9, tyy + .4, tyy + 2.6, Z[3] + .5, Z[3] + 5.3); tw.box(tx - .3, tx + 3.7, tyy - .3, tyy + 3.3, Z[3] + 5.5, Z[3] + 5.75)
pole = part('旗竿とアンテナ', M_WHT, C_T)
for i in range(0, 10): pole.box(i * P + 5.6 - .04, i * P + 5.6 + .04, .0, .08, Z[3], Z[3] + 2.7)
pole.box(tx + 1.7 - .04, tx + 1.7 + .04, tyy + 1.5, tyy + 1.58, Z[3] + 5.7, Z[3] + 9)

# ================================================================ 東の付属棟(2層・約7.5m)と 1999年増築の別棟(外観は簡略)
AH = [.15, 3.75, 7.5]
for x in (9 * P, 9 * P + G2, 10 * P):
    for r in range(11): column(x + .01, X(r), 0, AH[2] - .3, .75)
for k in (1, 2):
    slab.box(9 * P, 10 * P, 0, 5 * P, AH[k] - .3, AH[k])
    for (a, b) in ((9 * P, 9 * P + G2), (9 * P + G2, 10 * P)): beam.box(a, b, -.25, .25, AH[k] - .6, AH[k] + .02); flower((a + H, 0, AH[k] - 1.45), (b - H, 0, AH[k] - 1.45), 2, .44, capz=False); flower((a + H, 0, AH[k] + .05), (b - H, 0, AH[k] + .05), 2, .44)
    for r in range(10):
        a, b = X(r), X(r + 1)
        for x in (9 * P, 10 * P): beam.box(x - .25, x + .25, a, b, AH[k] - .6, AH[k] + .02); flower((x, a + H, AH[k] + .05), (x, b - H, AH[k] + .05), 2, .44)
    window('x', 9 * P + G2, 10 * P, G2, AH[k - 1], AH[k] - .3); window('y', G2, 5 * P, 10 * P - 1.2, AH[k - 1], AH[k] - .3); window('y', G2, 5 * P, 9 * P + G2, AH[k - 1], AH[k] - .3)
garden(9 * P + 1.4, 10 * P - 1, 1.4, 5 * P - 1, AH[2], .3)
nb, nbw = part('1999年増築の別棟(簡略)', M_WHT, C_B), part('別棟の庇', M_CON, C_B); bx0, bx1, by0, by1 = 8 * P + 3.4, 10 * P + .6, 5 * P + 2.5, 7 * P + 7
nb.box(bx0, bx1, by0, by1, 0, 11.4)
for k in range(3):
    z = .1 + k * 3.7
    for s, a, b, c in (('N', bx0 + .6, bx1 - .6, by1 + .05), ('W', by0 + .6, by1 - .6, bx0 - .05), ('E', by0 + .6, by1 - .6, bx1 + .05)): window('x' if s == 'N' else 'y', a, b, c, z, z + 2.9, 1.0)
    nbw.box(bx0 - .8, bx1 + .8, by0 - .1, by1 + .8, z + 3.1, z + 3.4)

# ================================================================ 外構
gr, pv, asp, ln, yel, crb = part('芝生', M_GRS, C_G), part('赤レンガ舗装', M_PAV, C_G), part('車道と駐車場', M_ASP, C_G), part('白線', M_LIN, C_G), part('点字ブロック', M_YEL, C_G), part('縁石', M_CON, C_G)
gr.box(-450, 550, -450, 450, -1, -.03)
pv.box(2 * P + G2 + .5, 4 * P - .5, -44, 3 * P, -.03, .03); pv.box(-1, 10 * P, G2 - 1, 3 * P + 1, -.03, .02)
for i, j in ASAGI[0] + [(2, 2)]: pv.box(i * P - .8, i * P + P + G2 + .8, j * P, (j + 1) * P + (G2 + .6 if i != 3 else 3), -.03, .032 + .0007 * i)
for i, j in ((4, 4), (3, 3), (5, 5), (6, 6)): pv.box(i * P + 3, i * P + P, j * P, j * P + 6, -.03, .031)
pv.box(7 * P, 8 * P + 3, 7 * P, 92, -.03, .036); pv.box(-1, G2 + 1.5, 5 * P, 92, -.03, .036)
yel.box(2 * P + 5.2, 2 * P + 5.5, -44, 2 * P, .03, .045)
for x in (CX - 5, CX + 5): ln.box(x - .06, x + .06, -21, 0, .03, .04)
ln.box(CX - 5, CX + 5, -21.06, -20.94, .03, .04)
slab.box(-1, 2 * P + G2 + .4, -1.0, G2, -.02, .12); slab.box(4 * P - .4, 10 * P, -1.0, G2, -.02, .12)
asp.box(4 * P + 1, 95, -17, -5.5, -.03, .02); asp.box(95, 102, -46, 95, -.03, .02); asp.box(-200, 300, -64, -46, -.03, .03); asp.box(-12, -4, -46, 95, -.03, .02)
for x in np.arange(4 * P + 6, 92, 2.6): ln.box(x - .05, x + .05, -16.5, -11.7, .02, .03)
for x in np.arange(-198, 298, 10): ln.box(x, x + 5, -55.1, -54.9, .03, .04)
for x in (2 * P + G2 + .4, 4 * P - .6): crb.box(x, x + .2, -44, -1.5, -.03, .16)
crb.box(4 * P + 1, 95, -5.6, -5.4, -.03, .15); crb.box(-4, 100, -46.1, -45.9, -.03, .16)
sign = part('足元の銘板', M_PWL, C_G); sign.box(CX - .1, CX + .8, TY[0] - 1.9, TY[0] - 1.5, 0, .8)
cw, cs, cg = part('車_白', M_CAR[0], C_G), part('車_銀', M_CAR[1], C_G), part('車_窓', M_GLS, C_G); ct = part('車_タイヤ', M_DRK, C_G)
for n_, x in enumerate([]):
    if rng.random() < .3: continue
    c = cw if rng.random() < .7 else cs; h = rng.uniform(.0, .35); c.box(x - .8, x + .8, -16.1, -12.1, .3, .95 + h); cg.hexa([(x - .76, -15.9, .95 + h), (x + .76, -15.9, .95 + h), (x + .76, -13.0, .95 + h), (x - .76, -13.0, .95 + h), (x - .62, -15.5, 1.5 + h), (x + .62, -15.5, 1.5 + h), (x + .62, -13.7, 1.5 + h), (x - .62, -13.7, 1.5 + h)]); c.box(x - .63, x + .63, -15.5, -13.7, 1.48 + h, 1.54 + h)
    for y in (-15.2, -12.9): ct.box(x - .84, x + .84, y - .3, y + .3, .02, .62)
TW = [part(f'街並み_壁{i}(架空)', mat(f'街の壁{i}', c, .9, noise=.2), C_G) for i, c in enumerate(((.55, .53, .48), (.48, .42, .34), (.42, .43, .42), (.5, .4, .35)))]
tg = part('街並み_窓', M_GLS, C_G)
for _ in range(900):
    a = rng.uniform(0, 2 * math.pi); d = rng.uniform(78, 290); x, y = 45 + d * math.cos(a), 20 + d * math.sin(a)
    if -72 < y < -38: continue
    if -26 < x < 118 and -72 < y < 104: continue
    w_, d_, st_ = rng.uniform(4, 8), rng.uniform(4, 7), int(rng.integers(1, 4)); TW[int(rng.integers(4))].box(x - w_, x + w_, y - d_, y + d_, -.1, st_ * 3.1 + .6)
    for k in range(st_): tg.box(x - w_ * .8, x + w_ * .8, y - d_ - .05, y + d_ + .05, k * 3.1 + 1, k * 3.1 + 2.3); tg.box(x - w_ - .05, x + w_ + .05, y - d_ * .7, y + d_ * .7, k * 3.1 + 1, k * 3.1 + 2.3)
# 玄関(中央ピロティの東側): 桃色の庇壁・自動ドア・館名
ent, door, sil = part('玄関の桃色壁', M_PWL, C_B), part('玄関ドア枠', M_FRM, C_B), part('銀文字の下地', M_CON, C_B); ex = 4 * P - .5
ent.box(ex, ex + .45, P + G2 + H, 2 * P - H, 2.75, 4.2); sil.box(ex - 1.0, ex + .1, P + G2 + .6, 2 * P - .6, 2.62, 2.75)
for y in np.linspace(P + G2 + .7, 2 * P - .7, 5): door.box(ex + .3, ex + .42, y - .05, y + .05, 0, 2.7)
tc_ = bpy.data.curves.new('館名', 'FONT'); tc_.body = 'NAGO CITY HALL'; tc_.size = .62; tc_.extrude = .04; tc_.align_x = 'CENTER'; tc_.materials.append(mat('館名の文字', (.10, .09, .085), .5, .6))
to = bpy.data.objects.new('館名', tc_); to.location = (ex - .05, 1.5 * P + G2 / 2, 3.2); to.rotation_euler = (math.pi / 2, 0, -math.pi / 2); C_B.objects.link(to)
def area(n, loc, sx, sy, e, c=(1, .93, .82)):
    l = bpy.data.lights.new(n, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y, l.energy, l.color = sx, sy, e, c; o = bpy.data.objects.new(n, l); o.location = loc; C_X.objects.link(o); return o
for y in (6, 13, 20): area('ピロティの灯り', (24.2, y, 4.2 if y > 9 else 8.9), 3, 3, 170 if y > 9 else 260); area('ピロティの灯り東', (33.4, y, 4.2 if y > 9 else 8.9), 2, 3, 170 if y > 9 else 260)
for p in parts:
    v = p.v; o = p.done()
    if o and p.m is M_STR:                                             # 柱の中心 (縦目地用)
        A = np.array(v, 'f').reshape(-1, 8, 3); c = np.repeat(A.mean(1, keepdims=True), 8, 1); at = o.data.attributes.new('ctr', 'FLOAT_VECTOR', 'POINT'); at.data.foreach_set('vector', c.ravel())

# ================================================================ 植栽
SRC = SRC.replace('blob(1500, (rng','blob(5200, (rng').replace("np.concatenate(pts), .2, M_LEF","np.concatenate(pts), .115, M_LEF")
use('def cards(', 'for x, y, s in [(66')
for x, y, s in [(47, -8.5, .85), (55, -9, .95), (64, -8.7, .8), (74, -9, .95), (84, -8.8, .85), (12, -9, .75), (3, -10, .9), (10, 63, 1.25), (22, 58, 1.35), (15, 74, 1.1), (40, 70, .9), (52, 66, 1.0), (58, 74, 1.1), (30, 84, 1.1), (45, 86, 1.0), (4, 84, 1), (8, -26, .9), (-1, -34, 1), (52, -28, .9), (70, -32, 1), (86, -28, .95), (-18, 20, 1), (-18, 45, 1.1), (110, 10, 1), (110, 40, 1.1)]: plant(random.choice(trees), x, y, s)
for x, y, s in [(38.2, -3.4, .72), (15.5, -3.6, .62), (8, -3.6, .6), (30, 38, .8), (21.5, 40, .62)]: plant(PM, x, y, s)
for _ in range(170):
    a = rng.uniform(0, 2 * math.pi); d = rng.uniform(85, 230); x, y = 45 + d * math.cos(a), 10 + d * math.sin(a)
    if not -68 < y < -42 and not (88 < x < 106 and y < 100): plant(random.choice(trees), x, y, rng.uniform(1, 1.6))
vin, bou = [], []
for x0, x1, y0, y1, z, sx, ox, yo in green:                            # 1階アサギ屋根に這うブーゲンビリア
    n = 11000; u, v = rng.beta(1.0, 2.0, n) * 4.6, rng.beta(1.0, 2.0, n) * 4.6; p = np.stack([ox + sx * u, yo - v, z + .19 * np.minimum(u, v) - .1 + rng.gamma(2, .17, n)], 1)
    keep = np.sin(p[:, 0] * 1.3 + x0) + np.cos(p[:, 1] * 1.2) + rng.normal(0, .5, n) > -.6; p = p[keep]; f_ = rng.random(len(p)) < np.clip((p[:, 2] - z) * .5, .05, .45); bou.append(p[f_]); vin.append(p[~f_])
    m = 2000; e = np.stack([ox + sx * rng.uniform(-.4, 1.8, m), yo + rng.normal(.25, .2, m), z - .5 - rng.gamma(1.6, .45, m)], 1); e[:, 2] = np.maximum(e[:, 2], .3); vin.append(e)
    vin.append(blob(3000, (ox + sx * .6, yo + 1.1, .5), (2.0, .9, .6)))
for x0, x1, y in ((4 * P + 2, 90, -4.4), (1, 2 * P - 1, -4.6)):        # 南側の生け垣
    n = int((x1 - x0) * 700); vin.append(np.stack([rng.uniform(x0, x1, n), y + rng.normal(0, .3, n), np.abs(rng.normal(0, .33, n)) + .05], 1))
for (n_, L_, m_) in (('つる植物と生け垣', vin, M_LEF), ('ブーゲンビリア', bou, M_BOU)): C_P.objects.link(bpy.data.objects.new(n_, cards(n_, np.concatenate(L_), .095, m_)))
n = 700000; gx, gy = rng.uniform(3.7, 63, n), rng.uniform(26, 84, n); n2 = 220000; gx = np.concatenate([gx, rng.uniform(-3.8, 20.6, n2), rng.uniform(35.7, 66, n2)]); gy = np.concatenate([gy, rng.uniform(-40, -1.2, n2), rng.uniform(-42, -17.5, n2)])
ok = np.ones(len(gx), bool)
for a, b, c, d in [(i * P - .8, i * P + P + G2 + .8, -1, (j + 1) * P + (G2 + .6 if i != 3 else 3)) for i, j in ASAGI[0] + [(2, 2)]] + [(i * P + 3, i * P + P, j * P, j * P + 6) for i, j in ((4, 4), (3, 3), (5, 5), (6, 6))]: ok &= ~((gx > a) & (gx < b) & (gy > c) & (gy < d))
gx, gy = gx[ok], gy[ok]; n = len(gx); h = rng.uniform(.015, .055, n); a = rng.uniform(0, 6.3, n)
v = np.stack([np.stack([gx - .011 * np.cos(a), gy - .011 * np.sin(a), 0 * h - .03], 1), np.stack([gx + .011 * np.cos(a), gy + .011 * np.sin(a), 0 * h - .03], 1), np.stack([gx + rng.normal(0, .025, n), gy + rng.normal(0, .025, n), h], 1)], 1).reshape(-1, 3)
me = bpy.data.meshes.new('芝の葉'); me.from_pydata(v.tolist(), [], np.arange(3 * n).reshape(-1, 3).tolist()); me.materials.append(M_GRS); C_P.objects.link(bpy.data.objects.new('芝の葉', me))
r2 = np.random.default_rng(11); n = 230000; gx, gy, h, a = r2.uniform(66, 95, n), r2.uniform(-45.5, -17.2, n), r2.uniform(.015, .055, n), r2.uniform(0, 6.3, n)      # 南東側の芝
v = np.stack([np.stack([gx - .011 * np.cos(a), gy - .011 * np.sin(a), 0 * h - .03], 1), np.stack([gx + .011 * np.cos(a), gy + .011 * np.sin(a), 0 * h - .03], 1), np.stack([gx + r2.normal(0, .025, n), gy + r2.normal(0, .025, n), h], 1)], 1).reshape(-1, 3)
me = bpy.data.meshes.new('芝の葉_南東'); me.from_pydata(v.tolist(), [], np.arange(3 * n).reshape(-1, 3).tolist()); me.materials.append(M_GRS); C_P.objects.link(bpy.data.objects.new('芝の葉_南東', me))
use('vs, fs, K = [], [], 120', "# ---------------------------------------------------------------- 光・カメラ")

# ================================================================ 空・光・カメラ
use("w = bpy.data.worlds.new('空')", "sun = bpy.data.lights")
ra.color_ramp.elements[0].color = (.42, .62, .86, 1); ra.color_ramp.elements[1].color = (.045, .15, .46, 1); ra.color_ramp.elements[1].position = .55
lp = nt.nodes.new('ShaderNodeLightPath'); mr = nt.nodes.new('ShaderNodeMapRange'); mr.inputs['To Min'].default_value = 2.3; mr.inputs['To Max'].default_value = 1.15      # 日陰の明るさ / 空の見た目
nt.links.new(lp.outputs['Is Camera Ray'], mr.inputs[0]); nt.links.new(mr.outputs[0], bg.inputs['Strength'])
sun = bpy.data.lights.new('太陽', 'SUN'); sun.energy = 5.2; sun.angle = .0095; sun.color = (1, .95, .87); so = bpy.data.objects.new('太陽', sun); C_X.objects.link(so)
so.rotation_euler = Vector((.62, .42, -.78)).to_track_quat('-Z', 'Y').to_euler()                      # 南西の午後の日差し
def cam(name, loc, tgt, lens):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = 2000; o = bpy.data.objects.new(name, c); C_X.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
scene.camera = cam('1_スロープ正面', (22.0, -40, 1.7), (35.5, 0, 7.4), 24)
cam('2_スロープ東側', (47, -17.5, 2.2), (24, 1.5, 6.3), 20); cam('3_西棟', (33.0, -31, 2.6), (14, 0, 7.6), 24); cam('4_北側広場', (30, 66, 2.2), (44, 28, 6.4), 23)
cam('5_真上', (42, 28.5, 150), (42, 28.51, 0), 45); cam('6_鳥瞰', (-14, 92, 52), (42, 22, 2), 34); cam('7_南面の柱', (37.0, -3.2, 8.2), (62, 1.5, 6.6), 24); cam('8_ピロティ', (24.5, -4, 1.6), (29, 30, 3.6), 22); cam('9_斜路の上', (CX + 2.4, 5, 7.3), (CX + 2.4, -14, 8.6), 20)
scene.render.engine = 'CYCLES'; scene.cycles.samples = 96; scene.cycles.use_denoising = True; scene.cycles.max_bounces = 4; scene.view_settings.view_transform = 'AgX'; scene.view_settings.exposure = .45
try: scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('look', e)
scene.unit_settings.system = 'METRIC'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'nago_real.blend'), compress=True)
print('SAVED FACES', sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH'))
