# 冬日水墨破墨 · 3D 动画全代码工程 (Blender 5.2.2 LTS)

完全由 **Python + Blender 5.2.2 LTS（EEVEE）+ 程序化着色器 + 音乐自动卡点** 驱动生成的 15 秒 / 16:9 / 1920×1080 / 30fps 冬日水墨重彩 3D 动画项目。包含从 v1 到 v4 的完整迭代代码、音频合成与节拍表、可编辑 `.blend` 工程、关键帧预览与自动化质检脚本。

## 成片与版本演进

| 版本 | 视频 / 工程 | 核心特色 |
| :--- | :--- | :--- |
| **v1（初版）** | `output/winter_ink_1080p.mp4` (`13.4 MB`) / `winter_ink_scene.blend` | 水墨宣纸雪谷 → 孤舟破墨扩散 → 暖光木屋 → 极光雪暴 |
| **v2（穿越机版）** | `winter_epic_v2.blend` / `scripts/build_winter_epic.py` | 134 BPM 强节奏鼓点、240m 峡谷、7 点流金炸开、穿石拱门、书桌画卷反转 |
| **v3（重彩颗粒版）** | `v3_swarm/winter_swarm_v3.blend` *(MP4 139.64 MB 超过 GitHub 100MB 限制，未入库)* | 142 BPM 国风电音/大鼓、重彩岩彩颗粒、木刻焦墨、双层流金飞沫冲击波 |
| **v4（终版 · 水墨全景多镜头）** | `output/winter_v4_inkwash_1080p.mp4` (`26.67 MB`) / `v3_swarm/winter_swarm_v4.blend` | 颗粒感柔化至 24%、湿墨晕染（淡墨/中墨/浓墨 + 水渍晕边）、8 大矿物重彩、567 个景物、满天云层远山、**9 镜头硬切卡点** |

> **说明**：`v3_swarm/frames/` 与 `v3_swarm/frames_v4/` 中的 1080P 无损 PNG 序列帧（合计约 5.4 GB）已通过 `.gitignore` 排除，可通过下方命令一键重新渲染。

## v4 预览图

| F15 高空水墨全景 | F70 宝塔环绕 | F110 白鹤与瀑布 |
| :---: | :---: | :---: |
| ![F15](v3_swarm/previews_v4/01_high_panorama_f015.png) | ![F70](v3_swarm/previews_v4/02_pagoda_orbit_f070.png) | ![F110](v3_swarm/previews_v4/03_cranes_waterfall_f110.png) |

| F200 大峡谷全景 | F255 高潮重彩俯冲 | F436 书桌画卷反转 |
| :---: | :---: | :---: |
| ![F200](v3_swarm/previews_v4/04_grand_valley_panorama_f200.png) | ![F255](v3_swarm/previews_v4/05_climax_explosion_f255.png) | ![F436](v3_swarm/previews_v4/06_desk_scroll_finale_f436.png) |

## v4 九镜头硬切分镜表（同步 142 BPM `beats_v3.json`）

| 镜头 | 帧区间 | 切点 | 焦段 | 运镜与核心画面 |
| :--- | :--- | :--- | :--- | :--- |
| 1 | `F1–31` | 开场 | `14.5→15.5mm` | 高空俯瞰水墨山河全景，墨滴坠落 |
| 2 | `F32–62` | `F32` 硬切 | `17.5mm` | 墨滴入冰炸开，贴水面高速 FPV |
| 3 | `F63–94` | `F63` 硬切 | `16.0→17.4mm` | 78° 环绕崖边朱红宝塔与红梅/红枫 |
| 4 | `F95–126` | `F95` 硬切 | `16.6→17.8mm` | 侧跟 14 只振翅白鹤，前景悬崖瀑布 |
| 5 | `F127–151` | `F127` 硬切 | `16.8→18.2mm` | 侧倾 FPV 扎穿雪石拱门与朱红拱桥 |
| 6a | `F152–183` | `F152` 硬切 | `16.0→14.8mm` | 从帆船、竹林、银杏低位大摇臂拉升 |
| 6b | `F184–214` | `F184` 硬切 | `14.5→15.5mm` | 高位大峡谷 S 弯全景，俯览满谷重彩 |
| 7 | `F215–278` | `F215` 硬切 | `16.5→18.0mm` | 高潮俯冲 + `F241` 变焦冲击 + 压弯拉起 |
| 8 | `F279–348` | `F279` 硬切 | `17.0→20.5mm` | 仰冲冬日烈日，衔接 4D 流金日冕转场 |
| 9 | `F349–450` | `F349` 硬切 | `27.5→30.0mm` | 胡桃木书桌立体卷轴画大反转 |

## 目录结构

```text
Blender_Winter_Ink/
├── audio/                         # v1 / v2 音频与节拍表 (beats.json, epic_beats.json)
├── output/                        # 成品 MP4 (v1, v4)
├── previews/                      # v1 预览图
├── previews_v2/                   # v2 预览图
├── scripts/                       # v1 / v2 建模、着色器、音频与一键换歌分析脚本
│   ├── analyze_music.py           # 通用音频节拍分析器 -> beats.json
│   ├── build_winter_ink.py        # v1 场景构建脚本
│   ├── build_winter_epic.py       # v2 穿越机峡谷脚本
│   ├── generate_audio_and_beats.py
│   └── generate_epic_beats.py
└── v3_swarm/                      # v3 / v4 模块化主工程
    ├── audio/                     # 142 BPM 高燃音轨与 beats_v3.json
    ├── chunks/                    # 分片渲染辅助脚本
    ├── previews_v3/               # v3 1080p 预览图
    ├── previews_v4/               # v4 1080p 六镜头预览图
    ├── assemble_and_render.py     # 总装、预览渲染与 VSE 合流脚本
    ├── generate_v3_audio.py       # 142 BPM 音轨生成器
    ├── shader_grain_module.py     # v4 水墨晕染 + 8 大矿物重彩着色器与合成器 (24 材质)
    ├── world_fpv_module.py        # v4 峡谷世界、567 物体、天空云山与 9 镜头硬切
    ├── verify_video.py            # 450 帧零重复/零静止自动化质检脚本
    ├── verify_report.json         # v3 质检报告
    ├── verify_report_v4.json      # v4 质检报告 (PASS: true)
    ├── winter_swarm_v3.blend
    └── winter_swarm_v4.blend
```

## 环境要求与复现命令

- **Blender 5.2.2 LTS**（内置 Python + NumPy 2.3.4，无需额外安装包）
- 推荐支持 EEVEE 光追的独显（本项目在 RTX 5060 8GB 上渲染验证）

将下方 `<blender.exe>` 替换为你本机的 Blender 路径：

```powershell
# 1. 重新生成 142 BPM 音轨与卡点表
& "<blender.exe>" --background --factory-startup --python v3_swarm\generate_v3_audio.py

# 2. 组装 winter_swarm_v4.blend 并渲染 6 张 1080p 关键帧预览
& "<blender.exe>" --background --factory-startup --python v3_swarm\assemble_and_render.py -- --previews

# 3. 渲染全部 450 帧 1080p PNG（单进程稳健模式，8GB 显存推荐）
& "<blender.exe>" --background v3_swarm\winter_swarm_v4.blend --python v3_swarm\assemble_and_render.py -- --chunk-setup --start 1 --end 450

# 4. VSE 无损合流 PNG 序列与音轨为 MP4
& "<blender.exe>" --background --factory-startup --python v3_swarm\assemble_and_render.py -- --mux-mp4

# 5. 运行 450 帧逐帧自动化质检
& "<blender.exe>" --background --factory-startup --python v3_swarm\verify_video.py
```

### 换用自己的背景音乐

```powershell
& "<blender.exe>" --background --factory-startup --python scripts\analyze_music.py -- your_song.wav 15.0
```

## v4 质检数据 (`verify_report_v4.json`)

- 帧数：`450 / 450` 齐全（`1920×1080`, `30 fps`）
- 静止/重复帧：`0`（最小帧间差 `2.88 / 255`，平均 `17.93 / 255`）
- 过曝白裁切比例：`0.06%`
- 音频：`142 BPM` 立体声 `AAC 192 kbps`，无削波
