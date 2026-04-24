from app.main import user_current


def test_user_current():
    ret = user_current({"username": "test"})

    print(ret)

    assert ret["username"] == "test"


from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/api")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == '欢迎来到聊点什么！'


def test_checkin_out():
    response = client.post("/api/user/checkin",
                           json={"username": "_test_12345_", "password": "123456"},
                           headers={"Content-Type": "application/json"})

    assert response.status_code == 200
    data = response.json()
    assert  data["username"] =='_test_12345_'
    token = data["access_token"]

    response = client.post("/api/user/checkout",
                           json={},
                           headers={"Content-Type": "application/json",
                                    "Authorization": "Bearer " + token}
                           )

    assert response.status_code == 200
    assert response.text == "1"
