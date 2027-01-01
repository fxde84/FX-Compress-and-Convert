"""Exercise tag decisions without pushing a tag or writing a GitHub status."""
from copy import deepcopy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import acceptance_status as gate


class AcceptanceStatus(unittest.TestCase):
    def setUp(self):
        self.repo = "owner/project"
        self.run = dict(id=45, run_number=12, run_attempt=1, head_sha="a" * 40,
                        path=gate.WORKFLOW, event="workflow_dispatch", head_branch="main",
                        head_repository={"full_name": self.repo}, status="completed",
                        conclusion="success", html_url="https://github.com/owner/project/actions/runs/45")
        self.jobs = [dict(name=name, run_id=45, run_attempt=1, head_sha=self.run["head_sha"],
                          status="completed", conclusion="success") for name in sorted(gate.REQUIRED)]
        self.states = []

    def request(self, endpoint, **fields):
        if fields:
            self.assertEqual(endpoint, f"repos/{self.repo}/statuses/{self.run['head_sha']}")
            self.assertEqual(fields["context"], "release/abnahme-main")
            self.states.append(fields["state"])
        elif "/jobs?" in endpoint:
            self.assertIn("filter=latest", endpoint)
            return {"total_count": len(self.jobs), "jobs": self.jobs}
        else:
            self.assertIn("branch=main&event=workflow_dispatch&head_sha=" + self.run["head_sha"], endpoint)
            return {"workflow_runs": [deepcopy(self.run)]}

    def report(self, event=None):
        with patch.object(gate, "api", side_effect=self.request):
            gate.report(self.repo, event or self.run)

    def test_all_jobs_required(self):
        self.assertEqual(gate.REQUIRED, {
            "codecs (windows-latest)", "Windows-Fenster und CLI vergleichen",
            "codecs (ubuntu-24.04)", "linux-package (ubuntu-24.04)", "linux-package (ubuntu-26.04)",
        })
        self.report()
        self.assertEqual(self.states, ["pending", "success"])
        for key, value in (("conclusion", "skipped"), ("conclusion", "cancelled"),
                           ("conclusion", "failure"), ("head_sha", "b" * 40), ("run_id", 9),
                           ("run_attempt", 2), ("status", "in_progress"), ("name", "unexpected")):
            with self.subTest(key=key, value=value), patch.dict(self.jobs[0], {key: value}):
                self.states.clear()
                with self.assertRaises(ValueError):
                    self.report()
                self.assertEqual(self.states, ["pending", "failure"])
        for job in self.jobs.copy():
            with self.subTest(missing=job["name"]):
                self.jobs.remove(job)
                self.states.clear()
                with self.assertRaises(ValueError):
                    self.report()
                self.assertEqual(self.states, ["pending", "failure"])
                self.jobs.append(job)

    def test_both_package_jobs_must_match_build(self):
        for job in self.jobs:
            if not job["name"].startswith("linux-package"):
                continue
            for change in (dict(run_attempt=2), dict(head_sha="b" * 40), dict(run_id=123),
                           dict(conclusion="failure"), dict(conclusion="skipped"),
                           dict(name="codecs (ubuntu-24.04)")):
                with self.subTest(job=job["name"], change=change), patch.dict(job, change):
                    self.states.clear()
                    with self.assertRaises(ValueError):
                        self.report()
                    self.assertEqual(self.states, ["pending", "failure"])

    def test_unrelated_event_never_writes(self):
        for key, value in (("head_repository", {"full_name": "other/project"}), ("event", "push"),
                           ("path", "other.yml"), ("head_branch", "feature"), ("head_sha", "main")):
            with self.subTest(key=key), self.assertRaises(ValueError):
                self.report(dict(self.run, **{key: value}))
        self.assertEqual(self.states, [])

    def test_late_event_cannot_restore_previous_success(self):
        previous = deepcopy(self.run)
        self.run.update(run_number=13, id=46, status="in_progress", conclusion=None)
        self.report(previous)
        self.assertEqual(self.states, ["pending"])
        self.run.update(status="completed", conclusion="cancelled")
        self.report(previous)
        self.assertEqual(self.states[-1], "failure")

    def test_retry_uses_latest_jobs(self):
        self.run.update(run_attempt=2)
        for job in self.jobs:
            job.update(run_attempt=2)
        self.report()
        self.assertEqual(self.states, ["pending", "success"])

    def test_missing_data_or_race_does_not_pass(self):
        with self.assertRaises(ValueError):
            self.report(dict(self.run, run_attempt=2))
        self.assertEqual(self.states, ["pending"])
        for change in (dict(run_attempt=2), dict(head_sha="b" * 40), dict(status="in_progress")):
            with self.subTest(change=change), patch.object(gate, "api", side_effect=[
                    None, {"workflow_runs": [self.run]}, {"jobs": self.jobs, "total_count": len(self.jobs)},
                    {"workflow_runs": [dict(self.run, **change)]}]) as api:
                gate.report(self.repo, self.run)
                self.assertEqual(api.call_count, 4)
                self.assertEqual(api.call_args_list[0].kwargs["state"], "pending")


if __name__ == "__main__":
    unittest.main()
