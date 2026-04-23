import os

# Project-local Superset settings.
SECRET_KEY = "superset_local_dev_key_2026_bdtools_change_me"
WTF_CSRF_ENABLED = True
SQLALCHEMY_TRACK_MODIFICATIONS = False

# Keep metadata database inside project workspace for portability.
SUPERSET_HOME = os.getenv("SUPERSET_HOME", os.path.join(os.path.dirname(__file__), ".superset"))
