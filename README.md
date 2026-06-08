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
| **One-Click Auto** | Analyzes brightness histogram, dark-pixel ratio, and standard deviation to pick the best method and parameters automatically |
| **5 Enhancement Methods** | CLAHE, Gamma Correction, MSRCR, Adaptive Brightness/Contrast, Histogram Equalization |
| **Image & Video** | Processes both still images and video files frame by frame with progress tracking |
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
