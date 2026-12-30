"""학부모 학습지 JSON 스키마와 자동 채점."""

from datetime import datetime, timezone
from uuid import uuid4

from ..services.english_generator import generate_english_set
from ..services.grading import grade_answer
from ..services.korean_generator import generate_korean_set
from ..services.math_generator import generate_math_set
from ..services.social_generator import generate_social_set

AUTO_TYPES = {"choice", "write", "short", "listening"}
INK_TYPES = {"ink", "solution", "handwriting"}


def utcnow():
    return datetime.now(timezone.utc)


def new_question_id():
    return "q_" + uuid4().hex[:10]


def normalize_question(raw, index=1):
    qtype = (raw.get("type") or raw.get("question_type") or "write").strip()
    if qtype == "short":
        qtype = "write"
    auto = qtype in AUTO_TYPES and bool(str(raw.get("answer") or "").strip())
    if qtype in INK_TYPES:
        auto = False
        qtype = "ink" if qtype != "solution" else "solution"
    return {
        "id": raw.get("id") or new_question_id(),
        "number": raw.get("number") or index,
        "type": qtype,
        "prompt": (raw.get("prompt") or "").strip(),
        "options": raw.get("options") or [],
        "answer": "" if raw.get("answer") is None else str(raw.get("answer")),
        "explanation": raw.get("explanation") or "",
        "topic": raw.get("topic") or "",
        "max_score": int(raw.get("max_score") or raw.get("max_points") or 10),
        "auto_grade": bool(raw.get("auto_grade", auto)),
        "page": int(raw.get("page") or 1),
    }


def build_generated_content(subject, grade, questions, unit_name=None, semester=None):
    pages = []
    normalized = []
    for index, raw in enumerate(questions, start=1):
        item = dict(raw)
        item["page"] = index
        question = normalize_question(item, index)
        if question["type"] in {"choice", "write"}:
            question["auto_grade"] = True
        else:
            # 서술·풀이 문제는 필기 후 학부모가 정답을 보고 채점합니다.
            question["type"] = "solution"
            question["auto_grade"] = False
        normalized.append(question)
        pages.append({
            "index": index,
            "kind": "question",
            "question_ids": [question["id"]],
        })
    return {
        "version": 1,
        "source": "generated",
        "subject": subject,
        "grade_level": grade,
        "semester": semester,
        "unit_name": unit_name,
        "pages": pages,
        "questions": normalized,
    }


def build_file_content(source, page_count, title):
    questions = []
    pages = []
    for index in range(1, page_count + 1):
        question = normalize_question({
            "id": new_question_id(),
            "number": index,
            "type": "ink",
            "prompt": f"{title} · {index}쪽",
            "answer": "",
            "explanation": "아이가 필기로 푼 내용을 보고 맞았는지 표시해 주세요.",
            "max_score": 10,
            "auto_grade": False,
            "page": index,
        }, index)
        questions.append(question)
        pages.append({
            "index": index,
            "kind": source,
            "question_ids": [question["id"]],
        })
    return {
        "version": 1,
        "source": source,
        "pages": pages,
        "questions": questions,
    }


def generate_questions(subject, grade, count=5, semester=None, unit_name=None):
    preferred = [unit_name] if unit_name else None
    count = max(1, min(int(count or 5), 20))
    grade = int(grade)
    if subject == "math":
        raw = generate_math_set(grade, count=count, semester=semester, preferred_topics=preferred)
    elif subject == "english":
        raw = generate_english_set(grade, count=count, semester=semester, preferred_topics=preferred)
    elif subject == "korean":
        raw = generate_korean_set(grade, count=count, semester=semester, preferred_topics=preferred)
    elif subject == "social":
        raw = generate_social_set(grade, count=count, semester=semester, preferred_topics=preferred)
    else:
        raise ValueError("과목을 다시 골라 주세요.")
    return raw[:count]


def public_content(content, reveal_answers=False):
    """아이에게는 정답과 풀이를 숨깁니다."""
    payload = {
        "version": content.get("version", 1),
        "source": content.get("source"),
        "subject": content.get("subject"),
        "grade_level": content.get("grade_level"),
        "semester": content.get("semester"),
        "unit_name": content.get("unit_name"),
        "pages": content.get("pages") or [],
        "questions": [],
    }
    for question in content.get("questions") or []:
        item = {
            "id": question["id"],
            "number": question.get("number"),
            "type": question.get("type"),
            "prompt": question.get("prompt"),
            "options": question.get("options") or [],
            "topic": question.get("topic") or "",
            "max_score": question.get("max_score", 10),
            "page": question.get("page", 1),
        }
        if reveal_answers:
            item["answer"] = question.get("answer") or ""
            item["explanation"] = question.get("explanation") or ""
            item["auto_grade"] = question.get("auto_grade", False)
        payload["questions"].append(item)
    return payload


def grade_submission(content, answers, parent_marks=None):
    parent_marks = parent_marks or {}
    results = {}
    auto_score = 0
    final_score = 0
    max_score = 0
    needs_review = False
    wrong = []
    for question in content.get("questions") or []:
        qid = question["id"]
        max_points = int(question.get("max_score") or 10)
        max_score += max_points
        student_answer = answers.get(qid, "")
        mark = parent_marks.get(qid) or {}
        item = {
            "question_id": qid,
            "student_answer": student_answer,
            "correct_answer": question.get("answer") or "",
            "explanation": question.get("explanation") or "",
            "max_score": max_points,
            "auto_grade": bool(question.get("auto_grade")),
            "parent_mark": mark.get("mark"),
            "comment": mark.get("comment") or "",
        }
        if question.get("auto_grade"):
            points = grade_answer(
                str(student_answer or ""),
                str(question.get("answer") or ""),
                "choice" if question.get("type") == "choice" else "write",
                int(content.get("grade_level") or 1),
                max_points,
            )
            item["is_correct"] = points >= max_points
            item["score"] = points
            item["graded_by"] = "auto"
            auto_score += points
            final_score += points
        else:
            parent_mark = (mark.get("mark") or "").upper()
            if parent_mark in {"O", "X"}:
                points = max_points if parent_mark == "O" else 0
                if mark.get("score") is not None:
                    try:
                        points = max(0, min(max_points, int(mark.get("score"))))
                    except (TypeError, ValueError):
                        pass
                item["is_correct"] = parent_mark == "O"
                item["score"] = points
                item["graded_by"] = "parent"
                final_score += points
            else:
                item["is_correct"] = None
                item["score"] = None
                item["graded_by"] = None
                needs_review = True
        if item.get("is_correct") is False:
            wrong.append({
                "question_id": qid,
                "prompt": question.get("prompt"),
                "student_answer": student_answer,
                "correct_answer": question.get("answer") or "",
                "explanation": question.get("explanation") or "",
                "topic": question.get("topic") or "",
            })
        results[qid] = item
    percent = round((final_score / max_score) * 100) if max_score else 0
    return {
        "results": results,
        "auto_score": auto_score,
        "final_score": None if needs_review else final_score,
        "max_score": max_score,
        "percent": None if needs_review else percent,
        "needs_parent_review": needs_review,
        "wrong": wrong,
    }
