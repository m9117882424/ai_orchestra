"""Run the isolated team example with synthetic accounts and local evidence."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from demo.check import DATA, MANIFEST_SHA256, READY, read_verified
from .teams import ADMIN, API, EMPLOYEE, LEAD, REVIEWER, STAGES, SUBSCRIPTION, Teams


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--route", choices=[SUBSCRIPTION, API], help="Task default")
    for stage in STAGES:
        parser.add_argument(f"--{stage}", choices=[SUBSCRIPTION, API], help="Stage override")
    parser.add_argument("--case", choices=["ready", "blocked"], default="ready")
    options = parser.parse_args()
    stages = {k: v for k, v in vars(options).items() if k in STAGES and v}
    examples = read_verified(DATA / "manifest.json", MANIFEST_SHA256)["examples"]
    sha = next(item["sha"] for item in examples if item["report"] == options.case)

    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "pilot.sqlite"
        service = Teams(path)
        owner = service.bootstrap("sample", "owner")
        admin = service.add_member(owner, "admin", ADMIN, "ops")
        staff = service.add_member(admin, "alex", EMPLOYEE, "red")
        peer = service.add_member(admin, "sam", EMPLOYEE, "red")
        lead = service.add_member(admin, "lead", LEAD, "red")
        reviewer = service.add_member(admin, "casey", REVIEWER, "blue")
        service.set_limits(owner, subscription=3, api=3)
        service.set_policy(owner, EMPLOYEE, allow_api=True)
        service.simulate_subscription(staff, True)
        args = dict(route=options.route, stages=stages, reviewer="casey")
        task = service.submit(staff, "first", sha, **args)
        first = service.get(staff, task)

        service = Teams(path)
        same = service.submit(staff, "first", sha, **args)
        if same != task or service.get(reviewer, task) != first or service.tasks(lead) != [task]:
            raise RuntimeError("Unexpected report or duplicate after reopen")
        for outsider in (peer, admin, owner):
            if service.tasks(outsider):
                raise RuntimeError("Unexpected task visibility")
            try:
                service.get(outsider, task)
            except LookupError:
                continue
            raise RuntimeError("Unexpected report access")

        print("SIMULATION / ИМИТАЦИЯ · 0 provider calls / 0 обращений к провайдерам")
        for stage in STAGES:
            print(f"{stage} -> {first['simulated_routes'][stage]}")
        print("Visibility, database reopen and retry / Доступ, повторное открытие БД и повтор задачи · OK")
        print(f"Report / Отчёт SHA-256 {first['sha256']}\n")
        print(first["report"], end="")
        return 0 if first["report"].startswith(f"# {READY}\n") else 1


if __name__ == "__main__":
    raise SystemExit(main())
