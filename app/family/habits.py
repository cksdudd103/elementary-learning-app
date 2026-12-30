"""오답 간격 복습, 받아쓰기 기본 목록, 오늘의 학습, 도장, 진단."""

import random
import re
from datetime import timedelta

from ..extensions import db
from ..models import (
    ChildHabit,
    CurriculumUnit,
    DictationAssignment,
    ReviewItem,
    TodayLog,
    WorksheetAssignment,
    utcnow,
)
from ..services.grading import grade_answer

INTERVALS = [1, 3, 7]

DICTATION_DEFAULTS = {
    "ko": {
        1: ["나비", "나무", "바다", "하늘", "우리 가족"],
        2: ["학교", "친구", "연필", "고마워", "오늘 날씨가 좋아요"],
        3: ["도서관", "약속", "정직", "나는 책을 읽습니다"],
    },
    "en": {
        1: ["cat", "dog", "sun", "I see a cat."],
        2: ["book", "apple", "school", "This is my book."],
        3: ["friend", "happy", "water", "I like my friend."],
    },
}

DIAGNOSTIC = {
    "math": [
        {"prompt": "3 + 2 = ?", "answer": "5", "topic": "덧셈"},
        {"prompt": "9 - 4 = ?", "answer": "5", "topic": "뺄셈"},
        {"prompt": "5 + 5 = ?", "answer": "10", "topic": "덧셈"},
        {"prompt": "8 - 3 = ?", "answer": "5", "topic": "뺄셈"},
        {"prompt": "6 + 1 = ?", "answer": "7", "topic": "덧셈"},
    ]
}


def today_key(now=None):
    now = now or utcnow()
    return now.date().isoformat()


def get_habit(child):
    habit = ChildHabit.query.filter_by(child_id=child.id).first()
    if habit:
        return habit
    habit = ChildHabit(child_id=child.id, parent_id=child.parent_id)
    db.session.add(habit)
    db.session.commit()
    return habit


def habit_payload(habit):
    return {
        "review_enabled": habit.review_enabled,
        "daily_minutes": habit.daily_minutes,
        "daily_count": habit.daily_count,
        "reward_text": habit.reward_text,
        "reward_stamps_needed": habit.reward_stamps_needed,
        "stamps": habit.stamps,
        "streak_days": habit.streak_days,
        "last_complete_date": habit.last_complete_date,
        "diagnostic_done": habit.diagnostic_done,
        "recommended_unit": habit.recommended_unit,
        "best_add_score": habit.best_add_score,
        "best_mul_score": habit.best_mul_score,
    }


def similar_question(question):
    prompt = question.get("prompt") or ""
    answer = str(question.get("answer") or "")
    match = re.search(r"(\d+)\s*([+\-−])\s*(\d+)", prompt)
    if match:
        left, op, right = int(match.group(1)), match.group(2), int(match.group(3))
        span = max(3, left, right)
        new_left = max(1, left + random.randint(-span, span) or 1)
        new_right = max(1, right + random.randint(-span, span) or 1)
        if op in {"-", "−"} and new_left < new_right:
            new_left, new_right = new_right, new_left
        new_answer = new_left + new_right if op == "+" else new_left - new_right
        new_prompt = prompt.replace(match.group(0), f"{new_left} {op} {new_right}", 1)
        options = question.get("options") or []
        if options:
            choices = {str(new_answer)}
            while len(choices) < min(4, max(3, len(options))):
                choices.add(str(max(0, new_answer + random.randint(-4, 4))))
            options = list(choices)
            random.shuffle(options)
        return {
            "prompt": new_prompt,
            "answer": str(new_answer),
            "options": options,
            "explanation": f"{new_left} {op} {new_right} = {new_answer}",
        }
    return {
        "prompt": prompt,
        "answer": answer,
        "options": question.get("options") or [],
        "explanation": question.get("explanation") or "",
    }


def schedule_wrong_reviews(assignment):
    child_id = assignment.child_id
    habit = ChildHabit.query.filter_by(child_id=child_id).first()
    if habit and not habit.review_enabled:
        return 0
    created = 0
    questions = {item["id"]: item for item in (assignment.worksheet.content.get("questions") or [])}
    for qid, result in (assignment.results or {}).items():
        if result.get("is_correct") is not False:
            continue
        exists = ReviewItem.query.filter_by(
            child_id=child_id, source_assignment_id=assignment.id, question_id=qid, status="scheduled"
        ).first()
        if exists:
            continue
        question = questions.get(qid) or {}
        similar = similar_question(question) if assignment.worksheet.source == "generated" else {
            "prompt": question.get("prompt") or "",
            "answer": question.get("answer") or "",
            "options": question.get("options") or [],
            "explanation": question.get("explanation") or "",
        }
        item = ReviewItem(
            parent_id=assignment.parent_id,
            child_id=child_id,
            source_assignment_id=assignment.id,
            question_id=qid,
            subject=assignment.worksheet.subject,
            topic=question.get("topic") or assignment.worksheet.unit_name,
            question_type=question.get("type") or "write",
            prompt=similar["prompt"],
            answer=similar["answer"],
            explanation=similar["explanation"],
            interval_step=0,
            due_at=utcnow() + timedelta(days=INTERVALS[0]),
            status="scheduled",
        )
        item.options = similar.get("options") or []
        db.session.add(item)
        created += 1
    db.session.commit()
    return created


def due_reviews(child_id, now=None):
    now = now or utcnow()
    habit = ChildHabit.query.filter_by(child_id=child_id).first()
    if habit and not habit.review_enabled:
        return []
    return (
        ReviewItem.query.filter_by(child_id=child_id, status="scheduled")
        .filter(ReviewItem.due_at <= now)
        .order_by(ReviewItem.due_at.asc())
        .all()
    )


def review_payload(item, reveal=False):
    payload = {
        "id": item.id,
        "prompt": item.prompt,
        "type": item.question_type,
        "options": item.options,
        "topic": item.topic,
        "due_at": item.due_at.isoformat() if item.due_at else None,
        "consecutive_correct": item.consecutive_correct,
        "status": item.status,
    }
    if reveal:
        payload["answer"] = item.answer
        payload["explanation"] = item.explanation
    return payload


def answer_review(item, student_answer):
    points = grade_answer(str(student_answer or ""), str(item.answer or ""), "choice" if item.question_type == "choice" else "write", 1, 10)
    correct = points >= 10
    if correct:
        item.consecutive_correct = (item.consecutive_correct or 0) + 1
        if item.consecutive_correct >= 2:
            item.status = "done"
        else:
            item.interval_step = min(2, (item.interval_step or 0) + 1)
            item.due_at = utcnow() + timedelta(days=INTERVALS[item.interval_step])
            similar = similar_question({
                "prompt": item.prompt,
                "answer": item.answer,
                "options": item.options,
                "explanation": item.explanation,
            })
            item.prompt = similar["prompt"]
            item.answer = similar["answer"]
            item.explanation = similar["explanation"]
            item.options = similar.get("options") or []
    else:
        item.consecutive_correct = 0
        item.interval_step = 0
        item.due_at = utcnow() + timedelta(days=INTERVALS[0])
    db.session.commit()
    return correct


def default_dictation(language, grade):
    bank = DICTATION_DEFAULTS.get(language) or DICTATION_DEFAULTS["ko"]
    grade = 1 if grade < 1 else 3 if grade > 3 else grade
    return bank.get(grade) or bank[1]


def today_plan(child):
    habit = get_habit(child)
    items = []
    for review in due_reviews(child.id)[: habit.daily_count]:
        items.append({"kind": "review", "id": review.id, "title": f"다시 풀기 · {review.prompt[:24]}"})
    assignments = (
        WorksheetAssignment.query.filter_by(child_id=child.id)
        .filter(WorksheetAssignment.status.in_(["assigned", "in_progress"]))
        .order_by(WorksheetAssignment.assigned_at.asc())
        .all()
    )
    for assignment in assignments:
        if len(items) >= habit.daily_count:
            break
        items.append({"kind": "worksheet", "id": assignment.id, "title": assignment.worksheet.title})
    dictations = (
        DictationAssignment.query.filter_by(child_id=child.id)
        .filter(DictationAssignment.status.in_(["assigned", "in_progress", "needs_review"]))
        .all()
    )
    for row in dictations:
        if len(items) >= habit.daily_count:
            break
        items.append({"kind": "dictation", "id": row.id, "title": row.title})
    log = TodayLog.query.filter_by(child_id=child.id, day=today_key()).first()
    return {
        "minutes": habit.daily_minutes,
        "count": habit.daily_count,
        "items": items,
        "done": bool(log),
        "habit": habit_payload(habit),
    }


def complete_today(child):
    habit = get_habit(child)
    plan = today_plan(child)
    if plan["items"]:
        return None, "아직 오늘 할 일이 남아 있어요."
    day = today_key()
    log = TodayLog.query.filter_by(child_id=child.id, day=day).first()
    if log:
        return habit, None
    yesterday = (utcnow().date() - timedelta(days=1)).isoformat()
    if habit.last_complete_date == yesterday:
        habit.streak_days = (habit.streak_days or 0) + 1
    elif habit.last_complete_date != day:
        habit.streak_days = 1
    habit.last_complete_date = day
    habit.stamps = (habit.stamps or 0) + 1
    db.session.add(TodayLog(child_id=child.id, day=day, stamp_awarded=True))
    db.session.commit()
    return habit, None


def recommend_unit(child, score, total):
    units = (
        CurriculumUnit.query.filter_by(subject="math", grade_level=child.grade_level, semester=1)
        .order_by(CurriculumUnit.unit_order.asc())
        .all()
    )
    if not units:
        return "덧셈과 뺄셈"
    if total and score / total < 0.6:
        return units[0].unit_name
    return units[min(len(units) - 1, 1)].unit_name if len(units) > 1 else units[0].unit_name
