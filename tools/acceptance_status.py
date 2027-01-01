"""Report the manual main build as a commit status for protected release tags."""
import json
import os
from pathlib import Path
import re
import subprocess

WORKFLOW = ".github/workflows/build-manuell.yml"
CONTEXT = "release/abnahme-main"
REQUIRED = {
    "codecs (ubuntu-24.04)",
    "linux-package (ubuntu-24.04)",
    "linux-package (ubuntu-26.04)",
    "codecs (windows-latest)",
    "Windows-Fenster und CLI vergleichen",
}


def api(endpoint, **fields):
    args = ["gh", "api", endpoint]
    for key, value in fields.items():
        args.extend(["-f", f"{key}={value}"])
    return json.loads(subprocess.check_output(args, timeout=30))


def report(repo, event):
    sha = event["head_sha"]
    if not re.fullmatch("[0-9a-f]{40}", sha):
        raise ValueError("Invalid commit SHA")

    def matches(run):
        return (run["path"] == WORKFLOW and run["event"] == "workflow_dispatch"
                and run["head_repository"]["full_name"] == repo
                and run["head_branch"] == "main" and run["head_sha"] == sha)

    if not matches(event):
        raise ValueError("Expected the manual main workflow in this repository")

    base = f"repos/{repo}"
    runs = f"{base}/actions/workflows/build-manuell.yml/runs"
    query = f"branch=main&event=workflow_dispatch&head_sha={sha}&per_page=1"

    def update(state, run, description):
        print(f"{sha} {CONTEXT} {state}: {description}")
        api(f"{base}/statuses/{sha}", context=CONTEXT, state=state,
            target_url=run["html_url"], description=description)

    # Invalidate an earlier success before looking up jobs. A failed API call
    # must not turn a partial result into permission to tag the commit.
    update("pending", event, "Abnahme auf main wird geprüft")
    run, = api(f"{runs}?{query}")["workflow_runs"]
    if not matches(run) or (run["run_number"], run["run_attempt"]) < (
            event["run_number"], event["run_attempt"]):
        raise ValueError("Unexpected or stale workflow data")
    if run["status"] != "completed":
        return
    if run["conclusion"] != "success":
        update("failure", run, "Abnahme fehlgeschlagen oder abgebrochen")
        return

    # A matrix can succeed with a skipped job. Check each result explicitly.
    result = api(f"{base}/actions/runs/{run['id']}/jobs?filter=latest&per_page=100")
    jobs = result["jobs"]
    if (result["total_count"] != len(jobs) or len(jobs) != len(REQUIRED)
            or {job["name"] for job in jobs} != REQUIRED
            or not all(job["run_id"] == run["id"] and job["head_sha"] == sha
                       and job["run_attempt"] == run["run_attempt"]
                       and job["status"] == "completed" and job["conclusion"] == "success"
                       for job in jobs)):
        update("failure", run, "Erforderliche Abnahmejobs fehlen oder sind nicht erfolgreich")
        raise ValueError("Missing or inconsistent acceptance jobs")

    latest, = api(f"{runs}?{query}")["workflow_runs"]
    if not matches(latest) or latest["status"] != "completed" or (
            latest["id"], latest["run_attempt"], latest["conclusion"]) != (
            run["id"], run["run_attempt"], "success"):
        return
    update("success", run, "Windows mit Fenstervergleich und Linux-Paket auf Ubuntu 24.04 und 26.04 bestanden")


if __name__ == "__main__":
    payload = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    report(os.environ["GITHUB_REPOSITORY"], payload["workflow_run"])
