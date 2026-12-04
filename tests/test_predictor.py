"""Check score precision and overlay plumbing using a fake Grad-CAM result."""
import importlib.util
import json
import sys
import types
from pathlib import Path

import numpy as np


def test_predictor_keeps_full_precision_and_existing_paths(monkeypatch):
    root = Path(__file__).resolve().parents[1]
    mapping = json.loads((root / "data" / "class_to_index.json").read_text())
    classes = sorted(mapping, key=mapping.get)
    seen_paths = {}

    class FakeExplainer:
        def __init__(self, **kwargs):
            seen_paths.update(kwargs)
            self.class_names = classes

        def explain(self, path):
            scores = np.zeros(38, dtype=np.float64)
            scores[:4] = [0.5999, 0.2, 0.2, 0.0001]
            return {"probabilities": scores, "has_positive_activation": False}

    fake = types.ModuleType("gradcam")
    fake.AgroVisionGradCAM = FakeExplainer
    monkeypatch.setitem(sys.modules, "gradcam", fake)
    spec = importlib.util.spec_from_file_location("_test_precision_predictor", root / "predictor.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    predictions, overlay = module.predict("example.jpg")
    assert predictions[0] == (classes[0], 0.5999)
    assert overlay is None
    assert Path(seen_paths["model_path"]) == root / "model" / "best_model.keras"
    assert Path(seen_paths["class_mapping_path"]) == root / "data" / "class_to_index.json"
