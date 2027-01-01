from fastapi.testclient import TestClient

from predictops.main import app

client = TestClient(app)


def test_prediction_history_endpoint():
    response = client.get("/api/v1/predictions/history")

    assert response.status_code == 200

    result = response.json()

    assert "total" in result
    assert "items" in result
    assert isinstance(result["items"], list)

    if result["items"]:
        record = result["items"][0]
        assert "failure_probability" in record
        assert "failure_prediction" in record
        assert "created_at" in record


def test_prediction_history_pagination():
    response = client.get(
        "/api/v1/predictions/history?limit=1&offset=0"
    )

    assert response.status_code == 200
    assert len(response.json()["items"]) <= 1


def test_prediction_history_rejects_invalid_limit():
    response = client.get(
        "/api/v1/predictions/history?limit=500"
    )

    assert response.status_code == 422


def test_prediction_stats_endpoint():
    response = client.get("/api/v1/predictions/stats")

    assert response.status_code == 200

    result = response.json()

    assert result["total_predictions"] >= 0
    assert result["failures"] >= 0
    assert result["normal_predictions"] >= 0
    assert 0 <= result["failure_rate"] <= 1
    assert 0 <= result["average_failure_probability"] <= 1

    assert (
        result["failures"] + result["normal_predictions"]
        == result["total_predictions"]
    )
