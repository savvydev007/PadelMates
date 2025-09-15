import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def get_token():
    user = "hamzaclub@gmail.com"
    password = "123123"
    response = client.post("/login", json={"email": user, "password": password})
    assert response.status_code == 200
    data = response.json()
    return data.get("user").get("jwt")
