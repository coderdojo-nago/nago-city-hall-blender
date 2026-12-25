# 名護市庁舎 Blender モデル

沖縄県名護市の名護市庁舎(1981年竣工、設計: 象設計集団+アトリエ・モビル)を Blender で再現した3Dモデルです。
AI の Claude(Claude Code)に日本語で頼み、Claude が書いた Python コードで組み立てています。

![空から見た全景](images/aerial_south.jpg)

| アサギテラス | 格子屋根の下 |
|---|---|
| ![](images/asagi_terrace.jpg) | ![](images/under_lattice.jpg) |

| 夕景 | 夜景(照明は演出です) |
|---|---|
| ![](images/sunset.jpg) | ![](images/night.jpg) |

| 白模型風 | 花と柱 |
|---|---|
| ![](images/white_model.jpg) | ![](images/flowers.jpg) |

| 見上げ | 真上 |
|---|---|
| ![](images/look_up.jpg) | ![](images/top_view.jpg) |

動画(61秒・音なし): [nago_city_hall.mp4](nago_city_hall.mp4)

できあがったモデル(`nago_real.blend`)と高画質の動画は [Releases](https://github.com/coderdojo-nago/nago-city-hall-blender/releases) からダウンロードできます。

## 使い方

Blender 5.2 で動作を確認しています。`blender` は、お使いの環境の Blender の場所に読み替えてください
(Mac の例: `/Applications/Blender.app/Contents/MacOS/Blender`)。

モデルを作る(`nago_real.blend` ができます):

```bash
blender -b --factory-startup --python build_real.py
```

静止画を描画する(出力先・幅・サンプル数):

```bash
blender -b nago_real.blend --python render.py -- stills 1280 64
```

夕景・夜景・白模型風などの静止画を描画する(出力先・幅・サンプル数。Mac の GPU(Metal)用の設定です):

```bash
blender -b nago_real.blend --python stills_x.py -- stills 1920 80
```

動画のコマを描画し、MP4 にまとめる(動画の描画は Mac の GPU(Metal)用の設定です):

```bash
blender -b nago_real.blend --python movie_real.py -- frames 1280 20 all
blender -b --factory-startup --python assemble_real.py -- frames nago_city_hall.mp4
```

## ファイル

- `build_real.py`: モデル本体を作るコード
- `build_nago.py`: 最初の版のコード。材質や植栽の部品を `build_real.py` が読み込むので必要です
- `movie_real.py` / `assemble_real.py`: 動画のカメラワークと、MP4 へのまとめ
- `render.py`: 静止画の描画
- `stills_x.py`: 夕景・夜景・白模型風など、雰囲気を変えた静止画の描画

## 実物との違い

- 階ごとの高さや細かい寸法は、図面の画像や写真から読み取った推定です
- スロープを上った先の入口扉は、位置も形も推定です
- 周りの街並みと山は架空で、木の位置もおおよそです
- 北東の増築棟は簡略化し、西側の別館と室内は作っていません

個人・団体による再現で、名護市の公式データではありません。
