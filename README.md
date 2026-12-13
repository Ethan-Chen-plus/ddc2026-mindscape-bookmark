# 心境书签（Embodied Mood Bookmark）

> **DDC 2026 地瓜机器人黑客松 · 具身智能赛道**  
> **团队**：Embodied+（中国科学院大学 · 展台 **A区 08**）  
> **成员**：陈可为（队长）、龙垭宇  
> **申报专项**：地瓜 RDK 具身智能应用 · **数耀量子奖（QuantSparkle Metis）**

---

## 一、项目简介与心理学机制

在面对面倾诉或直视屏幕填写心理问卷时，人往往因防备感与隐私顾虑而难以立刻放松。**「心境书签」**是一台由**地瓜 RDK**驱动七轴机械臂现场实体水墨作画的具身心理沟通终端，引入表达性艺术治疗中的**「平行注意（Parallel Attention / Third Carrier）」**机制：

- **以实体水墨作画作为沟通的「第三载体」**：观众无需直视他人或回答直白追问，只需在柔和古筝声与温柔语音陪伴下回应 **6 道温和的情境隐喻题**（行路 / 归处 / 相逢 / 观心四维情感主题，共 8 套题）。
- **即答即画、对话落幕恰好收笔**：一旁的七轴机械臂在每道画面题落选后即刻蘸墨、运笔、洗笔、吸水，在 $54.5 \times 173\text{ mm}$ 宣纸书签上同步绘就天色、植物、小生灵与地景四层东方水墨意象（33 种基础水墨元素、多种构图与种子组合）。
- **两份可触摸、可带走的实体信物**：问答结束瞬间，系统同步输出由大模型生成的**心理镜像评语 + 原创五七言绝句 + 闲章推荐**并现场打印诗笺；观众可在展台 **12 枚实体篆刻印章**中亲手落印，带走「机械臂手绘水墨书签 + 心灵镜像诗笺」。

<p align="center">
  <img src="assets/hardware_cutout.jpg" width="38%" alt="AIRBOT P7 真机作画系统" />
  <img src="assets/心境书签_易拉宝_预览.jpg" width="24%" alt="心境书签 80x200cm 展台易拉宝" />
  <img src="assets/心境书签_印章图鉴_A5_P1_预览.jpg" width="30%" alt="12 枚实体篆刻印章图鉴" />
</p>

---

## 二、零后端线上互动体验版（GitHub Pages）

> **在线体验地址（手机 / 平板 / 电脑直达）**：<https://ethan-chen-plus.github.io/ddc2026-mindscape-bookmark/>

本仓库 `docs/` 目录提供 **100% 纯静态、零后端依赖**的简体中文「心境书签」线上互动体验版，已部署至 GitHub Pages（`main` 分支 `/docs` 目录），支持在手机 4G/5G、平板或电脑浏览器直接扫码体验：

- **预渲染 33 枚高保真透明水墨图层**（`docs/layers/sky_0..7.png`、`plant_0..8.png`、`creature_0..6.png`、`ground_0..8.png`）+ 宣纸底纹（`docs/layers/paper.jpg`），答题时实时叠层水墨显影；
- **内置 58 句神经网络语音 MP3**（`docs/audio/v00..v57.mp3`）与 Web Audio 五声音阶古筝环境乐（`docs/music.js`）；
- **内置 12 枚实体篆刻印章透明原图**（`docs/seals/*.png`），成画后支持一键切换试盖 12 枚实刻印章，并可通过 HTML5 `<canvas>` 一键合成下载高清专属书签 PNG（`保存专属书签`）。

> 本地预览方式：在仓库根目录运行 `python -m http.server 8000 -d docs`，浏览器访问 `http://127.0.0.1:8000/` 即可体验。

---

## 三、系统总体架构

```mermaid
flowchart LR
  subgraph UI["交互与交付层"]
    Kiosk["平板全屏 Kiosk / 静态 Web<br/>58 句语音 + 古筝 BGM + 实时预览"]
    LLM["Claude 5.5 心理镜像诗笺<br/>评语 + 五七言绝句 + 印章推荐"]
    Printer["小米口袋打印机 + 12 枚实体篆刻印章"]
  end

  subgraph Edge["地瓜 RDK 端侧算力与调度中枢"]
    S600["RDK S600-32G<br/>BPU 视觉定位 / VLA Client"]
    Cam["双 3D 相机<br/>顶部 Orbbec Gemini 336L + 腕部相机"]
    Sched["即答即画双缓冲调度器<br/>scheduler.py + 洗笔/吸水状态机"]
  end

  subgraph Cloud["量子优化与 VLA 策略"]
    Metis["数耀量生 Metis 量子混合云<br/>961-bit QUBO 入锋保护顺笔排程"]
    VLA["π0.5 VLA 策略服务<br/>墨竹 / 红日 / 书签对准 / 蘸墨四技能"]
  end

  subgraph Robot["七轴实体绘画执行层"]
    X5["RDK X5 底层控制"]
    P7["AIRBOT P7 七轴机械臂 + G2P 夹爪<br/>Da Vinci #4 4 号圆头水彩笔"]
    Desk["12 格调色盘 + 涡旋洗笔水盆 + 双层吸水海绵 + 宣纸书签画板"]
  end

  Kiosk --> Sched
  Kiosk --> LLM --> Printer
  Cam --> S600
  S600 <--> VLA
  Sched <--> Metis
  Sched --> X5 --> P7 --> Desk
  S600 --> Sched
```

---

## 四、实测定量指标与验收结果

所有数据均来自现场真机实测、板端日志与物理仿真核验：

| 维度 | 核心指标 | 实测结果 |
| :--- | :--- | :--- |
| **地瓜 RDK S600 BPU** | `dinov2_nashp.hbm` 4 线程推理 | 平均延迟 **`2.47 ms`**，吞吐 **`1,543.41 FPS`** |
| **RDK S600 ↔ π0.5 闭环** | 端云协同四技能控制（墨竹/红日/对准/蘸墨） | Server 推理 `31.50~63.61 ms`，端到端 RTT `275.5~306.0 ms`，闭环频率 **`3.3~3.6 Hz`** |
| **π0.5 VLA 策略微调** | 399 条轨迹 / 34,434 帧，8,000 步微调 | Train Loss `0.344 → 0.003`；未见随机扰动闭环成功率 **`40.0% → 100.0%`**（单步推理 `13.23~15.46 ms`） |
| **高保真物理数字孪生** | MuJoCo 500 Hz + Isaac Sim 5.1 RTX（原厂 `AirBot_P7_URDF_V5`，757,565 三角面） | FK 对齐误差 **`< 0.54 mm`**；10-DOF 柔性毛笔 18,950 子步 **`air_ink_events = 0`**；112×112 浅水波最大波幅 `2.77 mm`；海绵最大压痕 `3.10 mm` |
| **AIRBOT P7 + G2P 真机作画** | 3 点羽化斜面标定（纵向斜率 `-0.08487`，横向补偿 `-0.024`）+ `F=20.0` 握笔 + `Z=-10.00 mm` 触底洗笔 | 零碰撞报警；完成真机书签 **B1《新月·兰·萤火·茶具》（69 笔、5 色）** 完稿与 **B2《虹·荷·游鱼·小桥》（84 笔、5 色）** 多色实画；沉淀 7 段 4K 实拍素材（62.33 GB，93 分钟） |
| **Metis 量子顺笔优化** | 961-bit QUBO + 14-bit Ising 自适应量化 | 《明月·兰·蝴蝶·茶具》（961 bit）笔间无效空移 **`-61.2%`**（`1800.4 → 698.8 mm`，省时 `31.5 s`）；《夕阳·竹·燕子·小舟》（676 bit）空移 **`-57.1%`**（`2066.9 → 886.4 mm`，省时 `33.7 s`） |
| **三层 Force-VLA 书签闭环** | 3 点力控 Z 标定 + 14-D `pi05_force_v1` + 500 Hz 混合 Z 导纳 | 未知桌面偏移 `(+4.0, -3.0, +2.2) mm` 下 **`7/7` 阶段全通过**（`over_press = 0`、`col = 0`，红日 `100.0%`、墨竹 `97.2%`） |
| **路线 A 大幅《深山藏古寺》** | Layer-2 `pi05_force_v1` 视觉蘸墨 + Layer-3a 5 点力标定 + Layer-3b 500 Hz 导纳 | 未知垫高 `+2.4 mm` + 倾斜 `(+0.008, -0.006)` + `±0.45 mm` 翘曲画板上完成 `300×225 mm` **`7,417` 笔**（`over_press = 0`、`air_ink = 0`、`max Fz = 0.985 N`、`PSNR = 20.75 dB`） |

---

## 四（续）、最新全面开源：$\pi_{0.5}$ 策略权重（Datawhale Hugging Face）、三层 Force-VLA 与路线 A 大幅演示

为方便合作团队与社区完整复现，项目现已将 **全部微调后的 $\pi_{0.5}$ 模型权重（视觉版 + 力控版）、配套推理与力控源码、以及最新明亮日光版 Isaac Sim 5.1 RTX 演示视频** 全局开源：

- **🤗 Datawhale Hugging Face 权重与 1080p 演示视频库**：<https://huggingface.co/Datawhale/mindscape-bookmark-force-vla>
  - **`pi05_ab_v2_full/`**：7-DoF 双目纯 RGB $\pi_{0.5}$ 策略权重（Step `008000`，`8.8 GB`，对应四技能书签闭环）
  - **`pi05_force_v1/`**：14-D 力觉感知 $\pi_{0.5}$ 策略权重（Step `004000`，`8.8 GB`，输入 `[j1..j7, fx..tz, contact_flag]` + 双 RGB，输出 `[q_target(7), fz_target(1)]`）
- **配套源码与评测脚本**：完整收录在本仓库 [`vla_force/`](vla_force/README.md) 目录（含 `pi05_policy_server.py`、`pi05_force_policy_server.py`、`z_plane_calibration.py`、`painting_vla_force_env.py`、`run_chained_force_vla_rollout.py` 与 `run_route_a_shenshan_force_vla.py`）。

<p align="center">
  <img src="assets/route_a_shenshan_quad_64spp.jpg" width="49%" alt="路线 A 明亮日光版 Isaac Sim 5.1 RTX 四机位《深山藏古寺》" />
  <img src="assets/route_a_shenshan_hud_final.jpg" width="49%" alt="路线 A 实时力控遥测 HUD（Fz_meas vs Fz_target & 500Hz Z-Admittance）" />
</p>
<p align="center">
  <img src="assets/force_vla_bookmark_hud_final.jpg" width="76%" alt="三层串联 Force-VLA 书签 7/7 阶段全通实时力控 HUD" />
</p>

### 最新高清演示视频（Hugging Face / GitHub Release `v2.0-force-vla` 直链）
- **路线 A《深山藏古寺》实时力控 HUD 慢速版（`49 s`，明亮日光书房，`1920×1080`）**：[Hugging Face 在线/下载](https://huggingface.co/Datawhale/mindscape-bookmark-force-vla/resolve/main/videos/isaac_route_a_shenshan_telemetry_showcase_slow_49s.mp4) · [GitHub Release 镜像](https://github.com/Ethan-Chen-plus/ddc2026-mindscape-bookmark/releases/tag/v2.0-force-vla)
- **路线 A《深山藏古寺》四机位书房慢速版（`49 s`，明亮日光，`1920×1080`）**：[Hugging Face 在线/下载](https://huggingface.co/Datawhale/mindscape-bookmark-force-vla/resolve/main/videos/isaac_route_a_shenshan_quad_4cam_slow_49s.mp4)
- **路线 A《深山藏古寺》主视角书房慢速版（`49 s`，`1280×720`）**：[Hugging Face 在线/下载](https://huggingface.co/Datawhale/mindscape-bookmark-force-vla/resolve/main/videos/isaac_route_a_shenshan_main_slow_49s.mp4)
- **三层串联 Force-VLA 书签 `7/7` 全通实时力控 HUD（`1920×1080`）**：[Hugging Face 在线/下载](https://huggingface.co/Datawhale/mindscape-bookmark-force-vla/resolve/main/videos/isaac_force_vla_telemetry_showcase.mp4)
- **三层串联 Force-VLA 书签四机位书房（`1920×1080`）**：[Hugging Face 在线/下载](https://huggingface.co/Datawhale/mindscape-bookmark-force-vla/resolve/main/videos/isaac_force_vla_quad_4cam.mp4)
- **500 Hz 大幅《深山藏古寺》四机位慢速版（`48 s`，`1920×1080`）**：[Hugging Face 在线/下载](https://huggingface.co/Datawhale/mindscape-bookmark-force-vla/resolve/main/videos/isaac_study_shenshan_quad_4cam_slow_48s.mp4)

---

## 五、数耀量生 Metis 量子混合算力使用说明（申报数耀量子奖）

详细数学推导、Ising 14-bit 位宽自适应量化与任务审计记录见 [`src/QUANTUM_USAGE_NOTE.md`](src/QUANTUM_USAGE_NOTE.md)。

1. **使用位置**：机械臂多色水墨书签的笔划顺笔走刀排程模块 [`src/quantum_optimizer.py`](src/quantum_optimizer.py)，无缝集成于实时「即答即画」调度器 [`src/scheduler.py`](src/scheduler.py) 与展台后端调试台 [`src/app/server.py`](src/app/server.py)（`/api/quantum/solve`、`/api/quantum/quota`）。
2. **使用方法**：
   - 在严格保护东方水墨三大物理不变量（由浅入深单笔零串色、植物骨架先于细部偏序、压感笔锋单向入锋不可逆约束 `|press[0] - press[-1]| >= 0.08`）的前提下，将同色批次的笔间无效空中折返距离建模为最高 **961 比特（$31 \times 31$）** 对称整数 QUBO 矩阵（超出 31 笔时自动进行 $K=26$ 空间连贯宏链聚类，形成 676 比特 QUBO）；
   - 针对 Metis 光量子机 14-bit FPGA 有符号整数硬件位宽限制（$[-8192, 8191]$），实现 Ising 域自适应等比例量化缩放（保持惩罚距离比 $A/\alpha \equiv 300\text{ mm}$ 不变）；
   - 通过 Python 标准库 TLS Keep-Alive 直连 Metis REST API，提供 `local` / `sa` / `cim_fast` / `cim_ultra` 四档分级求解与 SHA-256 缓存机制。
3. **硬件边界意识、如实对比与演进路线**：
   - **严格硬件边界定位**：基于 Metis 支持 ~999 全连接变量、14-bit 有符号整数权重（`[-8192, 8191]`）与 ~20–38 s 云端往返延迟的真实边界，本项目**不**将量子求解放入实时控制环或逐帧 VLA 推理，而是限定于**「单次求解、长期复用」**的稠密耦合 QUBO 决策；
   - **《明月·兰·蝴蝶·茶具》Original vs. Cloud SA vs. CIM Fast 如实对比**（`violet` 31 笔直接编码 **961 vars**）：Metis 相干光量子真机 `metis_cim_fast`（真实硬件 `task_id: 9b043261-df9b-49ad-b0dc-398bb047dd40`，`sample_number=10`，当前剩余配额 `90/100 Fast, 10/10 Ultra`）返回更低哈密顿能量 **`-7383`**（vs. Cloud SA `7bb4d63e-266a-47e3-b67b-83376e4d0b5b` 的 `-7327`）、端到端耗时 **`20.39 s`**（vs. Cloud SA `38.44 s`，缩短 `47.0%`）；经物理笔锋后处理后全画空移从 `1800.4 mm` 降至 **`698.8 mm`（`-61.2%`）**、主力批次降幅 **`-78.0%`**、单幅省时 **`31.5 s`**（在 ~1,000-bit 规模下如实报告对比结果，不夸大量子霸权）；
   - **《夕阳·竹·燕子·小舟》云端退火 `metis_sa`**（`sepia` 83 笔宏链编码 **676 vars**，真实 `task_id: 82402917-c8e8-4703-9172-9d6169721919`，`energy = -7217`，`27.62 s`）：全画笔间空移从 `2066.9 mm` 降至 **`886.4 mm`（`-57.1%`）**，单幅省时 **`33.7 s`**；
   - **下一阶段 RDK S600 / VLA & LLM 路线**：面向 RDK S600 内存与延迟约束，引入 CLADO 风格跨层 Fisher 耦合混合精度量化 QUBO（~600 二元变量）与结构化块/注意力头剪枝 QUBO，实现「离线一次求解、板端长期加速」。

---

## 六、硬件接线、环境依赖与复现步骤

### 1. 硬件清单与接线拓扑
- **端侧视觉算力**：地瓜 **RDK S600-32G**（千兆以太网接入局域网），USB 3.0 连接顶部 **Orbbec Gemini 336L** 深度相机与腕部 3D 相机；
- **执行机械臂**：**AIRBOT P7** 七轴机械臂（内置 **RDK X5** 控制板，底座逆时针 90° 安装使 `J1=0°` 正对画板）+ **AIRBOT G2P** 平行夹爪（夹持 Da Vinci #4 4 号圆头水彩笔，锁定握持力 `F=20.0`）；
- **画材与交互外设**：宣纸书签夹板（$54.5 \times 173\text{ mm}$）、6 色透明水彩调色盘（柠檬黄→猩红→天蓝青→紫群青→青铜绿→深乌贼墨）、涡旋洗笔水盆、双层吸水海绵、全屏平板 Kiosk、小米口袋相片打印机与 12 枚实体篆刻印章。

### 1.1 双相机选型与 RealSense D435i 替代复现参考
- **策略是否使用深度数据**：**不使用。** `pi05_ab_v2_full` 与 `pi05_force_v1` 均只接收顶部/全局与腕部两路 **纯 RGB（`3×224×224`）**，纸面高度与倾角补偿由 3 点/5 点触碰标定及力控导纳完成，因此**可直接用两台 RealSense D435i 替代复现**。
- **选用 Gemini 336L 的考量**：彩色视场角宽（`94° H × 68° V`），在 `~48–50 cm` 低架设高度即可框全整个桌面，且室内近距离稳定、与展台 RDK S600 生态即插即用。
- **D435i 视角与高度换算**（D435i RGB FOV 为 `69.4° H × 42.5° V`）：
  - **策略第三人称视角 `observation.images.top`**：训练机位 `venue_overview` 垂直视场角 `fovy ≈ 44°–46°`、高度 `46–48 cm`，与 D435i 的 `42.5° V` 接近；将 D435i 架在距画板 **`48–55 cm`** 处斜俯视（框全书签 + 12 格调色盘 + 洗笔盆 + 机械臂）即可高度还原。
  - **纯正顶俯拍**：因 D435i 视场角较窄，垂直向下架设时建议将高度抬至 **`60–75 cm`**（对比 Gemini 336L 的 `48–55 cm`）。
  - **腕部 D435i**：装在 G2P 法兰上方约 `5–6 cm`、向下偏前倾约 `20°` 对准笔尖接触区，取 `16:9` 原生 RGB（如 `640×360` / `1280×720`）由推理服务缩放至 `224×224`。详参 [`vla_force/README.md`](vla_force/README.md)。

### 2. 软件依赖安装
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
```

### 3. 配置环境变量（可选，未配置时自动启用内置心理镜像库与本地退火）
```bash
cp .env.example src/.env.local
# 按需填入 LLM_API_KEY（用于动态生成诗笺）与 METIS_API_KEY / METIS_TEAM_ID（用于调用 Metis 量子云）
```

### 4. 启动展台交互后端（含模拟器 / 调试台 / 工作人员面板）
```bash
cd src/app
python server.py
# 默认监听 http://0.0.0.0:8080/
# - 观众交互平板端：http://127.0.0.1:8080/
# - 工作人员控制页：http://127.0.0.1:8080/staff
# - 量子走刀与画布调试台：http://127.0.0.1:8080/studio
```

### 5. 单独导出水墨笔触或渲染单张预览
```bash
cd src
python catalog.py one 夕陽 竹 燕子 小舟 1   # 渲染组合书签
python catalog.py export                    # 导出全部 33 类元素机器轨迹 JSON
```

---

## 七、仓库目录结构

```text
.
├── docs/                       # 100% 纯静态 GitHub Pages 线上互动体验版（零后端）
│   ├── index.html              # 宣纸楷书响应式主界面（兼容手机竖屏与平板横屏）
│   ├── style.css               # 苏州博物馆宣纸美学样式 + 移动端适配
│   ├── static_app.js           # 纯前端交互、实时叠层水墨显影、12 枚印章试盖与 PNG 导出
│   ├── quiz_static.js          # 简体中文题库、33 图层索引、12 印章资料与心理镜像诗笺库
│   ├── music.js                # Web Audio 五声音阶古筝环境乐
│   ├── audio_map.js & audio/   # 58 句神经网络朗读静态 MP3
│   ├── layers/                 # 预渲染宣纸底图 paper.jpg + 33 枚透明水墨图层 PNG
│   ├── seals/                  # 12 枚实体篆刻印章透明原图（ASCII 命名）
│   └── samples/                # 首页悬浮书签范例图
├── src/                        # 核心后端、水墨笔触引擎、调度与量子优化源码
│   ├── catalog.py              # 33 种水墨元素目录、由浅入深换色排序与轨迹导出
│   ├── elements*.py            # 水墨笔触几何生成器（含原液防串色 flat 版本）
│   ├── layout.py               # 54.5×173 mm 书签留白、挂绳孔与底部夹持安全守卫
│   ├── painter.py              # Da Vinci #4 压感水彩模拟渲染器
│   ├── quiz_data.py            # 四主题八套投射式情境隐喻题库
│   ├── note_prompt.py          # 心理镜像评语与原创五七言绝句提示词及校验器
│   ├── scheduler.py            # 即答即画双缓冲调度器与洗笔状态机
│   ├── quantum_optimizer.py    # 数耀量生 Metis 961-bit QUBO 顺笔优化器
│   ├── QUANTUM_USAGE_NOTE.md   # 数耀量子奖专项技术说明与审计记录
│   ├── app/                    # 展台零依赖 HTTP 服务、静态前端与语音生成脚本
│   ├── mi_printer/             # 小米口袋相片打印机诗笺排版渲染器与 12 枚印章
│   └── poster/                 # 80×200 cm 易拉宝与 A5 12 枚印章图鉴生成脚本
├── vla_force/                  # 开源 π0.5 视觉/力控推理服务、三层 Force-VLA 与路线 A 大幅水墨源码
│   ├── README.md               # 权重下载、HTTP 推理启动与 D435i 双相机复现指南
│   ├── pi05_visual/            # 7-DoF 双目纯 RGB π0.5 推理服务、数据采集与闭环评测
│   ├── force_vla/              # 14-D Force-VLA 推理服务、3 点力控 Z 标定与 500 Hz 导纳闭环
│   ├── isaac_force_vla/        # 三层串联 Force-VLA 书签 7/7 全通 Isaac Sim 5.1 RTX 渲染
│   ├── route_a_large_landscape/# 路线 A 大幅《深山藏古寺》(7,417 笔) 混合 Force-VLA 与明亮书房渲染
│   └── sim_venue/              # AIRBOT P7 + G2P 1:1 真机对齐仿真控制器与展台布局配置
├── assets/                     # 展台视觉预览图、真机设备图与最新 Isaac Sim Force-VLA 预览图
├── .env.example                # 环境变量模板（不含任何真实密钥）
├── .gitignore
├── requirements.txt
└── README.md
```

---

## 八、赛前已有工作 vs. 现场 48 小时新增量与团队分工

### 1. 赛前已有工作
- 完成「心境书签」基础概念设计、东方水墨矢量笔触元素库框架及基础 Web 问答页面原型；
- 完成基础心理镜像提示词结构设计、小米口袋相片打印机本地渲染原型与 7 枚基础篆刻印章透明底图；
- 赛前**尚未**接入地瓜 RDK S600、未完成 AIRBOT P7+G2P 真实多色水墨闭环、未训练 π0.5 VLA 策略、未建立高保真流体/柔性毛笔仿真，也未接入数耀量生 Metis 量子算力平台。

### 2. 现场 48 小时全栈新增量（A区 08）
1. **真机多色水彩书签闭环**：完成 AIRBOT P7 开箱组网与底座逆时针 90° 重装定位、3 点纸面羽化斜面标定、G2P 力控握笔（`F=20.0`）与触底洗笔（`Z=-10.00 mm`，零碰撞报警）及海绵防染污中心吸干区工艺，完成 B1（69 笔 5 色）完稿与 B2（84 笔 5 色）多色推进；
2. **地瓜 RDK S600 与 π0.5 VLA 闭环**：实测板端 BPU `dinov2_nashp.hbm` 达 `2.47 ms / 1,543.41 FPS`；打通 S600 ↔ π0.5 四技能实机闭环（`3.3~3.6 Hz`）；微调 π0.5（399 条轨迹 / 34,434 帧）将未见扰动闭环成功率由 `40.0%` 提升至 `100.0%`；
3. **高保真物理数字孪生**：基于原厂 `AirBot_P7_URDF_V5` 在 MuJoCo 500 Hz + Isaac Sim 5.1 RTX 构建 10-DOF 柔性毛笔、112×112 浅水波洗笔与双层粘弹性海绵仿真（FK `<0.54 mm`，`air_ink_events=0`）；
4. **量子走刀与展台交付**：完成数耀量生 Metis 961-bit QUBO 接入与 14-bit Ising 自适应量化（空移降低 `57.1%~61.2%`）；部署平板全屏 Kiosk、58 句静态神经网络语音、12 枚实刻闲章图鉴、80×200 cm 易拉宝及本仓库纯静态 GitHub Pages 线上体验版。

### 3. 团队分工（Embodied+ · 中国科学院大学 · 展台 A区 08）
- **陈可为（队长）**：系统总体架构、AIRBOT P7+G2P 多色水彩真机标定与闭环控制、RDK S600 与 π0.5 VLA 联调、高保真物理数字孪生、Metis 量子优化与平板端/展台全栈交付。
- **龙垭宇（队员）**：真机调色洗笔工艺配合、机械臂示教与现场测试、展台交互体验打磨与 4K 现场素材拍摄剪辑。

---

## 九、AI-Native 研发范式记录

本项目全程遵循**「需求拆解 → AI 辅助生成 → 人工工程复核与安全把关 → 实机定量闭环验收」**流程：
- **安全边界人工把关**：所有涉及机械臂运动轨迹、3 点斜面补偿、夹持力（`F=20.0`）与洗笔深度（`Z=-10.00 mm`）的代码，均先经人工复核限位与软锁，再在真机分阶段低速点动验证，实现 69 笔 5 色零碰撞完稿；
- **数学根因联合定位**：接入数耀量生 Metis 遇到 14-bit Ising 硬件位宽溢出时，人工定位行和上界数学约束并指导 AI 实现等比例自适应量化，云端实测空移下降 `61.2%`；
- **多代理定量验收**：仿真与 VLA 流水线每一步均以定量硬指标（FK `<0.54 mm`、`air_ink_events=0`、未见扰动成功率 `40.0% → 100.0%`）验收；静态语音、印章抠图与易拉宝排版均经真机与目视核验。
