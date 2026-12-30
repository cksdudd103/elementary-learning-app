"""학부모-아이 학습지, 영어, 찾아서 찍기 흐름 테스트."""

import io

from tests.conftest import login, make_user


def _parent_with_child(app):
    parent = make_user("parent", "엄마")
    return parent


def test_parent_creates_child_and_assigns_generated_sheet(client, app):
    parent = _parent_with_child(app)
    login(client, parent.username)
    created = client.post("/api/parent/children", json={"name": "하늘", "grade_level": 2, "pin": "2468"})
    assert created.status_code == 200
    child_id = created.get_json()["child"]["id"]

    generated = client.post("/api/parent/worksheets/generate", json={
        "subject": "math",
        "grade_level": 2,
        "semester": 1,
        "count": 3,
        "title": "덧셈 연습",
        "child_ids": [child_id],
    })
    assert generated.status_code == 200
    assert generated.get_json()["assigned"] == ["하늘"]

    home = client.get("/api/parent/home").get_json()
    assert home["children"][0]["assigned"] == 1

    enter = client.post("/api/child/enter", json={"child_id": child_id, "pin": "2468"})
    assert enter.status_code == 200
    listing = client.get("/api/child/assignments").get_json()
    assignment_id = listing["assignments"][0]["id"]
    detail = client.get(f"/api/child/assignments/{assignment_id}").get_json()["assignment"]
    questions = detail["worksheet"]["content"]["questions"]
    assert questions
    assert "answer" not in questions[0]

    answers = {}
    for question in questions:
        answers[question["id"]] = "0"
    saved = client.put(f"/api/child/assignments/{assignment_id}", json={
        "answers": answers,
        "ink": {"1": [{"tool": "pen", "color": "#17233b", "size": 4, "points": [[0.1, 0.1, 0.5], [0.2, 0.2, 0.6]]}]},
        "study_seconds": 40,
    })
    assert saved.status_code == 200
    submitted = client.post(f"/api/child/assignments/{assignment_id}/submit", json={"answers": answers, "ink": {}, "study_seconds": 55})
    assert submitted.status_code == 200
    body = submitted.get_json()["assignment"]
    assert body["status"] in {"graded", "needs_review"}

    parent_view = client.get(f"/api/parent/assignments/{assignment_id}").get_json()["assignment"]
    assert parent_view["worksheet"]["content"]["questions"][0]["answer"] != ""


def test_pdf_upload_and_parent_grade(client, app):
    parent = make_user("parent", "아빠")
    login(client, parent.username)
    child_id = client.post("/api/parent/children", json={"name": "별", "grade_level": 3, "pin": "1357"}).get_json()["child"]["id"]
    from pypdf import PdfWriter

    buffer = io.BytesIO()
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=400)
    writer.write(buffer)
    pdf = buffer.getvalue()
    uploaded = client.post(
        "/api/parent/worksheets/upload",
        data={"title": "학교 학습지", "child_ids": str(child_id), "file": (io.BytesIO(pdf), "sheet.pdf")},
        content_type="multipart/form-data",
    )
    assert uploaded.status_code == 200, uploaded.get_data(as_text=True)
    client.post("/api/child/enter", json={"child_id": child_id, "pin": "1357"})
    assignment_id = client.get("/api/child/assignments").get_json()["assignments"][0]["id"]
    submitted = client.post(f"/api/child/assignments/{assignment_id}/submit", json={"answers": {}, "ink": {"1": []}})
    assert submitted.get_json()["assignment"]["status"] == "needs_review"
    detail = client.get(f"/api/parent/assignments/{assignment_id}").get_json()["assignment"]
    qid = detail["worksheet"]["content"]["questions"][0]["id"]
    graded = client.post(f"/api/parent/assignments/{assignment_id}/grade", json={"marks": {qid: {"mark": "O"}}})
    assert graded.get_json()["assignment"]["status"] == "graded"
    progress = client.get(f"/api/parent/children/{child_id}/progress").get_json()
    assert progress["study_seconds"] >= 0


def test_english_and_find_hunt_flow(client, app):
    parent = make_user("parent", "보호자")
    login(client, parent.username)
    child_id = client.post("/api/parent/children", json={"name": "민", "grade_level": 1, "pin": "1111"}).get_json()["child"]["id"]
    lessons = client.get("/api/parent/english/lessons").get_json()["lessons"]
    assert len([item for item in lessons if item["kind"] == "song"]) == 3
    assert len([item for item in lessons if item["kind"] == "tale"]) == 3
    assert len([item for item in lessons if item["kind"] == "dialogue"]) == 5
    assigned = client.post("/api/parent/english/assign", json={"lesson_id": "song-twinkle", "child_ids": [child_id]})
    assert assigned.status_code == 200
    client.post("/api/child/enter", json={"child_id": child_id, "pin": "1111"})
    english_id = client.get("/api/child/english").get_json()["assignments"][0]["id"]
    lesson = client.get(f"/api/child/english/{english_id}").get_json()["assignment"]["lesson"]
    answers = {item["id"]: item.get("answer") or "star" for item in lesson["quiz"]}
    # answers hidden; use known quiz answers
    answers = {"s1q1": "little star", "s1q2": "star", "s1q3": "Like a diamond in the sky."}
    submitted = client.post(f"/api/child/english/{english_id}/submit", json={"answers": answers, "speak_mode": "choice"})
    assert submitted.get_json()["assignment"]["score"] == 30

    sets = client.get("/api/parent/find/sets").get_json()["sets"]
    assert any(item["id"] == "kitchen" for item in sets)
    client.post("/api/parent/find/assign", json={"set_id": "kitchen", "child_ids": [child_id]})
    hunt = client.get("/api/child/find").get_json()["hunts"][0]
    hunt_id = hunt["id"]
    cup = next(item for item in hunt["words"] if item["en"] == "cup")
    assert "cup" in cup["labels"]
    photo = io.BytesIO(b"\xff\xd8\xff\xd9")
    result = client.post(
        f"/api/child/find/{hunt_id}/result",
        data={"word": "cup", "matched": "1", "needs_parent": "0", "labels": "cup", "file": (photo, "cup.jpg")},
        content_type="multipart/form-data",
    )
    assert result.status_code == 200
    parent_home = client.get("/api/parent/home").get_json()
    assert parent_home["find_recent"]
    deleted = client.delete(f"/api/parent/find/{hunt_id}/photo/cup")
    assert deleted.status_code == 200
    assert deleted.get_json()["hunt"]["words"][0]["photo_url"] is None


def test_student_cannot_open_parent_family_api(client, student):
    login(client, student.username)
    assert client.get("/api/parent/home").status_code == 403
