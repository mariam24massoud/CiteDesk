from fastapi.testclient import TestClient

def test_cloud(monkeypatch):
    from app import main
    monkeypatch.setattr(main.app,"user_middleware",list(main.app.user_middleware))
    monkeypatch.setattr(main.app,"middleware_stack",None)
    monkeypatch.setenv("CITEDESK_PASSWORD","x"*32)
    from app.cloud import app
    client=TestClient(app)
    assert client.get("/").status_code==401
    assert client.get("/api/models").status_code==401
    assert client.get("/health",auth=("demo","x"*32)).status_code==200
