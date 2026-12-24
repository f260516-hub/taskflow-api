import pytest


@pytest.fixture()
def project(client, auth):
    return client.post("/projects", json={"name": "P"}, headers=auth).json()["id"]


def test_task_crud(client, auth, project):
    base = f"/projects/{project}/tasks"
    r = client.post(base, json={"title": "Write report", "priority": "high"}, headers=auth)
    assert r.status_code == 201
    task = r.json()
    assert task["status"] == "todo" and task["priority"] == "high"

    r = client.patch(f"{base}/{task['id']}", json={"status": "done"}, headers=auth)
    assert r.json()["status"] == "done"
    assert r.json()["title"] == "Write report"

    assert client.delete(f"{base}/{task['id']}", headers=auth).status_code == 204
    assert client.get(f"{base}/{task['id']}", headers=auth).status_code == 404


def test_invalid_enum_rejected(client, auth, project):
    r = client.post(f"/projects/{project}/tasks", json={"title": "x", "status": "maybe"}, headers=auth)
    assert r.status_code == 422


def test_task_from_other_project_is_404(client, auth, project):
    other = client.post("/projects", json={"name": "Q"}, headers=auth).json()["id"]
    tid = client.post(f"/projects/{other}/tasks", json={"title": "t"}, headers=auth).json()["id"]
    assert client.get(f"/projects/{project}/tasks/{tid}", headers=auth).status_code == 404


def test_filter_search_sort_paginate(client, auth, project):
    base = f"/projects/{project}/tasks"
    for i, (title, st, pr, due) in enumerate(
        [
            ("Buy groceries", "todo", "low", "2030-01-05"),
            ("Study algorithms", "in_progress", "high", "2030-01-02"),
            ("Algorithms quiz", "todo", "high", "2030-01-03"),
            ("Gym", "done", "medium", None),
        ]
    ):
        client.post(
            base,
            json={"title": title, "status": st, "priority": pr, "due_date": due},
            headers=auth,
        )

    def titles(**params):
        page = client.get(base, params=params, headers=auth).json()
        return [t["title"] for t in page["items"]], page["total"]

    assert titles(status="todo")[1] == 2
    assert titles(priority="high")[1] == 2
    assert sorted(titles(q="algorithm")[0]) == ["Algorithms quiz", "Study algorithms"]
    assert titles(sort="due", due_before="2030-01-04")[0] == [
        "Study algorithms",
        "Algorithms quiz",
    ]
    assert titles(sort="title", order="desc")[0][0] == "Study algorithms"
    items, total = titles(limit=2, offset=2)
    assert total == 4 and len(items) == 2


def test_limit_bounds(client, auth, project):
    r = client.get(f"/projects/{project}/tasks", params={"limit": 1000}, headers=auth)
    assert r.status_code == 422
