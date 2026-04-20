from app.main import user_current


def test_user_current():
    ret = user_current({"username":"test"})
    print(ret)
    assert ret["message"] == "Hello, test!"
