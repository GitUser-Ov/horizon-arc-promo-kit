# Horizon Arc Promo Kit｜同弧线匹配转场宣传片全流程 Skill（MIT 开源）

手把手带你从 **0** 做出刷屏同款 **「固定地平线圆弧」高燃卡点城市 / 校园 / 旅行宣传片** 的开源 **Agent Skill + 本地工程工具包**。

- **零内置生图 / 生视频 API**：不绑定任何付费接口，直接在你常用的 **豆包 / 即梦 / 可灵 / 海螺 / Muse / Nano Banana Pro / Midjourney / Runway** 里抄模板生图生视频。
- **把真正容易翻车的细节全部沉淀成模板与脚本**：
  - 亮底 & 暗底 **双版本纯净无字参考底图**（解决夜空被白底拉灰发脏的经典坑，并支持自生成 **圆弧 / 竖直中轴 / 对角斜线 / 居中圆窗** × 任意画幅）；
  - **贴弧填满（`Flush`）vs 沿弧站立（`Crest`）** 双首帧提示词模板（解决兵马俑、人物、雕塑强塞弧面里被削头或认不出来的坑）+ **文化安全红线**（杜绝古建/石桥起火燃烧）+ **6 大翻车改词急救表**；
  - **「镜头锁死」5 秒微动图生视频提示词**（含绝对禁词红黑榜 + 8 大常见题材微动词库 + **2 镜试跑省积分工作流**）；
  - **本地弧线与起手卡顿质检脚本**（一键叠洋红基准线出拼图 + 16 镜叠加平均铁证图 + 自动抓出前 `0.65s` 这类起手定格帧，免重抽直接裁掉！）；
  - **本地离线 `±2.5ms` 音乐鼓点分析脚本**（不靠大模型盲猜拍点，支持 `auto / vocal / drum` 三模式，一键导出 `JSON / CSV / EDL` 与 `1400/1850Hz` 滴声验拍音轨，剪映 / 达芬奇 / Remotion / FFmpeg 全通用）。

---

## 目录结构

```text
horizon-arc-promo-kit/
├── SKILL.md                        # 标准 Agent Skill 入口（4 步交互式导演教练）
├── assets/
│   ├── arc_guide_light_16x9.png    # 16:9 黄金凸圆弧 · 亮底参考图（日景/素白用）
│   └── arc_guide_dark_16x9.png     # 16:9 黄金凸圆弧 · 暗底反相图（夜景/暗调防发灰）
├── prompts/
│   ├── 01_ideation.md              # Step 1：五类选题公式、亮暗排表、站弧标注与安全红线
│   ├── 02_first_frame.md           # Step 2：中/英首帧万能模板、急救表 + 12 个城市/校园完整示范
│   ├── 03_image_to_video.md        # Step 3：固定机位微动模板、禁词红黑榜与八大微动词库
│   └── 04_agent_editing.md         # Step 4：鼓点验拍、六大剪辑法则、Agent 提示词与剪映兜底
├── scripts/
│   ├── make_guide.py               # 生成任意线条（arc/vertical/diagonal/circle）× 画幅纯净底图
│   ├── audit_arc.py                # 首帧/视频洋红线质检拼图、叠加平均图与起手定格秒数检测
│   ├── analyze_beats.py            # 离线 STFT 频谱通量音乐鼓点分析（JSON/CSV/EDL/滴声/波形图）
│   └── make_clicktrack.py          # 微调 beats.json 后重新叠加滴声验拍
├── requirements.txt
└── LICENSE                         # MIT
```

---

## 怎么使用（两种方式）

### 方式 A｜作为 Agent Skill 安装（推荐）

将整个 `horizon-arc-promo-kit` 文件夹放到你所用 AI 编程助手的 `skills/` 目录中（支持 Antigravity、Claude Code、Codex、Cursor 等常见 Skill 规范目录），重新打开对话后直接说：

```text
用 horizon-arc-promo-kit 帮我手把手做一个【成都 / 杭州 / 某某大学】的同弧线卡点宣传片
```

Agent 会按 **选题排表 → 2 镜试跑出首帧 → 锁机位生视频 → 离线测鼓点成片** 的节奏一步步带你做完并帮你质检每一批素材。

### 方式 B｜纯人类手册 + 本地命令行使用

1. 安装 Python 依赖（Python 3.9+）与 FFmpeg：
   ```bash
   pip install -r requirements.txt
   # FFmpeg 安装（按系统选一条）
   # Windows: winget install Gyan.FFmpeg
   # macOS:   brew install ffmpeg
   # Linux:   sudo apt install ffmpeg
   ```
2. 按顺序打开 `prompts/01_ideation.md` → `02_first_frame.md` → `03_image_to_video.md` → `04_agent_editing.md` 边看边做。

---

## 本地脚本速查

### 1. 生成其他线条或画幅的纯净双色底图

> **注意**：只把纯净无字的双色图上传给 AI 生图工具；加 `--with-ruler` 生成的 `*_ruler_QA_ONLY_*.png` 仅用于后期核验对线，**不要喂给生图模型**。

```bash
# 凸起圆弧 / 竖直中轴 / 黄金对角斜线 / 居中圆窗（支持 16:9 / 4:3 / 9:16 / 3:4 / 1:1）
python scripts/make_guide.py --shape arc --aspect 16:9 --tone both -o out/guides
python scripts/make_guide.py --shape vertical --aspect 9:16 --tone both -o out/guides
python scripts/make_guide.py --shape diagonal --aspect 16:9 --tone both -o out/guides
python scripts/make_guide.py --shape circle --aspect 4:3 --tone both --with-ruler -o out/guides
```

### 2. 质检回流的首帧与视频（叠洋红基准线 + 抓起手定格）

```bash
# 质检首帧文件夹 -> 4 列核验网格 + 叠加平均图
python scripts/audit_arc.py frames -i 01_frames -o out/qa_frames_grid.png --avg-out out/qa_frames_avg.png --shape arc

# 质检视频文件夹 -> 每条抽 0.2/1.5/3.0/4.5s 联图 + 自动检测起手静止帧并输出 trim_start_sec JSON
python scripts/audit_arc.py clips -i 02_clips -o out/qa_clips_temporal.png --avg-out out/qa_clips_avg.png --report-json out/qa_clips_report.json --times 0.2,1.5,3.0,4.5 --shape arc
```

### 3. 离线分析音乐鼓点 & 生成滴声验拍

```bash
# --mode 支持 auto（通用）/ vocal（人声切片、电子快剪）/ drum（国风锣鼓、重低音）
python scripts/analyze_beats.py \
  -i your_music.mp3 \
  -o out/beats.json \
  --out-csv out/beats.csv \
  --out-edl out/beats.edl \
  --click-out out/clickcheck.mp3 \
  --mode auto \
  --fps 60 \
  --end 20.0 \
  --finale-hold 3.8

# 手动微调 beats.json 后重听滴声
python scripts/make_clicktrack.py -i your_music.mp3 -b out/beats.json -o out/clickcheck_recheck.mp3
```

---

## 开源协议与版权声明

- 本仓库全部代码、脚本、纯色构图底图与文档采用 **[MIT License](./LICENSE)** 免费开源，可自由用于个人学习或商业项目。
- **零版权音视频声明**：本仓库**不包含、也不分发任何受版权保护的音乐或视频素材**（`.gitignore` 已默认屏蔽常见音视频格式）。公开或商业发布成片时，请务必确保所用音乐与字体均具备合法授权（推荐使用开源免费可商用的思源黑体 / 思源宋体）。
