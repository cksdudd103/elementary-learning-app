import os
import secrets


def _load_local_env():
    """프로젝트 루트의 .env가 있으면 비어 있는 환경변수만 채웁니다."""
    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    if not os.path.isfile(env_path):
        return
    try:
        with open(env_path, encoding="utf-8") as handle:
            for raw in handle:
                line = raw.strip()
                if not line or line.startswith("#") or "=" not in line:
                    continue
                key, value = line.split("=", 1)
                key = key.strip()
                value = value.strip().strip('"').strip("'")
                if key and key not in os.environ:
                    os.environ[key] = value
    except OSError:
        return


_load_local_env()


def _env_secret_key():
    value = (os.environ.get("SECRET_KEY") or "").strip()
    if value:
        return value
    # 로컬 개발에서는 프로세스마다 임시 키를 만듭니다. 운영에서는 반드시 환경변수를 넣습니다.
    return secrets.token_hex(32)


class Config:
    SECRET_KEY = _env_secret_key()
    database_url = os.environ.get(
        "DATABASE_URL",
        "sqlite:///" + os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance", "learning.db"),
    )
    # SQLAlchemy 2.x 권장 드라이버: postgresql+psycopg
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql+psycopg://", 1)
    elif database_url.startswith("postgresql://"):
        database_url = database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    SQLALCHEMY_DATABASE_URI = database_url
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True}
    TEMPLATES_AUTO_RELOAD = True
    MAX_CONTENT_LENGTH = int(os.environ.get("MAX_UPLOAD_MB", "20")) * 1024 * 1024
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER",
        os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance", "uploads"),
    )


class TestConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SECRET_KEY = "test-secret"
    UPLOAD_FOLDER = os.path.join(os.path.dirname(os.path.dirname(__file__)), "instance", "test-uploads")
