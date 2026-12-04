# vinyl-turntable-mv（Blender 微缩黑胶唱片机 MV 开源 Skill 与三层模块化资产库）

[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-2ea44f?style=flat-square)](https://agentskills.io)
[![Blender](https://img.shields.io/badge/Blender-5.3%20%7C%204.x-EA7600?style=flat-square&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

[English](README.md) | **简体中文**

一套面向 AI Agent 与创作者的开源 [Agent Skill](https://agentskills.io) 与 Blender 程序化建模资产库，专门用于制作**首尾无缝闭环的 3D 微缩黑胶唱片机音乐短片（MV）**——现已重磅升级至 **v3.0（三层模块化资产库旗舰版）**！将微缩世界解耦为 **「8 款异形唱片机 × 6 款前景地台 × 6 款宏大背景」= 288 种零外部贴图自由混搭世界**，一行命令即可在 **`pbr`（科幻硬表面）/ `arcane`（厚涂油画 2渲3D）/ `cel`（GPU 原生动漫赛璐璐）** 三种画风间一键切换，同时完整保留 **v2.0 大戏院 8 机位版** 与 **v1 经典版** 全部工业化脚本。

只需给 Agent 一首无损歌曲（`.wav`）、歌词与视觉主题，即可一键复用完整管线：三层模块化零贴图资产拼装、音频节拍 / 3 频段能量 / 逐字起音解析、8 机位零拖影切镜、原生 C++ `AVERAGE` 3D 噪波场消融、真实 WAV 16 段硬件 VU 电平表烘焙、双光棚拍 Lookdev 质检、微批次防回收云端 GPU 农场调度、带柔光压暗条的同步字幕 BT.709 母版封装，以及标准 `4:3` / `3:4` 社交封面生成。

---

## v3.0 · 三层模块化资产库（`8 × 6 × 6 = 288` 种零贴图混搭世界）

![v3.0 三层合体真 2K 旗舰主视觉四宫格：行星发动机巨构（Hard-Surface PBR）、航海家星轨海湾（Arcane 2渲3D）、红楼飞檐古戏台（国风工艺）、鎏金歌剧院深渊（电影级戏剧光影）（2560x1440 Cycles AgX）](assets/showcase/v3_hero_3layer_combined.jpg)

> *上图（**v3.0 三层合体真 2K 旗舰主视觉 · `2560×1440` 四宫格 Cycles + AgX**）：四套完整三层拼装微缩世界横跨 **Hard-Surface PBR**（行星发动机巨构）、**Arcane 2渲3D**（航海家星轨海湾）、**国风工艺**（红楼飞檐古戏台）与 **电影级戏剧光影**（鎏金歌剧院深渊）。*

![v3.0 异形唱片机四宫格：极地行星发动机唱机、黄铜星轨地球仪、液氮战术棋盘 -196°C、圣堂金缮管风琴（2560x1440 Cycles AgX）](assets/showcase/v3_turntables_4up.jpg)

> *上图（**v3.0 原创异形唱片机包 · 4 款代表机型 · `2560×1440` 四宫格**）：极地行星发动机唱机（`orbital_engine`）、黄铜星轨地球仪（`brass_orrery`）、液氮战术棋盘 `-196°C`（`cryo_chess`）与圣堂金缮管风琴（`cathedral_organ`）——严格统一公制底座包络（`|X|<=0.26m, |Y|<=0.22m`，12 寸黑胶盘 `R=0.150m @ Z=+0.098m`）。*

![v3.0 模块化前景地台四宫格：赤道重工发射甲板、黑曜熔金烛台祭坛、镜花水月荷塘青瓷台、航海家复古海图皮箱桌（2560x1440 Cycles AgX）](assets/showcase/v3_stages_4up.jpg)

> *上图（**v3.0 模块化前景地台包 · 4 款代表地台 · `2560×1440` 四宫格**）：赤道重工发射甲板（`polar_mining_pit`）、黑曜熔金烛台祭坛（`obsidian_altar`）、镜花水月荷塘青瓷台（`lotus_mirror_pier`）与航海家复古海图皮箱桌（`mariner_trunk_desk`）——中央自动预留通用唱机卡槽（`|X|<=0.275m, |Y|<=0.235m`），后缘严控 `Y<=+0.42m`，8 台唱机即插即落零穿模。*

![v3.0 宏大背景世界四宫格：冰封巨构推进都市、哥特玫瑰花窗烛海、倒悬万盏水晶吊灯深渊、千灯云海秘境（2560x1440 Cycles AgX）](assets/showcase/v3_backdrops_4up.jpg)

> *上图（**v3.0 沉浸式背景世界包 · 4 款代表远景 · `2560×1440` 四宫格**）：冰封巨构推进都市（`frozen_megacity`）、哥特玫瑰花窗烛海（`gothic_rose_cathedral`）、倒悬万盏水晶吊灯深渊（Chandelier Abyss）与千灯云海秘境（`lantern_cloud_sea`）——严格布局于 `Y>=+0.58m` 远景带，贴合锁定 `#27` 35mm 主机位自带景深氛围与层级压暗。*

### v3.0 资产总览矩阵（`288` 种自由拼装 × `3` 种画风）

| 资产层级 | 数量 | 内置原创主题（100% 纯程序化，零外部贴图） |
| :--- | :---: | :--- |
| **第一层 · 异形唱片机**（`turntable_pack.py`） | **8** | `orbital_engine`（行星引擎）、`brass_orrery`（星轨浑天仪）、`cryo_chess`（冰霜棋盘）、`tramway_1987`（1987 复古电车）、`clockwork_reliquary`（哥特发条电子管）、`porcelain_pavilion`（青花玉卷亭）、`grand_opera`（红丝绒歌剧院）、`cathedral_organ`（管风琴金缮） |
| **第二层 · 前景地台**（`stage_pack.py`） | **6** | `polar_mining_pit`（极地矿坑钢台）、`rain_tram_alley`（雨夜有轨电车巷）、`obsidian_altar`（熔金黑曜石祭坛）、`lotus_mirror_pier`（黑镜荷塘亭台）、`opera_velvet_stage`（红丝绒剧院台口）、`mariner_trunk_desk`（复古航海箱桌面） |
| **第三层 · 宏大背景**（`backdrop_pack.py`） | **6** | `frozen_megacity`（冰封巨城天际线）、`neon_rain_canyon`（霓虹雨夜峡谷）、`gothic_rose_cathedral`（哥特彩窗圣堂）、`moonlit_ink_pavilion`（月夜水墨楼阁）、`sunset_lighthouse_bay`（落日灯塔海湾）、`lantern_cloud_sea`（云海天灯长夜） |
| **一键画风切换**（`--style`） | **3** | `pbr`（纯硬表面写实 + 辉光） · `arcane`（三层程序化厚涂笔触 + Blender 5.3 各向异性 Kuwahara + 克制炭笔棱线） · `cel`（Cycles 原生法线点积赛璐璐 + 菲涅尔轮廓光，零 Freestyle 瓶颈） |
| **情绪灯光预设**（`--mood`） | **4** | `warm_gold`（暖金剧场） · `cyber_cold`（冷青科幻） · `crimson_noir`（暗红黑金） · `jade_dawn`（青玉晨曦），原生搭配 Blender 5.3 Cycles Light Linking 三层光影主次分离 |

### v3.0 一行命令自由混搭上手

```bash
# 1. 查看全部 8 款唱机 × 6 款地台 × 6 款背景（共 288 种组合清单）
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- --list

# 2. 一行命令拼装并渲染任意三层世界（零外部贴图依赖）
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable brass_orrery \
  --stage mariner_trunk_desk \
  --backdrop sunset_lighthouse_bay \
  --style arcane --mood warm_gold \
  --width 1920 --height 1080 --samples 64 \
  --out ./demo_3layer.blend \
  --render ./demo_3layer.png

# 3. 自由切换科幻硬表面 PBR 或 GPU 原生动漫赛璐璐画风
blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable orbital_engine --stage polar_mining_pit --backdrop frozen_megacity \
  --style pbr --mood cyber_cold --out ./sci_fi.blend --render ./sci_fi.png

blender -b --python skills/vinyl-turntable-mv/scripts/compose_3layer_scene.py -- \
  --turntable porcelain_pavilion --stage lotus_mirror_pier --backdrop moonlit_ink_pavilion \
  --style cel --mood jade_dawn --out ./cel_pavilion.blend --render ./cel_pavilion.png
```

完整空间坐标契约与 CLI 参数手册详见：[skills/vinyl-turntable-mv/references/modular_3layer_assets.md](skills/vinyl-turntable-mv/references/modular_3layer_assets.md)。

---

## 安装 Skill

```bash
npx skills add XxSuy1/vinyl-turntable-mv
```

或直接将 `skills/vinyl-turntable-mv/` 复制到你的 Agent 技能目录（`.agents/skills/`、`.claude/skills/`、`~/.gemini/config/skills/` 等），兼容所有遵循 [Agent Skills](https://agentskills.io) 规范的工具（Antigravity、Claude Code、Codex、Cursor、Gemini CLI、OpenCode）。

### 安装后可直接这样向 Agent 提问

- *「用 v3.0 三层模块化资产库，把 `brass_orrery` 唱机 + `mariner_trunk_desk` 地台 + `sunset_lighthouse_bay` 背景拼成一套 `arcane` 油画风场景并渲染一张 2K 预览图。」*
- *「帮我把 `song.wav` 做成一首 60 秒首尾闭环的 Blender 微缩黑胶唱片机 MV：盘面里是深夜东京爵士小馆，胡桃木+黄铜底座，前面板配真实 WAV 16 格 VU 电平表。」*
- *「用 Blender 5.3 程序化生成一台赛博霓虹黑胶唱片机，带真凹陷盘井、各向异性黑胶微槽和精准落针 IK 唱臂，并用 `track.wav` 烘焙 VU 跳动。」*
- *「对唱片机硬件跑一遍中性光+月夜双光 Lookdev 棚拍质检，然后打包成可上传 Linux 云端 GPU 渲染的压缩 `.blend`。」*

---

## v2.0 大戏院多机位旗舰版 & v1 经典版（完整保留）

![v2.0 大戏院旗舰版真 2K 单帧主视觉：垂降双层水晶吊灯探戈双人舞与 35mm 双盘放映唱机（2560x1440 Cycles OptiX + AgX）](assets/showcase/cinema_hero_2k.jpg)

> *上图（**v2.0 真 2K 旗舰主视觉 · `2560×1440` Cycles OptiX + AgX**）：双层旋转水晶吊灯垂降、探戈双人舞、玫瑰金丝带、35mm 双盘放映机与跑马灯拱顶——原生 2K 渲染并经 `export_promo_2k.py` 导出为商业宣传级轻量渐进式 JPEG（零真人肖像、零版权贴图）。*

![v2.0 大戏院旗舰版 4 机位展示：大戏院拱顶唱机主视、海棠折门与三角钢琴、水晶吊灯双人舞丝带、54° 高空摇臂舞池](assets/showcase/cinema_edition_2x2.jpg)

> *上图（**v2.0 8 机位导演剪辑版 · `2560×1440` 四宫格**）：Cycles OptiX + AgX 多机位实机渲染（大戏院拱顶唱机闭环锚点 → 推开海棠玻璃折门与三角钢琴 → 垂降双层水晶吊灯双人舞 → 54° 高空摇臂万花舞池），全套灯箱与黑胶封套均为复古 Art Deco 程序化脱敏贴图。*

![4 款 80 年代港风异形唱机棚拍：转角老唐楼、复古大戏院、维港天星小轮、港风不对称霓虹叠机](assets/showcase/turntables_4styles_2x2.jpg)

> *上图（**v2.0 4 款复古港风异形唱机 · `2560×1440` 四宫格**）：转角圆弧老唐楼（骑楼+天台水箱+鱼骨天线）、80 年代大戏院、维港天星小轮船体、港风不对称霓虹叠机（Cycles OptiX 高精棚拍，零肖像）。*

![4 套 16:9 电影大世界与盘心微缩舞台：花样年华雨巷包厢、银盐暗房瞳孔光城、维港夜渡烟火露台、午夜红丝绒爵士舞厅](assets/showcase/worlds_4scenes_2x2.jpg)

> *上图（**v2.0 4 套 16:9 电影大世界与微缩舞台 · `2560×1440` 四宫格**）：花样年华雨巷红门、银盐胶片暗房机械光圈、维港夜渡天星烟火露台、午夜红丝绒爵士水晶舞厅。*

![纯程序化棚拍效果：夜景主视、VU 与面板微距、中性光几何微槽质检、10 球 AgX 材质校准阵](assets/showcase/hero_showcase_2x2.jpg)

> *上图（**v1 经典版 · `2560×1440` 四宫格**）：直接由仓库内置 `lookdev_studio.py` 100% 纯程序化 Cycles AgX 渲染直出（月夜主视 → 前面板 VU 与铭牌微距 → 中性光几何与黑胶微槽质检 → 10 种材质球校准阵）。*

---

## 经典版与大戏院版开箱体验（零外部贴图依赖）

### v1 经典起点唱机工程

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

### v2.0 大戏院 8 机位旗舰版快速上手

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

1. **v3.0 三层模块化空间契约（`288` 种零穿模组合）**：严格统一公制坐标包络（唱机 `|X|<=0.26, |Y|<=0.22`；地台中央卡槽 `|X|<=0.275, |Y|<=0.235` 净空、后悬崖严控 `Y<=+0.42`；背景严格位于 `Y>=+0.58`），配合锁定 `#27` 35mm 主机位与 `pbr / arcane / cel` 三画风一键切换（含 Cycles 原生无 `ShaderToRGB` 赛璐璐与 Blender 5.3 各向异性 Kuwahara）。
2. **严密的硬件防碰撞契约与精准落针 IK（v1 经典）**：`3.00 × 2.48` 阶梯大漆底座、真凹陷唱盘井（`r = 1.052`）、72 颗频闪点青铜转盘缘、物理级各向异性微槽黑胶着色器（`ShaderNodeTangent(RADIAL, Z)`）与解耦双轴万向唱臂逆解。
3. **零依赖双频硬件 VU 电平表烘焙器**：纯 Python 标准库（`wave + struct + math`）直跑于 Blender 内置 Python，支持 180 Hz 低通提鼓点、软拐点压缩、快起缓落弹道与 Blender 5.x Layered Action 极速写入。
4. **8 机位零拖影切镜 + 3D 噪波消融 + 三频段节拍灯光（v2.0）**：用 8 个独立机位对象绑定 `scene.timeline_markers` 消除 Cycles 动态模糊切镜拉丝，用原生 C++ `AVERAGE` 驱动 3D 噪波场消融转场，并配备抗洗白铭牌/灯箱与微批次云端 GPU 农场。
5. **Blender 5.x 实战避坑固化**：全面兼容 Layered Actions、`CompositorNodeGlare` 新接口、Linux 无头环境 `compositor_device = "CPU"` 稳定防崩、`OPENIMAGEDENOISE` GPU 降噪、以及 FFmpeg 9+ `-fps_mode passthrough` 与精确 BT.709 矩阵转换。

---

## 仓库目录结构

```text
vinyl-turntable-mv/
├── README.md                        # 英文主文档
├── README.zh-CN.md                  # 中文说明文档
├── LICENSE                          # MIT 开源协议
├── assets/showcase/                 # 真 2K（2560x1440）渐进式 JPEG 展示图（v1、v2 与 v3）
├── skills/vinyl-turntable-mv/
│   ├── SKILL.md                     # Agent Skill 核心入口与 SOP
│   ├── references/                  # 按需加载的 6 份深度技术手册
│   │   ├── modular_3layer_assets.md # v3.0 三层模块化空间契约、288 组合清单与 CLI 指南
│   │   ├── coordinate-and-hardware-spec.md
│   │   ├── stage-and-animation-playbook.md
│   │   ├── lookdev-and-materials.md
│   │   ├── render-and-delivery-pipeline.md
│   │   └── cinema-multicam-and-cloud-farm.md
│   ├── scripts/                     # 独立命令行工具脚本
│   │   ├── compose_3layer_scene.py  # v3.0 8x6x6 三层模块化场景拼装 CLI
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
│       ├── modular_3layer/          # v3.0 三层模块化资产包（8 唱机 / 6 地台 / 6 背景）
│       │   ├── __init__.py
│       │   ├── stylized_kit.py
│       │   ├── turntable_pack.py
│       │   ├── stage_pack.py
│       │   └── backdrop_pack.py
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
    └── test_skill_kit.py            # 自动化单元测试 + AST 语法 + 2K 展图校验 + 隐私/版权扫描
```

---

## 运行自检测试

```bash
python tests/test_skill_kit.py
```

自动校验：v3.0 三层模块化资产包与拼装脚本 AST 语法和核心接口导出、全部 4 张 `v3_*.jpg` 真 2K 渐进式 JPEG 规格（`2560×1440`、`<= 750 KB`）、VU 电平表弹道、节拍检测精度、`SKILL.md` Frontmatter 与相对链接完整性，以及零私有路径/内网 IP/个人账号邮箱/版权歌名歌手名与动漫 IP 泄漏。

---

## 开源协议

本项目基于 [MIT License](LICENSE) 开源。
