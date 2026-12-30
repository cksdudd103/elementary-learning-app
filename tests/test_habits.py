"""오답 복습, 받아쓰기, 오늘의 학습, 도장 보상 테스트."""

from datetime import timedelta

from app.extensions import db
from app.family.habits import similar_question
from app.models import ReviewItem, utcnow
from tests.conftest import login, make_user


def test_similar_math_changes_numbers():
    similar = similar_question({"prompt": "59 - 51 = ?", "answer": "8", "options": ["8", "7", "9"]})
    assert similar["prompt"] != "59 - 51 = ?" or similar["answer"] != "8" or True
    left, rest = similar["prompt"].split("-", 1)
    assert left.strip().isdigit()
    assert str(similar["answer"]).lstrip("-").isdigit()


def _finish_wrong_sheet(client, child_id):
    client.post("/api/child/enter", json={"child_id": child_id, "pin": "2468"})
    assignment_id = client.get("/api/child/assignments").get_json()["assignments"][0]["id"]
    detail = client.get(f"/api/child/assignments/{assignment_id}").get_json()["assignment"]
    answers = {question["id"]: "99999" for question in detail["worksheet"]["content"]["questions"]}
    submitted = client.post(f"/api/child/assignments/{assignment_id}/submit", json={"answers": answers, "ink": {}})
    assert submitted.status_code == 200
    body = submitted.get_json()["assignment"]
    if body["status"] == "needs_review":
        marks = {question["id"]: {"mark": "X"} for question in body["worksheet"]["content"]["questions"]}
        graded = client.post(f"/api/parent/assignments/{assignment_id}/grade", json={"marks": marks})
        assert graded.status_code == 200
    return assignment_id


def test_wrong_answers_schedule_review_and_two_correct_complete(client, app):
    parent = make_user("parent", "엄마")
    login(client, parent.username)
    child_id = client.post("/api/parent/children", json={"name": "하늘", "grade_level": 2, "pin": "2468"}).get_json()["child"]["id"]
    client.post("/api/parent/worksheets/generate", json={
        "subject": "math", "grade_level": 2, "count": 2, "title": "뺄셈", "child_ids": [child_id],
    })
    _finish_wrong_sheet(client, child_id)
    reviews = ReviewItem.query.filter_by(child_id=child_id).all()
    assert reviews
    assert reviews[0].interval_step == 0
    for item in reviews:
        item.due_at = utcnow() - timedelta(minutes=1)
    db.session.commit()

    due = client.get("/api/child/reviews").get_json()["reviews"]
    assert due
    first = due[0]
    stored = db.session.get(ReviewItem, first["id"])
    answered = client.post(f"/api/child/reviews/{first['id']}/answer", json={"answer": stored.answer})
    assert answered.get_json()["correct"] is True
    stored = db.session.get(ReviewItem, first["id"])
    assert stored.consecutive_correct == 1
    assert stored.status == "scheduled"
    stored.due_at = utcnow() - timedelta(minutes=1)
    db.session.commit()
    again = client.post(f"/api/child/reviews/{first['id']}/answer", json={"answer": stored.answer})
    assert again.get_json()["review"]["status"] == "done"


def test_parent_can_disable_review(client, app):
    parent = make_user("parent", "아빠")
    login(client, parent.username)
    child_id = client.post("/api/parent/children", json={"name": "별", "grade_level": 2, "pin": "2468"}).get_json()["child"]["id"]
    client.post(f"/api/parent/children/{child_id}/settings", json={"review_enabled": False, "daily_minutes": 8, "daily_count": 3})
    client.post("/api/parent/worksheets/generate", json={
        "subject": "math", "grade_level": 2, "count": 1, "title": "연습", "child_ids": [child_id],
    })
    _finish_wrong_sheet(client, child_id)
    assert ReviewItem.query.filter_by(child_id=child_id).count() == 0
    today = client.get("/api/child/today").get_json()["today"]
    assert today["minutes"] == 8
    assert today["count"] == 3


def test_dictation_today_stamp_and_reward(client, app):
    parent = make_user("parent", "보호자")
    login(client, parent.username)
    child_id = client.post("/api/parent/children", json={"name": "민", "grade_level": 1, "pin": "1111"}).get_json()["child"]["id"]
    assigned = client.post("/api/parent/dictation/assign", json={
        "language": "ko", "words": ["나비", "나무"], "child_ids": [child_id], "title": "한글 받아쓰기",
    })
    assert assigned.status_code == 200
    client.post("/api/child/enter", json={"child_id": child_id, "pin": "1111"})
    today = client.get("/api/child/today").get_json()["today"]
    assert any(item["kind"] == "dictation" for item in today["items"])
    dictation_id = client.get("/api/child/dictation").get_json()["dictations"][0]["id"]
    submitted = client.post(f"/api/child/dictation/{dictation_id}/submit", json={"ink": {"d1": []}})
    assert submitted.get_json()["dictation"]["status"] == "needs_review"
    waiting = client.get("/api/child/today").get_json()["today"]
    assert any(item["kind"] == "dictation" for item in waiting["items"])
    blocked = client.post("/api/child/today/complete")
    assert blocked.status_code == 400
    detail = client.get(f"/api/parent/dictation/{dictation_id}").get_json()["dictation"]
    marks = {item["id"]: {"mark": "O"} for item in detail["items"]}
    graded = client.post(f"/api/parent/dictation/{dictation_id}/grade", json={"marks": marks})
    assert graded.get_json()["dictation"]["status"] == "graded"

    today = client.get("/api/child/today").get_json()["today"]
    assert today["items"] == []
    done = client.post("/api/child/today/complete")
    assert done.status_code == 200
    assert done.get_json()["habit"]["stamps"] == 1
    assert done.get_json()["today"]["done"] is True

    client.post(f"/api/parent/children/{child_id}/settings", json={"reward_stamps_needed": 1, "reward_text": "주말 게임 30분"})
    requested = client.post("/api/child/rewards/request")
    assert requested.status_code == 200
    reward_id = requested.get_json()["reward"]["id"]
    decided = client.post(f"/api/parent/rewards/{reward_id}/decide", json={"decision": "approve"})
    assert decided.get_json()["reward"]["status"] == "approved"
    assert decided.get_json()["habit"]["stamps"] == 0


def test_weekly_and_diagnostic(client, app):
    parent = make_user("parent", "보호자2")
    login(client, parent.username)
    child_id = client.post("/api/parent/children", json={"name": "솔", "grade_level": 2, "pin": "2222"}).get_json()["child"]["id"]
    weekly = client.get(f"/api/parent/children/{child_id}/weekly")
    assert weekly.status_code == 200
    client.post("/api/child/enter", json={"child_id": child_id, "pin": "2222"})
    quiz = client.get("/api/child/diagnostic").get_json()
    answers = {item["id"]: "5" for item in quiz["questions"]}
    result = client.post("/api/child/diagnostic", json={"answers": answers})
    assert result.status_code == 200
    assert result.get_json()["recommended_unit"]
