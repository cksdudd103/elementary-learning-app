from functools import wraps

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required
from sqlalchemy import func

from ..extensions import db
from ..models import Attempt, User, MasteryRecord, RecommendedCourse, CurriculumUnit
from .. import subject_name
from ..services.explain import attempt_report, type_label

parent_bp = Blueprint("parent", __name__, url_prefix="/parent")


def parent_required(view):
    @wraps(view)
    @login_required
    def wrapped(*args, **kwargs):
        if not current_user.is_parent:
            abort(403)
        return view(*args, **kwargs)

    return wrapped


@parent_bp.route("/")
@parent_required
def dashboard():
    grade_filter = request.args.get("grade", "all")
    children_query = User.query.filter_by(parent_id=current_user.id).order_by(User.grade_level, User.display_name)
    if grade_filter.isdigit():
        children_query = children_query.filter_by(grade_level=int(grade_filter))
    children = children_query.all()
    child_ids = [child.id for child in children]
    completed_counts = {}
    in_progress_counts = {}
    if child_ids:
        completed_rows = (
            db.session.query(Attempt.user_id, func.count(Attempt.id))
            .filter(Attempt.user_id.in_(child_ids))
            .filter(Attempt.completed_at.isnot(None))
            .group_by(Attempt.user_id)
            .all()
        )
        completed_counts = {user_id: count for user_id, count in completed_rows}
        in_progress_rows = (
            db.session.query(Attempt.user_id, func.count(Attempt.id))
            .filter(Attempt.user_id.in_(child_ids))
            .filter(Attempt.completed_at.is_(None))
            .group_by(Attempt.user_id)
            .all()
        )
        in_progress_counts = {user_id: count for user_id, count in in_progress_rows}

    attempts_query = (
        Attempt.query.filter(Attempt.user_id.in_(child_ids))
        .filter(Attempt.completed_at.isnot(None))
    )
    if grade_filter.isdigit():
        attempts_query = attempts_query.filter_by(grade_level=int(grade_filter))
    attempts = attempts_query.order_by(Attempt.completed_at.desc()).limit(20).all()

    stats_query = (
        Attempt.query.filter(Attempt.user_id.in_(child_ids))
        .filter(Attempt.completed_at.isnot(None))
    )
    if grade_filter.isdigit():
        stats_query = stats_query.filter_by(grade_level=int(grade_filter))
    stats = {
        "count": stats_query.with_entities(func.count(Attempt.id)).scalar() or 0,
        "average": round(stats_query.with_entities(func.avg(Attempt.score)).scalar() or 0),
        "best": stats_query.with_entities(func.max(Attempt.score)).scalar() or 0,
    }
    return render_template(
        "parent/dashboard.html",
        children=children,
        attempts=attempts,
        stats=stats,
        completed_counts=completed_counts,
        in_progress_counts=in_progress_counts,
        grade_filter=grade_filter,
        all_grades=list(range(1, 10)),
    )


def _normalize_pin(pin):
    """PIN에서 공백을 제거하고 숫자 4자리만 남깁니다."""
    return "".join(ch for ch in (pin or "") if ch.isdigit())[:4]


@parent_bp.route("/children/new", methods=["GET", "POST"])
@parent_required
def child_new():
    if len(current_user.children) >= 8:
        flash("아이는 최대 8명까지 등록할 수 있습니다.", "error")
        return redirect(url_for("parent.dashboard"))
    if request.method == "POST":
        display_name = request.form.get("display_name", "").strip()
        child_pin = _normalize_pin(request.form.get("child_pin", ""))
        try:
            grade_level = int(request.form.get("grade_level", 1))
        except ValueError:
            grade_level = 1
        if not display_name:
            flash("학생 이름을 입력하세요.", "error")
        elif not 1 <= grade_level <= 9:
            flash("올바른 학년을 선택하세요.", "error")
        elif not child_pin or len(child_pin) != 4:
            flash("학생의 4자리 PIN을 입력하세요.", "error")
        else:
            child = User.query.filter(
                User.role == "student",
                User.display_name == display_name,
                User.grade_level == grade_level,
                User.simple_pin == child_pin,
                User.parent_id.is_(None),
            ).first()
            if child:
                child.parent_id = current_user.id
                db.session.commit()
                flash("자녀와 연동되었습니다.", "success")
                return redirect(url_for("parent.dashboard"))
            from uuid import uuid4

            suffix = uuid4().hex[:12]
            created = User(
                username=f"stu_{suffix}",
                email=f"{suffix}@student.harusso.kr",
                display_name=display_name,
                role="student",
                grade_level=grade_level,
                simple_pin=child_pin,
                parent_id=current_user.id,
                ui_language="ko",
            )
            created.set_password(uuid4().hex)
            db.session.add(created)
            db.session.commit()
            flash("아이를 등록했습니다. 아이는 이름, 학년, PIN으로 들어올 수 있어요.", "success")
            return redirect(url_for("family.spa"))
    return render_template("parent/child_form.html", child=None)


@parent_bp.post("/children/<int:child_id>/unlink")
@parent_required
def child_unlink(child_id):
    child = db.get_or_404(User, child_id)
    if child.parent_id != current_user.id:
        abort(403)
    child.parent_id = None
    db.session.commit()
    flash("자녀 연동을 해제했습니다.", "success")
    return redirect(url_for("parent.dashboard"))


@parent_bp.route("/children/<int:child_id>/edit", methods=["GET", "POST"])
@parent_required
def child_edit(child_id):
    flash("학년은 학생 계정의 가입 정보에 따라 자동으로 관리됩니다.", "info")
    return redirect(url_for("parent.dashboard"))


@parent_bp.post("/children/<int:child_id>/delete")
@parent_required
def child_delete(child_id):
    flash("학생 계정 삭제는 학생 본인이 회원 탈퇴 메뉴에서 진행할 수 있습니다.", "info")
    return redirect(url_for("parent.dashboard"))


@parent_bp.route("/children/<int:child_id>/attempt/<int:attempt_id>")
@parent_required
def child_attempt_result(child_id, attempt_id):
    child = db.get_or_404(User, child_id)
    if child.parent_id != current_user.id:
        abort(403)
    attempt = db.get_or_404(Attempt, attempt_id)
    if attempt.user_id != child.id:
        abort(403)
    if attempt.completed_at is None:
        flash("아직 완료되지 않은 시험입니다.", "info")
        return redirect(url_for("parent.child_detail", child_id=child.id))
    return render_template(
        "parent/child_attempt_result.html",
        child=child,
        attempt=attempt,
        report=attempt_report(attempt),
        type_label=type_label,
    )


@parent_bp.route("/children/<int:child_id>")
@parent_required
def child_detail(child_id):
    child = db.get_or_404(User, child_id)
    if child.parent_id != current_user.id:
        abort(403)
    attempts = (
        Attempt.query.filter_by(user_id=child.id)
        .filter(Attempt.completed_at.isnot(None))
        .order_by(Attempt.completed_at.desc())
        .all()
    )
    mastery = (
        MasteryRecord.query.filter_by(user_id=child.id)
        .order_by(MasteryRecord.accuracy_rate.asc(), MasteryRecord.total_questions.desc())
        .limit(10)
        .all()
    )
    # 과목별 평균 점수
    subject_stats = (
        db.session.query(Attempt.subject, func.count(Attempt.id), func.avg(Attempt.score))
        .filter(Attempt.user_id == child.id, Attempt.completed_at.isnot(None))
        .group_by(Attempt.subject)
        .all()
    )
    subject_chart = [
        {"subject": subject_name(s), "count": c, "average": round(a or 0)}
        for s, c, a in subject_stats
    ]
    return render_template(
        "parent/child_detail.html",
        child=child,
        attempts=attempts,
        mastery=mastery,
        subject_chart=subject_chart,
    )


@parent_bp.route("/children/<int:child_id>/reset-password", methods=["GET", "POST"])
@parent_required
def child_reset_password(child_id):
    child = db.get_or_404(User, child_id)
    if child.parent_id != current_user.id:
        abort(403)
    if request.method == "POST":
        new_password = request.form.get("new_password", "").strip()
        confirm_password = request.form.get("confirm_password", "").strip()
        if not new_password:
            flash("새 비밀번호를 입력하세요.", "error")
        elif len(new_password) < 6:
            flash("비밀번호는 6자 이상이어야 합니다.", "error")
        elif new_password != confirm_password:
            flash("비밀번호가 서로 일치하지 않습니다.", "error")
        else:
            child.set_password(new_password)
            db.session.commit()
            flash(f"{child.display_name} 학생의 비밀번호가 변경되었습니다.", "success")
            return redirect(url_for("parent.dashboard"))
    return render_template("parent/child_reset_password.html", child=child)
