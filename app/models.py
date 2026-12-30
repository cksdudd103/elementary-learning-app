import json
from datetime import datetime, timezone

from flask_login import UserMixin
from werkzeug.security import check_password_hash, generate_password_hash

from .extensions import db


def utcnow():
    return datetime.now(timezone.utc)


def ensure_aware(value):
    """SQLite처럼 timezone 정보가 유실되는 DB에서 가져온 datetime에 UTC를 붙입니다."""
    if value is not None and value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(40), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    display_name = db.Column(db.String(80), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="student")
    grade_level = db.Column(db.Integer, nullable=False, default=1)
    grade_updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    ui_language = db.Column(db.String(2), nullable=False, default="ko")
    time_limit_seconds = db.Column(db.Integer, nullable=False, default=3600)
    difficulty = db.Column(db.String(10), nullable=False, default="medium")
    reset_token = db.Column(db.String(120), unique=True, nullable=True, index=True)
    reset_token_expires_at = db.Column(db.DateTime(timezone=True), nullable=True)
    simple_pin = db.Column(db.String(20), nullable=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=True, index=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    children = db.relationship(
        "User", backref=db.backref("parent", remote_side=[id])
    )

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    @property
    def is_parent(self):
        return self.role == "parent"

    @property
    def is_admin(self):
        return self.role == "admin"

    @property
    def is_teacher(self):
        return self.role == "teacher"

    @property
    def is_student(self):
        return self.role == "student"

    def update_grade_annually(self):
        """가입일 기준 1년이 지날 때마다 학년을 1씩 올립니다 (최대 9학년)."""
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        last = ensure_aware(self.grade_updated_at or self.created_at) or now
        years_passed = (now - last).days // 365
        if years_passed >= 1 and self.grade_level < 9:
            new_grade = min(9, self.grade_level + years_passed)
            self.grade_level = new_grade
            self.grade_updated_at = now
            return True
        return False


class Question(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(20), nullable=False, index=True)
    grade_level = db.Column(db.Integer, nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False, default=1, index=True)
    topic = db.Column(db.String(80), nullable=False)
    difficulty = db.Column(db.Integer, nullable=False, default=1)
    question_type = db.Column(db.String(20), nullable=False, default="write")
    prompt = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text)
    answer = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=False, default="")
    source = db.Column(db.String(20), nullable=False, default="admin")
    active = db.Column(db.Boolean, nullable=False, default=True)
    image_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    @property
    def options(self):
        return json.loads(self.options_json) if self.options_json else []

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(value, ensure_ascii=False) if value else None


class Attempt(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    subject = db.Column(db.String(20), nullable=False)
    grade_level = db.Column(db.Integer, nullable=False)
    semester = db.Column(db.Integer, nullable=False, default=1)
    started_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    completed_at = db.Column(db.DateTime(timezone=True))
    score = db.Column(db.Integer)
    time_limit_seconds = db.Column(db.Integer, nullable=False, default=3600)
    question_count = db.Column(db.Integer, nullable=False, default=10)
    is_comprehensive = db.Column(db.Boolean, nullable=False, default=False)
    auto_submitted = db.Column(db.Boolean, nullable=False, default=False)
    user = db.relationship(
        "User", backref=db.backref("attempts", lazy=True, cascade="all, delete-orphan")
    )
    items = db.relationship(
        "AttemptItem", backref="attempt", cascade="all, delete-orphan", order_by="AttemptItem.position"
    )


class AttemptItem(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    attempt_id = db.Column(db.Integer, db.ForeignKey("attempt.id"), nullable=False, index=True)
    position = db.Column(db.Integer, nullable=False)
    question_type = db.Column(db.String(20), nullable=False)
    topic = db.Column(db.String(80), nullable=False)
    prompt = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text)
    correct_answer = db.Column(db.Text, nullable=False)
    explanation = db.Column(db.Text, nullable=False, default="")
    student_answer = db.Column(db.Text)
    is_correct = db.Column(db.Boolean)
    points = db.Column(db.Integer, nullable=False, default=0)
    image_url = db.Column(db.String(255), nullable=True)
    max_points = db.Column(db.Integer, nullable=False, default=10)

    @property
    def options(self):
        return json.loads(self.options_json) if self.options_json else []

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(value, ensure_ascii=False) if value else None


class EducationOffice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    region = db.Column(db.String(40), nullable=False)
    address = db.Column(db.String(255))
    phone = db.Column(db.String(40))
    homepage = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    schools = db.relationship("School", backref="education_office", lazy=True)


class School(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    education_office_id = db.Column(db.Integer, db.ForeignKey("education_office.id"), nullable=False, index=True)
    name = db.Column(db.String(120), nullable=False)
    school_type = db.Column(db.String(20), nullable=False)  # elementary, middle, high
    address = db.Column(db.String(255))
    phone = db.Column(db.String(40))
    homepage = db.Column(db.String(255))
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class CurriculumUnit(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    subject = db.Column(db.String(20), nullable=False, index=True)
    grade_level = db.Column(db.Integer, nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False, default=1, index=True)
    unit_order = db.Column(db.Integer, nullable=False, default=1)
    unit_name = db.Column(db.String(120), nullable=False)
    learning_objective = db.Column(db.Text)
    keywords = db.Column(db.Text)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class MasteryRecord(db.Model):
    """학생의 단원별 학습 성취도를 추적합니다."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    subject = db.Column(db.String(20), nullable=False, index=True)
    grade_level = db.Column(db.Integer, nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False, default=1, index=True)
    unit_name = db.Column(db.String(120), nullable=False, index=True)
    total_questions = db.Column(db.Integer, nullable=False, default=0)
    correct_answers = db.Column(db.Integer, nullable=False, default=0)
    wrong_answers = db.Column(db.Integer, nullable=False, default=0)
    accuracy_rate = db.Column(db.Float, nullable=False, default=0.0)
    last_attempt_at = db.Column(db.DateTime(timezone=True), default=utcnow)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow, onupdate=utcnow)

    user = db.relationship(
        "User", backref=db.backref("mastery_records", lazy=True, cascade="all, delete-orphan")
    )

    def update_accuracy(self):
        correct = self.correct_answers or 0
        wrong = self.wrong_answers or 0
        total = correct + wrong
        self.total_questions = total
        self.accuracy_rate = round((correct / total) * 100, 1) if total > 0 else 0.0
        self.updated_at = utcnow()


class RecommendedCourse(db.Model):
    """학생별 추천 학습 코스를 저장합니다."""
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    subject = db.Column(db.String(20), nullable=False, index=True)
    grade_level = db.Column(db.Integer, nullable=False, index=True)
    semester = db.Column(db.Integer, nullable=False, default=1)
    unit_name = db.Column(db.String(120), nullable=False)
    reason = db.Column(db.Text, nullable=False)
    priority = db.Column(db.Integer, nullable=False, default=1)
    is_completed = db.Column(db.Boolean, nullable=False, default=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    completed_at = db.Column(db.DateTime(timezone=True))

    user = db.relationship(
        "User", backref=db.backref("recommended_courses", lazy=True, cascade="all, delete-orphan")
    )


class Worksheet(db.Model):
    """학부모가 아이에게 내는 학습지입니다."""
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    title = db.Column(db.String(160), nullable=False)
    source = db.Column(db.String(20), nullable=False, default="generated")
    subject = db.Column(db.String(20), nullable=True)
    grade_level = db.Column(db.Integer, nullable=True)
    semester = db.Column(db.Integer, nullable=True)
    unit_name = db.Column(db.String(120), nullable=True)
    content_json = db.Column(db.Text, nullable=False, default="{}")
    file_name = db.Column(db.String(255), nullable=True)
    page_count = db.Column(db.Integer, nullable=False, default=1)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    parent = db.relationship("User", backref=db.backref("worksheets", lazy=True))

    @property
    def content(self):
        return json.loads(self.content_json) if self.content_json else {}

    @content.setter
    def content(self, value):
        self.content_json = json.dumps(value or {}, ensure_ascii=False)


class WorksheetAssignment(db.Model):
    """학습지를 아이에게 낸 기록입니다."""
    id = db.Column(db.Integer, primary_key=True)
    worksheet_id = db.Column(db.Integer, db.ForeignKey("worksheet.id"), nullable=False, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    due_at = db.Column(db.DateTime(timezone=True), nullable=True)
    status = db.Column(db.String(20), nullable=False, default="assigned")
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    started_at = db.Column(db.DateTime(timezone=True), nullable=True)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    graded_at = db.Column(db.DateTime(timezone=True), nullable=True)
    study_seconds = db.Column(db.Integer, nullable=False, default=0)
    answers_json = db.Column(db.Text, nullable=False, default="{}")
    ink_json = db.Column(db.Text, nullable=False, default="{}")
    results_json = db.Column(db.Text, nullable=False, default="{}")
    auto_score = db.Column(db.Integer, nullable=False, default=0)
    final_score = db.Column(db.Integer, nullable=True)
    max_score = db.Column(db.Integer, nullable=False, default=0)
    needs_parent_review = db.Column(db.Boolean, nullable=False, default=False)

    worksheet = db.relationship("Worksheet", backref=db.backref("assignments", lazy=True, cascade="all, delete-orphan"))
    parent = db.relationship("User", foreign_keys=[parent_id])
    child = db.relationship("User", foreign_keys=[child_id])

    @property
    def answers(self):
        return json.loads(self.answers_json) if self.answers_json else {}

    @answers.setter
    def answers(self, value):
        self.answers_json = json.dumps(value or {}, ensure_ascii=False)

    @property
    def ink(self):
        return json.loads(self.ink_json) if self.ink_json else {}

    @ink.setter
    def ink(self, value):
        self.ink_json = json.dumps(value or {}, ensure_ascii=False)

    @property
    def results(self):
        return json.loads(self.results_json) if self.results_json else {}

    @results.setter
    def results(self, value):
        self.results_json = json.dumps(value or {}, ensure_ascii=False)


class EnglishAssignment(db.Model):
    """학부모가 아이에게 낸 영어 동요·동화·대화 학습입니다."""
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    lesson_id = db.Column(db.String(40), nullable=False, index=True)
    lesson_kind = db.Column(db.String(20), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    status = db.Column(db.String(20), nullable=False, default="assigned")
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    started_at = db.Column(db.DateTime(timezone=True), nullable=True)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=True)
    study_seconds = db.Column(db.Integer, nullable=False, default=0)
    answers_json = db.Column(db.Text, nullable=False, default="{}")
    results_json = db.Column(db.Text, nullable=False, default="{}")
    score = db.Column(db.Integer, nullable=True)
    max_score = db.Column(db.Integer, nullable=False, default=0)
    recording_name = db.Column(db.String(255), nullable=True)
    speak_mode = db.Column(db.String(20), nullable=True)

    parent = db.relationship("User", foreign_keys=[parent_id])
    child = db.relationship("User", foreign_keys=[child_id])

    @property
    def answers(self):
        return json.loads(self.answers_json) if self.answers_json else {}

    @answers.setter
    def answers(self, value):
        self.answers_json = json.dumps(value or {}, ensure_ascii=False)

    @property
    def results(self):
        return json.loads(self.results_json) if self.results_json else {}

    @results.setter
    def results(self, value):
        self.results_json = json.dumps(value or {}, ensure_ascii=False)


class FindHunt(db.Model):
    """찾아서 찍기 단어 놀이. 사진은 학부모 확인용으로만 저장합니다."""
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    set_id = db.Column(db.String(40), nullable=False)
    title = db.Column(db.String(160), nullable=False)
    words_json = db.Column(db.Text, nullable=False, default="[]")
    results_json = db.Column(db.Text, nullable=False, default="{}")
    status = db.Column(db.String(20), nullable=False, default="assigned")
    stars = db.Column(db.Integer, nullable=False, default=0)
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=True)

    parent = db.relationship("User", foreign_keys=[parent_id])
    child = db.relationship("User", foreign_keys=[child_id])

    @property
    def words(self):
        return json.loads(self.words_json) if self.words_json else []

    @words.setter
    def words(self, value):
        self.words_json = json.dumps(value or [], ensure_ascii=False)

    @property
    def results(self):
        return json.loads(self.results_json) if self.results_json else {}

    @results.setter
    def results(self, value):
        self.results_json = json.dumps(value or {}, ensure_ascii=False)


class ChildHabit(db.Model):
    """아이별 복습·오늘의 학습·도장 설정입니다."""
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, unique=True, index=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    review_enabled = db.Column(db.Boolean, nullable=False, default=True)
    daily_minutes = db.Column(db.Integer, nullable=False, default=10)
    daily_count = db.Column(db.Integer, nullable=False, default=5)
    reward_text = db.Column(db.String(160), nullable=False, default="주말 게임 30분")
    reward_stamps_needed = db.Column(db.Integer, nullable=False, default=5)
    stamps = db.Column(db.Integer, nullable=False, default=0)
    streak_days = db.Column(db.Integer, nullable=False, default=0)
    last_complete_date = db.Column(db.String(10), nullable=True)
    diagnostic_done = db.Column(db.Boolean, nullable=False, default=False)
    recommended_unit = db.Column(db.String(120), nullable=True)
    best_add_score = db.Column(db.Integer, nullable=False, default=0)
    best_mul_score = db.Column(db.Integer, nullable=False, default=0)


class ReviewItem(db.Model):
    """틀린 문제를 1·3·7일 간격으로 다시 내는 기록입니다."""
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    source_assignment_id = db.Column(db.Integer, nullable=True)
    question_id = db.Column(db.String(40), nullable=False)
    subject = db.Column(db.String(20), nullable=True)
    topic = db.Column(db.String(80), nullable=True)
    question_type = db.Column(db.String(20), nullable=False, default="write")
    prompt = db.Column(db.Text, nullable=False)
    options_json = db.Column(db.Text, nullable=True)
    answer = db.Column(db.Text, nullable=False, default="")
    explanation = db.Column(db.Text, nullable=False, default="")
    interval_step = db.Column(db.Integer, nullable=False, default=0)
    consecutive_correct = db.Column(db.Integer, nullable=False, default=0)
    due_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    status = db.Column(db.String(20), nullable=False, default="scheduled")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    @property
    def options(self):
        return json.loads(self.options_json) if self.options_json else []

    @options.setter
    def options(self, value):
        self.options_json = json.dumps(value or [], ensure_ascii=False)


class DictationAssignment(db.Model):
    """받아쓰기 과제입니다. 아이가 손글씨로 쓰고 학부모가 O/X 합니다."""
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    language = db.Column(db.String(8), nullable=False, default="ko")
    title = db.Column(db.String(160), nullable=False, default="받아쓰기")
    items_json = db.Column(db.Text, nullable=False, default="[]")
    ink_json = db.Column(db.Text, nullable=False, default="{}")
    results_json = db.Column(db.Text, nullable=False, default="{}")
    status = db.Column(db.String(20), nullable=False, default="assigned")
    assigned_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    submitted_at = db.Column(db.DateTime(timezone=True), nullable=True)

    child = db.relationship("User", foreign_keys=[child_id])

    @property
    def items(self):
        return json.loads(self.items_json) if self.items_json else []

    @items.setter
    def items(self, value):
        self.items_json = json.dumps(value or [], ensure_ascii=False)

    @property
    def ink(self):
        return json.loads(self.ink_json) if self.ink_json else {}

    @ink.setter
    def ink(self, value):
        self.ink_json = json.dumps(value or {}, ensure_ascii=False)

    @property
    def results(self):
        return json.loads(self.results_json) if self.results_json else {}

    @results.setter
    def results(self, value):
        self.results_json = json.dumps(value or {}, ensure_ascii=False)


class TodayLog(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    day = db.Column(db.String(10), nullable=False, index=True)
    completed_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)
    stamp_awarded = db.Column(db.Boolean, nullable=False, default=True)


class RewardRequest(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    parent_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    child_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    reward_text = db.Column(db.String(160), nullable=False)
    stamps_spent = db.Column(db.Integer, nullable=False, default=0)
    status = db.Column(db.String(20), nullable=False, default="pending")
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)

    child = db.relationship("User", foreign_keys=[child_id])


class AcademyClass(db.Model):
    """나중에 학원 선생님용으로 남겨 둔 반 정보입니다. 기본 화면에서는 숨깁니다."""
    id = db.Column(db.Integer, primary_key=True)
    teacher_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False, default=utcnow)


class AcademyClassMember(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    class_id = db.Column(db.Integer, db.ForeignKey("academy_class.id"), nullable=False, index=True)
    student_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)