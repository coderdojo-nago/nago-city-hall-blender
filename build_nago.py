"""名護市庁舎 (象設計集団+アトリエ・モビル, 1981) の再現モデル。
blender -b --factory-startup --python build_nago.py
単位 m / +Y = 北。寸法は写真と延床面積からの推定。"""
import bpy, math, os, random
from mathutils import Vector
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
random.seed(7); rng = np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# ---------------------------------------------------------------- 寸法
PITCH, NARROW, N = 9.6, 3.0, 9          # 柱対の間隔 / 対の内のり / スパン数
LX = PITCH * N + NARROW                 # 全長 89.4
FL = [0.3, 4.0, 7.7]; ROOF = 11.4; H = 3.7
CW = 0.9                                # 柱幅
Y3 = 14.0                               # 3階の北端
Y1 = [40, 34, 28, 22, 22, 22, 28, 34, 40]   # 1階の北端(広場を囲むギザギザ)
Y2 = [33, 27, 21, 18, 18, 18, 21, 27, 33]   # 2階の北端
COLX = sorted([i * PITCH for i in range(N + 1)] + [i * PITCH + NARROW for i in range(N + 1)])
CX = LX / 2                             # 中央 = スロープ位置

# ---------------------------------------------------------------- マテリアル
def mat(name, color, rough=0.85, metallic=0, noise=0.0, scale=1.5, color2=None, bump=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metallic
    m.diffuse_color = (*color, 1)
    if noise or color2:
        geo = nt.nodes.new('ShaderNodeNewGeometry')
        n = nt.nodes.new('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = scale
        n.inputs['Detail'].default_value = 8
        nt.links.new(geo.outputs['Position'], n.inputs['Vector'])
        r = nt.nodes.new('ShaderNodeValToRGB')
        c2 = color2 or tuple(c * (1 - noise) for c in color)
        r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .65
        r.color_ramp.elements[0].color = (*c2, 1); r.color_ramp.elements[1].color = (*color, 1)
        nt.links.new(n.outputs['Fac'], r.inputs['Fac'])
        nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
        if bump:
            bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
            bp.inputs['Distance'].default_value = .05
            nt.links.new(n.outputs['Fac'], bp.inputs['Height'])
            nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m

def striped():
    """高さ20cmごとに白/桃が交互に積まれるコンクリートブロック"""
    m = bpy.data.materials.new('縞ブロック'); m.use_nodes = True
    m.diffuse_color = (.6, .42, .4, 1)
    nt = m.node_tree; L = nt.links.new
    b = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = .92
    geo = nt.nodes.new('ShaderNodeNewGeometry'); sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    L(geo.outputs['Position'], sep.inputs[0])
    def M(op, a, bb=None):
        n = nt.nodes.new('ShaderNodeMath'); n.operation = op
        for i, v in enumerate((a, bb)):
            if v is None: continue
            if isinstance(v, (int, float)): n.inputs[i].default_value = v
            else: L(v, n.inputs[i])
        return n.outputs[0]
    def mix(f, a, c, blend='MIX'):
        n = nt.nodes.new('ShaderNodeMix'); n.data_type = 'RGBA'; n.blend_type = blend
        cs = [s for s in n.inputs if s.type == 'RGBA']
        if isinstance(f, (int, float)): n.inputs[0].default_value = f
        else: L(f, n.inputs[0])
        for s, v in zip(cs, (a, c)):
            if isinstance(v, tuple): s.default_value = (*v, 1)
            else: L(v, s)
        return next(s for s in n.outputs if s.type == 'RGBA')
    z = M('DIVIDE', M('ADD', sep.outputs[2], 10), .2)
    odd = M('GREATER_THAN', M('MODULO', z, 2), 1)
    joint = M('LESS_THAN', M('FRACT', z), .07)
    col = mix(odd, (.56, .51, .46), (.46, .235, .21))
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 1.6; nz.inputs['Detail'].default_value = 10
    st = nt.nodes.new('ShaderNodeMapping'); st.inputs['Scale'].default_value = (1.6, 1.6, .45)   # 縦長の雨だれ
    L(geo.outputs['Position'], st.inputs[0]); L(st.outputs[0], nz.inputs['Vector'])
    dirt = nt.nodes.new('ShaderNodeValToRGB')
    dirt.color_ramp.elements[0].position = .33; dirt.color_ramp.elements[1].position = .6
    dirt.color_ramp.elements[0].color = (.27, .25, .23, 1); dirt.color_ramp.elements[1].color = (1, 1, 1, 1)
    L(nz.outputs['Fac'], dirt.inputs['Fac'])
    col = mix(1.0, col, dirt.outputs['Color'], 'MULTIPLY')
    col = mix(joint, col, (.2, .18, .17))
    L(col, b.inputs['Base Color'])
    bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = .5; bp.inputs['Distance'].default_value = .02
    L(M('SUBTRACT', 1, joint), bp.inputs['Height']); L(bp.outputs['Normal'], b.inputs['Normal'])
    return m

M_STR = striped()
M_CON = mat('コンクリート', (.40, .38, .34), .9, noise=.5, scale=.7, bump=.3)
M_PNK = mat('桃色花ブロック', (.45, .215, .195), .9, noise=.55, scale=1.2)
M_GLS = mat('ガラス', (.03, .06, .06), .06)
M_FRM = mat('サッシ', (.62, .63, .6), .4, .3)
M_WHT = mat('白壁', (.7, .67, .6), .9, noise=.2)
M_PWL = mat('桃色壁', (.66, .36, .34), .9, noise=.2)
M_TIL = mat('赤レンガ舗装', (.42, .15, .09), .9, color2=(.3, .11, .07), scale=3)
M_GRS = mat('芝生', (.135, .19, .05), 1, color2=(.095, .14, .035), scale=1.1, bump=.5)
M_ASP = mat('アスファルト', (.09, .09, .09), .95, noise=.3)
M_LIN = mat('白線', (.75, .75, .72), .8)
M_LEF = mat('葉', (.10, .22, .035), .6, color2=(.045, .12, .02), scale=.9)
M_BOU = mat('ブーゲンビリア', (.62, .05, .22), .6)
M_BRK = mat('幹', (.17, .12, .08), .95, noise=.4)
M_SH = [mat('シーサー赤瓦', (.48, .19, .1), .8, noise=.45, scale=5),
        mat('シーサー素焼', (.6, .42, .28), .85, noise=.45, scale=5),
        mat('シーサー灰', (.45, .42, .37), .9, noise=.45, scale=5)]
M_MTN = mat('山', (.12, .19, .17), 1, color2=(.08, .145, .13), scale=.03)

# ---------------------------------------------------------------- メッシュ生成
def coll(name):
    c = bpy.data.collections.new(name); scene.collection.children.link(c); return c

class Part:
    """箱を溜めて1オブジェクトにまとめる"""
    F = ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))
    def __init__(s, name, material, collection): s.n, s.m, s.c, s.v, s.f = name, material, collection, [], []
    def hexa(s, pts):
        o = len(s.v); s.v += [tuple(p) for p in pts]; s.f += [tuple(o + i for i in f) for f in Part.F]
    def box(s, x0, x1, y0, y1, z0, z1):
        s.hexa([(x0, y0, z0), (x1, y0, z0), (x1, y1, z0), (x0, y1, z0), (x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)])
    def beam(s, p, q, w, h):
        p, q = Vector(p), Vector(q); d = (q - p).normalized()
        a = d.cross(Vector((0, 0, 1)))
        a = (a.normalized() if a.length > 1e-4 else Vector((1, 0, 0))) * w / 2
        u = a.cross(d).normalized() * h / 2
        if u.z < 0: u = -u
        s.hexa([p - a - u, p + a - u, q + a - u, q - a - u, p - a + u, p + a + u, q + a + u, q - a + u])
    def done(s):
        if not s.f: return
        me = bpy.data.meshes.new(s.n); me.from_pydata(s.v, [], s.f); me.materials.append(s.m)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
        ob = bpy.data.objects.new(s.n, me); s.c.objects.link(ob); return ob

C_S, C_N, C_B = coll('01_南面'), coll('02_北側アサギテラス'), coll('03_躯体と窓')
C_R, C_T, C_SH = coll('04_スロープ'), coll('05_屋上'), coll('06_シーサー56体')
C_G, C_P, C_X = coll('07_外構'), coll('08_植栽'), coll('09_カメラと光')

def flower(part, axis, a0, a1, c, z0, rows, u=.45):
    """花ブロック帯。axis='x'なら y=c の面、'y'なら x=c の面"""
    n = max(1, round((a1 - a0) / u)); w = (a1 - a0) / n; t, e = .07, .045
    def bx(p0, p1, z_0, z_1, d=t):
        if axis == 'x': part.box(p0, p1, c - d, c + d, z_0, z_1)
        else: part.box(c - d, c + d, p0, p1, z_0, z_1)
    for r in range(rows + 1): bx(a0, a1, z0 + r * u - e, z0 + r * u + e)
    for i in range(n + 1): bx(a0 + i * w - e, a0 + i * w + e, z0, z0 + rows * u)
    for r in range(rows):
        for i in range(n):
            p, z = a0 + i * w, z0 + r * u; s = (i + r) % 2
            q0, q1 = (z, z + u) if s else (z + u, z)
            A, B = ((p, c, q0), (p + w, c, q1)) if axis == 'x' else ((c, p, q0), (c, p + w, q1))
            part.beam(A, B, .1, .07)

def window(axis, a0, a1, c, z0, z1):
    if a1 - a0 < .3: return
    def bx(P, p0, p1, z_0, z_1, d):
        if axis == 'x': P.box(p0, p1, c - d, c + d, z_0, z_1)
        else: P.box(c - d, c + d, p0, p1, z_0, z_1)
    bx(gls, a0, a1, z0, z1, .02)
    n = max(1, round((a1 - a0) / 1.2))
    for i in range(n + 1):
        x = a0 + (a1 - a0) * i / n; bx(frm, x - .03, x + .03, z0, z1, .05)
    for z in (z0 + .04, z0 + .9, z0 + 2.2, z1 - .04): bx(frm, a0, a1, z - .03, z + .03, .05)

def capital(P, x, y, z, toward=-1):
    """柱から段々にせり出す持ち送り"""
    for k in range(3):
        o = .14 * (k + 1); zz = z - .66 + k * .22
        P.box(x - CW / 2 - .08 * (k + 1), x + CW / 2 + .08 * (k + 1), min(y - .45, y - .45 + toward * o * 2) if toward < 0 else y - .45,
              y + .45 if toward < 0 else y + .45 + o * 2, zz, zz + .22)

gls, frm = Part('ガラス', M_GLS, C_B), Part('サッシ', M_FRM, C_B)
slab = Part('床スラブと梁', M_CON, C_B)

# ---------------------------------------------------------------- 南面
col, cap = Part('南面_縞柱', M_STR, C_S), Part('南面_持ち送りと梁', M_CON, C_S)
fb = Part('南面_花ブロック', M_PNK, C_S)
for x in COLX:
    col.box(x - CW / 2, x + CW / 2, -.45, .45, 0, ROOF + .55)
    for z in (*FL[1:], ROOF + 1.0): capital(cap, x, 0, z)
    cap.box(x - .75, x + .75, -1.32, .5, ROOF + 1.0, ROOF + 1.12)
    for z in FL[1:]: cap.box(x - .72, x + .72, -1.3, -.4, z, z + .1)
spans = list(zip(COLX[:-1], COLX[1:]))
for a, b in spans:
    p, q = a + CW / 2, b - CW / 2; center = p < CX < q
    for k, z in enumerate(FL):
        cap.box(p, q, -.35, .3, z + 3.2, z + H)
        flower(fb, 'x', p, q, 0, z + 2.3, 2)
        if k and not (center and k == 1): flower(fb, 'x', p, q, 0, z + .08, 2); cap.box(p, q, -.13, .13, z + .98, z + 1.08)
        if center and k < 2:      # 中央は風の通り抜ける通路
            continue
        window('x', a, b, 1.9, z, z + 3.2)
cap.box(-.45, LX + .45, -.4, .4, ROOF, ROOF + .55)

# ---------------------------------------------------------------- 躯体
def cells(edges):
    for i in range(N):
        x0 = i * PITCH - (.45 if i == 0 else 0); x1 = (i + 1) * PITCH + (NARROW + .45 if i == N - 1 else 0)
        yield i, x0, x1, edges[i]
Y3L = [Y3] * N
for i, x0, x1, y in cells(Y1):
    slab.box(x0, x1, -.4, y + .45, 0, FL[0]); slab.box(x0, x1, .3, y + .45, FL[1] - .3, FL[1])
for i, x0, x1, y in cells(Y2): slab.box(x0, x1, .3, y + .45, FL[2] - .3, FL[2])
slab.box(-.45, LX + .45, .3, Y3 + .45, ROOF - .35, ROOF)

ncol = Part('北側_縞柱', M_STR, C_N); nbm = Part('北側_梁', M_CON, C_N)
nfb = Part('北側_花ブロック', M_PNK, C_N); lou = Part('パーゴラとルーバー', M_CON, C_N)
placed = set()
def ncolumn(x, y, z0, z1, w=.8):
    k = (round(x, 1), round(y, 1), round(z0, 1))
    if k in placed: return
    placed.add(k); ncol.box(x - w / 2, x + w / 2, y - w / 2, y + w / 2, z0, z1)

def level(edges, k):
    z = FL[k]
    for i, x0, x1, y in cells(edges):
        xa, xb = i * PITCH, (i + 1) * PITCH + (NARROW if i == N - 1 else 0)
        xs = [xa, xa + NARROW, xb] + ([xb - NARROW] if i == N - 1 else [])
        for x in xs:
            ncolumn(x, y, z - (.3 if k == 0 else 0), z + H - .3)
        nbm.box(xa, xb, y - .3, y + .3, z + 3.2, z + H + .02)
        passage = i == N // 2 and k == 0
        for a, b in zip(sorted(xs)[:-1], sorted(xs)[1:]):
            if passage: continue
            flower(nfb, 'x', a + .4, b - .4, y, z + 2.3, 2)
            if k: flower(nfb, 'x', a + .4, b - .4, y, z + .08, 2)
            window('x', a, b, y - 1.7, z, z + 3.2)
        # 段差で現れる側面
        for side, nb in ((xa, edges[i - 1] if i else 0), (xb, edges[i + 1] if i < N - 1 else 0)):
            if nb >= y: continue
            nbm.box(side - .3, side + .3, nb, y, z + 3.2, z + H + .02)
            rows = [nb + (y - nb) * j / max(1, round((y - nb) / 6.5)) for j in range(max(1, round((y - nb) / 6.5)) + 1)]
            for r in rows: ncolumn(side, r, z - (.3 if k == 0 else 0), z + H - .3)
            for a, b in zip(rows[:-1], rows[1:]):
                flower(nfb, 'y', a + .4, b - .4, side, z + 2.3, 2)
                if k: flower(nfb, 'y', a + .4, b - .4, side, z + .08, 2)
            s = 1 if side == xa else -1
            if not (nb == 0 and side not in (0, LX)):
                window('y', nb if nb else 1.9, y - 1.7, side + s * 1.5, z, z + 3.2)
level(Y1, 0); level(Y2, 1); level(Y3L, 2)
# 中央通路の側壁
for x in (CX - 3.3 + .45, CX + 3.3 - .45):
    for k in (0, 1): slab.box(x - .1, x + .1, 1.9, (Y1, Y2)[k][4] - 1.7, FL[k], FL[k] + 3.4)

def hip(P, x0, x1, y0, y1, z, rise=1.7, n=9):
    """アサギ屋根: 寄棟状に重なる水平ルーバー"""
    m = min(x1 - x0, y1 - y0) / 2 * .92
    for i in range(n):
        o = m * i / n; zz = z + rise * i / (n - 1); a, b, c, d = x0 + o, x1 - o, y0 + o, y1 - o; w, t = .13, .06
        P.box(a, b, c - w, c + w, zz - t, zz + t); P.box(a, b, d - w, d + w, zz - t, zz + t)
        P.box(a - w, a + w, c, d, zz - t, zz + t); P.box(b - w, b + w, c, d, zz - t, zz + t)
    for sx, sy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
        ex = sx + (m if sx == x0 else -m); ey = sy + (m if sy == y0 else -m)
        P.beam((sx, sy, z - .1), (ex, ey, z + rise - .1), .18, .2)

def flat(P, x0, x1, y0, y1, z, step=.75):
    n = int((x1 - x0) / step)
    for i in range(n + 1):
        x = x0 + (x1 - x0) * i / n; P.box(x - .07, x + .07, y0 - .5, y1 + .5, z, z + .28)

green = []   # つる植物を載せる範囲
def asagi(x0, x1, y0, y1, z, kind, h=3.1):
    for x in (x0, x1):
        for y in (y0, y1): ncolumn(x, y, z, z + h, .75)
    for y in (y0, y1): nbm.box(x0 - .6, x1 + .6, y - .25, y + .25, z + h, z + h + .45)
    for x in (x0, x1): nbm.box(x - .25, x + .25, y0 - .6, y1 + .6, z + h, z + h + .45)
    (hip if kind == 'hip' else flat)(lou, x0, x1, y0, y1, z + h + .5)

for i in range(N):
    xa, xb = i * PITCH, (i + 1) * PITCH + (NARROW if i == N - 1 else 0)
    # テラスの手すり
    for edges, inner, z in ((Y1, Y2, FL[1]), (Y2, Y3L, FL[2])):
        y = edges[i]
        flower(nfb, 'x', xa + .4, xb - .4, y, z + .05, 2); nbm.box(xa, xb, y - .13, y + .13, z + .95, z + 1.07)
        for x, j in ((xa, i - 1), (xb, i + 1)):
            nb = edges[j] if 0 <= j < N else 0
            lo = max(nb, inner[i])
            if lo < y - .5:
                flower(nfb, 'y', lo + .4, y - .4, x, z + .05, 2); nbm.box(x - .13, x + .13, lo, y, z + .95, z + 1.07)
    X0 = xa + NARROW; X1 = xb - (NARROW if i == N - 1 else 0)
    if Y1[i] - Y2[i] > 3: asagi(X0, X1, Y2[i] + .9, Y1[i], FL[1], 'hip' if i % 2 == 0 else 'flat')
    if Y2[i] - Y3 > 3: asagi(X0, X1, Y2[i] - 6 if Y2[i] - Y3 > 8 else Y3 + .9, Y2[i], FL[2], 'flat' if i % 2 == 0 else 'hip')
    # 地上のパーゴラ
    g0, g1 = Y1[i] + 1.2, Y1[i] + 6.0
    if i != N // 2:
        asagi(xa + NARROW, X1, g0, g1, 0, 'flat', 3.0); green.append((xa + NARROW, X1, g0, g1, 3.9, .55 if i % 2 else .3))
    if Y1[i] - Y2[i] > 3 and i % 2: green.append((X0, X1, Y2[i] + 2.5, Y1[i], FL[1] + 3.9, .35))

# 東西の妻面 (3階建て部分)
for x in (0, LX):
    for z in (*FL[1:], ROOF): nbm.box(x - .35, x + .35, .4, Y3, z - .5, z + .02)
    nbm.box(x - .35, x + .35, 0, Y3, ROOF, ROOF + .55)

# ---------------------------------------------------------------- 屋上
rf, rw, rs, rb = Part('屋上_コンクリート', M_CON, C_T), Part('屋上_桃色小屋', M_PWL, C_T), Part('屋上_縞塔', M_STR, C_T), Part('屋上_花ブロック', M_PNK, C_T)
rf.box(-.45, LX + .45, Y3 - .1, Y3 + .4, ROOF, ROOF + .55)
for x in np.arange(1, LX, 1.2): rf.box(x - .08, x + .08, Y3 - 3.4, Y3 + 1.4, ROOF + .55, ROOF + .85)   # 北端の日除け
for x in COLX[::2]: rs.box(x - .35, x + .35, Y3 - 3.4, Y3 - 2.7, ROOF, ROOF + .55)
px, py = 27.0, 5.0                                   # 切妻屋根の小屋
rw.box(px, px + 5, py, py + 4, ROOF, ROOF + 2.6)
for s in (-1, 1): rf.beam((px + 2.5, py + 2, ROOF + 3.75), (px + 2.5 + s * 3.4, py + 2, ROOF + 2.45), 5.2, .2)
rw.hexa([(px, py, ROOF + 2.6), (px + 5, py, ROOF + 2.6), (px + 5, py + 4, ROOF + 2.6), (px, py + 4, ROOF + 2.6),
         (px + 2.4, py, ROOF + 3.6), (px + 2.6, py, ROOF + 3.6), (px + 2.6, py + 4, ROOF + 3.6), (px + 2.4, py + 4, ROOF + 3.6)])
tx, ty = 54.0, 5.0                                   # 高架水槽の塔
for x in (tx, tx + 4):
    for y in (ty, ty + 4): rs.box(x - .4, x + .4, y - .4, y + .4, ROOF, ROOF + 5)
for y in (ty, ty + 4): flower(rb, 'x', tx + .4, tx + 3.6, y, ROOF + 1.6, 7)
for x in (tx, tx + 4): flower(rb, 'y', ty + .4, ty + 3.6, x, ROOF + 1.6, 7)
rf.box(tx + .5, tx + 3.5, ty + .5, ty + 3.5, ROOF + 1.4, ROOF + 4.6); rf.box(tx - .7, tx + 4.7, ty - .7, ty + 4.7, ROOF + 5, ROOF + 5.3)
for x, h in ((12, 5), (20, 6), (29.5, 6.5), (56, 9.5), (72, 5)): rf.box(x - .05, x + .05, 3.95, 4.05, ROOF, ROOF + h)

# ---------------------------------------------------------------- 南に突き出すスロープ
rc, rst, rfb = Part('スロープ_床と手すり', M_CON, C_R), Part('スロープ_縞柱', M_STR, C_R), Part('スロープ_花ブロック', M_PNK, C_R)
RL, RW = 34.0, 1.6
rz = lambda y: FL[1] * (1 + (y + 1.5) / RL)
rc.box(CX - RW - .2, CX + RW + .2, -1.5, .5, FL[1] - .35, FL[1])
rc.beam((CX, -1.5, rz(-1.5) - .18), (CX, -1.5 - RL, -.12), RW * 2 + .4, .35)
for s in (-1, 1):
    x = CX + s * (RW + .1)
    rst.beam((x, -1.0, FL[1] + .45), (x, -1.5 - RL, .45), .2, .95)
    rc.beam((x, -1.0, FL[1] + .98), (x, -1.5 - RL, .98), .34, .14)
for y in (-6, -12, -18, -24):                         # 一本柱で支える
    rst.box(CX - .5, CX + .5, y - .5, y + .5, 0, rz(y) - .75); rc.box(CX - 1.7, CX + 1.7, y - .4, y + .4, rz(y) - .85, rz(y) - .3)
for s in (-1, 1):
    rst.box(CX + s * 2.3 - .5, CX + s * 2.3 + .5, -1.5 - RL - .5, -.5 - RL, 0, 1.8)

parts = [gls, frm, slab, col, cap, fb, ncol, nbm, nfb, lou, rf, rw, rs, rb, rc, rst, rfb]

# ---------------------------------------------------------------- シーサー 56体
def shisa_mesh(name, v, m):
    r = random.Random(v); mb = bpy.data.meshes.new('tmp'); import bmesh; bm = bmesh.new()
    from mathutils import Matrix
    def ball(x, y, z, sx, sy=None, sz=None):
        sy = sy or sx; sz = sz or sx
        bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1, matrix=Matrix.Translation((x, y, z)) @ Matrix.Diagonal((sx, sy, sz, 1)))
    ball(0, .12, .38, .25, .3, .33); ball(0, -.06, .5, .22, .2, .28)            # 胴と胸
    for s in (-1, 1):
        ball(s * .2, .2, .18, .15, .24, .18); ball(s * .2, -.05, .06, .09, .16, .07)   # 後脚
        ball(s * .15, -.22, .28, .075, .08, .28); ball(s * .15, -.29, .05, .1, .13, .06)  # 前脚
        ball(s * .2, -.12, 1.04, .07, .05, .1)                                  # 耳
        ball(s * .1, -.36, .95, .06, .05, .06)                                  # 目
    hz = .85 + r.uniform(-.02, .04)
    ball(0, -.12, hz, .24, .23, .22); ball(0, -.33, hz + .01, .15, .13, .07)    # 頭と上あご
    ball(0, -.29, hz - .15 - .03 * (v % 2), .13, .13, .05); ball(0, -.45, hz + .05, .06, .045, .045)  # 下あごと鼻
    for i in range(14):                                                         # たてがみ
        a = math.pi * (-.2 + 1.4 * i / 13); ball(.27 * math.cos(a), .02, hz - .02 + .25 * math.sin(a), .085)
    for i in range(5): ball(0, .42 + .02 * i, .3 + .12 * i, .07 + .012 * i)     # 尾
    bm.to_mesh(mb); bm.free(); ob = bpy.data.objects.new('tmp', mb); scene.collection.objects.link(ob)
    mod = ob.modifiers.new('r', 'REMESH'); mod.mode = 'VOXEL'; mod.voxel_size = .022; mod.use_smooth_shade = True
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); me.name = name
    me.materials.clear(); me.materials.append(m); bpy.data.objects.remove(ob); return me
SM = [shisa_mesh(f'シーサー{i}', i, M_SH[i % 3]) for i in range(6)]
cnt = 0
for x in COLX:
    for z in (FL[1] + .1, FL[2] + .1, ROOF + 1.12):
        if abs(x - CX) < 4 and z < ROOF: continue      # スロープ脇の柱は上段のみ
        cnt += 1; o = bpy.data.objects.new(f'シーサー_{cnt:02d}', random.choice(SM)); C_SH.objects.link(o)
        o.location = (x, -.88, z); o.scale = [random.uniform(1.0, 1.15)] * 3; o.rotation_euler.z = random.uniform(-.3, .3)
assert cnt == 56, cnt

# ---------------------------------------------------------------- 外構
gr, pv, asp, ln = Part('芝生', M_GRS, C_G), Part('赤レンガ舗装', M_TIL, C_G), Part('道路と駐車場', M_ASP, C_G), Part('白線', M_LIN, C_G)
gr.box(-400, 500, -400, 500, -1, -.02)
pv.box(-3, LX + 3, -3.2, 0, -.02, .05); pv.box(CX - 3.5, CX + 3.5, 20, 62, -.02, .06); pv.box(22, LX - 22, 26, 44, -.02, .05)
for i in range(N): pv.box(i * PITCH - .5, (i + 1) * PITCH + (3.5 if i == N - 1 else .5), Y1[i], Y1[i] + 8, -.02, .04 + .001 * i)
pv.box(CX - 4, CX + 4, -46, -34, -.02, .05)
asp.box(-60, 160, -60, -46, -.02, .03)
for x in np.arange(-58, 158, 6): ln.box(x, x + 3, -53.1, -52.9, .03, .04)
tw, tr_ = Part('街並み_壁', M_WHT, C_G), Part('街並み_窓', M_GLS, C_G)
for _ in range(420):         # 周辺の街並み(架空の簡略な箱)
    a = rng.uniform(0, 2 * math.pi); d = rng.uniform(135, 255); x, y = CX + d * math.cos(a), 10 + d * math.sin(a)
    if -66 < y < -40: continue
    w_, d_, st_ = rng.uniform(4, 8), rng.uniform(4, 7), int(rng.integers(1, 5))
    tw.box(x - w_, x + w_, y - d_, y + d_, -.1, st_ * 3.1 + .6)
    for k in range(st_): tr_.box(x - w_ * .8, x + w_ * .8, y - d_ - .05, y + d_ + .05, k * 3.1 + 1, k * 3.1 + 2.3); tr_.box(x - w_ - .05, x + w_ + .05, y - d_ * .7, y + d_ * .7, k * 3.1 + 1, k * 3.1 + 2.3)
parts += [gr, pv, asp, ln, tw, tr_]
for p in parts: p.done()

# ---------------------------------------------------------------- 植栽 (葉カード)
def cards(name, centers, size, m, up=.35):
    n = len(centers); a = rng.normal(size=(n, 3)); a[:, 2] *= .6; a /= np.linalg.norm(a, axis=1)[:, None]
    b = np.cross(a, rng.normal(size=(n, 3))); b /= np.linalg.norm(b, axis=1)[:, None]
    s = size * rng.uniform(.6, 1.3, (n, 1)); c = np.asarray(centers)
    v = np.stack([c - a * s, c + b * s * .5, c + a * s, c - b * s * .5], 1).reshape(-1, 3)
    me = bpy.data.meshes.new(name); me.from_pydata(v.tolist(), [], np.arange(4 * n).reshape(-1, 4).tolist()); me.materials.append(m); return me

def blob(n, c, r):
    d = rng.normal(size=(n, 3)); d /= np.linalg.norm(d, axis=1)[:, None]
    return np.asarray(c) + d * (rng.uniform(.55, 1, (n, 1)) ** .5) * np.asarray(r)
trees = []
for t in range(3):
    pts = [blob(1500, (rng.uniform(-2.3, 2.3), rng.uniform(-2.3, 2.3), rng.uniform(3.6, 6.0)), (1.9, 1.9, 1.2)) for _ in range(9)]
    tr = Part('幹', M_BRK, C_P); tr.beam((0, 0, 0), (.2, .1, 4), .45, .45)
    for a in range(5): tr.beam((.1, 0, 2 + a * .3), (2 * math.cos(a * 1.26), 2 * math.sin(a * 1.26), 4.6), .18, .18)
    o = tr.done(); trees.append((cards(f'樹冠{t}', np.concatenate(pts), .2, M_LEF), o.data)); bpy.data.objects.remove(o)
palm = Part('ヤシの葉', M_LEF, C_P); trunk = Part('ヤシの幹', M_BRK, C_P)
for i in range(6): trunk.beam((.03 * i * i / 3, 0, i), (.03 * (i + 1) ** 2 / 3, 0, i + 1.02), .32 - .02 * i, .32 - .02 * i)
for f in range(17):
    a = f * 2.4; el = .9 - (f % 4) * .35; p = Vector((.36, 0, 6))
    for s in range(9):
        q = p + Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el))) * .33
        palm.beam(p, q, .04, .04)
        for sd in (-1, 1):
            side = Vector((-math.sin(a), math.cos(a), 0)) * sd
            palm.beam(q, q + side * .6 * math.sin((s + 1.5) / 10.5 * math.pi) + Vector((math.cos(a), math.sin(a), 0)) * .25 + Vector((0, 0, -.22)), .09, .012)
        p = q; el -= .2
oa, ob_ = palm.done(), trunk.done(); PM = (oa.data, ob_.data); bpy.data.objects.remove(oa); bpy.data.objects.remove(ob_)
def plant(ms, x, y, s=1):
    r = random.uniform(0, 6.3)
    for me in ms:
        o = bpy.data.objects.new(me.name, me); o.location = (x, y, 0); o.scale = (s, s, s); o.rotation_euler.z = r; C_P.objects.link(o)
for x, y, s in [(66, -9, .75), (74, -10, .85), (82, -8, .75), (95, -8, 1), (100, 10, 1.1), (103, 24, 1.2), (102, 38, 1), (-9, 14, 1), (-11, 28, 1.1),
                (-9, 44, 1), (8, 53, .9), (82, 53, 1), (92, 50, 1.1), (72, 50, .7), (20, 48, .7), (60, -22, .8), (110, -20, 1.1)]:
    plant(random.choice(trees), x, y, s)
for x, y, s in [(14, -6, .9), (24, -7, 1), (33.5, -6, .85), (54, -6, 1), (62, -7, .9), (32, 36, .9), (57, 36, 1), (37, 46, .75), (52.5, 46, .8)]: plant(PM, x, y, s)
for i in range(170):          # 遠景の樹林
    a = rng.uniform(0, 2 * math.pi); d = rng.uniform(100, 200); plant(random.choice(trees), CX + d * math.cos(a), 10 + d * math.sin(a), rng.uniform(1, 1.7))
vin, bou = [], []
for x0, x1, y0, y1, z, den in green:
    n = int((x1 - x0) * (y1 - y0) * 95 * den); p = np.stack([rng.uniform(x0 - .4, x1 + .4, n), rng.uniform(y0 - .4, y1 + .6, n), z + rng.gamma(2, .12, n) - .15], 1)
    keep = np.sin(p[:, 0] * 1.1 + z) + np.cos(p[:, 1] * 1.4) + rng.normal(0, .4, n) > -.5; vin.append(p[keep])
    k = n // 4; e = np.stack([rng.uniform(x0, x1, k), np.full(k, y1 + .5) + rng.normal(0, .15, k), z - rng.gamma(1.5, .3, k)], 1); (bou if den > .5 else vin).append(e)
for i in range(N - 1):       # 花壇の低木
    if i != 4: vin.append(blob(900, (i * PITCH + 6, -2.6 - 1.2, .5), (2.6, .7, .6)))
for nme, L_, m in (('つる植物', vin, M_LEF), ('ブーゲンビリア', bou, M_BOU)):
    C_P.objects.link(bpy.data.objects.new(nme, cards(nme, np.concatenate(L_), .13, m)))
# 芝の葉
n = 160000; gx, gy = rng.uniform(5, 85, n), rng.uniform(46, 76, n)
ok = (np.abs(gx - CX) > 3.6) | (gy > 62); gx, gy = gx[ok], gy[ok]; n = len(gx); h = rng.uniform(.03, .09, n); a = rng.uniform(0, 6.3, n)
v = np.stack([np.stack([gx - .015 * np.cos(a), gy - .015 * np.sin(a), 0 * h], 1), np.stack([gx + .015 * np.cos(a), gy + .015 * np.sin(a), 0 * h], 1),
              np.stack([gx + rng.normal(0, .05, n), gy + rng.normal(0, .05, n), h], 1)], 1).reshape(-1, 3)
me = bpy.data.meshes.new('芝の葉'); me.from_pydata(v.tolist(), [], np.arange(3 * n).reshape(-1, 3).tolist()); me.materials.append(M_GRS); C_P.objects.link(bpy.data.objects.new('芝の葉', me))
# 遠くの山
vs, fs, K = [], [], 120
for j in range(6):
    for i in range(K):
        a = 2 * math.pi * i / K; d = 260 + j * 45
        hh = (22 + 16 * math.sin(a * 3 + 1) + 9 * math.sin(a * 7) + 5 * math.sin(a * 17 + j)) * math.sin(math.pi * j / 5) * 1.3
        vs.append((CX + d * math.cos(a), d * math.sin(a), hh - 1))
for j in range(5):
    for i in range(K): fs.append((j * K + i, j * K + (i + 1) % K, (j + 1) * K + (i + 1) % K, (j + 1) * K + i))
me = bpy.data.meshes.new('山'); me.from_pydata(vs, [], fs); me.materials.append(M_MTN)
for p in me.polygons: p.use_smooth = True
C_G.objects.link(bpy.data.objects.new('山', me))

# ---------------------------------------------------------------- 光・カメラ
w = bpy.data.worlds.new('空'); scene.world = w; w.use_nodes = True; nt = w.node_tree
bg = next(n for n in nt.nodes if n.type == 'BACKGROUND')
tc = nt.nodes.new('ShaderNodeTexCoord'); sp = nt.nodes.new('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'], sp.inputs[0])
ra = nt.nodes.new('ShaderNodeValToRGB'); nt.links.new(sp.outputs[2], ra.inputs['Fac'])
ra.color_ramp.elements[0].color = (.62, .76, .9, 1); ra.color_ramp.elements[1].color = (.07, .2, .52, 1); ra.color_ramp.elements[1].position = .7
mp = nt.nodes.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 3.2); nt.links.new(tc.outputs['Generated'], mp.inputs[0])
cn = nt.nodes.new('ShaderNodeTexNoise'); cn.inputs['Scale'].default_value = 2.4; cn.inputs['Detail'].default_value = 9; nt.links.new(mp.outputs[0], cn.inputs['Vector'])
cr = nt.nodes.new('ShaderNodeValToRGB'); cr.color_ramp.elements[0].position = .5; cr.color_ramp.elements[1].position = .72; nt.links.new(cn.outputs['Fac'], cr.inputs['Fac'])
mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'; cs = [s for s in mx.inputs if s.type == 'RGBA']; cs[1].default_value = (1, 1, 1, 1)
nt.links.new(cr.outputs['Color'], mx.inputs[0]); nt.links.new(ra.outputs['Color'], cs[0])
nt.links.new(next(s for s in mx.outputs if s.type == 'RGBA'), bg.inputs['Color']); bg.inputs['Strength'].default_value = 1.0
sun = bpy.data.lights.new('太陽', 'SUN'); sun.energy = 4.8; sun.angle = .01; sun.color = (1, .94, .85)
so = bpy.data.objects.new('太陽', sun); C_X.objects.link(so); so.rotation_euler = (Vector((62, 9, -58))).to_track_quat('-Z', 'Y').to_euler()

def cam(name, loc, tgt, lens):
    c = bpy.data.cameras.new(name); c.lens = lens; c.clip_end = 2000; o = bpy.data.objects.new(name, c); C_X.objects.link(o)
    o.location = loc; o.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler(); return o
scene.camera = cam('1_南面', (6, -33, 4.2), (39, 0, 6.0), 25)
cam('2_北側広場', (52, 74, 2.6), (36, 24, 6.0), 26)
cam('3_上空', (-26, 98, 58), (45, 16, 0), 34)
cam('4_シーサー', (6.5, -9.5, 7.2), (14, 0, 8.6), 32)
cam('5_写真と同じ角度', (-7, -13, 11.5), (22, 0, 6.6), 26)

scene.render.engine = 'CYCLES'; scene.cycles.samples = 128; scene.cycles.use_denoising = True
scene.cycles.max_bounces = 5; scene.view_settings.exposure = .4; scene.view_settings.view_transform = 'AgX'
try: scene.view_settings.look = 'AgX - Medium High Contrast'
except Exception as e: print('look:', e)
scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
scene.unit_settings.system = 'METRIC'
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'nago_city_hall.blend'), compress=True)
print('SHISA', cnt, 'FACES', sum(len(o.data.polygons) for o in scene.objects if o.type == 'MESH'))
