import io
import pytest
from app import app


@pytest.fixture
def client():
    app.config["TESTING"] = True
    return app.test_client()


def upload(client, data):
    return client.post("/upload", data=data, content_type="multipart/form-data")


def test_health(client):
    assert client.get("/health").status_code == 200


def test_home_page_loads(client):
    assert client.get("/").status_code == 200


def test_upload_page_loads(client):
    assert client.get("/upload").status_code == 200


def test_no_file_shows_error(client):
    res = upload(client, {})
    assert b"Please choose an image first" in res.data


def test_wrong_extension_shows_error(client):
    res = upload(client, {"leaf_image": (io.BytesIO(b"hello"), "notes.txt")})
    assert b"Please choose a JPG" in res.data


def test_fake_image_shows_error(client):
    res = upload(client, {"leaf_image": (io.BytesIO(b"not really an image"), "fake.jpg")})
    assert b"not a valid image" in res.data


def test_real_leaf_gives_result(client):
    with open("static/images/showcase-photo.jpg", "rb") as f:
        res = upload(client, {"leaf_image": (f, "leaf.jpg")})
    assert res.status_code == 200
    assert b"Please choose" not in res.data