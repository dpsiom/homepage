"""Choose a UTC CalVer fitting release-drafter and Docker SemVer parsing."""
import datetime as dt
import re
import subprocess
import sys


def resolve(timestamp: str, tags: list[str]) -> str:
    date = dt.datetime.strptime(timestamp, "%Y-%m-%dT%H:%M:%SZ").strftime("%Y%m%d")
    pattern = re.compile(rf"v{date}\.0\.(0|[1-9][0-9]*)")
    existing = [int(m[1]) for tag in tags if (m := pattern.fullmatch(tag))]
    return f"{date}.0.{max(existing, default=-1) + 1}"


def order(tag: str):
    match = re.fullmatch(r"v([0-9]{8})\.0\.(0|[1-9][0-9]*)", tag)
    if match:
        try:
            day = dt.datetime.strptime(match[1], "%Y%m%d").date()
        except ValueError:
            return None
        return day, int(match[2])
    return None


def draft_is_newer(version: str, drafts: list[str]) -> bool:
    candidate = order(f"v{version}")
    assert candidate is not None
    return any(value > candidate for draft in drafts if (value := order(draft)) is not None)


def tags(*args: str) -> list[str]:
    return subprocess.check_output(["git", "tag", "--list", *args], text=True).splitlines()


def already_versioned(sha: str) -> bool:
    for tag in tags("--points-at", sha):
        match = re.fullmatch(r"v([0-9]{8})\.0\.(?:0|[1-9][0-9]*)", tag)
        if match:
            try:
                dt.datetime.strptime(match[1], "%Y%m%d")
            except ValueError:
                continue
            return True
    return False


if __name__ == "__main__":
    stamp, sha, draft_tags = sys.argv[1:]
    version = resolve(stamp, tags())
    if already_versioned(sha) or draft_is_newer(version, draft_tags.splitlines()):
        print("skip=true")
    else:
        print(f"version={version}")
        print("skip=false")
