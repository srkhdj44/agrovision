# AgroVision

![CI](https://github.com/srkhdj44/agrovision/actions/workflows/ci.yml/badge.svg)

AgroVision is a web app that identifies crop leaf diseases from a photo using a deep learning model. It shows a Grad-CAM heatmap of where the model looked, and gives basic disease information and guidance.

Final Year Project 2, Kulliyyah of Information and Communication Technology (KICT), IIUM.

**Live site:** https://agrovision-iium-dsetaufdcffkathm.eastasia-01.azurewebsites.net

> AgroVision is an AI-assisted decision-support tool, not a diagnosis. Please confirm results with an agricultural expert.

## What it does

- Recognises 38 classes (healthy leaves and diseases) across 14 crops: Apple, Bell Pepper, Blueberry, Cherry, Corn (Maize), Grape, Orange, Peach, Potato, Raspberry, Soybean, Squash, Strawberry and Tomato.
- Shows the model score, other possible matches and a Grad-CAM heatmap.
- Gives disease information and treatment steps only when the result passes the app's checks.

## How a photo is checked

1. **File checks:** JPG or PNG only, and the real format must match the file name. Up to 5 MB, at least 160 pixels on each side, at most 16 megapixels. Damaged and animated images are rejected.
2. **Leaf check (pilot):** a small MobileNetV2 model decides whether the photo clearly shows a leaf. Photos scoring 0.50 or lower are stopped before the disease model runs.
3. **Crop (optional):** the user can choose the crop the leaf came from.
4. **Disease model:** EfficientNetB0 trained on PlantVillage, 160 × 160 input, 38 outputs.

| Situation | What the user sees |
|---|---|
| Crop chosen, matches the prediction, score at least 60% | Full result: heatmap, disease information and treatment steps |
| Crop chosen, does not match the prediction | "The crop does not match". No heatmap or guidance |
| Score below 60% | "We're not sure about this photo". No heatmap or guidance |
| Crop left blank, score at least 60% | "Possible match" (unconfirmed), heatmap and disease description. No treatment steps |

A frontal-face check (OpenCV) is still in the code but switched off (`FACE_CHECK_ENABLED = False` in `app.py`). In testing, the leaf checker rejected every photo of people, while the face check missed people in greenery and wrongly rejected real potato leaves.

## Limitations

- The disease model reaches 98.4% on PlantVillage test photos but only 27–32% on real field photos (PlantDoc, FieldPlant). Busy backgrounds and multiple leaves reduce accuracy.
- A high model score can still be wrong.
- The model cannot recognise unsupported crops. If the user leaves the crop blank, a banana leaf can show a "possible match" from a supported crop.
- The leaf checker is a pilot trained on 54 photos. It can accept some non-leaf objects (for example, a green bottle) and reject some wide field photos.

## Run locally (Windows)

Requires Python 3.12.

```
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
python app.py
```

Then open http://127.0.0.1:5000. The first start takes a little longer while both models load.

Run the automated tests with:

```
python -m pytest
```

## Project structure

| Path | Contents |
|---|---|
| `app.py` | Flask routes and the upload and result logic |
| `input_validation.py` | File checks, leaf checker and face check |
| `predictor.py` | Disease model prediction and Grad-CAM |
| `model/` | `best_model.keras` (disease model), `leaf_checker_pilot.keras` (leaf checker) |
| `data/` | Class list and disease information (`diseases.json`) |
| `templates/`, `static/` | Pages, styles and scripts |
| `tests/` | Automated tests (run on every push by GitHub Actions) |

## Deployment

Hosted on Azure App Service (B1, East Asia). Every push to `main` deploys automatically through GitHub Actions.

## Tech stack

Python, Flask, Jinja2, HTML, CSS, JavaScript, TensorFlow and Keras (EfficientNetB0 disease model, MobileNetV2 leaf checker), Pillow, OpenCV, pytest, Azure App Service, GitHub Actions.

## Team

- **Afiqah Najla:** model development, evaluation, Grad-CAM, input validation and leaf checker
- **Sara Khadeja:** web application, user interface, deployment and system testing

Supervisor: Asst. Prof. Dr. Raini binti Hassan          