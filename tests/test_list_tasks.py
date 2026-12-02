from sqlalchemy import event


def test_list_tasks_query_count_is_constant(client, db_session):
    # 할 일 개수와 관계없이 GET /tasks 의 쿼리 수가 일정해야 합니다(N+1 회귀 방지).
    for i in range(10):
        res = client.post("/tasks", json={"title": f"t{i}", "tags": [f"tag{i}"]})
        assert res.status_code == 201
    # 생성할 때 세션에 올라간 태그를 비워야 실제 조회 쿼리를 셀 수 있습니다.
    db_session.expire_all()

    count = 0

    def on_execute(*_):
        nonlocal count
        count += 1

    event.listen(db_session.bind, "before_cursor_execute", on_execute)
    try:
        res = client.get("/tasks")
    finally:
        event.remove(db_session.bind, "before_cursor_execute", on_execute)

    assert res.status_code == 200
    tasks = res.json()
    assert len(tasks) == 10
    assert all(len(t["tags"]) == 1 for t in tasks)
    assert count <= 2
