from tests.conftest import register_and_login


def test_project_crud(client, auth):
    r = client.post("/projects", json={"name": "Semester", "description": "CS101"}, headers=auth)
    assert r.status_code == 201
    pid = r.json()["id"]

    assert [p["name"] for p in client.get("/projects", headers=auth).json()] == ["Semester"]

    r = client.patch(f"/projects/{pid}", json={"name": "Semester 1"}, headers=auth)
    assert r.json()["name"] == "Semester 1"
    assert r.json()["description"] == "CS101"

    assert client.delete(f"/projects/{pid}", headers=auth).status_code == 204
    assert client.get(f"/projects/{pid}", headers=auth).status_code == 404


def test_projects_are_isolated_between_users(client, auth):
    pid = client.post("/projects", json={"name": "Mine"}, headers=auth).json()["id"]
    other = register_and_login(client, "other@example.com", "password123")
    assert client.get("/projects", headers=other).json() == []
    assert client.get(f"/projects/{pid}", headers=other).status_code == 404
    assert client.delete(f"/projects/{pid}", headers=other).status_code == 404
    assert client.get(f"/projects/{pid}/tasks", headers=other).status_code == 404


def test_stats(client, auth):
    pid = client.post("/projects", json={"name": "P"}, headers=auth).json()["id"]
    tasks = [
        {"title": "a", "status": "done", "priority": "high"},
        {"title": "b", "status": "todo", "priority": "low", "due_date": "2000-01-01"},
        {"title": "c", "status": "in_progress"},
        {"title": "d", "status": "done", "due_date": "2000-01-01"},
    ]
    for t in tasks:
        client.post(f"/projects/{pid}/tasks", json=t, headers=auth)
    s = client.get(f"/projects/{pid}/stats", headers=auth).json()
    assert s["total"] == 4
    assert s["by_status"] == {"todo": 1, "in_progress": 1, "done": 2}
    assert s["by_priority"] == {"low": 1, "medium": 2, "high": 1}
    assert s["overdue"] == 1  # done tasks are never overdue
    assert s["completion_rate"] == 0.5


def test_stats_empty_project(client, auth):
    pid = client.post("/projects", json={"name": "Empty"}, headers=auth).json()["id"]
    s = client.get(f"/projects/{pid}/stats", headers=auth).json()
    assert s["total"] == 0 and s["completion_rate"] == 0.0
