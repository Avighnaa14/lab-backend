from flask import Flask, request, jsonify
import os
from werkzeug.utils import secure_filename

from logic import (
    kolosal_ocr,
    normalize,
    infer_diseases,
    build_final_output
)

# =====================================================
# APP CONFIG
# =====================================================
app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg"}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


# =====================================================
# HELPERS
# =====================================================
def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


# =====================================================
# ROUTES
# =====================================================
@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "lab-backend"}), 200


@app.route("/analyze", methods=["POST"])
def analyze():
    # -------------------------
    # Validate file
    # -------------------------
    if "image" not in request.files:
        return jsonify({
            "error": "No image field found. Use form-data key 'image'."
        }), 400

    image = request.files["image"]

    if image.filename == "":
        return jsonify({
            "error": "No file selected."
        }), 400

    if not allowed_file(image.filename):
        return jsonify({
            "error": "Invalid file type. Allowed: png, jpg, jpeg."
        }), 400

    # -------------------------
    # Save file
    # -------------------------
    filename = secure_filename(image.filename)
    image_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
    image.save(image_path)

    try:
        # -------------------------
        # OCR → Labs → Diseases → Final Output
        # -------------------------
        text = kolosal_ocr(image_path)
        labs = normalize(text)
        raw_results = infer_diseases(labs)

        final_output = build_final_output(
            labs=labs,
            raw_results=raw_results,
            lang="en"
        )

        return jsonify(final_output), 200

    except Exception as e:
        return jsonify({
            "error": "Processing failed",
            "details": str(e)
        }), 500


# =====================================================
# MAIN
# =====================================================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
