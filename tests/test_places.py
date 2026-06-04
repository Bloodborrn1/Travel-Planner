import pytest


@pytest.fixture
def project_id(client):
    return client.post("/projects", json={"name": "Base"}).json()["id"]


def test_add_place(client, project_id):
    r = client.post(f"/projects/{project_id}/places", json={"external_id": 10})
    assert r.status_code == 201
    assert r.json()["external_id"] == 10
    assert r.json()["is_visited"] is False


def test_add_place_to_missing_project_404(client):
    r = client.post("/projects/99999/places", json={"external_id": 10})
    assert r.status_code == 404


def test_add_invalid_place_400(client, project_id):
    r = client.post(f"/projects/{project_id}/places", json={"external_id": 999_999_999})
    assert r.status_code == 400


def test_add_place_upstream_unavailable_502(client, project_id):
    r = client.post(f"/projects/{project_id}/places", json={"external_id": 777})
    assert r.status_code == 502


def test_duplicate_place_rejected(client, project_id):
    client.post(f"/projects/{project_id}/places", json={"external_id": 10})
    r = client.post(f"/projects/{project_id}/places", json={"external_id": 10})
    assert r.status_code == 400


def test_max_10_places_enforced_on_add(client, project_id):
    for ext in range(1, 11):
        assert client.post(f"/projects/{project_id}/places", json={"external_id": ext}).status_code == 201
    r = client.post(f"/projects/{project_id}/places", json={"external_id": 11})
    assert r.status_code == 400


def test_list_and_get_place(client, project_id):
    pid = client.post(f"/projects/{project_id}/places", json={"external_id": 10}).json()["id"]
    assert len(client.get(f"/projects/{project_id}/places").json()) == 1
    assert client.get(f"/projects/{project_id}/places/{pid}").status_code == 200
    assert client.get(f"/projects/{project_id}/places/99999").status_code == 404


def test_update_notes(client, project_id):
    pid = client.post(f"/projects/{project_id}/places", json={"external_id": 10}).json()["id"]
    r = client.put(f"/projects/{project_id}/places/{pid}", json={"notes": "morning"})
    assert r.json()["notes"] == "morning"
    # clear notes back to null
    r = client.put(f"/projects/{project_id}/places/{pid}", json={"notes": None})
    assert r.json()["notes"] is None


def test_completion_lifecycle(client):
    """Project completes only when every place is visited, and un-completes
    when an unvisited place is added."""
    created = client.post("/projects", json={"name": "Trip", "place_ids": [10]}).json()
    pid = created["id"]
    place1 = created["places"][0]["id"]

    assert client.get(f"/projects/{pid}").json()["is_completed"] is False

    # visit the only place -> completed
    client.put(f"/projects/{pid}/places/{place1}", json={"is_visited": True})
    assert client.get(f"/projects/{pid}").json()["is_completed"] is True

    # add a new unvisited place -> must un-complete
    place2 = client.post(f"/projects/{pid}/places", json={"external_id": 20}).json()["id"]
    assert client.get(f"/projects/{pid}").json()["is_completed"] is False

    # visit it too -> completed again
    client.put(f"/projects/{pid}/places/{place2}", json={"is_visited": True})
    assert client.get(f"/projects/{pid}").json()["is_completed"] is True

    # un-visit one -> un-complete
    client.put(f"/projects/{pid}/places/{place1}", json={"is_visited": False})
    assert client.get(f"/projects/{pid}").json()["is_completed"] is False
