import difflib
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import uuid
from pathlib import Path

from fastapi.testclient import TestClient


class CollectionSandboxTools:
    """Bounded inspection and patch tools for the local collection demo only.

    These tools do not accept arbitrary URLs, database paths, shell commands,
    repository paths, or patch targets. Proposed code is written to an isolated
    copy of the sandbox and tested there; the checked-out source is untouched.
    """

    ALLOWED_SOURCE_PATHS = {
        "sandbox/collection_app/app.py",
        "sandbox/collection_app/database.py",
        "sandbox/collection_app/summary.py",
    }
    PATCHABLE_SOURCE_PATH = "sandbox/collection_app/summary.py"
    MAX_ROWS = 50
    TEST_TIMEOUT_SECONDS = 25

    def __init__(
        self,
        *,
        repo_root: str | Path | None = None,
        artifact_dir: str | Path | None = None,
    ) -> None:
        self.repo_root = (
            Path(repo_root).resolve()
            if repo_root
            else Path(__file__).resolve().parents[3]
        )
        self.artifact_dir = (
            Path(artifact_dir).resolve()
            if artifact_dir
            else self.repo_root / "data" / "bug-investigations"
        )
        self.artifact_dir.mkdir(parents=True, exist_ok=True)
        self.database_path = self.artifact_dir / "collection-sandbox.db"
        self.log_path = self.artifact_dir / "collection-sandbox.log"
        self._workspaces: dict[str, Path] = {}

    def inspect_api(self) -> dict:
        """Call only the fixed local sandbox summary endpoint."""

        from sandbox.collection_app.app import create_app

        app = create_app(self.database_path, self.log_path)
        with TestClient(app) as client:
            response = client.get("/api/collections/summary")
        try:
            body = response.json()
        except ValueError:
            body = {"raw": response.text[:1000]}
        return {
            "method": "GET",
            "endpoint": "/api/collections/summary",
            "status_code": response.status_code,
            "body": body,
        }

    def query_database(self, sql: str) -> dict:
        """Run a read-only SELECT against the sandbox payments table only."""

        statement = sql.strip()
        if not re.match(r"(?is)^select\\b", statement):
            raise ValueError("Only SELECT queries are permitted.")
        if ";" in statement.rstrip(";"):
            raise ValueError("Multiple SQL statements are not permitted.")
        if re.search(r"(?is)\\b(insert|update|delete|drop|alter|attach|detach|pragma|vacuum)\\b", statement):
            raise ValueError("The query contains a prohibited SQL operation.")
        table_names = re.findall(r"(?is)\\b(?:from|join)\\s+([a-z_][a-z0-9_]*)", statement)
        if not table_names or any(name.lower() != "payments" for name in table_names):
            raise ValueError("Queries are restricted to the sandbox payments table.")

        self.inspect_api()
        uri = f"{self.database_path.as_uri()}?mode=ro"
        with sqlite3.connect(uri, uri=True) as connection:
            connection.execute("PRAGMA query_only = ON")
            cursor = connection.execute(statement)
            columns = [description[0] for description in cursor.description or []]
            rows = cursor.fetchmany(self.MAX_ROWS + 1)
            if len(rows) > self.MAX_ROWS:
                raise ValueError(f"Query returned more than {self.MAX_ROWS} rows.")
        return {
            "columns": columns,
            "rows": [dict(zip(columns, row)) for row in rows],
            "row_count": len(rows),
            "read_only": True,
        }

    def read_source(self, relative_path: str) -> dict:
        """Read a small, explicit allowlist of sandbox source files."""

        if relative_path not in self.ALLOWED_SOURCE_PATHS:
            raise ValueError("Source path is not on the sandbox inspection allowlist.")
        path = (self.repo_root / relative_path).resolve()
        if not path.is_relative_to(self.repo_root):
            raise ValueError("Resolved source path escaped the repository.")
        if not path.is_file():
            raise FileNotFoundError(relative_path)
        return {
            "path": relative_path,
            "content": path.read_text(encoding="utf-8")[:20000],
        }

    def inspect_logs(self, *, max_lines: int = 30) -> dict:
        """Read recent lines from the sandbox's own log file only."""

        if not 1 <= max_lines <= 100:
            raise ValueError("max_lines must be between 1 and 100.")
        if not self.log_path.exists():
            return {"path": "sandbox application log", "lines": []}
        lines = self.log_path.read_text(encoding="utf-8").splitlines()
        return {"path": "sandbox application log", "lines": lines[-max_lines:]}

    def propose_patch(self, *, relative_path: str, new_content: str) -> dict:
        """Create a patch in an isolated copy, limited to the seeded defect."""

        if relative_path != self.PATCHABLE_SOURCE_PATH:
            raise ValueError("Patch target is not on the sandbox patch allowlist.")
        if len(new_content) > 20000:
            raise ValueError("Proposed source file is too large.")

        original = self.read_source(relative_path)["content"]
        expected = original.replace(
            "WHERE status = 'pending'",
            "WHERE status = 'settled'",
            1,
        ).replace(
            '"counted_status": "pending"',
            '"counted_status": "settled"',
            1,
        )
        if original == expected or new_content != expected:
            raise ValueError(
                "This sandbox only accepts the verified pending-to-settled "
                "correction in the SQL filter and response status."
            )

        workspace_id = str(uuid.uuid4())
        workspace_root = self.artifact_dir / "workspaces" / workspace_id
        workspace_root.mkdir(parents=True, exist_ok=False)

        source_sandbox = self.repo_root / "sandbox"
        shutil.copytree(
            source_sandbox,
            workspace_root / "sandbox",
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.db", "*.log"),
        )

        target = workspace_root / relative_path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(new_content, encoding="utf-8")

        diff = "".join(
            difflib.unified_diff(
                original.splitlines(keepends=True),
                new_content.splitlines(keepends=True),
                fromfile=f"a/{relative_path}",
                tofile=f"b/{relative_path}",
            )
        )
        self._workspaces[workspace_id] = workspace_root
        return {
            "workspace_id": workspace_id,
            "changed_file": relative_path,
            "diff": diff,
            "isolated": True,
            "original_source_modified": False,
        }

    def run_workspace_tests(self, workspace_id: str) -> dict:
        """Run only the sandbox acceptance tests in the isolated workspace."""

        workspace = self._workspaces.get(workspace_id)
        if workspace is None or not workspace.is_dir():
            raise ValueError("Unknown or expired sandbox workspace.")

        test_path = workspace / "sandbox" / "collection_app" / "tests"
        if not test_path.is_dir():
            raise FileNotFoundError("Sandbox acceptance tests are missing.")

        environment = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": str(workspace),
            "PYTHONPATH": str(workspace),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        }
        try:
            completed = subprocess.run(
                [sys.executable, "-m", "pytest", "-q", str(test_path)],
                cwd=workspace,
                env=environment,
                capture_output=True,
                text=True,
                timeout=self.TEST_TIMEOUT_SECONDS,
                check=False,
            )
        except subprocess.TimeoutExpired as exc:
            return {
                "passed": False,
                "return_code": None,
                "timed_out": True,
                "output": (exc.stdout or "")[-4000:],
                "error": f"Sandbox tests exceeded {self.TEST_TIMEOUT_SECONDS} seconds.",
            }

        output = (completed.stdout + "\\n" + completed.stderr)[-8000:]
        return {
            "passed": completed.returncode == 0,
            "return_code": completed.returncode,
            "timed_out": False,
            "output": output,
            "error": None,
        }
