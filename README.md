# Agrovision

![CI](https://github.com/srkhdj44/agrovision/actions/workflows/ci.yml/badge.svg)
Web app that detects crop leaf diseases from a photo using deep learning model , with Grad-CAM explanations and guidance. Final year project 2, KICT, IIUM.

## Team
 - Afiqah Najla
 - Sara Khadeja

## Screenshots
<img width="1324" height="613" alt="image" src="https://github.com/user-attachments/assets/4b0bf045-d3b0-4f9f-9d07-6c47977b88d1" />
<img width="1194" height="1777" alt="127 0 0 1_5000_upload" src="https://github.com/user-attachments/assets/7df0f74f-4d85-4e86-845d-2c982a6d6dd9" />

## Run locally
1. `python -m venv venv`
2. `venv\Scripts\activate`
3. `pip install -r requirements.txt`
4. `python app.py`
5. Open http://127.0.0.1:5000
   
## Tech stack
Python, Flask, Jinja2, HTML, CSS, JavaScript, TensorFlow, Keras (EfficientNetB0)