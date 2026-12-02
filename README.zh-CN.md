# vinyl-turntable-mv（Blender 微缩黑胶唱片机 MV 开源 Skill）

[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-2ea44f?style=flat-square)](https://agentskills.io)
[![Blender](https://img.shields.io/badge/Blender-5.3%20%7C%204.x-EA7600?style=flat-square&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

[English](README.md) | **简体中文**

一套面向 AI Agent 与创作者的开源 [Agent Skill](https://agentskills.io) 与 Blender 程序化建模工具库，专门用于制作**首尾像素级无缝闭环的 3D 微缩黑胶唱片机音乐短片（MV）**——现已升级至 **v2.0（大戏院多机位旗舰版）**，融合两套完整交付的 Cycles OptiX 实战管线：经典胡桃木黄铜黑胶唱机（68 秒 / 2,040 帧）与 **80 年代复古大戏院 8 机位多幕微缩舞台系列**（100 秒 / 3,000 帧真 2K30、三幕动态转场与三频段节拍律动灯光）。

只需给 Agent 一首无损歌曲（`.wav`）、歌词与视觉主题，即可一键复用完整工业化管线：音频节拍 / 3 频段能量 / 逐字起音解析、严格防穿模的程序化黑胶与大戏院母机硬件、8 机位零动态模糊拖影切镜、原生 C++ `AVERAGE` 3D 噪波场消融、真实 WAV 16 段硬件 VU 电平表烘焙、双光棚拍 Lookdev 质检、微批次防回收云端 GPU 农场调度、带柔光压暗条的同步字幕 BT.709 母版封装，以及标准 `4:3` / `3:4` 社交封面生成。

![v2.0 大戏院旗舰版真 2K 单帧主视觉：垂降双层水晶吊灯探戈双人舞与 35mm 双盘放映唱机（2560x1440 Cycles OptiX + AgX）](assets/showcase/cinema_hero_2k.jpg)

> *上图（**真 2K 旗舰主视觉 · `2560×1440` Cycles OptiX + AgX**）：双层旋转水晶吊灯垂降、探戈双人舞、玫瑰金丝带、35mm 双盘放映机与跑马灯拱顶——原生 2K 渲染并经 `export_promo_2k.py` 导出为商业宣传级轻量渐进式 JPEG（零真人肖像、零版权贴图）。*

![v2.0 大戏院旗舰版 4 机位展示：大戏院拱顶唱机主视、海棠折门与三角钢琴、水晶吊灯双人舞丝带、54° 高空摇臂舞池](assets/showcase/cinema_edition_2x2.jpg)

> *上图（**v2.0 8 机位导演剪辑版 · `2560×1440` 四宫格**）：Cycles OptiX + AgX 多机位实机渲染（大戏院拱顶唱机闭环锚点 → 推开海棠玻璃折门与三角钢琴 → 垂降双层水晶吊灯双人舞 → 54° 高空摇臂万花舞池），全套灯箱与黑胶封套均为复古 Art Deco 程序化脱敏贴图。*

![4 款 80 年代港风异形唱机棚拍：转角老唐楼、复古大戏院、维港天星小轮、港风不对称霓虹叠机](assets/showcase/turntables_4styles_2x2.jpg)

> *上图（**4 款复古港风异形唱机 · `2560×1440` 四宫格**）：转角圆弧老唐楼（骑楼+天台水箱+鱼骨天线）、80 年代大戏院、维港天星小轮船体、港风不对称霓虹叠机（Cycles OptiX 高精棚拍，零肖像）。*

![4 套 16:9 电影大世界与盘心微缩舞台：花样年华雨巷包厢、银盐暗房瞳孔光城、维港夜渡烟火露台、午夜红丝绒爵士舞厅](assets/showcase/worlds_4scenes_2x2.jpg)

> *上图（**4 套 16:9 电影大世界与微缩舞台 · `2560×1440` 四宫格**）：花样年华雨巷红门、银盐胶片暗房机械光圈、维港夜渡天星烟火露台、午夜红丝绒爵士水晶舞厅。*

![纯程序化棚拍效果：夜景主视、VU 与面板微距、中性光几何微槽质检、10 球 AgX 材质校准阵](assets/showcase/hero_showcase_2x2.jpg)

> *上图（**v1 经典版 · `2560×1440` 四宫格**）：直接由仓库内置 `lookdev_studio.py` 100% 纯程序化 Cycles AgX 渲染直出（月夜主视 → 前面板 VU 与铭牌微距 → 中性光几何与黑胶微槽质检 → 10 种材质球校准阵）。*

---

## 安装 Skill

```bash
npx skills add XxSuy1/vinyl-turntable-mv
```

或直接将 `skills/vinyl-turntable-mv/` 复制到你的 Agent 技能目录（`.agents/skills/`、`.claude/skills/`、`~/.gemini/config/skills/` 等），兼容所有遵循 [Agent Skills](https://agentskills.io) 规范的工具（Antigravity、Claude Code、Codex、Cursor、Gemini CLI、OpenCode）。

### 安装后可直接这样向 Agent 提问

- *「帮我把 `song.wav` 做成一首 60 秒首尾闭环的 Blender 微缩黑胶唱片机 MV：盘面里是深夜东京爵士小馆，胡桃木+黄铜底座，前面板配真实 WAV 16 格 VU 电平表。」*
- *「用 Blender 5.3 程序化生成一台赛博霓虹黑胶唱片机，带真凹陷盘井、各向异性黑胶微槽和精准落针 IK 唱臂，并用 `track.wav` 烘焙 VU 跳动。」*
- *「对唱片机硬件跑一遍中性光+月夜双光 Lookdev 棚拍质检，然后打包成可上传 Linux 云端 GPU 渲染的压缩 `.blend`。」*

---

## 开箱即用快速体验（零外部贴图依赖）

一行命令直接生成带完整绑定、3 秒落针仪式、整数圈黑胶旋转、夜景布光和（可选）真实 WAV 电平表的起点工程：

```bash
blender -b --python skills/vinyl-turntable-mv/assets/templates/turntable_kit/starter_scene.py -- \
  --out ./starter_turntable.blend \
  --title "MIDNIGHT GROOVE" \
  --watermark "STUDIO" \
  --frames 300 --fps 30 \
  --wav ./your_song.wav \
  --render-preview ./starter_preview.png
```

![纯程序化开箱起点场景直出渲染效果](assets/showcase/starter_kit_preview.jpg)

> *上图：直接由 `starter_scene.py` 100% 纯程序化 Cycles 着色器直出——无需任何外部贴图、外部字体或第三方模型。*

### v2.0 大戏院 8 机位旗舰版快速上手（零外部贴图）

一行命令生成带 8 组平衡机位、三幕变形舞台（爵士卡座 → 推开海棠玻璃折门与三角钢琴 → 垂降双层水晶吊灯双人舞与探戈丝带）、3D 噪波场消融转场与三频段节拍律动灯光的大戏院黑胶工程：

```bash
# 1. 可选：从无损 WAV 提取 30 fps 三频段能量（低/中/高频+人声+起音）与拍点 JSON
python skills/vinyl-turntable-mv/scripts/extract_3band_energy.py song.wav --out-dir ./step0 --fps 30

# 2. 生成 8 机位大戏院工程 + 可选 2x2 Cycles AgX 多机位展示图
blender -b --python skills/vinyl-turntable-mv/assets/templates/cinema_kit/cinema_stage_jazz.py -- \
  --out ./cinema_jazz_8cam.blend \
  --title "MIDNIGHT JAZZ" --watermark "STUDIO" \
  --frames 600 --fps 30 \
  --energy ./step0/energy_30fps.json --beats ./step0/beats.json \
  --render-showcase ./cinema_showcase_2x2.jpg --samples 48

# 2b. 或者一键生成任意 1 款港风异形唱机（tonglau/cinema/ferry/boombox）或 4 套大世界场景（rainy_alley/darkroom/harbour/jazz）
blender -b --python skills/vinyl-turntable-mv/assets/templates/cinema_kit/retro_turntables_4styles.py -- \
  --style tonglau --out ./tonglau_turntable.blend --render-preview ./tonglau.png

blender -b --python skills/vinyl-turntable-mv/assets/templates/cinema_kit/cinema_worlds_4scenes.py -- \
  --world harbour --out ./world_harbour.blend --render-preview ./harbour.png

# 3. 串行锁微批次云端 GPU 农场渲染（<=120 帧微批、后台重叠下载 0s 空等、自动停卡核验零计费）
python skills/vinyl-turntable-mv/scripts/cloud_microbatch_farm.py \
  --blend ./05_cloud.blend --out-dir ./frames_2k \
  --start 1 --end 3000 --res 2560x1440 --samples 64 --gpu G4 --workers 2 --batch-size 120

# 4. 一键封装 Clean/Master/Share 三档 BT.709 成片（同步 ASS 字幕 + 余弦柔光压暗条 + 12 帧终审图）
python skills/vinyl-turntable-mv/scripts/master_with_subtitles.py \
  --frames ./frames_2k --start 1 --end 3000 --fps 30 \
  --audio ./song_master.wav --srt ./lyrics_synced.srt --sub-offset -1.14 \
  --slug midnight_jazz_2K30 --out-dir ./deliverables

# 5. 直出标准 4:3 横版（1920x1440）与 3:4 竖版（1242x1656）无损社交封面
python skills/vinyl-turntable-mv/scripts/make_social_covers.py \
  --hero ./frames_2k/f2220.png \
  --strip ./frames_2k/f0870.png ./frames_2k/f1560.png ./frames_2k/f2640.png \
  --strip-labels "Ⅰ 爵士舞厅" "Ⅱ 海棠折门" "Ⅲ 水晶穹顶" \
  --artist "歌手名" --song-line1 "第一行歌名" --song-line2 "第二行歌名" \
  --tagline "3D微缩黑胶舞台" --badge "8机位旗舰版" \
  --out-dir ./deliverables/covers --include-9x16
```

### 独立运行音频分析与渲染工具链

```bash
# 1. 提取歌曲 BPM、逐拍点、4 拍小节强拍相位与每小节响度 (dB)
python skills/vinyl-turntable-mv/scripts/analyze_beats.py song.wav step0/beats.json

# 2. 中置人声粗分离 + 谱通量 DP 逐字起音对齐（可输出「嗒」声试听检验轨）
python skills/vinyl-turntable-mv/scripts/align_char_onsets.py song.wav lyrics.srt step0/char_onsets.json \
  --click-out step0/onsets_check.wav

# 3. 纯 Python 标准库（零 pip 依赖）分析并打印 16 格硬件 VU 电平弹道
python skills/vinyl-turntable-mv/scripts/vu_meter_baker.py song.wav --frame-start 1 --frame-end 900 --fps 30

# 4. 后台运行双光 Lookdev 棚拍质检（材质球阵 + 夜景/中性光唱片机）
blender -b --python skills/vinyl-turntable-mv/assets/templates/turntable_kit/lookdev_studio.py -- \
  --target all --out ./lookdev_qa --samples 48

# 5. 一键打包全部贴图/字体、剔除 VSE 音轨并压缩保存 Linux 云端渲染工程
blender -b ./04_anim_full.blend --python skills/vinyl-turntable-mv/scripts/pack_for_cloud.py -- \
  --out ./05_cloud.blend --report ./pack_report.json

# 6. 先跑 3 帧探路（--probe），确认无误再跑断点续渲 OptiX + OIDN GPU 批量出图
blender -b ./05_cloud.blend --python skills/vinyl-turntable-mv/scripts/render_batch_optix.py -- \
  --start 1 --end 300 --out ./frames --samples 96 --res 1920x1080 --probe

# 7. FFmpeg BT.709 精准对齐音画混流 + ffprobe 自动校验帧数与音画漂移
python skills/vinyl-turntable-mv/scripts/mux_master_mp4.py \
  --frames ./frames --start 1 --end 300 --fps 30 \
  --audio ./song.wav --out ./master_1080p30.mp4 --crf 12
```

---

## 核心工程沉淀

1. **严密的空间坐标与防碰撞契约**：`3.00 × 2.48` 阶梯大漆底座（四足精准落桌 `z = -0.470`，顶板 `z = -0.050`）、真凹陷唱盘井（`r = 1.052`）、72 颗立体频闪点青铜转盘缘（`r = 1.000..1.045`）、齐平黑胶舞台面（`Z0 = 0.000`）、可选八方外圈转台（`r = 0.970..1.300`），右前所有旋钮/拨杆/推子严格约束在 `sqrt(x² + y²) > 1.38`，零穿模零干涉。
2. **解耦双轴万向唱臂 + 精准落针逆解（IK）**：将 Z 轴偏航（`Yaw`）与 Y 轴俯仰（`Lift`）解耦到嵌套 Empty 枢轴，由 `p_tip_local = R_y(-pitch_play) @ (arm_l, 0, dz)` 反解蓝宝石针尖局部坐标，彻底杜绝万向节歪斜，确保针尖零误差吻落黑胶唱纹（`z = 0.004`）。
3. **物理级各向异性微槽黑胶着色器**：利用 `ShaderNodeTangent(RADIAL, Z)` 在 Cycles 下呈现真实黑胶双扇形高光，叠加 1D 径向噪声音轨密度带、光滑静音曲间隔离环与高频同心微槽凹凸，100% 纯程序化零贴图。
4. **零依赖双频硬件 VU 电平表烘焙器**：纯 Python 标准库（`wave + struct + math`）直跑于 Blender 内置 Python；内置 180 Hz 二阶低通提鼓点 + 软拐点模拟压缩 + p08/p82 自适应标定 + 快起缓落弹道（`0.72 / 0.28`）+ 4 帧衰减峰值保持 + `foreach_set` 极速写入 Blender 5.x Layered Action。
5. **8 机位零拖影切镜 + 3D 噪波消融 + 三频段节拍灯光（v2.0）**：用 8 个独立机位对象绑定 `scene.timeline_markers` 彻底消除 Cycles 动态模糊切镜拉丝；用原生 C++ `AVERAGE` 驱动 3D 球面 Perlin 噪波场完成三幕无缝消融（无需 `--enable-autoexec`）；按低/中/高频驱动拱顶跑马灯、双色霓虹、冷暖轮廓光与水晶棱镜律动，同时恒定锁定前补光确保抗洗白灯箱（`Base Color 0.008` / `Gamma 1.60` / `Fresnel*0.08` 玻璃）在 `AgX + Fog Glow` 下锐利不泛白。
6. **微批次防回收云端农场与全套交付工具链（v2.0）**：`cloud_microbatch_farm.py` 强制串行会话锁、`≤120` 帧微批重叠下载 `0s` 空等、断连自动重排与 `Active assignments: 0` 停卡零计费核验；配套 `master_with_subtitles.py`（余弦柔光压暗条 + 12 帧终审图 + 首尾 `MAD/PSNR` 闭环审计）与 `make_social_covers.py`（标准 `4:3` 横版与 `3:4` 巨字歌名竖版封面）。
7. **Blender 5.x 实战避坑固化**：全面兼容 Layered Actions（`layers -> strips -> channelbags -> fcurves`）、Blender 5.3 `CompositorNodeGlare` 新节点接口、`scene.render.use_persistent_data = True`、Linux 容器零报错的 `OPENIMAGEDENOISE` GPU 降噪与 FFmpeg 9+ `-fps_mode passthrough`。

---

## 仓库目录结构

```text
vinyl-turntable-mv/
├── README.md                        # 英文主文档
├── README.zh-CN.md                  # 中文说明文档
├── LICENSE                          # MIT 开源协议
├── assets/showcase/                 # 100% 纯程序化 Cycles AgX 展示图（v1 & v2）
├── skills/vinyl-turntable-mv/
│   ├── SKILL.md                     # Agent Skill 核心入口与 7 步 SOP
│   ├── references/                  # 按需加载的 5 份深度技术手册
│   │   ├── coordinate-and-hardware-spec.md
│   │   ├── stage-and-animation-playbook.md
│   │   ├── lookdev-and-materials.md
│   │   ├── render-and-delivery-pipeline.md
│   │   └── cinema-multicam-and-cloud-farm.md
│   ├── scripts/                     # 独立命令行工具脚本
│   │   ├── analyze_beats.py
│   │   ├── extract_3band_energy.py
│   │   ├── align_char_onsets.py
│   │   ├── vu_meter_baker.py
│   │   ├── pack_for_cloud.py
│   │   ├── render_batch_optix.py
│   │   ├── cloud_microbatch_farm.py
│   │   ├── mux_master_mp4.py
│   │   ├── master_with_subtitles.py
│   │   ├── make_social_covers.py
│   │   ├── export_promo_2k.py
│   │   └── colab_render.sh
│   └── assets/templates/
│       ├── turntable_kit/           # 经典 v1 参数化唱片机硬件与双光棚拍套件
│       │   ├── __init__.py
│       │   ├── primitives.py
│       │   ├── turntable_hardware.py
│       │   ├── anim_helpers.py
│       │   ├── lookdev_studio.py
│       │   └── starter_scene.py
│       ├── cinema_kit/              # 旗舰 v2 4 款异形唱机 + 4 套世界场景 + 8 机位舞台套件
│       │   ├── __init__.py
│       │   ├── cinema_audio_driver.py
│       │   ├── cinema_turntable.py
│       │   ├── retro_turntables_4styles.py
│       │   ├── cinema_worlds_4scenes.py
│       │   └── cinema_stage_jazz.py
│       └── project_layout/
│           └── timeline_schema.json
└── tests/
    └── test_skill_kit.py            # 自动化单元测试 + 语法检查 + 链接与隐私脱敏扫描
```

---

## 运行自检测试

```bash
python tests/test_skill_kit.py
```

自动校验：VU 电平表算法在合成节拍 WAV 上的响应曲线、节拍检测精度、全部 Python 文件语法 AST、`SKILL.md` Frontmatter 与相对链接完整性，以及零私有路径/内网 IP/个人邮箱泄漏。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
