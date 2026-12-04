"""File checks and a limited visible-face guard, separate from disease inference.

Passing these checks does not establish that an image contains a leaf or that
the crop belongs to the supported 14 crops.
"""

import io
import threading
import warnings
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_FILE_BYTES = 5 * 1024 * 1024
MAX_IMAGE_PIXELS = 16_000_000
MAX_IMAGE_SIDE = 8192
MIN_IMAGE_SIDE = 160
FORM_OVERHEAD_BYTES = 256 * 1024
EXTENSION_FORMATS = {"jpg": "JPEG", "jpeg": "JPEG", "png": "PNG"}


class UploadValidationError(ValueError):
    """A file cannot proceed to content checking or disease inference."""


def decode_upload(file):
    """Return fully decoded, oriented RGB pixels, or a user-facing error.

    Browser MIME information is not trusted. Check the decoded format against
    the filename, verify the container, then fully decode inside the same error
    boundary. Pixel limits apply before full decoding.
    """
    if file is None or not file.filename:
        raise UploadValidationError("Please choose an image first.")

    extension = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    expected_format = EXTENSION_FORMATS.get(extension)
    if expected_format is None:
        raise UploadValidationError("Please choose a JPG, JPEG or PNG image.")

    contents = file.stream.read(MAX_FILE_BYTES + 1)
    if not contents:
        raise UploadValidationError("This file is empty. Please choose another image.")
    if len(contents) > MAX_FILE_BYTES:
        raise UploadValidationError("This image is larger than 5MB. Please choose a smaller one.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(io.BytesIO(contents)) as probe:
                if probe.format != expected_format:
                    raise UploadValidationError(
                        "The image format does not match its filename. Export it as a JPG or PNG and try again."
                    )
                width, height = probe.size
                if width * height > MAX_IMAGE_PIXELS or max(width, height) > MAX_IMAGE_SIDE:
                    raise UploadValidationError(
                        "This image has too many pixels. Resize it to at most 16 megapixels and 8192 pixels per side."
                    )
                if min(width, height) < MIN_IMAGE_SIDE:
                    raise UploadValidationError("Please choose an image at least 160 pixels wide and high.")
                if getattr(probe, "n_frames", 1) != 1:
                    raise UploadValidationError("Please upload a still photo rather than an animated image.")
                probe.verify()

            with Image.open(io.BytesIO(contents)) as source:
                source.load()
                return ImageOps.exif_transpose(source).convert("RGB")
    except UploadValidationError:
        raise
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as exc:
        raise UploadValidationError("This image has too many pixels. Please resize it and try again.") from exc
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as exc:
        raise UploadValidationError("This file is not a valid image. Please try another one.") from exc


class FaceGuard:
    """Reject a likely visible frontal face using OpenCV's bundled cascade.

    This detects some faces, not all people. It can miss small, covered, angled
    or rotated faces and can produce false positives. No face match does not
    mean that a photo contains a leaf. No runtime model download is needed.
    """

    def __init__(self):
        cascade_path = Path(cv2.data.haarcascades) / "haarcascade_frontalface_default.xml"
        if not cascade_path.is_file():
            raise RuntimeError("Face-check data missing. Install opencv-python-headless==4.11.0.86.")
        self.detector = cv2.CascadeClassifier(str(cascade_path))
        if self.detector.empty():
            raise RuntimeError("Could not load the face-check cascade.")
        self.lock = threading.Lock()

    def has_face(self, image):
        small = image.copy()
        small.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
        grey = cv2.cvtColor(np.asarray(small), cv2.COLOR_RGB2GRAY)
        grey = cv2.equalizeHist(grey)
        with self.lock:
            faces = self.detector.detectMultiScale(
                grey, scaleFactor=1.1, minNeighbors=6, minSize=(30, 30)
            )
        return len(faces) > 0
