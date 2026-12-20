# VideoShot — 视频字幕初步提取工具

## 开发背景

本工具源于「李文亚 Wiki」的编写需求。我们使用 `liwenya-universe` 世界观技能包来整理与创作李文亚相关的 Wiki 条目；而要确保条目内容准确、人物与事件脉络清晰，前提是先有可靠的字幕文本作为素材基础——只有先把李文亚视频里「说了什么、发生了什么」提取出来，才能进行后续的 Wiki 撰写与人物 / 事件分析。

为此我们尝试了多种字幕获取方案，最终发现：**对视频画面做 OCR 是准确率最高的一条路径**。于是便有了这个「视频字幕初步提取工具」（VideoShot）——它负责把视频画面中的文字（内嵌字幕、标题、台标等）逐帧识别并拼接，产出可供人工与 AI 进一步处理的文本线索。

更进一步：当我们把 OCR 提取结果与视频平台自带的字幕相互结合、再交给 AI 做分析校准时，可以得到准确率很高的成品字幕。围绕这条「OCR + 平台字幕 → AI 分析」的流水线，衍生出了配套项目 **video_sub_fix**你可以在[[https://github.com/ylhcqN/liwenya_video_sub]] 上查看示例

- **video_sub_fix**
- 仓库地址：[[https://github.com/ylhcqN/liwenya_video_sub]]
- 定位：在字幕提取基础上，结合平台字幕并进行 AI 分析，产出高准确率字幕。

> 一句话总结分工：**VideoShot 解决「从画面拿到字」这一步；video_sub_fix 解决「把字变成准字幕」这一步。liwenya_video_sub 汇总结果** 两者共同服务于李文亚 Wiki 的素材建设。

## 用途简介

本工具用于对视频进行**初步**字幕提取。它采用「**抽帧 + OCR**」的方式：定时从视频画面中抽取图像帧，使用 OCR 引擎识别画面中出现的文字（如内嵌字幕、标题、台标文字、弹幕等），并将各帧识别结果按时间顺序逐帧拼接，输出为一个纯文本文件（`.txt`）。

整体工作流程如下：

1. **输入视频路径** —— 通过命令行 `-p` 参数传入，或进入交互模式手动输入。
2. **可视化裁剪区域选择** —— 弹出图形界面（GUI）选择器，让用户框定字幕所在的画面纵向区域（起始 / 结束百分比），以只截取含字幕的条带，减少干扰与计算量。
3. **抽帧** —— 调用 `ffmpeg` 按固定帧率从视频中抽取图像帧，保存到视频同级目录下的 `<视频名>_frames/` 文件夹（默认每秒 1 帧，文件名形如 `frame_0001.jpg`）。
4. **OCR 识别与拼接** —— 对每一帧调用本地 `lw.PPOCR.Vulkan` OCR 服务识别文字（Vulkan GPU 推理，PP-OCRv6 Small 模型），将每帧识别出的文本以空格拼接后写入 `<视频名>.txt`，一行对应一帧。OCR 服务需**用户手动拉起**，脚本只负责连接与发请求。

> ⚠️ 本工具是**初步**提取手段，输出的是「画面里出现了哪些字」的粗粒度线索，而非可直接使用的精校字幕。
> ⚠️ 推荐使用video_sub_fix，仓库地址：https://github.com/ylhcqN/video_sub_fix进行后续的处理操作

---

## ⚠️ 重要说明：提取结果未去重，需后期校准

**本工具输出的 OCR 字幕未做任何去重、时序对齐或语义合并处理。** 由于采用固定帧率逐帧识别，相邻多帧很可能识别出相同或高度相似的字幕文本，导致 `.txt` 中存在大量重复行。

> 📌 **抽帧间隔说明（按代码实际实现）**：本程序实际抽帧参数为 `fps=1`，即**每秒截取 1 帧**（约每 1 秒一帧），而非更密集的采样。该间隔由 `main2.py` 中 `ffmpeg` 的 `-vf fps=1` 决定，如需调整请修改该参数。

因此，OCR 结果**不能直接作为最终字幕使用**，必须进入后期校准流程：

- **与平台字幕结合**：将本工具的结果与视频平台（如 B 站、YouTube 等）自带的官方/字幕文件对照、互补。
- **与本地语音识别（ASR）字幕结合**：与本地语音转写（如 Whisper 等 ASR 方案）产出的字幕相互印证、交叉校准，弥补 OCR 对画面遮挡、艺术字、快速切换等场景的漏识。

只有经过「**OCR + 平台字幕 + 本地 ASR 字幕**」三方合并、去重、时序对齐后的结果，才能作为可靠的字幕交付物。

---

## 环境要求

| 依赖 | 类型 | 说明 |
| --- | --- | --- |
| Python 3.12+ | 运行时 | 由 `uv` 管理，见 `.python-version` |
| `uv` | 工具 | 管理 Python 版本与虚拟环境依赖 |
| `ffmpeg` / `ffprobe` | 系统级二进制 | **非 pip 包**，需独立安装并加入 `PATH` |
| `Pillow` | Python 库 | 图像处理（tkinter 预览、帧缩放），由 `uv sync` 安装 |
| Vulkan Loader + 显卡驱动 | 系统级 | OCR 引擎需要 Vulkan 1.1 设备；运行时**不需要** Python/Vulkan SDK |
| `core/` 部署包 | 需自行下载 | lw.PPOCR.Vulkan v1.0.1，含原生库、HTTP 服务、PP-OCRv6 Small/Medium/Tiny 模型；**不含在本仓库中**，见安装步骤 3 |

> 本程序依赖 **图形界面（tkinter）**，需在带有桌面环境的系统中运行（裁剪区域选择器需要显示器）。
> OCR 引擎走 **Vulkan GPU**，没有 CPU 回退：无兼容设备会明确报错。已验证设备为 AMD Radeon 780M（集显）。
> Python 侧**不再需要** PaddleOCR / onnxruntime / numpy —— 这些都由 `core/` 的原生服务承担。

---

## 安装步骤

### 1. 安装系统依赖：ffmpeg / ffprobe

`ffmpeg` 不是 Python 包，需按操作系统安装：

- **Ubuntu / Debian**
  ```bash
  sudo apt update && sudo apt install -y ffmpeg
  ```
- **macOS (Homebrew)**
  ```bash
  brew install ffmpeg
  ```
- **Windows**
  到 https://ffmpeg.org/download.html 下载并解压，将 `bin/` 目录加入系统 `PATH`。

验证：
```bash
ffmpeg -version
ffprobe -version
```

### 2. 用 uv 安装 Python 依赖

本项目用 `uv` 管理虚拟环境（`.venv`，Python 3.12）。依赖声明在 `pyproject.toml`，只有 Pillow：

```bash
uv sync
```

这会自动创建/同步 `.venv` 并安装依赖。之后所有脚本用 `.venv/bin/python` 运行（或先 `source .venv/bin/activate`）。

### 3. 自行下载 OCR 引擎（`core/` 部署包）

**本仓库不包含 `core/` 目录**（第三方 Apache-2.0 二进制，约 216 MB），请自行从上游下载并放到项目根目录：

- 发布页：https://github.com/lxw112190/lw.PPOCR.Vulkan/releases
- Linux 包：`lw.PPOCR.Vulkan-v1.0.1-linux-x64-full-ocr.tar.gz`
- Windows 包：`lw.PPOCR.Vulkan-v1.0.1-windows-x64-full-ocr.zip`
- 两个包都有同名 `.sha256` 校验文件，建议下载后用 `sha256sum -c`（Linux）或 `certutil -hashfile`（Windows）核对。

下载后解压，把解压出的目录**重命名为 `core`** 放到项目根目录。完整目录树应为：

```
videoshottosub/                       # 项目根（本仓库）
├── main2.py                          # 主程序：GUI 裁剪 + 抽帧
├── files.py                          # OCR 调度与结果写盘
├── batch.py                          # 批量调度
├── lwvk_client.py                    # HTTP 客户端（标准库）
├── start-ocr.sh                      # OCR 服务启动脚本（先 cd 到自身目录再启动）
├── lwvk-http-service.json            # OCR 服务配置（GPU 编号 / 模型规格）
├── pyproject.toml / uv.lock          # uv 依赖
├── .python-version                   # 3.12
├── README.md / LICENSE               # 本项目：MITNC-1.0（MIT + NO CLAUDE）
└── core/                             # ← 你下载解压后放这里（不进 git）
    ├── liblw.PPOCR.Vulkan.so         # Linux 原生库（Windows 包为 .dll）
    ├── lw-ppocr-vulkan-http-service  # HTTP 服务程序（Windows 为 .exe）
    ├── lw-ppocr-vulkan-probe         # 设备探测程序（Windows 为 .exe）
    ├── run-http-service.sh           # Windows 包为 run-http-service.bat
    ├── http-service.json             # 包自带默认配置（本项目不用，用项目根那份）
    ├── models/onnx/                  # 三套 ONNX 模型 + 字典
    │   ├── ppocrv6-tiny/
    │   ├── ppocrv6-small/            # 本项目默认用这个
    │   └── ppocrv6-medium/
    ├── www/                          # Web 页面
    ├── schemas/ docs/ examples/ sdk/
    ├── LICENSE NOTICE licenses/      # 上游 Apache-2.0 及 MIT 组件许可（勿删改）
    └── BUILD-INFO.json RELEASE_VERSION
```

> 注意：Windows 用户请把包内文件**直接放在 `core/` 下**（不要多套一层子目录），否则客户端里的 `core/lw-ppocr-vulkan-http-service` 等相对路径会找不到。

放好后先探测可用的 Vulkan 设备，记下要用的 GPU 编号：

```bash
./core/lw-ppocr-vulkan-probe
```

示例输出（`device_type=1` 为真实 GPU，`4` 为软件渲染仅用于兼容测试）：
```
[0] AMD Radeon 780M Graphics (RADV PHOENIX) | device_type=1
[1] llvmpipe (LLVM ...)                      | device_type=4
```

若编号不是 `0`，修改项目根的 `lwvk-http-service.json` 里的 `device_index`。模型规格默认 Small（`model_root` 指向 `core/models/onnx/ppocrv6-small`），可按需改为 `ppocrv6-tiny` 或 `ppocrv6-medium`。服务配置与 core 部署包分离，升级 core 时不会被覆盖。

### 4. 手动拉起 OCR 服务（每次使用前）

**服务由用户手动启动，Python 脚本不会自动拉起。** 在一个终端里运行启动脚本：

```bash
# 直接用绝对路径即可：脚本会先 cd 到自身所在目录，再启动服务
/path/to/videoshottosub/start-ocr.sh   # 改成你的 videoshottosub 目录
```

脚本内部会先 `cd` 到**脚本所在目录**（不是你运行时所在的目录），因此从任何位置调用都能正确找到 `core/` 和配置；随后设置 `LD_LIBRARY_PATH` 并启动服务。若服务程序或配置缺失，脚本会给出明确报错。

> Windows 用户请跳过本节，按文末「Windows 系统注意事项」用包内 `run-http-service.bat` 启动；`start-ocr.sh` 是 bash 脚本，Windows 不适用。

看到 `HTTP service ready: http://127.0.0.1:8787` 即就绪。可验证：

```bash
curl http://127.0.0.1:8787/health
# {"api_version":1,"ok":true,...,"status":"ready"}
```

该服务是**单引擎串行 + 有界队列**，一个实例即可承接 `batch.py` 的多个并发进程；保持这个终端开着，跑完 OCR 后按 `Ctrl+C` 关闭即可。若服务未启动，脚本会直接报错并给出上述启动命令，不会静默失败。

---

## 使用方法

> 前置：先按上面「步骤 4」手动拉起 OCR 服务并保持运行。

### 单视频处理

```bash
# 方式一：命令行直接指定视频路径
.venv/bin/python main2.py -p /path/to/video.mp4

# 方式二：不带参数运行，进入交互模式手动输入路径
.venv/bin/python main2.py
```

运行后：
1. 弹出**裁剪区域选择器**窗口，拖动上 / 下边界（红色 / 青色线条）框定字幕区域，可前后跳转 3 秒预览不同时间点的画面，确认后点击「确定」。
2. 程序自动抽帧并逐帧 OCR，最终生成 `<视频名>.txt`（位于视频同级目录）。

### 批量处理

`batch.py` 可扫描整个文件夹下的视频文件，并以多线程并发调用 `main2.py`：

```bash
# 指定文件夹，默认 4 线程
.venv/bin/python batch.py -p /path/to/videos/

# 自定义并发线程数
.venv/bin/python batch.py -p /path/to/videos/ -w 8

# 不带参数运行，交互输入文件夹路径
.venv/bin/python batch.py
```

支持扩展名：`mp4, avi, mkv, mov, flv, wmv, webm, ts, m4v, mpg, mpeg`。

> 注意：批量模式仍会为每个视频弹出 GUI 选择器，需人工逐次确认裁剪区域；适合在有显示环境、可接受交互介入的机器上运行。

---

## 输出说明

- **抽帧图片**：`视频同级目录/<视频名>_frames/frame_XXXX.jpg`
- **OCR 文本**：`视频同级目录/<视频名>.txt`，**每一行对应一帧**，内容为该帧识别到的文字（以空格拼接）。

示例 `.txt` 内容：

```
欢迎收看本期节目
本期我们来聊聊人工智能
人工智能正在改变世界
人工智能正在改变世界
```

（注意：如上所示，相邻帧重复属正常现象，需按「重要说明」一节做去重与校准。）

---

## 项目结构

| 文件 | 作用 |
| --- | --- |
| `main2.py` | 主程序：参数解析、调用 GUI 选择器、抽帧、串接 OCR |
| `files.py` | 图片枚举与逐帧 OCR 调度、结果写盘（已改用 lw.PPOCR.Vulkan 后端） |
| `lwvk_client.py` | lw.PPOCR.Vulkan HTTP 客户端：健康检查、发请求、解析文字；**不负责启动服务** |
| `batch.py` | 批量扫描文件夹并以多线程调用 `main2.py` |
| `lwvk-http-service.json` | OCR 服务配置（GPU 编号、模型规格、队列/超时），与 core 分离 |
| `pyproject.toml` | uv 依赖声明（Python 3.12 + Pillow） |
| `core/` | **需自行下载**（见安装步骤 3，不进 git）：lw.PPOCR.Vulkan v1.0.1 部署包，含原生库、HTTP 服务、探测程序、ONNX 模型 |

---

## 许可证与合规

本项目自身采用 **MITNC-1.0（MIT + NO CLAUDE License）**，见根目录 `LICENSE`；SPDX 标识为 `LicenseRef-MITNC-1.0`。许可原文来自 https://github.com/the-shop/mitnc ，版权行已改为本项目作者。

**MITNC-1.0 是什么**：在标准 MIT 许可基础上增加一条**排除条款**——排除 Anthropic, PBC 及其关联方、代表其行事的人员，以及其拥有/运营的爬虫、训练与评测流水线、模型与产品（含 Claude、Claude Code 等）获得任何权利，并保留文本与数据挖掘权（EU DSM 指令 4(3) 条）。对**其他所有人**仍是宽松的 MIT 条款：可自由复制、修改、合并、发布、分发、再许可与销售。

> 注意：因含针对特定主体的限制，MITNC-1.0 **不是** OSI 开源许可，也不是 FSF 自由软件，GitHub 会显示为 `Other` / 自定义许可（属于 source-available 而非 open source）。这是有意为之的选择，若你希望项目被认定为开源，需改用标准 MIT 等 OSI 许可。

集成的 OCR 引擎 `core/`（lw.PPOCR.Vulkan v1.0.1）是**第三方组件，保持其原有许可不变**：Apache-2.0，内含若干 MIT 组件（nlohmann/json、cpp-httplib、fmt、spdlog、stb、lw.PPOCR.C）与 Apache-2.0 的 PaddleOCR 模型。`core/` 不随本仓库分发，由用户自行下载。

履行的义务：

- **本项目代码的再分发**：按 MITNC-1.0 第 1 条，须保留版权声明、许可声明及第 2 条（排除条款）；任何再分发、再许可或衍生作品（含由其产出的权重、数据集、benchmark）须继续受第 2 条约束，不得许可给 Excluded Party。
- **保留 core 许可证原文**：`core/LICENSE`（Apache-2.0）、`core/NOTICE`（作者与第三方归属声明）、`core/licenses/`（各 MIT 组件完整文本）均随 `core/` 原样保留，**不要删除或修改**。
- **保留归属声明**：`core/NOTICE` 记录了上游作者「天天代码码天天」及各第三方来源与提交号，必须随分发保留；Apache-2.0 第 6 条不授予使用上游商标/产品名称做背书的权限，不要在宣传中暗示上游为本项目背书。
- **组合而非混编**：本项目通过 HTTP 把 `core/` 作为**独立服务进程**调用，并未把其源码并入本项目代码，也未做静态链接；两套许可各管各的，互不冲突。若将来把 `core/` 的 C/C++ 源码直接编入本程序，那部分仍须遵守 Apache-2.0，需重新评估。
- **模型随包提供**：`core/` 部署包已含模型与字典，初次下载后运行时不需要再联网拉取，也不会引入未声明的第三方依赖。

> 以上为基于许可证文本的工程说明，不构成法律意见。若要对外分发，建议核对上游发布附件的实际许可与 NOTICE，必要时咨询法务。

---

## Windows 系统注意事项

`core/` 需按平台自行下载（见安装步骤 3）。在 Windows 上使用时需注意：

1. **下载 Windows 包**：从 https://github.com/lxw112190/lw.PPOCR.Vulkan/releases 下载 `lw.PPOCR.Vulkan-v1.0.1-windows-x64-full-ocr.zip`（及同名 `.sha256` 校验），解压后把内容放到项目根的 `core/` 目录（不要多套一层子目录）。**Linux 的 `.so` 无法在 Windows 加载**；Windows 包里是 `lw.PPOCR.Vulkan.dll` 和 `lw-ppocr-vulkan-http-service.exe`。
2. **启动方式不同**：Windows 用包内 `run-http-service.bat` 启动（客户端报错提示会自动给出对应的 `.bat` 命令），无需设置 `LD_LIBRARY_PATH`。服务同样监听 `127.0.0.1:8787`，`lwvk_client.py` 无需改动。
3. **配置路径**：`lwvk-http-service.json` 里的 `model_root` / `web_root` 用正斜杠（如 `core/models/onnx/ppocrv6-small`），Windows 下同样有效；`device_index` 必须按 Windows 机器上 `lw-ppocr-vulkan-probe.exe` 的输出重新确认，换机后编号可能变化。
4. **系统要求**：仅 Windows **10 / 11 x64**；不支持 Win7/8、x86、ARM64、macOS。需安装匹配显卡驱动（提供 `vulkan-1.dll` 与 Vulkan 1.1 设备）。Windows 包使用静态 MSVC 运行库，但仍依赖系统 API 和显卡驱动，**不能只复制 DLL 代替装驱动**。
5. **Python 侧**：用 uv 建环境，Windows 下解释器路径为 `.venv\Scripts\python.exe`（本文命令中的 `.venv/bin/python` 需相应替换）；`ffmpeg` / `ffprobe` 需单独安装并加入 `PATH`；GUI 裁剪选择器依赖 tkinter。
6. **无 CPU 回退、无 WinForms 依赖**：本项目只用 HTTP 服务，不需要 .NET Framework / WinForms；但没有兼容 Vulkan 设备时服务会明确报错，不会静默回退 CPU。

---

## 声明

除**本 README 文档**与软件内的**图形界面裁剪区域选择器（CropSelector）**由 AI 构建外，本项目其余所有代码与逻辑（抽帧、OCR 调用、批量调度等）均由人工编写构建。
