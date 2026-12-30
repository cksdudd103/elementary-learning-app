import os
from datetime import datetime, timedelta, timezone
from functools import wraps
from uuid import uuid4

from flask import (
    Blueprint,
    abort,
    current_app,
    jsonify,
    redirect,
    render_template,
    request,
    send_from_directory,
    session,
    url_for,
)
from flask_login import current_user, login_required
from PIL import Image
from pypdf import PdfReader
from werkzeug.utils import secure_filename

from ..extensions import csrf, db
from ..models import (
    ChildHabit,
    CurriculumUnit,
    DictationAssignment,
    EnglishAssignment,
    FindHunt,
    ReviewItem,
    RewardRequest,
    User,
    Worksheet,
    WorksheetAssignment,
)
from .english_lessons import grade_english, lesson_by_id, lesson_summaries, public_lesson
from .find_words import set_by_id, summaries as find_set_summaries
from .habits import (
    DIAGNOSTIC,
    answer_review,
    complete_today,
    default_dictation,
    due_reviews,
    get_habit,
    habit_payload,
    recommend_unit,
    review_payload,
    schedule_wrong_reviews,
    today_plan,
)
from .worksheets import (
    build_file_content,
    build_generated_content,
    generate_questions,
    grade_submission,
    public_content,
    utcnow,
)

family_bp = Blueprint("family", __name__)

ALLOWED_PDF = {".pdf"}
ALLOWED_IMAGE = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
MAX_CHILDREN = 8


def _json_error(message, status=400):
    return jsonify({"ok": False, "error": message}), status


def _require_login_api(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            return _json_error("로그인이 필요합니다.", 401)
        return view(*args, **kwargs)

    return wrapped


def _parent_api(view):
    @wraps(view)
    @_require_login_api
    def wrapped(*args, **kwargs):
        if not current_user.is_parent:
            return _json_error("학부모만 이용할 수 있습니다.", 403)
        return view(*args, **kwargs)

    return wrapped


def _child_user():
    if current_user.is_authenticated and current_user.is_student:
        return current_user
    child_id = session.get("family_child_id")
    if current_user.is_authenticated and current_user.is_parent and child_id:
        child = db.session.get(User, int(child_id))
        if child and child.parent_id == current_user.id and child.is_student:
            return child
    return None


def _child_api(view):
    @wraps(view)
    @_require_login_api
    def wrapped(*args, **kwargs):
        child = _child_user()
        if child is None:
            return _json_error("아이 화면에서 프로필을 먼저 골라 주세요.", 403)
        return view(child, *args, **kwargs)

    return wrapped


def _normalize_pin(pin):
    return "".join(ch for ch in (pin or "") if ch.isdigit())[:4]


def _upload_root():
    folder = current_app.config["UPLOAD_FOLDER"]
    os.makedirs(folder, exist_ok=True)
    return folder


def _assignment_payload(assignment, reveal_answers=False):
    worksheet = assignment.worksheet
    content = worksheet.content
    return {
        "id": assignment.id,
        "status": assignment.status,
        "due_at": assignment.due_at.isoformat() if assignment.due_at else None,
        "assigned_at": assignment.assigned_at.isoformat() if assignment.assigned_at else None,
        "started_at": assignment.started_at.isoformat() if assignment.started_at else None,
        "submitted_at": assignment.submitted_at.isoformat() if assignment.submitted_at else None,
        "graded_at": assignment.graded_at.isoformat() if assignment.graded_at else None,
        "study_seconds": assignment.study_seconds or 0,
        "auto_score": assignment.auto_score,
        "final_score": assignment.final_score,
        "max_score": assignment.max_score,
        "needs_parent_review": assignment.needs_parent_review,
        "answers": assignment.answers,
        "ink": assignment.ink,
        "results": assignment.results if reveal_answers or assignment.status == "graded" else {},
        "child": {
            "id": assignment.child.id,
            "name": assignment.child.display_name,
            "grade_level": assignment.child.grade_level,
        },
        "worksheet": {
            "id": worksheet.id,
            "title": worksheet.title,
            "source": worksheet.source,
            "subject": worksheet.subject,
            "grade_level": worksheet.grade_level,
            "unit_name": worksheet.unit_name,
            "page_count": worksheet.page_count,
            "file_url": url_for("family.worksheet_file", worksheet_id=worksheet.id) if worksheet.file_name else None,
            "content": public_content(content, reveal_answers=reveal_answers),
        },
    }


def _ensure_started(assignment):
    if assignment.started_at is None:
        assignment.started_at = utcnow()
        assignment.status = "in_progress"
        db.session.commit()


@family_bp.route("/family/")
@family_bp.route("/family/<path:path>")
@login_required
def spa(path=None):
    if current_user.is_admin:
        return redirect(url_for("admin.dashboard"))
    if current_user.is_teacher:
        return redirect(url_for("family.teacher_hidden"))
    return render_template("family/app.html")


@family_bp.route("/family-teacher")
@login_required
def teacher_hidden():
    return render_template("family/teacher_hidden.html")


@family_bp.route("/api/session")
@_require_login_api
def api_session():
    child = _child_user()
    children = []
    if current_user.is_parent:
        children = [
            {"id": item.id, "name": item.display_name, "grade_level": item.grade_level}
            for item in User.query.filter_by(parent_id=current_user.id, role="student")
            .order_by(User.grade_level, User.display_name)
            .all()
        ]
    return jsonify({
        "ok": True,
        "user": {
            "id": current_user.id,
            "name": current_user.display_name,
            "role": current_user.role,
            "grade_level": current_user.grade_level,
        },
        "child_mode": None if child is None else {
            "id": child.id,
            "name": child.display_name,
            "grade_level": child.grade_level,
        },
        "children": children,
        "csrf_token": _csrf_token(),
    })


def _csrf_token():
    from flask_wtf.csrf import generate_csrf
    return generate_csrf()


@family_bp.post("/api/child/enter")
@_require_login_api
def api_child_enter():
    data = request.get_json(silent=True) or {}
    pin = _normalize_pin(data.get("pin"))
    if current_user.is_student:
        if current_user.simple_pin and pin and pin != current_user.simple_pin:
            return _json_error("PIN을 다시 확인해 주세요.")
        session["family_child_id"] = current_user.id
        return jsonify({"ok": True, "child": {"id": current_user.id, "name": current_user.display_name}})
    if not current_user.is_parent:
        return _json_error("아이 화면은 학부모 또는 아이 계정에서 열 수 있습니다.", 403)
    try:
        child_id = int(data.get("child_id"))
    except (TypeError, ValueError):
        return _json_error("아이를 골라 주세요.")
    child = db.session.get(User, child_id)
    if not child or child.parent_id != current_user.id:
        return _json_error("등록된 아이가 아닙니다.", 403)
    if not pin or pin != (child.simple_pin or ""):
        return _json_error("PIN 숫자 4자리를 확인해 주세요.")
    session["family_child_id"] = child.id
    return jsonify({"ok": True, "child": {"id": child.id, "name": child.display_name, "grade_level": child.grade_level}})


@family_bp.post("/api/child/leave")
@_require_login_api
def api_child_leave():
    session.pop("family_child_id", None)
    return jsonify({"ok": True})


@family_bp.get("/api/parent/home")
@_parent_api
def api_parent_home():
    children = (
        User.query.filter_by(parent_id=current_user.id, role="student")
        .order_by(User.grade_level, User.display_name)
        .all()
    )
    child_cards = []
    pending_reviews = []
    for child in children:
        assignments = WorksheetAssignment.query.filter_by(child_id=child.id, parent_id=current_user.id).all()
        graded = [item for item in assignments if item.status == "graded"]
        submitted = [item for item in assignments if item.status in {"submitted", "needs_review", "graded"}]
        percents = []
        study = 0
        wrong_count = 0
        for item in assignments:
            study += item.study_seconds or 0
            if item.status == "graded" and item.max_score:
                percents.append(round((item.final_score or 0) / item.max_score * 100))
            if item.status == "needs_review":
                pending_reviews.append(_assignment_payload(item, reveal_answers=True))
            results = item.results or {}
            wrong_count += sum(1 for row in results.values() if row.get("is_correct") is False)
        child_cards.append({
            "id": child.id,
            "name": child.display_name,
            "grade_level": child.grade_level,
            "assigned": len(assignments),
            "submitted": len(submitted),
            "graded": len(graded),
            "accuracy": round(sum(percents) / len(percents)) if percents else None,
            "study_seconds": study,
            "wrong_count": wrong_count,
            "todo": sum(1 for item in assignments if item.status in {"assigned", "in_progress"}),
            "habit": habit_payload(get_habit(child)),
        })
    recent = (
        WorksheetAssignment.query.filter_by(parent_id=current_user.id)
        .order_by(WorksheetAssignment.assigned_at.desc())
        .limit(12)
        .all()
    )
    english_rows = (
        EnglishAssignment.query.filter_by(parent_id=current_user.id)
        .order_by(EnglishAssignment.assigned_at.desc())
        .limit(12)
        .all()
    )
    return jsonify({
        "ok": True,
        "children": child_cards,
        "pending_reviews": pending_reviews,
        "recent": [_assignment_payload(item, reveal_answers=True) for item in recent],
        "english_recent": [_english_payload(item) for item in english_rows],
        "find_recent": [_find_payload(item) for item in FindHunt.query.filter_by(parent_id=current_user.id).order_by(FindHunt.assigned_at.desc()).limit(12).all()],
        "dictation_pending": [
            _dictation_payload(item, reveal=True)
            for item in DictationAssignment.query.filter_by(parent_id=current_user.id, status="needs_review").all()
        ],
        "reward_pending": [
            _reward_payload(item)
            for item in RewardRequest.query.filter_by(parent_id=current_user.id, status="pending").all()
        ],
        "child_limit": MAX_CHILDREN,
    })


@family_bp.post("/api/parent/children")
@_parent_api
def api_parent_create_child():
    if User.query.filter_by(parent_id=current_user.id, role="student").count() >= MAX_CHILDREN:
        return _json_error(f"아이는 {MAX_CHILDREN}명까지 등록할 수 있습니다.")
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    pin = _normalize_pin(data.get("pin"))
    try:
        grade = int(data.get("grade_level") or 1)
    except (TypeError, ValueError):
        grade = 1
    if not name:
        return _json_error("아이 이름을 입력해 주세요.")
    if not 1 <= grade <= 9:
        return _json_error("학년을 다시 골라 주세요.")
    if len(pin) != 4:
        return _json_error("PIN은 숫자 4자리입니다.")
    suffix = uuid4().hex[:12]
    child = User(
        username=f"stu_{suffix}",
        email=f"{suffix}@student.harusso.kr",
        display_name=name,
        role="student",
        grade_level=grade,
        simple_pin=pin,
        parent_id=current_user.id,
        ui_language="ko",
    )
    child.set_password(uuid4().hex)
    db.session.add(child)
    db.session.commit()
    return jsonify({"ok": True, "child": {"id": child.id, "name": child.display_name, "grade_level": child.grade_level}})


@family_bp.get("/api/parent/units")
@_parent_api
def api_parent_units():
    subject = request.args.get("subject", "math")
    try:
        grade = int(request.args.get("grade_level", 1))
    except ValueError:
        grade = 1
    semester = request.args.get("semester")
    query = CurriculumUnit.query.filter_by(subject=subject, grade_level=grade)
    if semester in {"1", "2"}:
        query = query.filter_by(semester=int(semester))
    units = query.order_by(CurriculumUnit.semester, CurriculumUnit.unit_order).all()
    return jsonify({
        "ok": True,
        "units": [
            {
                "id": unit.id,
                "name": unit.unit_name,
                "semester": unit.semester,
                "objective": unit.learning_objective,
            }
            for unit in units
        ],
    })


@family_bp.post("/api/parent/worksheets/generate")
@_parent_api
def api_generate_worksheet():
    data = request.get_json(silent=True) or {}
    subject = data.get("subject") or "math"
    try:
        grade = int(data.get("grade_level") or 1)
        count = int(data.get("count") or 5)
        semester = int(data.get("semester")) if data.get("semester") else None
    except (TypeError, ValueError):
        return _json_error("학년과 문제 수를 확인해 주세요.")
    unit_name = (data.get("unit_name") or "").strip() or None
    title = (data.get("title") or "").strip() or f"{unit_name or '오늘'} 학습지"
    try:
        raw_questions = generate_questions(subject, grade, count=count, semester=semester, unit_name=unit_name)
    except ValueError as error:
        return _json_error(str(error))
    content = build_generated_content(subject, grade, raw_questions, unit_name=unit_name, semester=semester)
    worksheet = Worksheet(
        parent_id=current_user.id,
        title=title,
        source="generated",
        subject=subject,
        grade_level=grade,
        semester=semester,
        unit_name=unit_name,
        page_count=len(content["pages"]),
    )
    worksheet.content = content
    db.session.add(worksheet)
    db.session.commit()
    child_ids = data.get("child_ids") or []
    assigned = _assign_to_children(worksheet, child_ids, data.get("due_at"))
    return jsonify({
        "ok": True,
        "worksheet_id": worksheet.id,
        "assigned": assigned,
        "preview": public_content(content, reveal_answers=True),
    })


def _assign_to_children(worksheet, child_ids, due_at_raw):
    due_at = None
    if due_at_raw:
        try:
            due_at = datetime.fromisoformat(str(due_at_raw).replace("Z", "+00:00"))
            if due_at.tzinfo is None:
                due_at = due_at.replace(tzinfo=timezone.utc)
        except ValueError:
            due_at = None
    assigned = []
    for raw_id in child_ids:
        try:
            child_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        child = db.session.get(User, child_id)
        if not child or child.parent_id != current_user.id:
            continue
        assignment = WorksheetAssignment(
            worksheet_id=worksheet.id,
            parent_id=current_user.id,
            child_id=child.id,
            due_at=due_at,
            max_score=sum(int(q.get("max_score") or 10) for q in worksheet.content.get("questions") or []),
        )
        db.session.add(assignment)
        assigned.append(child.display_name)
    db.session.commit()
    return assigned


@family_bp.post("/api/parent/worksheets/upload")
@_parent_api
def api_upload_worksheet():
    uploaded = request.files.get("file")
    if not uploaded or not uploaded.filename:
        return _json_error("PDF나 사진을 올려 주세요.")
    filename = secure_filename(uploaded.filename)
    ext = os.path.splitext(filename)[1].lower()
    title = (request.form.get("title") or "").strip() or os.path.splitext(filename)[0] or "올린 학습지"
    child_ids = request.form.getlist("child_ids") or []
    if request.form.get("child_ids") and not child_ids:
        child_ids = [item.strip() for item in request.form.get("child_ids").split(",") if item.strip()]
    stored = f"{uuid4().hex}{ext}"
    path = os.path.join(_upload_root(), stored)
    uploaded.save(path)
    source = None
    page_count = 1
    try:
        if ext in ALLOWED_PDF:
            reader = PdfReader(path)
            page_count = max(1, len(reader.pages))
            source = "pdf"
        elif ext in ALLOWED_IMAGE:
            with Image.open(path) as image:
                image.verify()
            source = "photo"
            page_count = 1
        else:
            os.remove(path)
            return _json_error("PDF 또는 사진 파일만 올릴 수 있습니다.")
    except Exception:
        if os.path.exists(path):
            os.remove(path)
        return _json_error("파일을 읽지 못했습니다. 다른 파일로 다시 시도해 주세요.")
    content = build_file_content(source, page_count, title)
    worksheet = Worksheet(
        parent_id=current_user.id,
        title=title,
        source=source,
        file_name=stored,
        page_count=page_count,
        grade_level=current_user.grade_level,
    )
    worksheet.content = content
    db.session.add(worksheet)
    db.session.commit()
    assigned = _assign_to_children(worksheet, child_ids, request.form.get("due_at"))
    return jsonify({"ok": True, "worksheet_id": worksheet.id, "page_count": page_count, "assigned": assigned})


@family_bp.get("/api/worksheets/<int:worksheet_id>/file")
@_require_login_api
def worksheet_file(worksheet_id):
    worksheet = db.session.get(Worksheet, worksheet_id)
    if not worksheet or not worksheet.file_name:
        abort(404)
    allowed = False
    if current_user.is_parent and worksheet.parent_id == current_user.id:
        allowed = True
    child = _child_user()
    if child:
        assignment = WorksheetAssignment.query.filter_by(worksheet_id=worksheet.id, child_id=child.id).first()
        if assignment:
            allowed = True
    if not allowed:
        abort(403)
    return send_from_directory(_upload_root(), worksheet.file_name)


@family_bp.get("/api/child/assignments")
@_child_api
def api_child_assignments(child):
    rows = (
        WorksheetAssignment.query.filter_by(child_id=child.id)
        .order_by(WorksheetAssignment.assigned_at.desc())
        .all()
    )
    return jsonify({
        "ok": True,
        "child": {"id": child.id, "name": child.display_name, "grade_level": child.grade_level},
        "assignments": [_assignment_payload(item, reveal_answers=item.status == "graded") for item in rows],
    })


@family_bp.get("/api/child/assignments/<int:assignment_id>")
@_child_api
def api_child_assignment(child, assignment_id):
    assignment = db.session.get(WorksheetAssignment, assignment_id)
    if not assignment or assignment.child_id != child.id:
        return _json_error("학습지를 찾을 수 없습니다.", 404)
    if assignment.status in {"assigned"}:
        _ensure_started(assignment)
    reveal = assignment.status == "graded"
    return jsonify({"ok": True, "assignment": _assignment_payload(assignment, reveal_answers=reveal)})


@family_bp.put("/api/child/assignments/<int:assignment_id>")
@_child_api
def api_child_save(child, assignment_id):
    assignment = db.session.get(WorksheetAssignment, assignment_id)
    if not assignment or assignment.child_id != child.id:
        return _json_error("학습지를 찾을 수 없습니다.", 404)
    if assignment.status in {"submitted", "needs_review", "graded"}:
        return _json_error("이미 제출한 학습지입니다.")
    data = request.get_json(silent=True) or {}
    if "answers" in data and isinstance(data["answers"], dict):
        assignment.answers = data["answers"]
    if "ink" in data and isinstance(data["ink"], dict):
        assignment.ink = data["ink"]
    if data.get("study_seconds") is not None:
        try:
            assignment.study_seconds = max(assignment.study_seconds or 0, int(data["study_seconds"]))
        except (TypeError, ValueError):
            pass
    _ensure_started(assignment)
    db.session.commit()
    return jsonify({"ok": True})


@family_bp.post("/api/child/assignments/<int:assignment_id>/submit")
@_child_api
def api_child_submit(child, assignment_id):
    assignment = db.session.get(WorksheetAssignment, assignment_id)
    if not assignment or assignment.child_id != child.id:
        return _json_error("학습지를 찾을 수 없습니다.", 404)
    if assignment.status in {"submitted", "needs_review", "graded"}:
        return _json_error("이미 제출한 학습지입니다.")
    data = request.get_json(silent=True) or {}
    if isinstance(data.get("answers"), dict):
        assignment.answers = data["answers"]
    if isinstance(data.get("ink"), dict):
        assignment.ink = data["ink"]
    if data.get("study_seconds") is not None:
        try:
            assignment.study_seconds = max(assignment.study_seconds or 0, int(data["study_seconds"]))
        except (TypeError, ValueError):
            pass
    graded = grade_submission(assignment.worksheet.content, assignment.answers)
    assignment.results = graded["results"]
    assignment.auto_score = graded["auto_score"]
    assignment.max_score = graded["max_score"]
    assignment.needs_parent_review = graded["needs_parent_review"]
    assignment.submitted_at = utcnow()
    if assignment.started_at is None:
        assignment.started_at = assignment.submitted_at
    if graded["needs_parent_review"]:
        assignment.status = "needs_review"
        assignment.final_score = None
    else:
        assignment.status = "graded"
        assignment.final_score = graded["final_score"]
        assignment.graded_at = utcnow()
    db.session.commit()
    if assignment.status == "graded":
        schedule_wrong_reviews(assignment)
    return jsonify({"ok": True, "assignment": _assignment_payload(assignment, reveal_answers=assignment.status == "graded")})


@family_bp.get("/api/parent/assignments/<int:assignment_id>")
@_parent_api
def api_parent_assignment(assignment_id):
    assignment = db.session.get(WorksheetAssignment, assignment_id)
    if not assignment or assignment.parent_id != current_user.id:
        return _json_error("학습지를 찾을 수 없습니다.", 404)
    return jsonify({"ok": True, "assignment": _assignment_payload(assignment, reveal_answers=True)})


@family_bp.post("/api/parent/assignments/<int:assignment_id>/grade")
@_parent_api
def api_parent_grade(assignment_id):
    assignment = db.session.get(WorksheetAssignment, assignment_id)
    if not assignment or assignment.parent_id != current_user.id:
        return _json_error("학습지를 찾을 수 없습니다.", 404)
    if assignment.status not in {"submitted", "needs_review", "graded"}:
        return _json_error("아직 아이가 제출하지 않았습니다.")
    data = request.get_json(silent=True) or {}
    marks = data.get("marks") or {}
    graded = grade_submission(assignment.worksheet.content, assignment.answers, parent_marks=marks)
    assignment.results = graded["results"]
    assignment.auto_score = graded["auto_score"]
    assignment.max_score = graded["max_score"]
    assignment.needs_parent_review = graded["needs_parent_review"]
    if graded["needs_parent_review"]:
        assignment.status = "needs_review"
        assignment.final_score = None
    else:
        assignment.status = "graded"
        assignment.final_score = graded["final_score"]
        assignment.graded_at = utcnow()
    db.session.commit()
    if assignment.status == "graded":
        schedule_wrong_reviews(assignment)
    return jsonify({"ok": True, "assignment": _assignment_payload(assignment, reveal_answers=True)})


@family_bp.get("/api/parent/children/<int:child_id>/progress")
@_parent_api
def api_child_progress(child_id):
    child = db.session.get(User, child_id)
    if not child or child.parent_id != current_user.id:
        return _json_error("아이를 찾을 수 없습니다.", 404)
    assignments = (
        WorksheetAssignment.query.filter_by(child_id=child.id, parent_id=current_user.id)
        .order_by(WorksheetAssignment.assigned_at.desc())
        .all()
    )
    wrong = []
    study = 0
    percents = []
    for item in assignments:
        study += item.study_seconds or 0
        if item.status == "graded" and item.max_score:
            percents.append(round((item.final_score or 0) / item.max_score * 100))
        for row in (item.results or {}).values():
            if row.get("is_correct") is False:
                question = next((q for q in item.worksheet.content.get("questions") or [] if q["id"] == row.get("question_id")), {})
                wrong.append({
                    "assignment_id": item.id,
                    "title": item.worksheet.title,
                    "prompt": question.get("prompt"),
                    "student_answer": row.get("student_answer"),
                    "correct_answer": row.get("correct_answer") or question.get("answer"),
                    "explanation": row.get("explanation") or question.get("explanation"),
                    "comment": row.get("comment") or "",
                })
    return jsonify({
        "ok": True,
        "child": {"id": child.id, "name": child.display_name, "grade_level": child.grade_level},
        "accuracy": round(sum(percents) / len(percents)) if percents else None,
        "study_seconds": study,
        "assignments": [_assignment_payload(item, reveal_answers=True) for item in assignments],
        "wrong_notes": wrong,
        "english": [_english_payload(item) for item in EnglishAssignment.query.filter_by(child_id=child.id, parent_id=current_user.id).order_by(EnglishAssignment.assigned_at.desc()).all()],
        "find_hunts": [_find_payload(item) for item in FindHunt.query.filter_by(child_id=child.id, parent_id=current_user.id).order_by(FindHunt.assigned_at.desc()).all()],
    })


def _english_payload(assignment, hide_answers=False):
    lesson = lesson_by_id(assignment.lesson_id) or {}
    return {
        "id": assignment.id,
        "lesson_id": assignment.lesson_id,
        "kind": assignment.lesson_kind,
        "title": assignment.title,
        "status": assignment.status,
        "score": assignment.score,
        "max_score": assignment.max_score,
        "study_seconds": assignment.study_seconds,
        "speak_mode": assignment.speak_mode,
        "answers": assignment.answers,
        "results": assignment.results,
        "recording_url": url_for("family.english_recording", assignment_id=assignment.id) if assignment.recording_name else None,
        "child": {"id": assignment.child.id, "name": assignment.child.display_name},
        "lesson": public_lesson(lesson, hide_answers=hide_answers) if lesson else None,
    }


@family_bp.get("/api/parent/english/lessons")
@_parent_api
def api_english_lessons():
    return jsonify({"ok": True, "lessons": lesson_summaries()})


@family_bp.post("/api/parent/english/assign")
@_parent_api
def api_english_assign():
    data = request.get_json(silent=True) or {}
    lesson = lesson_by_id(data.get("lesson_id"))
    if not lesson:
        return _json_error("학습을 다시 골라 주세요.")
    assigned = []
    for raw_id in data.get("child_ids") or []:
        try:
            child_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        child = db.session.get(User, child_id)
        if not child or child.parent_id != current_user.id:
            continue
        row = EnglishAssignment(
            parent_id=current_user.id,
            child_id=child.id,
            lesson_id=lesson["id"],
            lesson_kind=lesson["kind"],
            title=lesson["title_ko"],
        )
        db.session.add(row)
        assigned.append(child.display_name)
    db.session.commit()
    return jsonify({"ok": True, "assigned": assigned})


@family_bp.get("/api/child/english")
@_child_api
def api_child_english(child):
    rows = EnglishAssignment.query.filter_by(child_id=child.id).order_by(EnglishAssignment.assigned_at.desc()).all()
    return jsonify({"ok": True, "assignments": [_english_payload(item, hide_answers=item.status != "graded") for item in rows]})


@family_bp.get("/api/child/english/<int:assignment_id>")
@_child_api
def api_child_english_one(child, assignment_id):
    assignment = db.session.get(EnglishAssignment, assignment_id)
    if not assignment or assignment.child_id != child.id:
        return _json_error("학습을 찾을 수 없습니다.", 404)
    if assignment.status == "assigned":
        assignment.status = "in_progress"
        assignment.started_at = utcnow()
        db.session.commit()
    hide = assignment.status != "graded"
    return jsonify({"ok": True, "assignment": _english_payload(assignment, hide_answers=hide)})


@family_bp.post("/api/child/english/<int:assignment_id>/submit")
@_child_api
def api_child_english_submit(child, assignment_id):
    assignment = db.session.get(EnglishAssignment, assignment_id)
    if not assignment or assignment.child_id != child.id:
        return _json_error("학습을 찾을 수 없습니다.", 404)
    lesson = lesson_by_id(assignment.lesson_id)
    if not lesson:
        return _json_error("학습 내용을 찾을 수 없습니다.", 404)
    data = request.get_json(silent=True) or {}
    answers = data.get("answers") if isinstance(data.get("answers"), dict) else {}
    graded = grade_english(lesson, answers)
    assignment.answers = answers
    assignment.results = graded["results"]
    assignment.score = graded["score"]
    assignment.max_score = graded["max_score"]
    assignment.speak_mode = data.get("speak_mode") or assignment.speak_mode
    if data.get("study_seconds") is not None:
        try:
            assignment.study_seconds = max(assignment.study_seconds or 0, int(data["study_seconds"]))
        except (TypeError, ValueError):
            pass
    assignment.status = "graded"
    assignment.submitted_at = utcnow()
    db.session.commit()
    return jsonify({"ok": True, "assignment": _english_payload(assignment, hide_answers=False)})


@family_bp.post("/api/child/english/<int:assignment_id>/recording")
@_child_api
def api_child_english_recording(child, assignment_id):
    assignment = db.session.get(EnglishAssignment, assignment_id)
    if not assignment or assignment.child_id != child.id:
        return _json_error("학습을 찾을 수 없습니다.", 404)
    uploaded = request.files.get("file")
    if not uploaded:
        return _json_error("녹음 파일이 없습니다.")
    ext = os.path.splitext(secure_filename(uploaded.filename or "speak.webm"))[1].lower() or ".webm"
    if ext not in {".webm", ".ogg", ".mp4", ".m4a", ".wav"}:
        ext = ".webm"
    stored = f"rec_{assignment.id}_{uuid4().hex}{ext}"
    uploaded.save(os.path.join(_upload_root(), stored))
    assignment.recording_name = stored
    db.session.commit()
    return jsonify({"ok": True, "recording_url": url_for("family.english_recording", assignment_id=assignment.id)})


@family_bp.get("/api/english/<int:assignment_id>/recording")
@_require_login_api
def english_recording(assignment_id):
    assignment = db.session.get(EnglishAssignment, assignment_id)
    if not assignment or not assignment.recording_name:
        abort(404)
    allowed = current_user.is_parent and assignment.parent_id == current_user.id
    child = _child_user()
    if child and assignment.child_id == child.id:
        allowed = True
    if not allowed:
        abort(403)
    return send_from_directory(_upload_root(), assignment.recording_name)


def _find_payload(hunt):
    results = hunt.results or {}
    words = []
    for word in hunt.words:
        row = results.get(word["en"]) or {}
        words.append({
            **word,
            "status": row.get("status") or "todo",
            "labels": word.get("labels") or [word.get("en")],
            "detected_labels": row.get("labels") or [],
            "spoken": row.get("spoken") or "",
            "parent_mark": row.get("parent_mark"),
            "photo_url": url_for("family.find_photo", hunt_id=hunt.id, word=word["en"]) if row.get("photo_name") else None,
        })
    return {
        "id": hunt.id,
        "title": hunt.title,
        "set_id": hunt.set_id,
        "status": hunt.status,
        "stars": hunt.stars,
        "child": {"id": hunt.child.id, "name": hunt.child.display_name},
        "words": words,
    }


@family_bp.get("/api/parent/find/sets")
@_parent_api
def api_find_sets():
    return jsonify({"ok": True, "sets": find_set_summaries()})


@family_bp.post("/api/parent/find/assign")
@_parent_api
def api_find_assign():
    data = request.get_json(silent=True) or {}
    chosen = set_by_id(data.get("set_id"))
    if not chosen:
        return _json_error("단어 세트를 다시 골라 주세요.")
    assigned = []
    for raw_id in data.get("child_ids") or []:
        try:
            child_id = int(raw_id)
        except (TypeError, ValueError):
            continue
        child = db.session.get(User, child_id)
        if not child or child.parent_id != current_user.id:
            continue
        hunt = FindHunt(
            parent_id=current_user.id,
            child_id=child.id,
            set_id=chosen["id"],
            title=chosen["title"],
        )
        hunt.words = chosen["words"]
        db.session.add(hunt)
        assigned.append(child.display_name)
    db.session.commit()
    return jsonify({"ok": True, "assigned": assigned})


@family_bp.get("/api/child/find")
@_child_api
def api_child_find(child):
    rows = FindHunt.query.filter_by(child_id=child.id).order_by(FindHunt.assigned_at.desc()).all()
    return jsonify({"ok": True, "hunts": [_find_payload(item) for item in rows]})


@family_bp.get("/api/child/find/<int:hunt_id>")
@_child_api
def api_child_find_one(child, hunt_id):
    hunt = db.session.get(FindHunt, hunt_id)
    if not hunt or hunt.child_id != child.id:
        return _json_error("놀이를 찾을 수 없습니다.", 404)
    if hunt.status == "assigned":
        hunt.status = "in_progress"
        db.session.commit()
    return jsonify({"ok": True, "hunt": _find_payload(hunt)})


@family_bp.post("/api/child/find/<int:hunt_id>/result")
@_child_api
def api_child_find_result(child, hunt_id):
    hunt = db.session.get(FindHunt, hunt_id)
    if not hunt or hunt.child_id != child.id:
        return _json_error("놀이를 찾을 수 없습니다.", 404)
    word = (request.form.get("word") or "").strip()
    target = next((item for item in hunt.words if item["en"] == word), None)
    if not target:
        return _json_error("단어를 다시 확인해 주세요.")
    matched = request.form.get("matched") == "1"
    needs_parent = request.form.get("needs_parent") == "1"
    labels = [item.strip() for item in (request.form.get("labels") or "").split(",") if item.strip()]
    spoken = (request.form.get("spoken") or "").strip()
    results = hunt.results
    row = results.get(word) or {}
    uploaded = request.files.get("file")
    if uploaded and uploaded.filename:
        ext = os.path.splitext(secure_filename(uploaded.filename))[1].lower() or ".jpg"
        if ext not in ALLOWED_IMAGE:
            ext = ".jpg"
        stored = f"find_{hunt.id}_{uuid4().hex}{ext}"
        uploaded.save(os.path.join(_upload_root(), stored))
        row["photo_name"] = stored
    row.update({
        "labels": labels,
        "spoken": spoken,
        "status": "found" if matched else ("needs_parent" if needs_parent else "retry"),
        "matched": matched,
    })
    results[word] = row
    hunt.results = results
    hunt.stars = sum(1 for item in results.values() if item.get("status") == "found" or item.get("parent_mark") == "O")
    if all((results.get(item["en"]) or {}).get("status") in {"found", "needs_parent", "checked"} for item in hunt.words):
        hunt.status = "needs_review" if any((results.get(item["en"]) or {}).get("status") == "needs_parent" for item in hunt.words) else "done"
        hunt.submitted_at = utcnow()
    db.session.commit()
    return jsonify({"ok": True, "hunt": _find_payload(hunt)})


@family_bp.post("/api/parent/find/<int:hunt_id>/grade")
@_parent_api
def api_parent_find_grade(hunt_id):
    hunt = db.session.get(FindHunt, hunt_id)
    if not hunt or hunt.parent_id != current_user.id:
        return _json_error("놀이를 찾을 수 없습니다.", 404)
    data = request.get_json(silent=True) or {}
    marks = data.get("marks") or {}
    results = hunt.results
    for word, mark in marks.items():
        row = results.get(word) or {}
        row["parent_mark"] = mark
        row["status"] = "checked"
        row["matched"] = mark == "O"
        results[word] = row
    hunt.results = results
    hunt.stars = sum(1 for item in results.values() if item.get("matched") or item.get("parent_mark") == "O" or item.get("status") == "found")
    hunt.status = "done"
    db.session.commit()
    return jsonify({"ok": True, "hunt": _find_payload(hunt)})


@family_bp.delete("/api/parent/find/<int:hunt_id>/photo/<word>")
@_parent_api
def api_parent_find_delete_photo(hunt_id, word):
    hunt = db.session.get(FindHunt, hunt_id)
    if not hunt or hunt.parent_id != current_user.id:
        return _json_error("놀이를 찾을 수 없습니다.", 404)
    results = hunt.results
    row = results.get(word) or {}
    name = row.get("photo_name")
    if name:
        path = os.path.join(_upload_root(), name)
        if os.path.exists(path):
            os.remove(path)
        row["photo_name"] = None
        results[word] = row
        hunt.results = results
        db.session.commit()
    return jsonify({"ok": True, "hunt": _find_payload(hunt)})


@family_bp.get("/api/find/<int:hunt_id>/photo/<word>")
@_require_login_api
def find_photo(hunt_id, word):
    hunt = db.session.get(FindHunt, hunt_id)
    if not hunt:
        abort(404)
    row = (hunt.results or {}).get(word) or {}
    if not row.get("photo_name"):
        abort(404)
    allowed = current_user.is_parent and hunt.parent_id == current_user.id
    child = _child_user()
    if child and hunt.child_id == child.id:
        allowed = True
    if not allowed:
        abort(403)
    return send_from_directory(_upload_root(), row["photo_name"])


def _dictation_payload(row, reveal=False):
    return {
        "id": row.id,
        "title": row.title,
        "language": row.language,
        "status": row.status,
        "items": row.items if reveal or row.status != "graded" else row.items,
        "ink": row.ink,
        "results": row.results if reveal or row.status == "graded" else {},
        "child": {"id": row.child.id, "name": row.child.display_name},
    }


def _reward_payload(row):
    return {
        "id": row.id,
        "reward_text": row.reward_text,
        "stamps_spent": row.stamps_spent,
        "status": row.status,
        "child": {"id": row.child.id, "name": row.child.display_name},
    }


@family_bp.post("/api/parent/children/<int:child_id>/settings")
@_parent_api
def api_child_settings(child_id):
    child = db.session.get(User, child_id)
    if not child or child.parent_id != current_user.id:
        return _json_error("아이를 찾을 수 없습니다.", 404)
    habit = get_habit(child)
    data = request.get_json(silent=True) or {}
    if "review_enabled" in data:
        habit.review_enabled = bool(data.get("review_enabled"))
    if data.get("daily_minutes") is not None:
        habit.daily_minutes = max(5, min(20, int(data.get("daily_minutes"))))
    if data.get("daily_count") is not None:
        habit.daily_count = max(1, min(20, int(data.get("daily_count"))))
    if data.get("reward_text"):
        habit.reward_text = str(data.get("reward_text"))[:160]
    if data.get("reward_stamps_needed") is not None:
        habit.reward_stamps_needed = max(1, min(30, int(data.get("reward_stamps_needed"))))
    db.session.commit()
    return jsonify({"ok": True, "habit": habit_payload(habit)})


@family_bp.get("/api/parent/children/<int:child_id>/weekly")
@_parent_api
def api_weekly_report(child_id):
    child = db.session.get(User, child_id)
    if not child or child.parent_id != current_user.id:
        return _json_error("아이를 찾을 수 없습니다.", 404)
    since = utcnow() - timedelta(days=7)
    rows = (
        WorksheetAssignment.query.filter_by(child_id=child.id, parent_id=current_user.id)
        .filter(WorksheetAssignment.submitted_at.isnot(None))
        .all()
    )
    def _aware(value):
        if value is None:
            return None
        if value.tzinfo is None:
            return value.replace(tzinfo=timezone.utc)
        return value

    week = [item for item in rows if _aware(item.submitted_at) and _aware(item.submitted_at) >= since]
    dictation_week = [
        item for item in DictationAssignment.query.filter_by(child_id=child.id, parent_id=current_user.id).all()
        if item.submitted_at and _aware(item.submitted_at) >= since
    ]
    percents = []
    topics = {}
    study = 0
    for item in week:
        study += item.study_seconds or 0
        if item.max_score:
            percents.append(round((item.final_score or item.auto_score or 0) / item.max_score * 100))
        for result in (item.results or {}).values():
            if result.get("is_correct") is False:
                question = next((q for q in item.worksheet.content.get("questions") or [] if q["id"] == result.get("question_id")), {})
                topic = question.get("topic") or item.worksheet.unit_name or "기타"
                topics[topic] = topics.get(topic, 0) + 1
    weak = sorted(topics.items(), key=lambda pair: pair[1], reverse=True)[:5]
    return jsonify({
        "ok": True,
        "child": {"id": child.id, "name": child.display_name},
        "count": len(week) + len(dictation_week),
        "accuracy": round(sum(percents) / len(percents)) if percents else None,
        "study_seconds": study,
        "weak_topics": [{"topic": name, "count": count} for name, count in weak],
        "habit": habit_payload(get_habit(child)),
    })


@family_bp.post("/api/parent/dictation/assign")
@_parent_api
def api_dictation_assign():
    data = request.get_json(silent=True) or {}
    language = data.get("language") if data.get("language") in {"ko", "en"} else "ko"
    words = data.get("words") or []
    if isinstance(words, str):
        words = [line.strip() for line in words.replace(",", "\n").splitlines() if line.strip()]
    assigned = []
    for raw_id in data.get("child_ids") or []:
        child = db.session.get(User, int(raw_id))
        if not child or child.parent_id != current_user.id:
            continue
        items = words or default_dictation(language, child.grade_level)
        row = DictationAssignment(
            parent_id=current_user.id,
            child_id=child.id,
            language=language,
            title=(data.get("title") or "받아쓰기"),
        )
        row.items = [{"id": f"d{index}", "text": text} for index, text in enumerate(items, start=1)]
        db.session.add(row)
        assigned.append(child.display_name)
    db.session.commit()
    return jsonify({"ok": True, "assigned": assigned})


@family_bp.get("/api/parent/dictation/<int:dictation_id>")
@_parent_api
def api_parent_dictation(dictation_id):
    row = db.session.get(DictationAssignment, dictation_id)
    if not row or row.parent_id != current_user.id:
        return _json_error("받아쓰기를 찾을 수 없습니다.", 404)
    return jsonify({"ok": True, "dictation": _dictation_payload(row, reveal=True)})


@family_bp.post("/api/parent/dictation/<int:dictation_id>/grade")
@_parent_api
def api_parent_dictation_grade(dictation_id):
    row = db.session.get(DictationAssignment, dictation_id)
    if not row or row.parent_id != current_user.id:
        return _json_error("받아쓰기를 찾을 수 없습니다.", 404)
    marks = (request.get_json(silent=True) or {}).get("marks") or {}
    results = {}
    for item in row.items:
        mark = (marks.get(item["id"]) or {}).get("mark")
        results[item["id"]] = {"mark": mark, "is_correct": mark == "O", "text": item["text"]}
    row.results = results
    row.status = "graded"
    db.session.commit()
    return jsonify({"ok": True, "dictation": _dictation_payload(row, reveal=True)})


@family_bp.post("/api/parent/rewards/<int:request_id>/decide")
@_parent_api
def api_reward_decide(request_id):
    row = db.session.get(RewardRequest, request_id)
    if not row or row.parent_id != current_user.id:
        return _json_error("요청을 찾을 수 없습니다.", 404)
    decision = (request.get_json(silent=True) or {}).get("decision")
    child = db.session.get(User, row.child_id)
    habit = get_habit(child)
    if decision == "approve":
        if habit.stamps < row.stamps_spent:
            return _json_error("도장이 부족합니다.")
        habit.stamps -= row.stamps_spent
        row.status = "approved"
    else:
        row.status = "rejected"
    db.session.commit()
    return jsonify({"ok": True, "reward": _reward_payload(row), "habit": habit_payload(habit)})


@family_bp.get("/api/child/today")
@_child_api
def api_child_today(child):
    return jsonify({"ok": True, "today": today_plan(child)})


@family_bp.post("/api/child/today/complete")
@_child_api
def api_child_today_complete(child):
    habit, error = complete_today(child)
    if error:
        return _json_error(error)
    return jsonify({"ok": True, "habit": habit_payload(habit), "today": today_plan(child)})


@family_bp.get("/api/child/reviews")
@_child_api
def api_child_reviews(child):
    return jsonify({"ok": True, "reviews": [review_payload(item) for item in due_reviews(child.id)]})


@family_bp.post("/api/child/reviews/<int:review_id>/answer")
@_child_api
def api_child_review_answer(child, review_id):
    item = db.session.get(ReviewItem, review_id)
    if not item or item.child_id != child.id:
        return _json_error("복습 문제를 찾을 수 없습니다.", 404)
    answer = (request.get_json(silent=True) or {}).get("answer")
    correct = answer_review(item, answer)
    return jsonify({"ok": True, "correct": correct, "review": review_payload(item, reveal=True)})


@family_bp.get("/api/child/dictation")
@_child_api
def api_child_dictation_list(child):
    rows = DictationAssignment.query.filter_by(child_id=child.id).order_by(DictationAssignment.assigned_at.desc()).all()
    return jsonify({"ok": True, "dictations": [_dictation_payload(item) for item in rows]})


@family_bp.get("/api/child/dictation/<int:dictation_id>")
@_child_api
def api_child_dictation(child, dictation_id):
    row = db.session.get(DictationAssignment, dictation_id)
    if not row or row.child_id != child.id:
        return _json_error("받아쓰기를 찾을 수 없습니다.", 404)
    if row.status == "assigned":
        row.status = "in_progress"
        db.session.commit()
    return jsonify({"ok": True, "dictation": _dictation_payload(row, reveal=row.status == "graded")})


@family_bp.post("/api/child/dictation/<int:dictation_id>/submit")
@_child_api
def api_child_dictation_submit(child, dictation_id):
    row = db.session.get(DictationAssignment, dictation_id)
    if not row or row.child_id != child.id:
        return _json_error("받아쓰기를 찾을 수 없습니다.", 404)
    data = request.get_json(silent=True) or {}
    if isinstance(data.get("ink"), dict):
        row.ink = data["ink"]
    row.status = "needs_review"
    row.submitted_at = utcnow()
    db.session.commit()
    return jsonify({"ok": True, "dictation": _dictation_payload(row)})


@family_bp.post("/api/child/rewards/request")
@_child_api
def api_child_reward_request(child):
    habit = get_habit(child)
    if habit.stamps < habit.reward_stamps_needed:
        return _json_error("도장이 아직 부족해요.")
    pending = RewardRequest.query.filter_by(child_id=child.id, status="pending").first()
    if pending:
        return _json_error("이미 교환을 기다리고 있어요.")
    row = RewardRequest(
        parent_id=child.parent_id,
        child_id=child.id,
        reward_text=habit.reward_text,
        stamps_spent=habit.reward_stamps_needed,
    )
    db.session.add(row)
    db.session.commit()
    return jsonify({"ok": True, "reward": _reward_payload(row)})


@family_bp.get("/api/child/diagnostic")
@_child_api
def api_child_diagnostic(child):
    habit = get_habit(child)
    questions = [{"id": f"g{index}", "prompt": item["prompt"], "topic": item["topic"]} for index, item in enumerate(DIAGNOSTIC["math"], start=1)]
    return jsonify({"ok": True, "done": habit.diagnostic_done, "recommended_unit": habit.recommended_unit, "questions": questions})


@family_bp.post("/api/child/diagnostic")
@_child_api
def api_child_diagnostic_submit(child):
    answers = (request.get_json(silent=True) or {}).get("answers") or {}
    score = 0
    for index, item in enumerate(DIAGNOSTIC["math"], start=1):
        if str(answers.get(f"g{index}") or "").strip() == item["answer"]:
            score += 1
    habit = get_habit(child)
    habit.diagnostic_done = True
    habit.recommended_unit = recommend_unit(child, score, len(DIAGNOSTIC["math"]))
    db.session.commit()
    return jsonify({"ok": True, "score": score, "total": len(DIAGNOSTIC["math"]), "recommended_unit": habit.recommended_unit})


@family_bp.post("/api/child/challenge")
@_child_api
def api_child_challenge(child):
    data = request.get_json(silent=True) or {}
    kind = data.get("kind") if data.get("kind") in {"add", "mul"} else "add"
    try:
        score = max(0, int(data.get("score") or 0))
    except (TypeError, ValueError):
        score = 0
    habit = get_habit(child)
    if kind == "mul":
        habit.best_mul_score = max(habit.best_mul_score or 0, score)
    else:
        habit.best_add_score = max(habit.best_add_score or 0, score)
    db.session.commit()
    return jsonify({"ok": True, "habit": habit_payload(habit)})


@family_bp.get("/manifest.webmanifest")
def manifest():
    return current_app.send_static_file("family/manifest.webmanifest")


@family_bp.get("/sw.js")
def service_worker():
    response = current_app.send_static_file("family/sw.js")
    response.headers["Service-Worker-Allowed"] = "/"
    response.headers["Cache-Control"] = "no-cache"
    return response


