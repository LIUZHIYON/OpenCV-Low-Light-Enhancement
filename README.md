<p align="center">
  <em>English</em> &nbsp;|&nbsp; <a href="#chinese">中文</a>
</p>

# NightLift — Low-Light Image & Video Enhancer

**NightLift** is a web-based low-light enhancement tool built entirely on OpenCV. It provides five classical enhancement algorithms with an intelligent auto-analyzer that inspects brightness distribution and selects the optimal method and parameters — one click, no tuning required.

Supports both **images** and **videos**, with side-by-side preview and direct result download.

---

## Quick Start

```bash
git clone git@github.com:LIUZHIYON/OpenCV-Low-Light-Enhancement.git
cd OpenCV-Low-Light-Enhancement
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser. Drag an image or video onto the upload zone, click **Auto Enhance**, and download the result.

---

## Features

| Feature | Description |
|---------|-------------|
| **Auto Enhance** | Analyzes brightness histogram, dark-pixel ratio, and std to automatically pick the best method and parameters |
| **5 Methods** | CLAHE, Gamma Correction, MSRCR, Adaptive Brightness/Contrast, Histogram Equalization |
| **Image & Video** | Processes still images and video files frame by frame with progress tracking |
| **Side-by-Side Preview** | Original and enhanced views displayed together for direct comparison |
| **Parameter Tuning** | All method parameters exposed as sliders for manual fine-tuning |
| **Download** | Save enhanced results locally with one click |

---

## Enhancement Methods

| Method | Algorithm | Best For | Key Parameter |
|--------|-----------|----------|---------------|
| **CLAHE** | Contrast Limited Adaptive Histogram Equalization (LAB L-channel) | Most general low-light scenes | `clip_limit` |
| **Gamma** | Power-law transformation (`gamma > 1` brightens) | Uniformly underexposed images | `gamma` |
| **MSRCR** | Multi-Scale Retinex with Color Restoration (Gaussian σ = 15, 80, 250) | Extremely dark images | — |
| **Adaptive** | Linear transform (`dst = alpha * src + beta`) | Mild underexposure | `alpha`, `beta` |
| **HE** | Histogram Equalization (HSV V-channel) | Baseline / reference | — |

---

## Auto-Analyze Logic

When an image is uploaded (or **Auto Enhance** is clicked), the system:

1. Converts to grayscale, computes `mean`, `std`, and histogram
2. Calculates dark-pixel ratio (pixels with value ≤ 50)
3. Classifies brightness into five levels

| Brightness Level | Condition | Recommended Method | Parameter Strategy |
|------------------|-----------|-------------------|-------------------|
| Extremely dark | `mean < 30` or `dark > 65%` | **MSRCR** | clip_limit = 5.0 |
| Very dark | `mean 30–55` or `dark > 40%` | **CLAHE** | clip_limit = 4.0–8.0 (linear with mean), tile 6 or 8 |
| Dark | `mean 55–90` or `dark > 20%` | **CLAHE** | clip_limit = 3.0–5.0 (linear with mean) |
| Slightly dark | `mean 90–130` | **Adaptive** | alpha/beta computed from mean |
| Moderate | `mean > 130` | **Gamma** or **CLAHE** | gamma = 1.15 (low contrast → CLAHE 2.0) |

Parameters are not fixed; `clip_limit`, `alpha`, and `beta` scale linearly with brightness, so every image gets a tailored configuration.

---

## Project Structure

```
OpenCV-Low-Light-Enhancement/
├── app.py                    # Flask web application (routes & API)
├── requirements.txt          # Python dependencies
├── .gitignore
├── core/
│   ├── __init__.py
│   ├── enhancer.py           # Enhancement algorithms + auto-analyzer
│   └── video_processor.py    # Frame-by-frame video processing
├── templates/
│   └── index.html            # Web UI
├── static/
│   ├── css/style.css
│   └── js/main.js            # Frontend logic (upload, auto, preview, download)
├── uploads/                  # Uploaded originals (gitignored)
└── results/                  # Processed outputs (gitignored)
```

---

## API Endpoints

| Method | Route | Description |
|--------|-------|-------------|
| `GET` | `/` | Web interface |
| `POST` | `/upload` | Upload image or video file |
| `POST` | `/analyze` | Analyze image, return recommended method & parameters |
| `POST` | `/process` | Enhance with specified method and parameters |
| `POST` | `/auto_enhance` | One-click: analyze + enhance |
| `GET` | `/preview/<filename>` | Serve original or result for preview |
| `GET` | `/download/<filename>` | Download processed file |
| `GET` | `/progress/<task_id>` | Video processing progress |

---

## Dependencies

- **Python** ≥ 3.8
- **Flask** ≥ 2.3
- **opencv-python** ≥ 4.8
- **NumPy** ≥ 1.24

---

## License

MIT

---

<h2 id="chinese">中文文档</h2>

<p align="center">
  <a href="#nightlift--low-light-image--video-enhancer">English</a> &nbsp;|&nbsp; <em>中文</em>
</p>

# NightLift — 低光照图像与视频增强工具

**NightLift** 是一个完全基于 OpenCV 构建的低光照增强 Web 工具。内置五种经典增强算法，并配备智能自动分析器——通过检测亮度分布自动选择最佳方法和参数，无需手动调参，一键完成。

支持**图像**和**视频**处理，提供左右对比预览和结果下载。

---

## 快速开始

```bash
git clone git@github.com:LIUZHIYON/OpenCV-Low-Light-Enhancement.git
cd OpenCV-Low-Light-Enhancement
pip install -r requirements.txt
python app.py
```

浏览器打开 `http://127.0.0.1:5000`，拖入图片或视频到上传区，点击 **Auto Enhance**，即可下载增强结果。

---

## 功能

| 功能 | 说明 |
|------|------|
| **一键自动增强** | 分析亮度直方图、暗像素比例和标准差，自动选择最佳方法及参数 |
| **五种增强方法** | CLAHE、Gamma 校正、MSRCR、自适应亮度/对比度、直方图均衡化 |
| **图像 & 视频** | 支持静态图像和视频逐帧处理，视频处理带进度条 |
| **左右对比预览** | 原图与增强结果并排显示，方便对比 |
| **参数调节** | 所有方法参数可通过滑块手动微调 |
| **结果下载** | 一键保存增强后的文件到本地 |

---

## 增强方法

| 方法 | 算法 | 适用场景 | 关键参数 |
|------|------|----------|----------|
| **CLAHE** | 限制对比度自适应直方图均衡化（LAB L 通道） | 大多数低光照场景 | `clip_limit` |
| **Gamma** | 幂律变换（`gamma > 1` 提亮暗部） | 整体欠曝图像 | `gamma` |
| **MSRCR** | 多尺度 Retinex 与色彩恢复（Gaussian σ = 15, 80, 250） | 极端低光照图像 | — |
| **Adaptive** | 线性变换（`dst = alpha * src + beta`） | 轻微欠曝 | `alpha`, `beta` |
| **HE** | 直方图均衡化（HSV V 通道） | 基准对照 | — |

---

## 自动分析逻辑

上传图像后（或点击 **Auto Enhance**），系统会：

1. 转为灰度图，计算均值（`mean`）、标准差（`std`）和直方图
2. 计算暗像素比例（像素值 ≤ 50）
3. 将亮度分为五个等级

| 亮度等级 | 判定条件 | 推荐方法 | 参数策略 |
|----------|----------|----------|----------|
| 极端暗 | `mean < 30` 或 `dark > 65%` | **MSRCR** | clip_limit = 5.0 |
| 非常暗 | `mean 30–55` 或 `dark > 40%` | **CLAHE** | clip_limit = 4.0–8.0（随 mean 线性计算），tile 6 或 8 |
| 较暗 | `mean 55–90` 或 `dark > 20%` | **CLAHE** | clip_limit = 3.0–5.0（随 mean 线性计算） |
| 稍暗 | `mean 90–130` | **Adaptive** | alpha/beta 由 mean 计算得出 |
| 正常 | `mean > 130` | **Gamma** 或 **CLAHE** | gamma = 1.15（低对比度 → CLAHE 2.0） |

参数并非固定值；`clip_limit`、`alpha`、`beta` 随亮度线性浮动，每张图都会获得定制配置。

---

## 项目结构

```
OpenCV-Low-Light-Enhancement/
├── app.py                    # Flask Web 应用（路由与 API）
├── requirements.txt          # Python 依赖
├── .gitignore
├── core/
│   ├── __init__.py
│   ├── enhancer.py           # 增强算法 + 自动分析器
│   └── video_processor.py    # 视频逐帧处理
├── templates/
│   └── index.html            # Web 界面
├── static/
│   ├── css/style.css
│   └── js/main.js            # 前端逻辑（上传、自动、预览、下载）
├── uploads/                  # 上传原始文件（gitignore）
└── results/                  # 处理结果（gitignore）
```

---

## API 接口

| 方法 | 路由 | 说明 |
|------|------|------|
| `GET` | `/` | Web 界面 |
| `POST` | `/upload` | 上传图像或视频文件 |
| `POST` | `/analyze` | 分析图像，返回推荐方法和参数 |
| `POST` | `/process` | 使用指定方法和参数进行增强 |
| `POST` | `/auto_enhance` | 一键：分析 + 增强 |
| `GET` | `/preview/<filename>` | 提供原图或结果的预览 |
| `GET` | `/download/<filename>` | 下载处理后的文件 |
| `GET` | `/progress/<task_id>` | 视频处理进度 |

---

## 依赖

- **Python** ≥ 3.8
- **Flask** ≥ 2.3
- **opencv-python** ≥ 4.8
- **NumPy** ≥ 1.24

---

## License

MIT
