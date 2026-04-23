import os

SECRET_KEY = "superset_docker_local_dev_key_2026_change_me"
WTF_CSRF_ENABLED = True
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Superset metadata database (inside Docker network)
SQLALCHEMY_DATABASE_URI = os.getenv(
    "SUPERSET_METADATA_DB_URI",
    "postgresql+psycopg2://superset:superset@superset-db:5432/superset",
)

# Keep Superset state in mounted volume
SUPERSET_HOME = os.getenv("SUPERSET_HOME", "/app/superset_home")
