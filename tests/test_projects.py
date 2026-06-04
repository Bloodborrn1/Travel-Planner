def test_create_project_minimal(client):
    r = client.post("/projects", json={"name": "Trip"})
    assert r.status_code == 201
    data = r.json()
    assert data["name"] == "Trip"
    assert data["description"] is None
    assert data["is_completed"] is False
    assert data["places"] == []


def test_create_project_with_places(client):
    r = client.post("/projects", json={"name": "Art", "place_ids": [10, 20]})
    assert r.status_code == 201
    places = r.json()["places"]
    assert {p["external_id"] for p in places} == {10, 20}
    assert all(p["title"].startswith("Artwork") for p in places)


def test_empty_name_rejected(client):
    assert client.post("/projects", json={"name": ""}).status_code == 422


def test_more_than_10_places_rejected(client):
    r = client.post("/projects", json={"name": "Big", "place_ids": list(range(1, 12))})
    assert r.status_code == 422


def test_duplicate_place_ids_in_request_rejected(client):
    r = client.post("/projects", json={"name": "Dup", "place_ids": [5, 5]})
    assert r.status_code == 400


def test_invalid_external_id_rejected(client):
    r = client.post("/projects", json={"name": "X", "place_ids": [999_999_999]})
    assert r.status_code == 400
    assert "not found" in r.json()["detail"].lower()


def test_upstream_unavailable_returns_502(client):
    r = client.post("/projects", json={"name": "X", "place_ids": [777]})
    assert r.status_code == 502


def test_list_pagination(client):
    for i in range(3):
        client.post("/projects", json={"name": f"P{i}"})
    r = client.get("/projects?limit=2&offset=0")
    body = r.json()
    assert body["total"] == 3
    assert body["limit"] == 2
    assert len(body["items"]) == 2

    r2 = client.get("/projects?limit=2&offset=2")
    assert len(r2.json()["items"]) == 1


def test_get_single_project_and_404(client):
    pid = client.post("/projects", json={"name": "P"}).json()["id"]
    assert client.get(f"/projects/{pid}").status_code == 200
    assert client.get("/projects/99999").status_code == 404


def test_update_project_fields(client):
    pid = client.post("/projects", json={"name": "Old", "description": "d"}).json()["id"]
    r = client.put(f"/projects/{pid}", json={"name": "New", "start_date": "2025-08-01"})
    assert r.status_code == 200
    assert r.json()["name"] == "New"
    assert r.json()["start_date"] == "2025-08-01"


def test_update_project_can_clear_description(client):
    pid = client.post("/projects", json={"name": "P", "description": "to clear"}).json()["id"]
    r = client.put(f"/projects/{pid}", json={"description": None})
    assert r.json()["description"] is None


def test_delete_project(client):
    pid = client.post("/projects", json={"name": "P"}).json()["id"]
    assert client.delete(f"/projects/{pid}").status_code == 204
    assert client.get(f"/projects/{pid}").status_code == 404


def test_delete_project_with_visited_place_blocked(client):
    created = client.post("/projects", json={"name": "P", "place_ids": [10]}).json()
    pid = created["id"]
    place_id = created["places"][0]["id"]
    client.put(f"/projects/{pid}/places/{place_id}", json={"is_visited": True})
    r = client.delete(f"/projects/{pid}")
    assert r.status_code == 400
