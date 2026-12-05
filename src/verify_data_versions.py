"""Restore each committed DVC version in a separate clone with an empty cache."""

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


def run(command, cwd, env):
    result = subprocess.run(command, cwd=cwd, env=env, text=True,
                            capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"{command!r} failed:\n{result.stdout}\n{result.stderr}")
    return result.stdout.strip()


def main():
    root = Path(__file__).resolve().parent.parent
    versions = json.loads((root / "evidence/data-versions.json").read_text(encoding="utf-8"))
    scratch = root / ".verification"
    scratch.mkdir(exist_ok=True)
    reports = []
    for version in versions:
        with tempfile.TemporaryDirectory(prefix="dvc-restore-", dir=scratch) as folder:
            clone = Path(folder) / "checkout"
            if not clone.resolve().is_relative_to(scratch.resolve()):
                raise RuntimeError("verification path escaped scratch directory")
            env = os.environ.copy()
            env.update({"DVC_NO_ANALYTICS": "1", "GIT_CONFIG_COUNT": "1",
                        "DVC_SITE_CACHE_DIR": str(clone / ".dvc/tmp/site-cache"),
                        "GIT_CONFIG_KEY_0": "safe.directory",
                        "GIT_CONFIG_VALUE_0": clone.resolve().as_posix()})
            run(["git", "-c", f"safe.directory={root.as_posix()}", "clone",
                 "--quiet", "--no-local", str(root), str(clone)], root, env)
            run(["git", "checkout", "--quiet", version["git_revision"]], clone, env)
            data = clone / "data/nvda.csv"
            cache = clone / ".dvc/cache"
            if data.exists() or cache.exists():
                raise RuntimeError("fresh clone unexpectedly contains workspace data/cache")
            pulled = run([sys.executable, "-m", "dvc", "pull"], clone, env)
            digest = hashlib.sha256(data.read_bytes()).hexdigest()
            if digest != version["sha256"]:
                raise RuntimeError(f"restored SHA-256 mismatch: {version['name']}")
            validation = json.loads(run([sys.executable, "-m", "src.data",
                                         "data/nvda.csv"], clone, env))
            if validation["rows"] != version["rows"]:
                raise RuntimeError("restored row count mismatch")
            status = run([sys.executable, "-m", "dvc", "status", "--json"], clone, env)
            if json.loads(status) != {}:
                raise RuntimeError(f"DVC status not clean: {status}")
            reports.append({**version, "fresh_clone_empty_cache": True,
                            "pull_output": pulled, "restored_sha256": digest,
                            "validation": validation, "dvc_status": "clean"})
    report = json.dumps({"result": "PASS", "versions": reports}, indent=2)
    (root / "evidence/data-recovery.json").write_text(report + "\n", encoding="utf-8")
    print(report)


if __name__ == "__main__":
    main()
