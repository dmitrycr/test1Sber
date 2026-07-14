from uuid import uuid4

from fastapi.testclient import TestClient


def _file(name: str, content: bytes = b"content", media_type: str = "application/pdf"):
    return ("files", (name, content, media_type))


def test_post_and_get_round_trip_preserves_result(client: TestClient) -> None:
    response = client.post(
        "/api/checks",
        data={"program": "regional"},
        files=[_file("договор.pdf"), _file("счет.pdf"), _file("акт.pdf")],
    )
    assert response.status_code == 201
    created = response.json()
    assert created["status"] == "approved"
    assert created["status_label"] == "Можно заявлять в банк"
    assert [document["detected_type"] for document in created["documents"]] == [
        "contract",
        "invoice",
        "act",
    ]

    list_response = client.get("/api/checks")
    assert list_response.status_code == 200
    assert list_response.json() == [
        {
            "id": created["check_id"],
            "checked_at": created["checked_at"],
            "program": "regional",
            "status": "approved",
            "documents_count": 3,
        }
    ]

    detail_response = client.get(f"/api/checks/{created['check_id']}")
    assert detail_response.status_code == 200
    assert detail_response.json() == created


def test_missing_federal_document_returns_created_rejection(client: TestClient) -> None:
    response = client.post(
        "/api/checks",
        data={"program": "federal"},
        files=[_file("договор.pdf"), _file("счет.pdf"), _file("акт.pdf")],
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "rejected"
    assert body["reason"] == "Отсутствует обязательный документ: спецификация"
    assert body["issues"] == [
        {
            "level": "error",
            "message": "Отсутствует обязательный документ: спецификация",
        }
    ]


def test_unknown_file_adds_warning_but_does_not_reject(client: TestClient) -> None:
    response = client.post(
        "/api/checks",
        data={"program": "regional"},
        files=[
            _file("договор.pdf"),
            _file("счет.pdf"),
            _file("акт.pdf"),
            _file("scan_0041.jpg", media_type="image/jpeg"),
        ],
    )
    assert response.status_code == 201
    body = response.json()
    assert body["status"] == "approved"
    assert body["reason"] == "Пакет одобрен с предупреждениями"
    assert body["issues"] == [
        {
            "level": "warning",
            "message": "Не удалось определить тип документа: «scan_0041.jpg»",
        }
    ]


def test_invalid_program_returns_422(client: TestClient) -> None:
    response = client.post(
        "/api/checks",
        data={"program": "municipal"},
        files=[_file("договор.pdf")],
    )
    assert response.status_code == 422


def test_missing_files_returns_422(client: TestClient) -> None:
    response = client.post("/api/checks", data={"program": "regional"})
    assert response.status_code == 422


def test_unknown_check_returns_404(client: TestClient) -> None:
    response = client.get(f"/api/checks/{uuid4()}")
    assert response.status_code == 404
    assert response.json() == {"detail": "Проверка не найдена"}


def test_malformed_check_id_returns_422(client: TestClient) -> None:
    assert client.get("/api/checks/not-a-uuid").status_code == 422


def test_health_endpoints(client: TestClient) -> None:
    assert client.get("/health/live").json() == {"status": "ok"}
    assert client.get("/health/ready").json() == {"status": "ok"}
