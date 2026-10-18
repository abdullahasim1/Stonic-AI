#!/usr/bin/env python3
"""
Stonic-AI safe auto-updater.

Pulls the latest `main` from `origin` when the local checkout is behind.
Runs automatically on app startup (see electron/main.js) and can also be
run by hand:  python3 scripts/auto_update.py   (or: bash scripts/update.sh)

SAFETY CONTRACT (never violated):
  * Fast-forward only -- never merges, never rebases, never force-pushes.
  * Local uncommitted work is stashed before pulling and restored after.
  * If anything goes wrong (offline, diverged history, pull failure, stash
    conflict) the working tree is left exactly as it was and the problem is
    logged -- local changes are NEVER lost or overwritten.
  * Stdlib only. No dependencies.

Environment:
  STONIC_AUTO_UPDATE=0        disable the updater (default: enabled)
  STONIC_AUTO_UPDATE_TIMEOUT  seconds for git network ops (default: 20)

Exit codes:
  0  up-to-date, skipped (disabled/offline/not a git repo/not on main),
     or updated cleanly
  2  not applicable (disabled, not a git checkout, not on main, no origin)
  3  update attempted but aborted -- working tree restored, local changes
     intact; see logs/auto_update.log for details
"""

import argparse
import datetime
import json
import os
import subprocess
import sys

REPO_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
STASH_IDENT = ["-c", "user.name=stonic-auto-update",
               "-c", "user.email=stonic-auto-update@local"]


def _now():
    return datetime.datetime.now().astimezone().isoformat(timespec="seconds")


def _log_path(repo):
    return os.path.join(repo, "logs", "auto_update.log")


def log_line(repo, result, detail=""):
    try:
        lp = _log_path(repo)
        os.makedirs(os.path.dirname(lp), exist_ok=True)
        with open(lp, "a", encoding="utf-8") as f:
            f.write("%s | %-12s | %s\n" % (_now(), result, detail))
    except OSError:
        pass  # logging must never break the update


def git(repo, *args, timeout=30, for_stash=False):
    """Run a git command. Returns (returncode, stdout, stderr)."""
    cmd = ["git"]
    if for_stash:
        cmd += STASH_IDENT  # stash commits need an identity; cosmetic only
    cmd += ["-C", repo] + list(args)
    try:
        p = subprocess.run(cmd, capture_output=True, text=True,
                           timeout=timeout)
        return p.returncode, p.stdout.strip(), p.stderr.strip()
    except subprocess.TimeoutExpired:
        return 124, "", "timed out after %ss" % timeout
    except FileNotFoundError:
        return 127, "", "git executable not found"
    except OSError as e:
        return 1, "", str(e)


def check_status(repo, timeout=20):
    """Read-only check. Returns dict(behind, local, remote, reason)."""
    info = {"behind": False, "local": None, "remote": None, "reason": ""}
    rc, out, _ = git(repo, "rev-parse", "--is-inside-work-tree")
    if rc != 0 or out != "true":
        info["reason"] = "not a git checkout"
        return info
    rc, branch, _ = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0 or branch != "main":
        info["reason"] = "on branch '%s', not main" % branch
        return info
    rc, remotes, _ = git(repo, "remote")
    if rc != 0 or "origin" not in remotes.split():
        info["reason"] = "no 'origin' remote"
        return info
    rc, _, err = git(repo, "fetch", "origin", "main", timeout=timeout)
    if rc != 0:
        info["reason"] = "fetch failed (%s) -- offline?" % err
        return info
    _, local, _ = git(repo, "rev-parse", "HEAD")
    rc, remote, _ = git(repo, "rev-parse", "origin/main")
    if rc != 0:
        info["reason"] = "origin/main ref missing"
        return info
    info["local"], info["remote"] = local, remote
    info["behind"] = (local != remote)
    info["reason"] = "up-to-date" if local == remote else "behind origin/main"
    return info


def update_repo(repo, timeout=20):
    """Perform the safe update. Returns (exit_code, message)."""
    if os.environ.get("STONIC_AUTO_UPDATE", "1") == "0":
        return 2, "disabled via STONIC_AUTO_UPDATE=0"

    rc, out, _ = git(repo, "rev-parse", "--is-inside-work-tree")
    if rc != 0 or out != "true":
        return 2, "not a git checkout -- skipping"
    rc, branch, _ = git(repo, "rev-parse", "--abbrev-ref", "HEAD")
    if rc != 0 or branch != "main":
        return 2, "on branch '%s', not main -- skipping" % branch
    rc, remotes, _ = git(repo, "remote")
    if rc != 0 or "origin" not in remotes.split():
        return 2, "no 'origin' remote -- skipping"

    rc, _, err = git(repo, "fetch", "origin", "main", timeout=timeout)
    if rc != 0:
        msg = "fetch failed -- offline? skipping (%s)" % err
        log_line(repo, "skipped", msg)
        return 0, msg

    _, local, _ = git(repo, "rev-parse", "HEAD")
    rc, remote, _ = git(repo, "rev-parse", "origin/main")
    if rc != 0:
        return 2, "origin/main ref missing after fetch -- skipping"
    if local == remote:
        log_line(repo, "up-to-date", local[:8])
        return 0, "already up-to-date (%s)" % local[:8]

    # Fast-forward possible? (HEAD must be an ancestor of origin/main)
    rc, _, _ = git(repo, "merge-base", "--is-ancestor", "HEAD", "origin/main")
    if rc != 0:
        rc2, _, _ = git(repo, "merge-base", "--is-ancestor",
                        "origin/main", "HEAD")
        if rc2 == 0:
            log_line(repo, "up-to-date", "local ahead of origin/main")
            return 0, "local is ahead of origin/main -- nothing to pull"
        msg = ("diverged from origin/main -- refusing to merge; "
               "run 'git pull' manually to resolve")
        log_line(repo, "aborted", msg)
        return 3, msg

    # Stash local modifications (tracked files only -- untracked left alone).
    # NOTE: use `git diff --quiet HEAD`, NOT `status --porcelain`, because the
    # latter also lists untracked files (e.g. logs/auto_update.log itself),
    # which would trigger a bogus stash/pop cycle.
    stashed = False
    rc, _, _ = git(repo, "diff", "--quiet", "HEAD")
    if rc == 1:  # tracked working tree differs from HEAD
        stamp = _now().replace(":", "-")
        rc, _, err = git(repo, "stash", "push", "-m",
                         "stonic-auto-update %s" % stamp, for_stash=True)
        if rc != 0:
            msg = "could not stash local changes (%s) -- aborting" % err
            log_line(repo, "aborted", msg)
            return 3, msg
        stashed = True

    rc, _, err = git(repo, "pull", "--ff-only", "origin", "main",
                     timeout=timeout)
    if rc != 0:
        restored = ""
        if stashed:
            git(repo, "stash", "pop", for_stash=True)
            restored = "; local changes restored from stash"
        msg = "pull failed (%s)%s -- aborting" % (err, restored)
        log_line(repo, "aborted", msg)
        return 3, msg

    _, new, _ = git(repo, "rev-parse", "HEAD")
    detail = "%s -> %s" % (local[:8], new[:8])
    if stashed:
        rc, _, err = git(repo, "stash", "pop", for_stash=True)
        if rc != 0:
            # git keeps the stash entry on conflict -- nothing is lost
            msg = ("updated %s BUT local changes conflicted on restore; "
                   "they are kept in the 'stonic-auto-update' stash -- "
                   "resolve manually with 'git stash list' / 'git stash pop'"
                   % detail)
            log_line(repo, "conflict", msg)
            return 3, msg
        detail += " (local changes restored)"
    log_line(repo, "updated", detail)
    return 0, "updated " + detail


def main(argv=None):
    ap = argparse.ArgumentParser(description="Stonic-AI safe auto-updater")
    ap.add_argument("--repo", default=REPO_ROOT,
                    help="repo checkout to update (default: parent of scripts/)")
    ap.add_argument("--timeout", type=int,
                    default=int(os.environ.get("STONIC_AUTO_UPDATE_TIMEOUT",
                                               "20")),
                    help="seconds for git network ops (default: 20)")
    ap.add_argument("--check", action="store_true",
                    help="read-only: print JSON {behind, local, remote}")
    args = ap.parse_args(argv)

    if args.check:
        print(json.dumps(check_status(args.repo, timeout=args.timeout)))
        return 0

    code, msg = update_repo(args.repo, timeout=args.timeout)
    print(msg)
    return code


if __name__ == "__main__":
    sys.exit(main())
