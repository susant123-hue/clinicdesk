import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def test_production_deploy_check_has_no_warnings():
    env = os.environ.copy()
    env["SECRET_KEY"] = "ci-only-secret-key-0123456789-ABCDEFGHIJKLMNOPQRSTUVWXYZ-9876543210"  # noqa: S105
    env["DATABASE_URL"] = "postgresql://clinicdesk:test-password@127.0.0.1:5432/clinicdesk"
    env["ALLOWED_HOSTS"] = "localhost,127.0.0.1"
    env["CLINICDESK_SKIP_DOTENV"] = "1"

    result = subprocess.run(  # noqa: S603
        [
            sys.executable,
            str(PROJECT_ROOT / "manage.py"),
            "check",
            "--deploy",
            "--fail-level",
            "WARNING",
            "--settings=config.settings",
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )

    assert result.returncode == 0, (
        f"Production deploy check failed.\nSTDOUT:\n{result.stdout}\nSTDERR:\n{result.stderr}"
    )
