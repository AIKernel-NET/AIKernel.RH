"""Build and check every project Lean module, including unimported source files."""

from pathlib import Path
import json
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
LEAN = ROOT / "lean"
GUARD = ROOT / "scripts" / "check_lean_proofs.lean"


def lean_environment():
    # Resolve Lake's search path once rather than reloading the workspace for
    # every file or test fixture. No assumptions about the caller's LEAN_PATH.
    output = subprocess.check_output(
        ["lake", "env", sys.executable, "-c", "import json, os; print(json.dumps(dict(os.environ)))"],
        cwd=LEAN,
    )
    environment = json.loads(output)
    executable = shutil.which("lean", path=environment.get("PATH", environment.get("Path")))
    if executable is None:
        raise RuntimeError("Lean executable not found in Lake's environment")
    return executable, environment


def project_sources():
    # Include new local sources; exclude ignored Lake dependencies/build artifacts.
    paths = subprocess.check_output(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.lean"],
        cwd=ROOT,
    ).decode("utf-8").split("\0")
    return sorted({
        Path(path).relative_to("lean")
        for path in paths
        if path.startswith("lean/") and path != "lean/lakefile.lean"
    })


def main():
    sources = project_sources()
    if not sources:
        raise SystemExit("No project Lean sources found; refusing an empty proof check.")
    modules = [".".join(path.with_suffix("").parts) for path in sources]
    # Main alone does not import all proofs. Build each module independently so
    # unrelated modules need not be imported into a single Lean environment.
    build = subprocess.run(["lake", "build", *[f"+{name}:olean" for name in modules]], cwd=LEAN)
    if build.returncode:
        raise SystemExit("Project module build failed; proof elaboration was not run.")
    executable, environment = lean_environment()
    failed = []
    for module, source in zip(modules, sources):
        result = subprocess.run(
            [executable, "--run", str(GUARD), module, str(source)],
            cwd=LEAN,
            env=environment,
        )
        if result.returncode:
            failed.append(str(source))
    if failed:
        raise SystemExit(f"Proof check failed: rejected files={failed}")
    print(f"Proof guard passed for all {len(sources)} project modules.")


if __name__ == "__main__":
    main()
