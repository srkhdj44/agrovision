"""HTTP tests use fixed model outputs without loading TensorFlow.

Real model inference must also be smoke-tested in the app's existing environment.
"""
import importlib
import io
import sys
import types
from unittest.mock import Mock

import pytest
from PIL import Image


def unused_predictor(*args, **kwargs):
    raise AssertionError("Each test must provide a prediction stub.")


stub = types.ModuleType("predictor")
stub.predict = unused_predictor
previous_predictor = sys.modules.get("predictor")
sys.modules["predictor"] = stub
try:
    app_module = importlib.import_module("app")
finally:
    if previous_predictor is None:
        sys.modules.pop("predictor", None)
    else:
        sys.modules["predictor"] = previous_predictor


@pytest.fixture
def image_bytes():
    def create(size=(256, 256), colour=(35, 140, 35), format="PNG", **kwargs):
        output = io.BytesIO()
        Image.new("RGB", size, colour).save(output, format=format, **kwargs)
        return output.getvalue()
    return create


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setitem(app_module.app.config, "TESTING", True)
    monkeypatch.setitem(app_module.app.config, "UPLOAD_FOLDER", str(tmp_path))
    monkeypatch.setattr(app_module, "face_guard", types.SimpleNamespace(has_face=Mock(return_value=False)))
    monkeypatch.setattr(app_module, "leaf_checker", types.SimpleNamespace(is_leaf=Mock(return_value=True)))
    monkeypatch.setattr(app_module, "predict", Mock(return_value=(
        [("Tomato___healthy", 0.95), ("Tomato___Early_blight", 0.03), ("Apple___healthy", 0.02)], None
    )))
    return app_module.app.test_client()


@pytest.fixture
def post_image(client, image_bytes):
    def post(contents=None, name="leaf.png", crop="Tomato", confirmed=True):
        data = {"leaf_image": (io.BytesIO(image_bytes() if contents is None else contents), name)}
        if crop is not None:
            data["crop"] = crop
        if confirmed:
            data["leaf_only"] = "yes"
        return client.post("/upload", data=data, content_type="multipart/form-data")
    return post
