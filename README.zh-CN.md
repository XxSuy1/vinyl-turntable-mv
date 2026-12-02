# vinyl-turntable-mv（Blender 微缩黑胶唱片机 MV 开源 Skill）

[![Agent Skills](https://img.shields.io/badge/Agent_Skills-Compatible-2ea44f?style=flat-square)](https://agentskills.io)
[![Blender](https://img.shields.io/badge/Blender-5.3%20%7C%204.x-EA7600?style=flat-square&logo=blender&logoColor=white)](https://www.blender.org/)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

[English](README.md) | **简体中文**

一套面向 AI Agent 与创作者的开源 [Agent Skill](https://agentskills.io) 与 Blender 程序化建模工具库，专门用于制作**一镜到底、首尾像素级无缝闭环的 3D 微缩黑胶唱片机音乐动画（MV）**——浓缩自已完整交付的 68 秒、2,040 帧 Cycles OptiX 实战项目《缘分一道桥》黑胶微缩唱机 MV。

只需给 Agent 一首无损歌曲（`.wav`）、歌词与视觉主题，即可一键复用完整的 7 步工业化管线：音频节拍与逐字起音解析、严格防穿模的参数化程序化唱片机硬件、零第三方依赖的真实 WAV 16 段硬件 VU 电平表烘焙、双光棚拍 Lookdev 质检、Blender 5.x Layered Action 动画工具库、Linux 云端自动打包、断点续渲 Cycles OptiX 渲染与 FFmpeg BT.709 母版混流。

![纯程序化棚拍效果：夜景主视、VU 与面板微距、中性光几何微槽质检、10 球 AgX 材质校准阵](assets/showcase/hero_showcase_2x2.jpg)

> *上图：直接由仓库内置 `lookdev_studio.py` 100% 纯程序化 Cycles AgX 渲染直出（月夜主视 → 前面板 VU 与铭牌微距 → 中性光几何与黑胶微槽质检 → 10 种材质球校准阵）——零外部贴图、零外部字体、零第三方素材与零真人肖像。*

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
5. **Blender 5.x 实战避坑固化**：全面兼容 Layered Actions（`layers -> strips -> channelbags -> fcurves`）、`scene.render.use_persistent_data = True`、Linux 容器零报错的 `OPENIMAGEDENOISE` GPU 降噪与 FFmpeg 9+ `-fps_mode passthrough`。

---

## 仓库目录结构

```text
vinyl-turntable-mv/
├── README.md                        # 英文主文档
├── README.zh-CN.md                  # 中文说明文档
├── LICENSE                          # MIT 开源协议
├── assets/showcase/                 # 实战参考预览图 & 纯程序化起点预览图
├── skills/vinyl-turntable-mv/
│   ├── SKILL.md                     # Agent Skill 核心入口与 7 步 SOP
│   ├── references/                  # 按需加载的 4 份深度技术手册
│   │   ├── coordinate-and-hardware-spec.md
│   │   ├── stage-and-animation-playbook.md
│   │   ├── lookdev-and-materials.md
│   │   └── render-and-delivery-pipeline.md
│   ├── scripts/                     # 独立命令行工具脚本
│   │   ├── analyze_beats.py
│   │   ├── align_char_onsets.py
│   │   ├── vu_meter_baker.py
│   │   ├── pack_for_cloud.py
│   │   ├── render_batch_optix.py
│   │   ├── mux_master_mp4.py
│   │   └── colab_render.sh
│   └── assets/templates/
│       ├── turntable_kit/           # 参数化程序化唱片机硬件与动画套件
│       │   ├── __init__.py
│       │   ├── primitives.py
│       │   ├── turntable_hardware.py
│       │   ├── anim_helpers.py
│       │   ├── lookdev_studio.py
│       │   └── starter_scene.py
│       └── project_layout/
│           └── timeline_schema.json
└── tests/
    └── test_skill_kit.py            # 自动化单元测试 + 语法检查 + 隐私/硬编码扫描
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
