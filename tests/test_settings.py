import json
import os
import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def run_settings_with_env(extra_env):
    env = os.environ.copy()
    env.pop("SECRET_KEY", None)
    env.pop("DEBUG", None)
    env.pop("ALLOWED_HOSTS", None)
    env.pop("DATABASE_URL", None)
    env["CLINICDESK_SKIP_DOTENV"] = "1"
    env["DATABASE_URL"] = "postgresql://clinicdesk:test-password@127.0.0.1:5432/clinicdesk"
    env.update(extra_env)

    return subprocess.run(  # noqa: S603
        [
            sys.executable,
            "-c",
            (
                "import json; "
                "from config.settings import base; "
                "print(json.dumps({"
                "'DEBUG': base.DEBUG, "
                "'ALLOWED_HOSTS': base.ALLOWED_HOSTS"
                "}))"
            ),
        ],
        cwd=PROJECT_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )


def test_production_settings_require_secret_key():
    result = run_settings_with_env({})

    assert result.returncode != 0
    assert "SECRET_KEY" in result.stderr


def test_production_debug_is_false_even_when_environment_is_true():
    result = run_settings_with_env(
        {
            "SECRET_KEY": "subprocess-test-secret-key",
            "DEBUG": "True",
        }
    )

    assert result.returncode == 0, result.stderr
    settings = json.loads(result.stdout.strip().splitlines()[-1])
    assert settings["DEBUG"] is False


def test_allowed_hosts_environment_value_becomes_list():
    result = run_settings_with_env(
        {
            "SECRET_KEY": "subprocess-test-secret-key",
            "ALLOWED_HOSTS": "a.example,b.example",
        }
    )

    assert result.returncode == 0, result.stderr
    settings = json.loads(result.stdout.strip().splitlines()[-1])
    assert settings["ALLOWED_HOSTS"] == ["a.example", "b.example"]
