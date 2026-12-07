import io
from pathlib import Path

import pytest
from PIL import Image

from conftest import app_module
from input_validation import FaceGuard, FORM_OVERHEAD_BYTES, MAX_FILE_BYTES


@pytest.mark.parametrize("url", ["/", "/upload", "/health"])
def test_pages_load(client, url):
    assert client.get(url).status_code == 200


@pytest.mark.parametrize("url,anchor", [("/about", "#about"), ("/how-it-works", "#how")])
def test_existing_redirects(client, url, anchor):
    response = client.get(url)
    assert response.status_code == 302
    assert response.location.endswith(anchor)


def test_no_file_stops_inference(client):
    response = client.post("/upload", data={})
    assert response.status_code == 400
    assert b"Please choose an image first" in response.data
    app_module.predict.assert_not_called()


@pytest.mark.parametrize("contents,name,message", [
    (b"hello", "notes.txt", b"Please choose a JPG"),
    (b"not really an image", "fake.jpg", b"not a valid image"),
    (b"", "empty.png", b"file is empty"),
])
def test_bad_files_stop_inference(post_image, contents, name, message):
    response = post_image(contents, name)
    assert response.status_code == 400
    assert message in response.data
    app_module.face_guard.has_face.assert_not_called()
    app_module.predict.assert_not_called()


def test_mismatched_format(post_image, image_bytes):
    response = post_image(image_bytes(), "renamed.jpg")
    assert response.status_code == 400
    assert b"format does not match" in response.data
    app_module.predict.assert_not_called()


def test_gif_renamed_png(post_image, image_bytes):
    assert post_image(image_bytes(format="GIF"), "renamed.png").status_code == 400
    app_module.predict.assert_not_called()


def test_truncated_jpeg_stops_inference(post_image, image_bytes):
    assert post_image(image_bytes(format="JPEG")[:-100], "broken.jpg").status_code == 400
    app_module.predict.assert_not_called()


def test_multiple_files_stop_inference(client, image_bytes):
    data = {"leaf_image": [(io.BytesIO(image_bytes()), "one.png"), (io.BytesIO(image_bytes()), "two.png")]}
    assert client.post("/upload", data=data).status_code == 400
    app_module.predict.assert_not_called()


@pytest.mark.parametrize("size", [(159, 256), (256, 159), (8193, 160), (4001, 4000)])
def test_pixel_limits(post_image, image_bytes, size):
    assert post_image(image_bytes(size=size)).status_code == 400
    app_module.predict.assert_not_called()


def test_exact_five_megabyte_file_can_pass(post_image, image_bytes):
    contents = image_bytes()
    # PNG permits trailing bytes; exercise file and multipart size boundaries.
    contents += b"\0" * (MAX_FILE_BYTES - len(contents))
    assert post_image(contents).status_code == 200
    app_module.predict.assert_called_once()


def test_file_above_five_megabytes_stops_inference(post_image):
    assert post_image(b"a" * (MAX_FILE_BYTES + 1)).status_code == 400
    app_module.predict.assert_not_called()


def test_total_request_limit_has_error_page(post_image):
    response = post_image(b"a" * (MAX_FILE_BYTES + FORM_OVERHEAD_BYTES + 1))
    assert response.status_code == 413
    assert b"upload is too large" in response.data
    app_module.predict.assert_not_called()


@pytest.mark.parametrize("crop", ["Banana", "__unsupported__", "__unsure__"])
def test_unknown_crop_value_rejected_on_server(post_image, crop):
    response = post_image(crop=crop)
    assert response.status_code == 400
    assert b"Please select the crop" in response.data
    app_module.predict.assert_not_called()


@pytest.mark.parametrize("crop", [None, ""])
def test_skipped_crop_shows_heatmap_only(post_image, crop):
    app_module.predict.return_value = ([("Peach___Bacterial_spot", 0.99)], Image.new("RGB", (256, 256)))
    response = post_image(crop=crop)
    assert response.status_code == 200
    assert b"Possible match" in response.data
    assert b"Unconfirmed" in response.data
    assert b"What to do" not in response.data
    assert b"About this disease" not in response.data
    assert len(list(Path(app_module.app.config["UPLOAD_FOLDER"]).glob("*_heatmap.jpg"))) == 1


def test_skipped_crop_low_score_shows_no_heatmap(post_image):
    app_module.predict.return_value = ([("Tomato___Early_blight", 0.55)], Image.new("RGB", (256, 256)))
    response = post_image(crop="")
    assert response.status_code == 200
    assert b"not sure about this photo" in response.data
    assert b"Possible match" not in response.data
    assert len(list(Path(app_module.app.config["UPLOAD_FOLDER"]).glob("*_heatmap.jpg"))) == 0


def test_confirmation_required_on_server(post_image):
    assert post_image(confirmed=False).status_code == 400
    app_module.predict.assert_not_called()

def test_no_leaf_stops_before_crop_check_and_save(post_image):
    app_module.leaf_checker.is_leaf.return_value = False
    response = post_image(crop="")
    assert response.status_code == 400
    assert b"identify a leaf" in response.data
    assert list(Path(app_module.app.config["UPLOAD_FOLDER"]).iterdir()) == []
    app_module.face_guard.has_face.assert_not_called()
    app_module.predict.assert_not_called()


def test_leaf_checker_error_does_not_bypass_check(post_image):
    app_module.leaf_checker.is_leaf.side_effect = RuntimeError("model failed")
    response = post_image()
    assert response.status_code == 503
    assert b"temporarily unavailable" in response.data
    app_module.predict.assert_not_called()

def test_face_check_is_off_by_default(post_image):
    app_module.face_guard.has_face.return_value = True
    assert post_image().status_code == 200
    app_module.face_guard.has_face.assert_not_called()


def test_detected_face_stops_before_save(post_image, monkeypatch):
    monkeypatch.setattr(app_module, "FACE_CHECK_ENABLED", True)
    app_module.face_guard.has_face.return_value = True
    response = post_image()
    assert response.status_code == 400
    assert b"appears to contain a face" in response.data
    assert list(Path(app_module.app.config["UPLOAD_FOLDER"]).iterdir()) == []
    app_module.predict.assert_not_called()


def test_actual_face_with_green_background_is_blocked(post_image, monkeypatch):
    monkeypatch.setattr(app_module, "FACE_CHECK_ENABLED", True)
    monkeypatch.setattr(app_module, "face_guard", FaceGuard())
    with Image.open(Path(__file__).parent / "fixtures" / "frontal_face.png") as face:
        background = Image.new("RGB", (800, 600), (30, 160, 30))
        background.paste(face.resize((400, 400)), (200, 100))
    output = io.BytesIO()
    background.save(output, format="PNG")
    response = post_image(output.getvalue())
    assert response.status_code == 400
    assert b"appears to contain a face" in response.data
    app_module.predict.assert_not_called()


def test_face_checker_error_does_not_bypass_check(post_image, monkeypatch):
    monkeypatch.setattr(app_module, "FACE_CHECK_ENABLED", True)
    app_module.face_guard.has_face.side_effect = RuntimeError("test failure")
    assert post_image().status_code == 503
    app_module.predict.assert_not_called()


def test_valid_file_reaches_predictor(post_image):
    response = post_image()
    assert response.status_code == 200
    assert b"Your result" in response.data
    assert b"Crop: Tomato" in response.data
    app_module.predict.assert_called_once()


def test_no_green_colour_rejection(post_image, image_bytes):
    # A routing test, not evidence that this uniform-colour fixture is a leaf.
    assert post_image(image_bytes(colour=(100, 60, 30))).status_code == 200
    app_module.predict.assert_called_once()


@pytest.mark.parametrize("score", [0.95, 0.9872])
def test_crop_mismatch_withholds_guidance_and_heatmap(post_image, score):
    app_module.predict.return_value = ([("Apple___Apple_scab", score)], Image.new("RGB", (256, 256)))
    response = post_image(crop="Cherry")
    assert response.status_code == 200
    assert b"The crop does not match" in response.data
    assert b"You selected Cherry" in response.data
    assert b"What to do" not in response.data
    assert b"About this disease" not in response.data
    files = list(Path(app_module.app.config["UPLOAD_FOLDER"]).glob("*"))
    assert len(files) == 1
    assert not files[0].name.endswith("_heatmap.jpg")


@pytest.mark.parametrize("score,withheld", [(0.5999, True), (0.60, False)])
def test_confidence_boundary_uses_full_score(post_image, score, withheld):
    app_module.predict.return_value = ([("Tomato___Early_blight", score)], Image.new("RGB", (256, 256)))
    response = post_image()
    assert response.status_code == 200
    assert (b"What to do" not in response.data) == withheld
    assert len(list(Path(app_module.app.config["UPLOAD_FOLDER"]).glob("*_heatmap.jpg"))) == (0 if withheld else 1)


def test_same_crop_high_score_retains_guidance_and_overlay(post_image):
    app_module.predict.return_value = ([("Tomato___Early_blight", 0.90)], Image.new("RGB", (256, 256)))
    response = post_image()
    assert b"What to do" in response.data
    assert b"A high score can be wrong" in response.data
    assert len(list(Path(app_module.app.config["UPLOAD_FOLDER"]).glob("*_heatmap.jpg"))) == 1


def test_prediction_error_cleans_saved_photo(post_image):
    app_module.predict.side_effect = RuntimeError("test failure")
    assert post_image().status_code == 503
    assert list(Path(app_module.app.config["UPLOAD_FOLDER"]).iterdir()) == []


def test_invalid_prediction_cleans_photo(post_image):
    app_module.predict.return_value = ([("Unexpected___class", 0.99)], None)
    assert post_image().status_code == 503
    assert list(Path(app_module.app.config["UPLOAD_FOLDER"]).iterdir()) == []
