"""連番画像をクロスフェードでつなぎ MP4 にする。
blender -b --factory-startup --python assemble_real.py -- 連番フォルダ 出力.mp4"""
import bpy, sys, os, re
src, dst, Q = (sys.argv[sys.argv.index('--') + 1:] + ['HIGH'])[:3]      # Q: HIGH=高画質 / MEDIUM=軽い版
SECS = [int(x) for x in re.findall(r"^ \('[^']+', (\d+),", open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'movie_real.py'), encoding='utf-8').read(), re.M)]      # movie_real.py の SHOTS の秒数
FPS, X = 24, 12                                     # コマ/秒, 重ねるコマ数
sc = bpy.context.scene; se = sc.sequence_editor_create(); strips = se.strips
first, at, prev = 1, 1, None
for i, sec in enumerate(SECS):
    n = sec * FPS; names = [f'f{k:04d}.png' for k in range(first, first + n)]
    miss = [x for x in names if not os.path.exists(os.path.join(src, x))]
    assert not miss, f'足りないコマ: {miss[:5]} ほか計{len(miss)}'
    s = strips.new_image(f'cut{i+1}', os.path.join(src, names[0]), channel=1 + i % 2, frame_start=at)
    for x in names[1:]: s.elements.append(x)
    s.blend_type = 'ALPHA_OVER'
    # 上のチャンネルにあるカットの不透明度を動かして重ねる
    if i % 2:
        for f, v in ((at, 0), (at + X, 1), (at + n - X, 1), (at + n, 0)):
            s.blend_alpha = v; s.keyframe_insert('blend_alpha', frame=f)
    end = at + n; first += n; at = end - X
last = end - 1
black = strips.new_effect('fade', 'COLOR', channel=5, frame_start=1, length=last); black.color = (0, 0, 0); black.blend_type = 'ALPHA_OVER'
for f, v in ((1, 1), (15, 0), (last - 20, 0), (last, 1)):
    black.blend_alpha = v; black.keyframe_insert('blend_alpha', frame=f)
sc.frame_start, sc.frame_end = 1, last
im = bpy.data.images.load(os.path.join(src, 'f0001.png')); r = sc.render
r.resolution_x, r.resolution_y = im.size; r.resolution_percentage = 100; r.fps = FPS
sc.view_settings.view_transform = 'Standard'          # 色は描画時に決めてあるのでそのまま
r.use_sequencer = True; r.filepath = os.path.abspath(dst)
if hasattr(r.image_settings, 'media_type'): r.image_settings.media_type = 'VIDEO'
r.image_settings.file_format = 'FFMPEG'; r.use_file_extension = False
r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'; r.ffmpeg.constant_rate_factor = Q; r.ffmpeg.gopsize = 24
bpy.ops.render.render(animation=True)
print('MOVIE', last, 'frames', round(last / FPS, 2), 's')
