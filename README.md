# TimeVaryingLoudness_compare

ISO 532-1（Zwicker 时变响度）与 ISO 532-3（Moore-Glasberg-Schlittenlacher）时变响度测量准确度对比实验。

课程作业：心理声学与听觉计算模型（课件第 25 面「作业」），截止 12 月 16 日 24:00。

## 先看这些文件

| 文件 | 内容 |
| --- | --- |
| `实验计划_ISO532-1_vs_ISO532-3.md` | 完整实验计划（目标、三阶段方案、输入规范、校验判据、刺激设计、统计分析、时间表）与「§5.4 已知坑」 |
| `report/report_template.md` | 报告骨架（每节写什么、数据从哪来） |
| `report/report.md` / `report/report.docx` | 报告正文（Markdown 唯一源 / Word 导出版） |

本文档 = 项目说明 + **全部脚本用法**。

## 目录

```
iso532_1/    ISO 532-1 独立工作区（官方 C 实现 + Windows exe）
iso532_3/    ISO 532-3 独立工作区（官方 Matlab 参考实现 tv2018.m）
shared/      跨标准共用：母带、脚本、听音数据、分析结果
report/      报告（report.md → report.docx 由 make_docx.py 生成；图由 make_figs.py 生成；模板 report_template.md）
```

两个工作区互不引用；跨区数据只走 `shared/`（分区规则见计划 §9）。

## 快速开始（按顺序）

```powershell
# 1) 选设备：记下 48k=yes、default 48000 的那条（本机通常是 WASAPI 那条）
python shared\scripts\play_trial.py --list-devices

# 2) 声学校准：目标读数 60.0 dB SPL；结束后自动保存 device/gain
#    （14 是本机示例，编号用 --list-devices 查）
python shared\scripts\play_trial.py --task calibration --device 14 --gain-db 0

# 3) 两名组员互测（校准后 device/gain 自动沿用，不用再写）
python shared\scripts\play_trial.py --task pairwise --participant P01
python shared\scripts\play_trial.py --task ranking  --participant P01
python shared\scripts\play_trial.py --task pairwise --participant P02
python shared\scripts\play_trial.py --task ranking  --participant P02

# 4) 数据锁定后再算模型（保持盲法）
python iso532_1\src\run_stimuli_532_1.py
matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3"
python shared\scripts\merge_model_values.py
python shared\scripts\analyze.py
```

## 播放设备与声学校准（重要）

### 1. 选设备：看 `--list-devices` 的采样率列

```powershell
python shared\scripts\play_trial.py --list-devices
```

输出示例（同一副耳机在 MME/WASAPI 下各出现一次）：

```
idx out  default  48k  44k  host API         name
  4   2    44100  yes  yes  MME              扬声器 (5- USB Audio CODEC )
 14   2    48000  yes   no  Windows WASAPI   扬声器 (5- USB Audio CODEC )
 31   2    44100  yes  yes  Windows WDM-KS   扬声器 (USB Audio CODEC)
 33   1    16000   no   no  Windows WDM-KS   耳机 (Bluetooth)
```

| 列 | 含义 |
| --- | --- |
| `default` | 设备默认采样率（系统混音格式） |
| `48k` / `44k` | `yes` = 可直接单声道播放；`2ch` = 只能双声道（脚本会自动复制）；`no` = 不支持或被独占 |
| `host API` | MME / DirectSound / WASAPI / WDM-KS |

**选择原则**：

1. **`48k` 必须是 `yes` 或 `2ch`**——本项目的刺激是 48 kHz，打不开就没法播。
2. **优先 `default = 48000` 的设备，通常是 Windows WASAPI 那条**。这样 48 kHz 直达，不会被系统隐藏重采样。MME/DirectSound 默认 44.1 kHz，虽然 `48k` 也可能显示 `yes`，但那意味着 PortAudio 接受后由系统内部重采样（不是错，但多一层处理，报告里应记录）。
3. `--device` 填**整数序号**（如 `14`）。写设备名只做子串匹配，同名设备多时会挑错。
4. 换新声卡时先跑一次 `--list-devices`；`no` 也可能是设备被其它程序独占（WASAPI 独占/WDM-KS），关掉其它播放软件再试。
5. 播放函数本身有兜底：原样 → 单声道复制双声道 → 重采样到设备默认率。但能直接 48 kHz 就尽量不要靠兜底。

### 2. 校准：让耳朵听到 60 dB SPL

- 参考音是 1 kHz 正弦，按文件约定就是 **60.0 dB SPL rms**（0.02 Pa）。
- 用声级计 / 人工耳在耳道处测，调 **Windows 系统音量**，使读数 = **60.0 dB SPL（±1 dB）**。
- 音量拉满仍不够：提高 `--gain-db`（如 +5、+10），再调；脚本会打印本批刺激的**最大可用增益（约 +18 dB）**，超过就直接报错拒绝（不会悄悄压小声）。
- 播放前会把文件里的 Pa 值按"0 dBFS = 100 dB SPL"归一化（÷2.828），所以同一个 `--gain-db` 下的数字电平由文件里的绝对声压决定。校准读数目标仍是 **60.0 dB SPL**。
- 线性校验：把音量降 10 dB 再测，读数应约 50 dB；偏差 >1 dB 说明链路有压缩/限幅。
- 没有声级计：固定音量、记录"名义电平"，报告中声明绝对 SPL 未知（只做相对比较），并依赖 ±10 dB 敏感性分析。
- 532-3 耳机呈现：记录耳机在 1 kHz 的灵敏度级；`ff`/`df`/`ed` 的选择取决于**耳机的呈现条件**（是否做过自由场/扩散场/耳膜均衡），不是灵敏度级本身能决定的。本项目的选择、依据与局限：`shared/data/calibration.md` §4。
- 校准记录（设备、推子、实测值、待补项）：`shared/data/calibration.md`。

### 3. 增益与播放配置

- `--gain-db` 只影响**播放电平**，不影响模型输入（模型永远用文件里的 Pa 值）。
- 校准确定的是 **device + gain + 系统音量 + 耳机** 这条整链；这四项必须固定，换任何一个都要重新校准到 60.0 dB。
- 如果用的是 RME/TotalMix 这类带硬件混音的声卡：TotalMix 的 **Main 推子**和 **Software Playback 推子**也是增益级（推子下方的数字是增益 dB，不是 dBFS；dBFS 看电平表）。校准后把这些位置一并记进 `calibration.md` 并固定。
- 校准结束会把 `device` 与 `gain_db` 写入 `shared/data/playback_config.json`；之后 `pairwise` / `ranking` 不写这两个参数也会自动沿用（`--no-save-config` 可关闭）。
- 改了 gain 或系统音量 → 重跑校准命令，确认读数仍是 60.0。
- **换设备时配置怎么变**：
  - 只有 `--task calibration` 结束时会**覆盖**配置（写入新的 device 与 gain）；
  - 在 `pairwise` / `ranking` 里临时写 `--device 20` **不会**更新配置，只对当次有效；
  - 所以换声卡/换耳机后的正确顺序是：`--list-devices` 看新编号 → 用新编号**重新校准**（自动覆盖配置）→ 之后的命令继续不写参数。
  - 如果配置里的旧设备已经不存在，脚本会**直接报错退出**（不会偷偷换到别的设备播），并按提示重新 `--list-devices` + 校准，或删除 `playback_config.json`。

## 脚本清单与用法

所有命令都在 `TimeVaryingLoudness_compare/` 下执行。Python 为 PATH 上的 `python`（本机 `C:\Python314\python.exe`）；MATLAB 为 `matlab`（需在 PATH 上，否则换成 `matlab.exe` 全路径）。

### 一、刺激与输入（`shared/scripts/`）

#### `make_stimuli.py`

生成 6 个实验刺激和两套模型输入。

```powershell
python shared\scripts\make_stimuli.py
```

- 输入：`iso532_1/standards/ISO_532-1/Annex B.5/` 的 TS14/16/19/20/21/23
- 输出：
  - `shared/stimuli/master/*.wav`（48 kHz / 单声道 / float / **Pa**，母带）
  - `iso532_1/stimuli/in_532_1/*.wav`（与母带逐字节相同）
  - `iso532_3/stimuli/in_532_3/*.wav`（32 kHz / 双声道 / 24-bit，满刻度正弦 = 100 dB SPL）
  - `shared/stimuli/stimuli_manifest.csv`
- 窗口选择、20 ms 斜坡、去直流、等 RMS 60 dB 都在脚本里，可复现

#### `check_inputs.py`

逐项检查 18 个输入文件是否满足两标准的文件级要求。

```powershell
python shared\scripts\check_inputs.py
```

- 输出：`shared/analysis/input_compliance.md`（532-1 10 项、532-3 8 项，各项 6/6）
- 检查内容：采样率、声道、编码、WAV 块结构、RMS 与标称偏差、削波、直流、diotic、余量

#### `fig_stimuli.py`

```powershell
python shared\scripts\fig_stimuli.py
```

- 输出：`shared/analysis/fig_stimuli.png`（6 个刺激的波形 + 20 ms RMS 包络）

### 二、听音实验（`shared/scripts/play_trial.py`）

```powershell
python shared\scripts\play_trial.py --list-devices
python shared\scripts\play_trial.py --task calibration --device 14 --gain-db 0
python shared\scripts\play_trial.py --task pairwise --participant P01
python shared\scripts\play_trial.py --task ranking  --participant P01
```

| 参数 | 说明 | 默认 |
| --- | --- | --- |
| `--task` | `calibration` / `pairwise` / `ranking` | `pairwise` |
| `--participant` | 被试编号（P01、P02） | `P00` |
| `--session` | 场次编号 | `1` |
| `--gain-db` | 数字增益（不影响模型输入） | 配置/0 |
| `--device` | 输出设备**整数序号**（`--list-devices` 查）或名称子串 | 配置/系统默认 |
| `--reps` | 整套 30 个顺序试次重复几遍；2 → 60 试次 | `2` |
| `--block-size` | 每多少试次休息一次（60 试次、默认 10 → 6 组） | `10` |
| `--post-pause` | 每次按键后、继续播放前的停顿（秒） | `0.5` |
| `--rank-isi` | 排序任务 6 个声音之间的停顿（秒）；首次播放与全部重听都生效 | `1.0` |
| `--isi` | 两个声音之间的静音间隔（秒）；连续声听不清分界时调大 | `1.0` |
| `--max-replay` | 每对最多重听几次 | `1` |
| `--seed` | 试次随机种子 | `20261205` |
| `--cal-seconds` / `--cal-repeat` | 校准音时长 / 播放次数 | `10.0` / `3` |
| `--no-save-config` | 校准后不写播放配置 | 关 |
| `--dry-run` | 不放音、随机作答，写 `_selftest_*.csv` | 关 |
| `--list-devices` | 设备表：编号、最大输出声道、默认采样率、48k/44k 可播性、宿主 API、名称 | — |

输出：

- `shared/data/task_pairwise.csv`（timestamp, participant, session, trial, block, pair_id, stim_x, stim_y, order, choice, rt_ms, replay, is_repeat）
- `shared/data/task_ranking.csv`（timestamp, participant, session, round, stimulus, rank, order_shown）

**任务与数据文件的对应**（没有 `task` 列，各任务各写一个文件）：

| 计划里的任务 | 命令 | 数据文件 |
| --- | --- | --- |
| A 两两比较 | `--task pairwise` | `task_pairwise.csv` |
| B 直接排序 | `--task ranking` | `task_ranking.csv` |
| C 幅度估计（可选） | **未实现**（无此模式） | — |

**数据文件的列含义**

`task_pairwise.csv`：

| 列 | 含义 |
| --- | --- |
| `timestamp` | 写入时间（ISO 格式） |
| `participant` | 被试编号（`--participant`） |
| `session` | **场次标签**（`--session`，默认 `1`）：同一人分几次做时用 `2`、`3` 区分；分析脚本按 `participant` 合并，不按 session 拆分 |
| `trial` | **本次运行内的试次序号 1…N**（N = 30 × `--reps`），即实际呈现顺序；每次运行都从 1 重新编号 |
| `block` | **休息分组**：`floor((trial−1)/block_size)+1`，默认每 10 个试次一组，只用来提示分段休息（60 试次 = 6 组），不是实验设计因子 |
| `pair_id` | 刺激对编号 1…15（六个刺激的 15 种两两组合，映射固定；同一对在不同试次里 `pair_id` 相同） |
| `stim_x` / `stim_y` | 该试次**第一个 / 第二个**播放的刺激文件名（真实名称，分析用） |
| `order` | `AB` / `BA`：该对刺激按文件名顺序还是反序播放（每个 `pair_id` 各出现一次 AB、一次 BA） |
| `choice` | 被试判断：`x`（第一个更响）/ `y`（第二个更响）/ `equal`（差不多） |
| `rt_ms` | 反应时（毫秒，从第二个声音播完到按键瞬间；不含按键后的停顿；重听后重新计时） |
| `replay` | 该试次按了几次 `r` 重听（0…`--max-replay`） |
| `is_repeat` | 保留列，**当前恒为 0**（早期的"额外 3 个重复试次"已取消，重复改由 `--reps` 控制） |

`task_ranking.csv`：

| 列 | 含义 |
| --- | --- |
| `timestamp` / `participant` / `session` | 同上 |
| `round` | 第几轮排序（1 / 2） |
| `stimulus` | 被排序的刺激文件名 |
| `rank` | 被试给它的名次（1 = 最轻，6 = 最响） |
| `order_shown` | 该轮的实际播放顺序（用竖线分隔），用来还原"第 i 个声音"对应哪个刺激 |

> `trial` 是"第几次播放"的顺序号，`pair_id` 是"哪一对刺激"的编号，两者不同：同一对在 60 试次里会出现 2 次（AB、BA 各一次），它们的 `pair_id` 相同、`trial` 不同。

操作要点：

- 按键 `1` = 第一个更响，`2` = 第二个更响，`3` = 差不多，`r` = 重听（默认每对最多 1 次，`--max-replay` 可调），`q` = 退出并保存。
- 每次播放前会打印"第 1 个声音 / 第 2 个声音"；两个声音之间默认静音 **1.0 s**。若连续声（电吹风、螺旋桨）仍分不清分界，用 `--isi 1.5` 或 `2.0` 加大间隔（间隔太长会加重响度记忆衰减，别超过 ~2 s）。
- **每次按键后有 0.5 s 停顿**（`--post-pause` 可调），让被试反应过来再继续；反应时按**按键瞬间**计算，不含这段停顿。
- 屏幕只显示"第一个/第二个声音""第 1~6 个声音"，不显示声源与电平。
- **排序任务的输入是从最响到最轻的声音序号**（例如 `4 2 5 1 6 3`），不是给每个声音打名次；输入 `r 3` 重听第 3 个，`r` 全部重听。存进 CSV 的 `rank` 仍按 **1 = 最轻**记录，所以分析不用改。
- 排序任务里 6 个声音之间默认停 **1.0 s**（`--rank-isi` 可调，首次播放和全部重听都生效），留时间记笔记。
- 数据是**追加**写入；同一被试不要重复跑同一场（会重复记录）。中途 `q` 退出后重跑会从 `trial=1` 重新开始，**不会续接**——这时建议换一个 `--session` 标签，分析时按 session 取舍，或直接清掉该被试的行重做。
- 防重复：如果该 `participant + session` 在文件里已有记录，脚本会**拒绝运行**并提示；确实要追加请加 `--force`。
- 启动时会打印实际设备：`[device] 名称 | 宿主 API | default fs 48000 Hz`，可用来确认 `--device` 是否选对。

### 三、ISO 532-1（`iso532_1/src/`）

#### `run_532_1.py` — 跑官方测试信号

```powershell
python iso532_1\src\run_532_1.py            # 全部 24 个
python iso532_1\src\run_532_1.py TS03 TS10  # 指定
```

- 输入：`iso532_1/standards/ISO_532-1/Annex B.3~B.5` 的 wav（48 kHz/16-bit/单声道）+ 校准文件
- 输出：`iso532_1/results/models/<NAME>/{loudness.csv, specloudness.csv, run.json}` 与 `summary_532_1.csv`
- 每个信号在 `iso532_1/work/<NAME>/` 里独立运行（exe 输出落在当前目录）

#### `verify_532_1.py` — 与官方 xlsx 比对

```powershell
python iso532_1\src\verify_532_1.py
```

- 输出：`iso532_1/results/verification/verify_532_1.md`（+ `.csv`）
- 判据：标准 5.1/6.1 的 max(5%, 0.1 sone)，N(t) 全曲线 ±2 ms 容差、最多 1% 点放宽
- 附带 Annex C 锚点检查（1 kHz 40 dB → 1.00 sone）

#### `run_stimuli_532_1.py` — 6 个实验刺激的单值响度

```powershell
python iso532_1\src\run_stimuli_532_1.py
```

- 输入：`iso532_1/stimuli/in_532_1/*.wav`
- 输出：`shared/analysis/model_single_values_532_1.csv`（N5 / Nmax / N_energy / N_cubic）
- **等主观数据锁定后再跑**（保持盲法）

#### `wavio.py`

内部工具（最小 WAV 写入/信息），不单独调用；532-1 的 exe 只接受 `fmt `+`data` 两个块，所以不能用 libsndfile 直接写。

### 四、ISO 532-3（`iso532_3/src/`）

MATLAB 命令统一形式：

```powershell
matlab -batch "addpath('iso532_3\src'); <函数调用>"
```

#### `run_532_3.m` — 跑官方测试信号

```powershell
matlab -batch "addpath('iso532_3\src'); run_532_3"          # 25 个 Annex B + 13 个 Annex C
matlab -batch "addpath('iso532_3\src'); run_532_3('annexB')"
matlab -batch "addpath('iso532_3\src'); run_532_3('annexC')"
```

- 输出：`iso532_3/results/models/<NAME>/{result.mat, loudness.csv}` 与 `summary_532_3.csv`
- Annex B 用 `dBMax=100`；Annex C 用 `dBMax=94`（两套文件电平约定不同，见计划 §5.2）
- 断点续跑：已有 `result.mat` 的信号会跳过

#### `verify_532_3.py` — 与 Table B.1 / Annex C 比对

```powershell
python iso532_3\src\verify_532_3.py
```

- 输出：`iso532_3/results/verification/verify_532_3.md`（+ `.csv`）
- 自定阈值：|ΔN| ≤ max(5%, 0.1 sone)、|Δphon| ≤ max(2%, 0.5 phon)（Annex B/C 为资料性，标准未给容差）

#### `run_stimuli_532_3.m` — 6 个实验刺激的单值响度

```powershell
matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3"
```

- 输入：`iso532_3/stimuli/in_532_3/*.wav`（`dBMax=100`，`ff_32000.mat`）
- 输出：`shared/analysis/model_single_values_532_3.csv`（LTmax / STmax / LTmean_e）与 `stim_<name>_532_3.mat`
- 同样**等主观数据锁定后再跑**

#### `tv2018p.m` / `FilteredSignal2MonauralInstantaneousSpecificLoudnessP.m`

官方 `tv2018.m` 的并行版（只把逐帧循环改成 parfor，去掉画图/写 txt）。与官方版**逐点相同**（`dL=dST=dLT=0`），1 s 信号 47.7 s → 11.7 s。函数签名：

```matlab
[L, ST, LT, instL, instR] = tv2018p(filename, dBMax, filterName)
```

`filterName`：`ff_32000.mat`（自由场）/ `df_32000.mat`（扩散场）/ `ed_32000.mat`（仅中耳）。

### 五、合并与分析（`shared/scripts/`）

#### `merge_model_values.py`

```powershell
python shared\scripts\merge_model_values.py
```

- 合并 `model_single_values_532_1.csv` 与 `..._532_3.csv` → `shared/analysis/model_single_values.csv`

#### `analyze.py`

```powershell
python shared\scripts\analyze.py
python shared\scripts\analyze.py --demo                     # 合成数据自测
python shared\scripts\analyze.py --bootstrap-unit trial     # 强制按试次重抽样
```

- 输入：`shared/data/task_pairwise.csv`、`shared/data/task_ranking.csv`、`shared/analysis/model_single_values.csv`
- 输出：`shared/analysis/analysis.md`、`bt_scale.csv`、`pairwise_agreement.csv`、`fig_bt_scale.png`
- 内容：Bradley-Terry 主观尺度（含 95% CI）、分人尺度、两听者一致性、模型配对一致率 / Spearman / Kendall
- 2 人设计下 bootstrap 自动按**试次**重抽样（`--bootstrap-unit auto`）

#### `sensitivity.py` — 敏感性分析（计划 §7.4）

先跑变体（单值表写到 `model_single_values_532_1_<tag>.csv` / `..._532_3_<tag>.csv`，基础表不受影响）：

```powershell
# 532-1：声场 D；电平 ±10 dB（float Pa 缩放，写进 work/，不改 stimuli/）
python iso532_1\src\run_stimuli_532_1.py --field D --tag D_z0
python iso532_1\src\run_stimuli_532_1.py --level-db -10 --tag F_m10
python iso532_1\src\run_stimuli_532_1.py --level-db +10 --tag F_p10

# 532-3：传递函数 df / ed；电平 ±10 dB（用 dBMax 平移，不重新量化）
matlab -batch "addpath('iso532_3\src'); run_stimuli_532_3('df_32000.mat',0,'df_z0'); run_stimuli_532_3('ed_32000.mat',0,'ed_z0'); run_stimuli_532_3('ff_32000.mat',-10,'ff_m10'); run_stimuli_532_3('ff_32000.mat',+10,'ff_p10')"

python shared\scripts\sensitivity.py
```

- 输入：上面这些变体表 + `bt_scale.csv`（由 `analyze.py` 生成）；主指标取 532-1 的 N5、532-3 的 LTmax
- 输出：`shared/analysis/sensitivity.md`、`sensitivity.csv`
- 内容：每个条件相对基准的排序 Kendall τ，以及与该主观 BT 尺度的 ρ / 配对一致率 / 量程

### 六、实现校验（只在需要复查时跑）

```powershell
python iso532_1\src\run_532_1.py
python iso532_1\src\verify_532_1.py
matlab -batch "addpath('iso532_3\src'); run_532_3"
python iso532_3\src\verify_532_3.py
```

结果：532-1 **24/24**、532-3 **38/38** 通过；明细见 `iso532_1/results/verification/verify_532_1.md` 与 `iso532_3/results/verification/verify_532_3.md`。

### 七、报告与 Word 导出（`report/`）

```powershell
python report\make_figs.py     # 图 3、图 4 → report/figs/
python report\make_docx.py     # report/report.md → report/report.docx
```

- `report.md` 是正文唯一源；`make_docx.py` 用 pandoc 转 docx，再用 python-docx 设置中文字体（正文宋体、标题黑体）、A4 页面、页脚页码、图表排版与表格列宽/字号。
- 需要 `pandoc` 和 `python-docx`；改动 `report.md` 后重跑 `make_docx.py` 即可，脚本会覆盖 `report.docx`。

## 注意事项

- 532-1 的 exe 只接受只含 `fmt `+`data` 两个块的 WAV（仓库内脚本都会这样写）。
- 532-3 的 `tv2018.m` 含 `addpath(genpath(pwd))`，必须在 `iso532_3/standards/ISO_532-3/` 下运行，不要在项目根目录跑。
- `--gain-db` 只改变播放电平，不影响模型输入。
- Windows 终端若中文显示乱码，先执行 `chcp 65001`（脚本按 UTF-8 输出）。
- **复现前先读计划 §5.4「已知坑」**（13 条：WAV 头、Pa 单位、`dBMax` 的含义、包内信号格式不统一、N5 的静音约定、并行版改动说明等）。
