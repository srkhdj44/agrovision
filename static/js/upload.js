// Browser checks improve feedback. The server repeats all important checks.
const fileInput = document.getElementById("file-input");
const dropZone = document.getElementById("drop-zone");
const dropEmpty = document.getElementById("drop-empty");
const dropSelected = document.getElementById("drop-selected");
const preview = document.getElementById("preview");
const fileName = document.getElementById("file-name");
const errorMessage = document.getElementById("error-message");
const predictBtn = document.getElementById("predict-btn");
const uploadForm = document.getElementById("upload-form");
const thumb = document.getElementById("thumb");
const cropSelect = document.getElementById("crop-select");
const leafOnly = document.getElementById("leaf-only");

const MAX_SIZE = 5 * 1024 * 1024;
const BUTTON_TEXT = "Check this leaf";
let validatedFile = null;
let previewURL = null;
let selectionVersion = 0;
let submitting = false;
let fileError = ""; // keeps a file problem visible when the crop changes

function scopeError() {
    if (cropSelect.value === "__unsupported__") {
        return "This crop is not supported. Please choose a leaf from the supported crops.";
    }
    if (cropSelect.value === "__unsure__") {
        return "Please identify the crop before using AgroVision.";
    }
    return "";
}

function updateButton() {
    predictBtn.disabled = submitting || !validatedFile || !cropSelect.value
        || Boolean(scopeError()) || !leafOnly.checked;
}

function resetPreview() {
    validatedFile = null;
    if (previewURL) URL.revokeObjectURL(previewURL);
    previewURL = null;
    preview.removeAttribute("src");
    fileName.textContent = "";
    dropEmpty.hidden = false;
    dropSelected.hidden = true;
    updateButton();
}

function handleFile(file) {
    const version = ++selectionVersion;
    fileError = "";
    errorMessage.textContent = "";
    resetPreview();
    if (!file) return;

    function reject(message) {
        if (version !== selectionVersion) return;
        fileError = message;
        errorMessage.textContent = message;
        fileInput.value = "";
        resetPreview();
    }

    if (!/\.(jpe?g|png)$/i.test(file.name)) {
        reject("Please choose a JPG, JPEG or PNG image.");
        return;
    }
    if (!file.size || file.size > MAX_SIZE) {
        reject(file.size ? "This image is larger than 5MB. Please choose a smaller one." : "This file is empty.");
        return;
    }

    const objectURL = URL.createObjectURL(file);
    previewURL = objectURL;
    const probe = new Image();
    probe.onload = function () {
        if (version !== selectionVersion) return;
        const width = probe.naturalWidth;
        const height = probe.naturalHeight;
        if (Math.min(width, height) < 160) {
            reject("Please choose an image at least 160 pixels wide and high.");
            return;
        }
        if (width * height > 16000000 || Math.max(width, height) > 8192) {
            reject("This image has too many pixels. Resize it to at most 16 megapixels and 8192 pixels per side.");
            return;
        }
        validatedFile = file;
        preview.src = objectURL;
        fileName.textContent = file.name;
        dropEmpty.hidden = true;
        dropSelected.hidden = false;
        errorMessage.textContent = scopeError();
        updateButton();
    };
    probe.onerror = function () {
        reject("This file is not a valid image. Please try another one.");
    };
    probe.src = objectURL;
}

fileInput.addEventListener("change", function () {
    handleFile(fileInput.files[0]);
});

dropZone.addEventListener("dragover", function (event) {
    event.preventDefault();
    dropZone.classList.add("dragover");
});
dropZone.addEventListener("dragleave", function () {
    dropZone.classList.remove("dragover");
});
dropZone.addEventListener("drop", function (event) {
    event.preventDefault();
    dropZone.classList.remove("dragover");
    if (submitting) return;
    if (event.dataTransfer.files.length !== 1) {
        ++selectionVersion;
        fileInput.value = "";
        resetPreview();
        fileError = "Please upload one photo at a time.";
        errorMessage.textContent = fileError;
        return;
    }
    const transfer = new DataTransfer();
    transfer.items.add(event.dataTransfer.files[0]);
    fileInput.files = transfer.files;
    handleFile(fileInput.files[0]);
});

cropSelect.addEventListener("change", function () {
    errorMessage.textContent = scopeError() || fileError;
    updateButton();
});
leafOnly.addEventListener("change", updateButton);

uploadForm.addEventListener("submit", function (event) {
    if (submitting || !validatedFile || fileInput.files[0] !== validatedFile
            || !cropSelect.value || scopeError() || !leafOnly.checked) {
        event.preventDefault();
        errorMessage.textContent = scopeError()
            || "Choose a valid image and crop, then confirm the photo requirements.";
        updateButton();
        return;
    }
    submitting = true;
    predictBtn.disabled = true;
    predictBtn.textContent = "Analysing…";
    thumb.classList.add("scanning");
});

window.addEventListener("pageshow", function (event) {
    submitting = false;
    predictBtn.textContent = BUTTON_TEXT;
    thumb.classList.remove("scanning");
    if (event.persisted) handleFile(fileInput.files[0]);
    else updateButton();
});

if (fileInput.files.length) handleFile(fileInput.files[0]);
else updateButton();
