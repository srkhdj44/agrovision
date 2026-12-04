import io
from pathlib import Path

import pytest
from PIL import Image
from werkzeug.datastructures import FileStorage

from input_validation import FaceGuard, UploadValidationError, decode_upload


def test_exif_orientation(image_bytes):
    exif = Image.Exif()
    exif[274] = 6
    contents = image_bytes(size=(360, 200), format="JPEG", exif=exif)
    image = decode_upload(FileStorage(io.BytesIO(contents), filename="phone.jpg"))
    assert image.mode == "RGB"
    assert image.size == (200, 360)


def test_animated_png_rejected():
    output = io.BytesIO()
    first = Image.new("RGB", (256, 256), "green")
    first.save(output, format="PNG", save_all=True, append_images=[Image.new("RGB", (256, 256), "red")])
    with pytest.raises(UploadValidationError, match="still photo"):
        decode_upload(FileStorage(io.BytesIO(output.getvalue()), filename="animated.png"))


@pytest.mark.parametrize("limit", [40_000, 16_000])
def test_decompression_bomb_is_reported(monkeypatch, image_bytes, limit):
    contents = image_bytes()
    monkeypatch.setattr(Image, "MAX_IMAGE_PIXELS", limit)
    with pytest.raises(UploadValidationError, match="too many pixels"):
        decode_upload(FileStorage(io.BytesIO(contents), filename="large.png"))


def test_actual_frontal_face_detected():
    with Image.open(Path(__file__).parent / "fixtures" / "frontal_face.png") as image:
        assert FaceGuard().has_face(image)


def test_uniform_colour_is_not_a_face():
    assert not FaceGuard().has_face(Image.new("RGB", (256, 256), "green"))
