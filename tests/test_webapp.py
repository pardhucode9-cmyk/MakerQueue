from fastapi.testclient import TestClient

from webapp.app import app

client = TestClient(app)


def test_sample_and_page():
    assert client.get("/").status_code == 200
    data = client.get("/api/sample").json()
    assert len(data["printers"]) == 3 and len(data["jobs"]) == 14


def test_compare_demo_queue_with_outage():
    sample = client.get("/api/sample").json()
    res = client.post("/api/compare", json={"jobs": sample["jobs"], "outage": sample["outage"], "trials": 20})
    assert res.status_code == 200
    body = res.json()
    missed = {s["key"]: s["clean"]["missed"] for s in body["strategies"]}
    assert missed["makerqueue"] < missed["fcfs"]
    for s in body["strategies"]:
        assert len(s["runs"]) == 14


def test_bad_input_is_rejected():
    job = {"name": "a", "hours": 1, "deadline": 5, "material": "PLA"}
    assert client.post("/api/compare", json={"jobs": [job, job]}).status_code == 400          # duplicate names
    assert client.post("/api/compare", json={"jobs": []}).status_code == 422                  # empty queue
    assert client.post("/api/compare", json={"jobs": [{**job, "hours": -1}]}).status_code == 422
    assert client.post("/api/compare", json={"jobs": [job], "outage": {"printer": "Nope", "at": 1, "duration": 1}}).status_code == 400
