"""
Low-Light Image & Video Enhancer - Flask Web Application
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
app.config["MAX_CONTENT_LENGTH"] = 500 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = os.path.join(os.path.dirname(__file__), "uploads")
app.config["RESULT_FOLDER"] = os.path.join(os.path.dirname(__file__), "results")

ALLOWED_IMAGE = {"png", "jpg", "jpeg", "bmp", "tiff", "tif", "webp"}
ALLOWED_VIDEO = {"mp4", "avi", "mov", "mkv", "wmv", "flv"}

enhancer = LowLightEnhancer()
video_processor = VideoProcessor(enhancer)

_progress = {}


def allowed_file(filename, file_type):
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    allowed = ALLOWED_IMAGE if file_type == "image" else ALLOWED_VIDEO
    return ext in allowed


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/upload", methods=["POST"])
def upload():
    if "file" not in request.files:
        return jsonify({"error": "No file provided"}), 400
    file = request.files["file"]
    if file.filename == "":
        return jsonify({"error": "No file selected"}), 400
    file_type = request.form.get("type", "image")
    if not allowed_file(file.filename, file_type):
        return jsonify({"error": "Unsupported file format"}), 400

    ext = file.filename.rsplit(".", 1)[-1].lower()
    unique_name = f"{uuid.uuid4().hex}.{ext}"
    save_path = os.path.join(app.config["UPLOAD_FOLDER"], unique_name)
    file.save(save_path)

    return jsonify({"filename": unique_name, "path": save_path, "type": file_type})


@app.route("/preview/<filename>")
def preview(filename):
    path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(path):
        path = os.path.join(app.config["RESULT_FOLDER"], filename)
    if not os.path.exists(path):
        return jsonify({"error": "File not found"}), 404

    ext = filename.rsplit(".", 1)[-1].lower()
    if ext in ALLOWED_IMAGE:
        return send_file(path, mimetype=f"image/{'jpeg' if ext in ('jpg','jpeg') else ext}")

    frame = VideoProcessor.extract_frame(path, 0)
    if frame is not None:
        preview_name = f"{filename}.preview.jpg"
        preview_path = os.path.join(app.config["RESULT_FOLDER"], preview_name)
        cv2.imwrite(preview_path, frame)
        return send_file(preview_path, mimetype="image/jpeg")
    return jsonify({"error": "Cannot generate preview"}), 500


@app.route("/analyze", methods=["POST"])
def analyze():
    """Analyze uploaded image and return recommended method + optimal params."""
    data = request.get_json()
    filename = data.get("filename", "")
    input_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(input_path):
        return jsonify({"error": "File not found"}), 404

    image = cv2.imread(input_path)
    if image is None:
        return jsonify({"error": "Cannot read image"}), 400

    analysis = enhancer.auto_analyze(image)
    return jsonify(analysis)


@app.route("/process", methods=["POST"])
def process():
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
                alpha=alpha, beta=beta)
            cv2.imwrite(result_path, enhanced)
        elif ext in ALLOWED_VIDEO:
            def pc(current, total):
                _progress[f"video_{filename}"] = int(current / max(total, 1) * 100)
            video_processor.process(
                input_path, result_path, method=method,
                clip_limit=clip_limit, tile_grid_size=tile_grid_size,
                gamma=gamma, alpha=alpha, beta=beta,
                progress_callback=pc)
        else:
            return jsonify({"error": "Unsupported format"}), 400

        return jsonify({"result_filename": result_name, "result_path": result_path, "method": method})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/auto_enhance", methods=["POST"])
def auto_enhance():
    """One-click: analyze + enhance automatically."""
    data = request.get_json()
    filename = data.get("filename", "")
    input_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    if not os.path.exists(input_path):
        return jsonify({"error": "File not found"}), 404

    ext = filename.rsplit(".", 1)[-1].lower()
    if ext not in ALLOWED_IMAGE:
        return jsonify({"error": "Auto-enhance currently supports images only"}), 400

    image = cv2.imread(input_path)
    if image is None:
        return jsonify({"error": "Cannot read image"}), 400

    enhanced, analysis = enhancer.auto_enhance(image)
    result_name = f"enhanced_{filename.split('.')[0]}_auto.{ext}"
    result_path = os.path.join(app.config["RESULT_FOLDER"], result_name)
    cv2.imwrite(result_path, enhanced)

    return jsonify({
        "result_filename": result_name,
        "result_path": result_path,
        "analysis": analysis,
        "method": analysis["method"],
    })


@app.route("/download/<filename>")
def download(filename):
    result_path = os.path.join(app.config["RESULT_FOLDER"], filename)
    if not os.path.exists(result_path):
        return jsonify({"error": "Result not found"}), 404
    return send_file(result_path, as_attachment=True)


@app.route("/progress/<task_id>")
def progress(task_id):
    return jsonify({"progress": _progress.get(task_id, 0), "task_id": task_id})


if __name__ == "__main__":
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    os.makedirs(app.config["RESULT_FOLDER"], exist_ok=True)
    app.run(host="127.0.0.1", port=5000, debug=True)
