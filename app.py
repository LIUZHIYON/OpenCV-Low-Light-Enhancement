"""
Low-Light Image & Video Enhancer - Flask Web Application
Provides a web interface for uploading and enhancing low-light images/videos.
"""
import os
import uuid
import time
import threading
from flask import (Flask, render_template, request, jsonify,
                   send_file, send_from_directory)
from werkzeug.utils import secure_filename
import cv2
import numpy as np

from core.enhancer import LowLightEnhancer
from core.video_processor import VideoProcessor

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024  # 500 MB
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
app.config["RESULT_FOLDER"] = os.path.join(os.path.dirname(__file__), "results")

ALLOWED_IMAGE = {"png", "jpg", "jpeg", "bmp", "tiff", "tif", "webp"}
ALLOWED_VIDEO = {"mp4", "avi", "mov", "mkv", "wmv", "flv"}

enhancer = LowLightEnhancer()
video_processor = VideoProcessor(enhancer)

# Track processing progress
_progress = {}


def allowed_file(filename: str, file_type: str) -> bool:
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    allowed = ALLOWED_IMAGE if file_type == "image" else ALLOWED_VIDEO
    return ext in allowed


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    """Upload an image or video file."""
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400

    file_type = request.form.get("type", "image")
    if not allowed_file(file.filename, file_type):
        return jsonify({"error": f"Unsupported file format"}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    file.save(save_path)

    return jsonify({
        "filename": unique_name,
        "path": save_path,
        "type": file_type
    })


@app.route("/preview/<filename>")
def preview(filename: str):
    """Preview an uploaded image or the first frame of a video."""
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(path):
        path = os.path.join(app.config["RESULT_FOLDER"], filename)

    if not os.path.exists(path):
        return jsonify({"error": "File not found"}), 404

    ext = filename.rsplit(".", 1)[-1].lower()
    if ext in ALLOWED_IMAGE:
        return send_file(path, mimetype=f"image/{'jpeg' if ext == 'jpg' else ext}")

    # For video, extract first frame as preview
    frame = VideoProcessor.extract_frame(path, 0)
    if frame is not None:
        preview_name = f"{filename}.preview.jpg"
        preview_path = os.path.join(app.config["RESULT_FOLDER"], preview_name)
        cv2.imwrite(preview_path, frame)
        return send_file(preview_path, mimetype="image/jpeg")

    return jsonify({"error": "Cannot generate preview"}), 500


@app.route("/process", methods=["POST"])
def process():
    """Enhance an uploaded image or video."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "Invalid request"}), 400

    filename = data.get("filename", "")
    method = data.get("method", "clahe")
    clip_limit = float(data.get("clip_limit", 3.0))
    tile_grid_size = int(data.get("tile_grid_size", 8))
    gamma = float(data.get("gamma", 1.5))
    alpha = float(data.get("alpha", 1.3))
    beta = float(data.get("beta", 40.0))

    input_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(input_path):
        return jsonify({"error": "File not found"}), 404

    ext = filename.rsplit(".", 1)[-1].lower()
    result_name = f"enhanced_{filename.split('.')[0]}_{method}.{ext}"
    result_path = os.path.join(app.config["RESULT_FOLDER"], result_name)

    try:
        if ext in ALLOWED_IMAGE:
            image = cv2.imread(input_path)
            if image is None:
                return jsonify({"error": "Cannot read image"}), 400

            enhanced = enhancer.enhance(
                image, method=method, clip_limit=clip_limit,
                tile_grid_size=tile_grid_size, gamma=gamma,
                alpha=alpha, beta=beta
            )
            cv2.imwrite(result_path, enhanced)

        elif ext in ALLOWED_VIDEO:
            def progress_callback(current, total):
                task_id = f"video_{filename}"
                _progress[task_id] = int(current / max(total, 1) * 100)

            video_processor.process(
                input_path, result_path, method=method,
                clip_limit=clip_limit, tile_grid_size=tile_grid_size,
                gamma=gamma, alpha=alpha, beta=beta,
                progress_callback=progress_callback
            )
        else:
            return jsonify({"error": "Unsupported format"}), 400

        return jsonify({
            "result_filename": result_name,
            "result_path": result_path,
            "method": method
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/download/<filename>")
def download(filename: str):
    """Download a processed file."""
    result_path = os.path.join(app.config["RESULT_FOLDER"], filename)
    if not os.path.exists(result_path):
        return jsonify({"error": "Result not found"}), 404
    return send_file(result_path, as_attachment=True)


@app.route("/progress/<task_id>")
def progress(task_id: str):
    """Get video processing progress."""
    pct = _progress.get(task_id, 0)
    return jsonify({"progress": pct, "task_id": task_id})


@app.route("/auto_params", methods=["POST"])
def auto_params():
    """Auto-estimate enhancement parameters from an uploaded image."""
    data = request.get_json()
    filename = data.get("filename", "")
    input_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(input_path):
        return jsonify({"error": "File not found"}), 404

    image = cv2.imread(input_path)
    if image is None:
        return jsonify({"error": "Cannot read image"}), 400

    alpha, beta = enhancer.auto_adjust(image)
    return jsonify({"alpha": alpha, "beta": beta})


if __name__ == "__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["RESULT_FOLDER"], exist_ok=True)
    app.run(host="127.0.0.1", port=5000, debug=True)
