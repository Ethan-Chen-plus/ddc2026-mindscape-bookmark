# 量子计算使用说明（数耀量子奖专项附件）

> **项目模块**：心境书签 · 单支水彩笔具身绘画机器人顺笔轨迹量子优化器（`bookmark_v2/quantum_optimizer.py`）  
> **接入平台**：数耀量子 Metis 混合量子计算云平台（`https://metis.quantsparkle.cn`，Team ID: `team_0df93204-ffac-4e58-8b1e-fdea5e3236b4`）

---

## 一、量子计算在作品中的使用位置

在「观众即答即画」的单支 4 号圆头水彩笔（Da Vinci #4）具身作画流程中，机器人需在 $54.5 \times 173\text{ mm}$ 书签画芯（有效画框 $44.5 \times 144\text{ mm}$，对角线 $\approx 151\text{ mm}$）上连续绘制 **70～130 笔**水彩笔触。原始按素材拼接的落笔顺序存在大量跨画幅折返抬笔空移（单幅空移高达 $1.8\text{–}2.1\text{ m}$，占非绘画耗时近半，且长距离带墨悬空易引发滴墨与笔尖干涸）。

本项目将**同色水彩笔触序列的最优顺笔与双向落笔规划**建模为**带工艺偏序与笔锋方向约束的开放式旅行商 QUBO（Quadratic Unconstrained Binary Optimization）问题**，嵌入以下两个核心环节：

1. **实时即答即画调度层（`scheduler.py` $\to$ `optimize_stroke_batch`）**：观众每答完一道题，新元素进入待画池；当同色待画笔触数 $\ge 3$ 时自动触发顺笔重排，无缝衔接当前笔尖末端坐标 `last_xy`。
2. **展台工作台与真机核验层（`app/server.py` $\to$ `/api/quantum/solve` & `/api/quantum/quota`）**：支持一键将主力颜色批次的对称整数 QUBO 矩阵提交至 **Metis 云端求解器（`sa` / `cim_fast` / `cim_ultra`）**，实时渲染「珊瑚红虚线（原序折返）vs 青黛金青流线（量子顺笔）」双轨迹叠加对比图与配额看板。

---

## 二、QUBO 数学建模与水彩物理笔锋约束

### 1. 水彩书画三大物理不变量保护
不同于普通激光雕刻或绘图仪的无向路径规划，水彩毛笔具有强方向性与叠色物理规律，优化器在 QUBO 构图前后严格施加三层约束：
- **单笔由浅入深零串色约束**：严格在 `PAINT_ORDER`（柠檬黄 $\to$ 猩红 $\to$ 天蓝青 $\to$ 紫群青 $\to$ 青铜绿 $\to$ 深乌贼墨）同色批次内部重排，绝不跨色混排，保持洗笔次数最优。
- **植物骨架先于细部偏序约束**：将同色笔触拆分为骨架子集 `solids`（`solid=True`，如竹竿、梅枝）与细部子集 `details`（`solid=False`，如竹叶、花瓣），先求骨架最优链，再以骨架末笔终点为起点求解细部链，杜绝「先画叶后穿枝」的违和笔顺。
- **压感笔锋可逆性判据（`is_reversible`）**：检查笔触首尾下压曲线对称性：
  $$\text{reversible}(s) \iff |\text{press}_s[0] - \text{press}_s[-1]| < 0.08 \quad (\text{len}(\text{press}_s) \ge 2)$$
  竹叶/兰叶（`prof_leaf` 入笔 `0.10` $\to$ 提锋出尖 `0.00`，差值 `0.10 >= 0.08`）被严格锁定落笔方向，保护入锋藏头与出锋叶尖；竹节（`prof_bone` 两端顿笔对称）与平涂勾线则允许通过非原地浅拷贝 `copy.copy(s)` 双向择优落笔。

### 2. 对称整数 QUBO 哈密顿量与 14-bit Ising 硬件位宽适配
设待排笔触（或宏节点）数为 $M \in [1, 31]$，引入二元决策变量 $x_{i,t} \in \{0, 1\}$ 表示第 $i$ 支笔在第 $t$ 步绘制，展平下标 $u = iM + t$，总比特数 $N = M^2 \le 961 \le 999$。

针对 **Metis 平台最小化 $E(\mathbf{x}) = \mathbf{x}^\mathsf{T} Q \mathbf{x}$（非对角元 $Q_{u,v}$ 与 $Q_{v,u}$ 双边累加）** 以及 **云端 QUBO 转 Ising 后的 14 位有符号整数硬件上限（$h'_u = \sum_v Q_{u,v} \in [-8192, 8191],\; J'_{u,v} = Q_{u,v} \in [-8192, 8191]$）**：
- 以基准距离量化因子 $\alpha_0 = 12.0\text{ units/mm}$、One-Hot 惩罚系数 $A_0 = 3600$（惩罚距离比 $A/\alpha = 300\text{ mm} > 151\text{ mm}$ 画幅对角线，确保合法排列严格位于基态流形）构造四维张量；当 $M$ 增大使行和超出 14-bit Ising 上限时，按等比例自适应缩放 $(\alpha, A)$，严格保持 $A/\alpha \equiv 300\text{ mm}$ 不变且 $\max_u |\sum_v Q_{u,v}| \le 8191$：
  - **对角元**：$Q_{u,u} = -2A + \text{round}(\alpha \,\|\mathbf{p}_{\text{start}} - \mathbf{s}_i\|_2)\cdot\mathbb{I}[t=0] + \text{round}(\alpha \,\|\mathbf{e}_i - \mathbf{p}_{\text{end}}\|_2)\cdot\mathbb{I}[t=M-1]$
  - **同笔互斥**（$\forall i,\; t_1 \neq t_2$）：$Q_{u,v} \mathrel{+}= A,\; Q_{v,u} \mathrel{+}= A$（交叉项合计 $+2A x_u x_v$）
  - **同步互斥**（$\forall t,\; i_1 \neq i_2$）：$Q_{u,v} \mathrel{+}= A,\; Q_{v,u} \mathrel{+}= A$（交叉项合计 $+2A x_u x_v$）
  - **相邻步空移代价**（$t \to t+1,\; i \neq j$）：令 $w_{ij} = \text{round}\!\left(\frac{\alpha}{2}\|\mathbf{e}_i - \mathbf{s}_j\|_2\right)$，$Q_{u,v} \mathrel{+}= w_{ij},\; Q_{v,u} \mathrel{+}= w_{ij}$（合计 $2w_{ij} \approx \alpha d_{ij}$）
- **超大规模自动宏节点分簇（$M > 31 \to K = 26$）**：当单子集笔数 $M > 31$（如竹叶墨色细部 60 笔）时，先按双向桥接距离聚类为 $K = 26$ 条空间连贯有序笔链宏节点（$K^2 = 676 \le 999$ 维 QUBO），提交 Metis 求解宏链全局拓扑顺序后，再用 $O(M)$ 方向动态规划与前缀和加速双向 2-opt / Or-opt 解码抛光。

---

## 三、Metis 云平台接入方式与分级配额保护

- **标准库零依赖接入**：通过 Python 标准库 `urllib.request` + 线程级 TLS Keep-Alive 长连接复用调用：
  - 配额查询：`GET {METIS_ENDPOINT}/v0/teams/{METIS_TEAM_ID}/quota`
  - 任务提交：`POST {METIS_ENDPOINT}/v0/optimization-tasks`（`type="qubo"`, 对称整数矩阵 `matrix`）
  - 状态轮询：`GET {METIS_ENDPOINT}/v0/optimization-tasks/{task_id}`
- **密钥隔离与审计**：自动从 Git 忽略的 `.env.local` 加载凭证，所有异常输出、缓存（`app/quantum_cache/`）与调用审计日志（`app/quantum_logs/metis_calls.jsonl`）均经 `_scrub_secrets` 脱敏，绝不暴露 `METIS_API_KEY`。
- **四档混合求解与配额保护**：
  1. `local`（默认高频预览，`<15 ms`/批）：本地快速排列退火 + 双向 2-opt，日常刷新零网络延迟；
  2. `sa`（Metis 云端 OpenJij 退火，**消耗 0 次 CIM 配额**）：用于全流程真云端联调验证，并按 QUBO 矩阵 SHA-256 自动缓存；
  3. `cim_fast`（Metis 相干光量子真机 `optimizer="cim", level="fast", sample_number=10`）与 `cim_ultra`（`level="ultra"` 决赛路演级）：整幅书签自动挑选**有效 QUBO 维度最大（最接近 961 维）的 1 个主力颜色批次**提交量子真机，次要小批次本地瞬时完成，每次路演最多仅消耗 1 次真机额度。

---

## 四、实测效果数据与真实 Metis 任务核验记录

按真机抬落与空移等效速度 $35\text{ mm/s}$ 折算，代表性书签组合在 Metis 云端实测结果如下：

### 1. 整幅书签与主力批次空移压缩实测对比

| 测试书签组合（`seed=1`） | 总笔数 | 主力批次（笔数 $\to$ QUBO 维度） | 全画原序空移 | 全画优化后空移 | 全画空移缩减率 | 主力批次空移变化（缩减率） | 单幅节省时间 |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **明月 · 蘭 · 蝴蝶 · 茶具** | 78 笔 | `violet` 紫群青（31 笔 $\to$ **961 bits** 直接编码） | $1800.4\text{ mm}$ | **$698.8\text{ mm}$** | **$-61.2\%$**（省 $1101.6\text{ mm}$） | $1100.0 \to 241.9\text{ mm}$（**$-78.0\%$**） | **$31.5\text{ s}$** |
| **夕陽 · 竹 · 燕子 · 小舟** | 126 笔 | `sepia` 乌贼墨（83 笔: 23 骨+60 叶 $\to$ $K=26$, **676 bits** 宏链） | $2066.9\text{ mm}$ | **$886.4\text{ mm}$** | **$-57.1\%$**（省 $1180.5\text{ mm}$） | $1154.8 \to 423.2\text{ mm}$（**$-63.4\%$**） | **$33.7\text{ s}$** |

### 2. Metis 云端与 CIM 真机真实任务审计记录（来自 `app/quantum_logs/metis_calls.jsonl`）

| 提交时间 (UTC) | Metis 真实 `task_id` | 求解器 | 书签组合 / 批次 | QUBO 规模 | Ising 位宽 | 云端返回哈密顿能量 `energy` | 求解耗时 | CIM 配额消耗 |
| :--- | :--- | :---: | :--- | :---: | :---: | :---: | :---: | :---: |
| `2026-12-05T14:24:23Z` | `7bb4d63e-266a-47e3-b67b-83376e4d0b5b` | `metis_sa` | 明月·蘭·蝴蝶·茶具（`violet` 31 笔） | **961 vars** ($31\times 31$) | 14 bits (`max=7921`) | **`-7327`**（合法 One-Hot 基态带） | `38.44 s` | **0** |
| `2026-12-05T14:24:51Z` | `82402917-c8e8-4703-9172-9d6169721919` | `metis_sa` | 夕陽·竹·燕子·小舟（`sepia` 83 笔宏链） | **676 vars** ($26\times 26$) | 14 bits (`max<=7950`) | **`-7217`**（合法 One-Hot 基态带） | `27.62 s` | **0** |
| `2026-12-07T02:44:10Z` | **`9b043261-df9b-49ad-b0dc-398bb047dd40`** | **`metis_cim_fast`**（相干光量子真机） | 明月·蘭·蝴蝶·茶具（`violet` 31 笔） | **961 vars** ($31\times 31$) | 14 bits (`max=7921`) | **`-7383`**（优于 Cloud SA `-7327`） | **`20.39 s`**（提速 `47.0%`） | **10**（`sample_number=10`） |

### 3. Cloud SA vs. 相干光量子真机（CIM Fast）同题对比（961-bit QUBO）
在同一幅旗舰书签《明月·蘭·蝴蝶·茶具》（`violet` 31 笔，961 维对称 QUBO）上，我们对比了 `Original（原始顺序） vs. Metis Cloud SA vs. Metis CIM Fast（相干光量子真机）`：
- **硬件边界意识**：Metis 平台支持最高 ~999 全连接二元变量、14-bit 有符号整数权重（`[-8192, 8191]`）、云端 RTT 约 `20–38 s` 与 `100 Fast + 10 Ultra` 团队配额——因此我们**绝不**将量子求解放入实时控制环或逐帧 VLA 推理，而是严格限定于**「单次求解、长期复用」**的稠密耦合 QUBO 决策问题；
- **如实对比数据（不夸大量子霸权）**：在 961-bit 规模下，`metis_cim_fast`（`task_id: 9b043261-df9b-49ad-b0dc-398bb047dd40`）返回更低哈密顿能量 **`-7383`**（vs. Cloud SA `-7327`，降低 `56` 单位）、端到端耗时 **`20.39 s`**（vs. Cloud SA `38.44 s`，缩短 `47.0%`）；经同一套 `is_reversible` + 2-opt 物理笔锋后处理后，两者均将主力批次空移从 `1099.95 mm` 压缩至 **`241.94 mm`（`-78.0%`）**、全画空移从 `1800.4 mm` 压缩至 **`698.8 mm`（`-61.2%`）**，单幅省时 **`31.5 s`**。在 ~1,000-bit 规模下，本方案如实报告实测指标与工程增益，不宣称经典不可解的「量子霸权」；
- **配额完整性核验**：调用 `get_metis_quota()` 核实当前剩余配额为 **`fast.available = 90 / 100`**（`consumed = 10`）、**`ultra.available = 10 / 10`**（`consumed = 0`），保留充足真机配额用于决赛现场路演演示。

### 4. 下一阶段演进：RDK S600 / VLA & LLM 端侧部署的「离线一次求解、长期加速」QUBO 路线
遵循相同的「单次离线求解、长期端侧复用」边界，后续将把 Metis 稠密耦合 QUBO 扩展至 RDK S600 上的 π0.5 VLA 与心理镜像 LLM 部署优化：
- **跨层依赖感知混合精度量化 QUBO（CLADO 风格）**：利用层间二阶 Fisher 敏感度耦合矩阵 $J$（约 ~600 二元变量），在 RDK S600 内存与延迟硬预算下一次性离线求解最优逐层位宽配置；
- **结构化块/注意力头剪枝 QUBO**：将稠密互依赖的子模块剪枝建模为整数 QUBO，实现「离线一次量子求解，加速板端每一次推理」。
