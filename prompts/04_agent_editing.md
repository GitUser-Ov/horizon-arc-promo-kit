# Step 4｜离线鼓点分析 + 自动（或手动）卡点成片

> **版权前置铁律**：请始终使用**你自己本地准备且享有合法发布授权**的音乐文件；本 Skill 不提供、不下载、不内置任何受版权保护的音频或视频。若你要公开分享工程源码，切勿提交 `*.mp3 / *.wav / *.mp4`（`.gitignore` 已默认拦截）。

---

## 一、先测鼓点，再戴耳机听滴声（千万别让大模型盲猜秒数！）

多模态大模型直接口头听歌报毫秒切点，通常会偏 `100–500ms`。直接跑仓库自带的零 API 离线脚本（对称零延迟 STFT 频谱通量，`±2.5ms` 步长）：

```bash
# 1) 通用音乐（不确定曲风先跑这个）
python scripts/analyze_beats.py \
  -i your_music.mp3 \
  -o out/beats.json \
  --out-csv out/beats.csv \
  --out-edl out/beats.edl \
  --click-out out/clickcheck.mp3 \
  --fps 60 \
  --end 20.0 \
  --finale-hold 3.8

# 2) 人声切片 / 电子旋律快剪（高频密集起音）→ 加 --mode vocal
# 3) 国风锣鼓 / 重低音史诗卡点（强抓 40-180Hz 鼓锤）→ 加 --mode drum
# 4) 想看波形峰值可视化（需已安装 matplotlib）→ 加 --plot out/waveform.png
```

### 听拍验收 & 2 步微调

打开 **`out/clickcheck.mp3`** 戴耳机听 15 秒（常规切点 = `1400Hz` 滴声，强拍 = `1850Hz` 高滴声）：
- **滴声太密、切得眼花** → 调大 `--min-gap`（例如 `0.24` → `0.35`）或调低 `--sensitivity`（例如 `0.42`）重跑；
- **漏掉了明显的重鼓/副歌落点** → 调高 `--sensitivity`（例如 `0.65`）或切 `--mode drum` / `--mode vocal`；
- **只差 1–2 个点想手调** → 直接改 `out/beats.json` 里的 `from_sec` / `from_frame`，然后跑重验脚本确认正中鼓点：
  ```bash
  python scripts/make_clicktrack.py -i your_music.mp3 -b out/beats.json -o out/clickcheck_recheck.mp3
  ```

---

## 二、让这条片一眼显贵的 6 条硬核剪辑法则

无论是让 AI Agent 用 **Remotion / FFmpeg** 自动剪辑，还是你在 **剪映 / 达芬奇** 里手剪，**6 条全部做到，质感直接拉开两档**：

1. **三段式节奏呼吸（先立弧 → 再炸场 → 尾落版）**
   - **起势立弧（前 `2–4` 镜）**：每镜 `0.55 – 1.30s`，让观众先看懂“诶，弧线没动！”；
   - **密集快切（中后段）**：逐拍卡死 `beats.json`（`0.18 – 0.45s`），跟着音乐推进；
   - **压轴落版（尾镜 `END`）**：用 `--finale-hold 3.5` ~ `4.5` 预留长镜头（星夜城市 / 亮灯教学楼），稳稳落下片尾主标题。
2. **严格 `L` 亮底 ↔ `D` 暗底交替**
   - `beats.json` 已为每一刀自动附带交替的 `"theme": "light" | "dark"` 字段；
   - 尽量严格按 `亮 → 暗 → 亮 → 暗` 填镜，避免连续 3 镜全是暗底或全是白底导致节奏平掉。
3. **高辨识度主体「前后拉开，别扎堆」**
   - 像油泼面、鲜红美食、标志性大红灯笼这类视觉记忆极强的镜头，在 20 秒片子里**最多出现 2 次，且间隔 ≥ 8–10 秒**（例如第 `1.8s` 亮一次吊胃口，第 `13.1s` 高潮再回响一次），不要在 3 秒内连闪两次。
4. **切记跳过起手定格帧（读取 `qa_clips_report.json`）**
   - 凡 `audit_arc.py clips` 报出 `recommended_trim_start_sec > 0` 的镜头（例如 `0.65s`），**一律从该秒数之后开始截取**，彻底消灭“切进去第一帧卡一下”的廉价感。
5. **文字叠层严守「两不撞 + 开源字体」**
   - **后半段弯曲/居中大字（如 `There is ...` / `Welcome / to / Xi'an`）**：
     - **只允许出现在 `Flush`（贴弧填满）镜头上！** 严禁压在 `Crest`（沿弧站立，如兵马俑 / 唐三彩 / 石桥烟花）镜头上，防止文字压脸/压烟花；
     - 亮底配深炭墨字（`#141210`），暗底配纯白字（`#FFFFFF`），干净克制，**不要加霓虹外发光或粗重描边**。
   - **顶部极简地标名（如 `— 秦岭 —` / `— 兵马俑 —`）**：
     - 统一锁在顶部居中安全留白区（`Y ≈ 2.8% – 5.2%`），字号克制优雅，随亮暗底自动反色；
     - 务必选用**免费开源可商用字体**（推荐 **思源宋体 `Noto Serif SC`** / **思源黑体 `Noto Sans SC`**），避免闭源商业字体侵权。
6. **色彩导出强锁 `BT.709 TV`（根治浅色晨雾/素白底泛白！）**
   - 任何 FFmpeg / Remotion 导出务必写入完整 `BT.709` 有限色域标记（`yuv420p` + `color_range=tv` + `bt709`），不要叠加 `contrast > 1.0`；
   - 最终导出 `60fps`，抖音/B 站等平台压缩后快切依然丝滑顺眼。

---

## 三、路径 A｜直接交给能跑命令的 AI Agent 自动成片（推荐）

当你已经准备好 `02_clips/shot01..16.mp4`、`out/qa_clips_report.json`、`out/beats.json` 和 `your_music.mp3`，把下面这段提示词直接发给你的 AI Agent（根据你电脑环境选 **FFmpeg** 或 **Remotion**）：

```text
请帮我把这些素材按鼓点自动剪辑成一支 16:9、60fps 的「同弧线匹配转场」宣传片：
- 音乐文件：your_music.mp3（裁取 0.00s – 20.00s，末尾 0.5s 平滑淡出，原视频素材全部静音）
- 鼓点时间表：out/beats.json（每一刀严格按 from_frame ~ to_frame 对齐，0 帧漂移）
- 视频素材目录：02_clips/（并严格读取 out/qa_clips_report.json 中的 recommended_trim_start_sec 跳过起手静止帧）
- 镜头清单与亮暗/构图标记：【粘贴 Step 1 确认后的表格】
- 固定圆弧参数：1920x1080 基准下 cx=960, y_apex=540, y_edge=725, R=2583.2

请严格遵守以下编排与质量要求：
1. 若某段视频相对基准圆弧存在轻微整体垂直偏移（≤35px），先做平移微调对齐（必要时轻微等比放大 1.03–1.05 避免露黑边），不要拉伸变形。
2. 全片按 beats.json 的 theme 尽量严格「亮底 ↔ 暗底」交替；高辨识度/美食类 HERO 镜头最多出现 2 次且间隔 ≥ 8 秒。
3. 顶部居中安全区（Y ≈ 3%–5%）叠极简地标名（格式：`— 地标名 —`），亮底用 #141210 深墨色、暗底用 #FFFFFF 白色，字体强制使用免费开源思源宋体（Noto Serif SC）。
4. 最后 1/3 高潮段可在 Flush（贴弧填满）镜头弧线上方中央依次叠反色简洁大字：【如 Welcome / to / XX】，绝不压在 Crest（沿弧站立）镜头上，且绝不与圆弧重叠。
5. 优先使用 [Remotion / FFmpeg] 制作：先出 1 份全切点抽帧接触表（带洋红弧线基准）和音画核验，等我确认无偏弧、无卡顿、无字图重叠后，再导出高码率 60fps MP4（yuv420p, color_range=tv, bt709, +faststart, AAC 320k, 真峰值 ≤ -1.0 dBTP）。
```

### FFmpeg 最终编码标准参考片段（防泛白 + 手机兼容）

```bash
ffmpeg -y -i video_raw.mp4 -i your_music.mp3 \
  -map 0:v:0 -map 1:a:0 -shortest \
  -c:v libx264 -preset slow -crf 14 -r 60 \
  -pix_fmt yuv420p -color_range tv \
  -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 320k -ar 48000 \
  -af "alimiter=limit=0.85:attack=5:release=60:level=false" \
  -movflags +faststart \
  out/final_arc_promo_60fps.mp4
```

> **提示**：如用 FFmpeg 单独切多段拼接，为避免 H.264 关键帧偏移导致几帧抢拍/拖拍，**切镜阶段严禁 `-c copy`**，必须统一重编码为恒定帧率 `fps=60` 后按精确帧数 `trim=start_frame:end_frame,setpts=PTS-STARTPTS` 拼接。

---

## 四、路径 B｜剪映 / 达芬奇 / Premiere 手动兜底（零代码）

1. **剪映专业版**：导入 `your_music.mp3` 和所有视频（先一键静音视频轨）→ 打开脚本生成的 **`out/beats.csv`** → 对照 `from_sec` 秒数按 `M` 键在音乐轨打标记（也可以直接把 `out/clickcheck.mp3` 拖进辅音轨看着尖峰对齐，剪完再静音删除辅音轨！）→ 按 `theme` 列亮暗交替拖入素材，跳过 `qa_clips_report.json` 里标出的起手定格秒数。
2. **达芬奇 Resolve / Premiere Pro**：直接选择 `导入时间线 → EDL`，载入 **`out/beats.edl`** 即可一次性还原全部精确切点。
3. **手动校准微微偏弧的单镜**：把 `scripts/make_guide.py --with-ruler` 生成的 `*_ruler_QA_ONLY_*.png` 叠在最顶层轨（混合模式调「变暗」或降不透明度），逐镜微调 `位置 Y` 对齐洋红弧线，**导出前务必隐藏或删除这一层参考轨！**

---

## 五、发布前 5 项终检清单

- [ ] **全切点零偏弧**：快速拉过每一刀切点，那条固定线条像焊在屏幕上一样纹丝不动。
- [ ] **零起手定格 / 黑帧**：特别检查文物/雕塑/慢动镜头，没有切进去卡顿半秒或闪黑帧。
- [ ] **零字图重叠**：弯曲大字没撞弧线、没压住人物头顶/烟花；顶部宋体地标名在亮/暗底上都清晰可读。
- [ ] **声音在线 & 零爆音**：完整听一遍成片，每刀正中鼓点、末尾平滑淡出；**上传抖音等短视频平台时，务必确认原声保留 100% 且没有被自动叠加默认热门音乐导致重音/静音**。
- [ ] **字体与音乐合规**：成片文字仅使用免费开源/已授权字体，音乐具备对应平台合法使用授权。
