import json
import math
import uuid
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

from input_validation import (
    FaceGuard,
    LeafChecker,
    FORM_OVERHEAD_BYTES,
    MAX_FILE_BYTES,
    UploadValidationError,
    decode_upload,
)
from predictor import predict

app = Flask(__name__)
# The image itself may be 5 MiB. Allow room for multipart form headers/fields.
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES + FORM_OVERHEAD_BYTES

# Retain the existing score-based caution rule. This is not an OOD detector.
CONFIDENCE_THRESHOLD = 0.60
# Face check switched off (8 Dec): the leaf checker rejected every photo of people tested,
# while the face check missed people in greenery and wrongly rejected real potato leaves.
# Set to True to switch it back on.
FACE_CHECK_ENABLED = False
BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

with (BASE_DIR / "data" / "diseases.json").open(encoding="utf-8") as file:
    DISEASES = json.load(file)
with (BASE_DIR / "data" / "class_to_index.json").open(encoding="utf-8") as file:
    CLASS_MAPPING = json.load(file)

# Derive the selectable crop names from the existing model's class mapping.
CLASS_CROPS = {name: DISEASES[name]["crop"] for name in CLASS_MAPPING}
SUPPORTED_CROPS = sorted(set(CLASS_CROPS.values()))
app.jinja_env.globals["supported_crops"] = SUPPORTED_CROPS
face_guard = FaceGuard()
leaf_checker = LeafChecker()


def upload_error(message, status=400, selected_crop="", leaf_only=False):
    return render_template(
        "upload.html",
        error=message,
        selected_crop=selected_crop,
        leaf_only=leaf_only,
    ), status


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/health")
def health():
    return {"status": "ok"}, 200


@app.route("/about")
def about():
    return redirect(url_for("home") + "#about")


@app.route("/how-it-works")
def how_it_works():
    return redirect(url_for("home") + "#how")


@app.route("/upload", methods=["GET", "POST"])
def upload():
    if request.method == "GET":
        return render_template("upload.html")

    selected_crop = request.form.get("crop", "")
    leaf_only = request.form.get("leaf_only") == "yes"

    def reject(message, status=400):
        return upload_error(message, status, selected_crop, leaf_only)

    # 1. File validation: actual file bytes, format, dimensions and decoding.
    files = request.files.getlist("leaf_image")
    if len(files) > 1:
        return reject("Please upload one photo at a time.")
    try:
        image = decode_upload(files[0] if files else None)
    except UploadValidationError as exc:
        return reject(str(exc))

    # Leaf check on a 160 x 160 copy. The original photo is kept for the disease model.
    try:
        if not leaf_checker.is_leaf(image):
            return reject("We couldn't clearly identify a leaf in this photo. Please upload a closer photo with the leaf as the main subject.")
    except Exception:
        app.logger.exception("Leaf check failed")
        return reject("Photo checking is temporarily unavailable. Please try again later.", 503)

    # 2. User-declared crop (optional). An empty value means the user skipped it.
    no_crop = selected_crop == ""
    if not no_crop and selected_crop not in SUPPORTED_CROPS:
        return reject("Please select the crop shown in your photo.")
    if not leaf_only:
        return reject("Please confirm that the photo shows one leaf close up, without people or unrelated objects.")

    # 3. Limited content guard. No face detected does not mean a valid leaf.
    try:
        if FACE_CHECK_ENABLED and face_guard.has_face(image):            
            return reject("This photo appears to contain a face. Please upload a close-up of the leaf without people.")
    except Exception:
        app.logger.exception("Photo content check failed")
        return reject("Photo checking is temporarily unavailable. Please try again later.", 503)

    # Keep the existing JPEG preparation, model, and Grad-CAM inference path.
    saved_name = f"{uuid.uuid4().hex}.jpg"
    saved_path = Path(app.config["UPLOAD_FOLDER"]) / saved_name
    heatmap_path = None

    try:
        image.save(saved_path, quality=90)
        results, overlay = predict(str(saved_path))
        class_name, confidence = results[0]
        confidence = float(confidence)
        if class_name not in CLASS_CROPS or not math.isfinite(confidence) or not 0 <= confidence <= 1:
            raise RuntimeError("Unexpected prediction output.")

        predicted_crop = CLASS_CROPS[class_name]
        crop_mismatch = (not no_crop) and predicted_crop != selected_crop
        low_confidence = confidence < CONFIDENCE_THRESHOLD
        withhold_guidance = no_crop or crop_mismatch or low_confidence
        # Skipped crop with a score above the threshold: heatmap only,
        # no disease information or treatment steps.
        show_heatmap_only = no_crop and not low_confidence
        info = DISEASES.get(class_name)

        # Do not filter or renormalise the 38 model outputs to the selected crop.
        others = []
        for name, score in results[1:]:
            if score >= 0.01:
                entry = DISEASES.get(name)
                others.append({
                    "name": entry["display_name"] if entry else name,
                    "pct": round(score * 100),
                })

        heatmap_file = None
        if overlay is not None and (not withhold_guidance or show_heatmap_only):
            heatmap_file = saved_name.replace(".jpg", "_heatmap.jpg")
            heatmap_path = Path(app.config["UPLOAD_FOLDER"]) / heatmap_file
            overlay.save(heatmap_path, quality=90)

        return render_template(
            "result.html",
            image_file=saved_name,
            class_name=class_name,
            confidence=confidence,
            info=info,
            others=others,
            low_confidence=low_confidence,
            crop_mismatch=crop_mismatch,
            no_crop=no_crop,
            show_heatmap_only=show_heatmap_only,
            withhold_guidance=withhold_guidance,
            selected_crop=selected_crop,
            predicted_crop=predicted_crop,
            heatmap_file=heatmap_file,
        )
    except Exception:
        app.logger.exception("Prediction could not be completed")
        for path in (saved_path, heatmap_path):
            if path is not None:
                path.unlink(missing_ok=True)
        return reject("We could not analyse this photo. Please try again later.", 503)


@app.errorhandler(413)
def file_too_large(error):
    # Do not access request.form here: parsing it can raise 413 again.
    return upload_error("The upload is too large. Choose one image up to 5MB and try again.", 413)


if __name__ == "__main__":
    app.run(debug=True)
