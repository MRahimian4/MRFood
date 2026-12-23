#!/usr/bin/env python3
"""
MRFood — Automated GitHub Repository Creator & Initial Pusher
Uses existing Windows git credential helper (never prints or stores any token).

Usage:
  python scripts/deploy_github.py --dir "D:\\Py Codes\\BurgerLand" --repo "burgerland-menu"
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import urllib.error
import urllib.request


def get_github_token() -> str:
    p = subprocess.run(
        ["git", "credential", "fill"],
        input="protocol=https\nhost=github.com\n",
        text=True,
        capture_output=True,
        check=True,
    )
    creds = dict(line.split("=", 1) for line in p.stdout.splitlines() if "=" in line)
    token = creds.get("password", "").strip()
    if not token:
        raise RuntimeError("No GitHub credential found in git credential manager.")
    return token


def gh_api(token: str, method: str, path: str, body: dict | None = None) -> tuple[int, dict]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(
        f"https://api.github.com{path}",
        data=data,
        headers={
            "Authorization": f"token {token}",
            "Accept": "application/vnd.github+json",
            "User-Agent": "MRFood-Factory",
            "Content-Type": "application/json",
        },
        method=method,
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8")
        return e.code, (json.loads(raw) if raw else {})


def deploy_repo(project_dir: str, repo_name: str, private: bool = False) -> str:
    token = get_github_token()
    st_u, user = gh_api(token, "GET", "/user")
    if st_u != 200 or not user.get("login"):
        raise RuntimeError(f"GitHub auth check failed ({st_u})")
    owner = user["login"]

    st_r, repo_data = gh_api(token, "GET", f"/repos/{owner}/{repo_name}")
    if st_r != 200:
        st_c, created = gh_api(
            token,
            "POST",
            "/user/repos",
            {
                "name": repo_name,
                "description": f"{repo_name} — Built with MRFood Digital QR Menu Factory",
                "private": private,
                "auto_init": False,
            },
        )
        if st_c not in (200, 201):
            raise RuntimeError(f"Failed creating GitHub repo: {st_c} {created}")
        repo_url = created["clone_url"]
        html_url = created["html_url"]
    else:
        repo_url = repo_data["clone_url"]
        html_url = repo_data["html_url"]

    def run(cmd: list[str]) -> None:
        subprocess.run(cmd, cwd=project_dir, check=True)

    if not os.path.exists(os.path.join(project_dir, ".git")):
        run(["git", "init", "-b", "main"])
    remotes = subprocess.run(["git", "remote"], cwd=project_dir, text=True, capture_output=True).stdout.splitlines()
    if "origin" not in remotes:
        run(["git", "remote", "add", "origin", repo_url])
    run(["git", "add", "-A"])
    # Safety guard: ensure .env* and admin-auth are never committed
    staged = subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=project_dir, text=True, capture_output=True).stdout.splitlines()
    forbidden = [f for f in staged if "admin-auth" in f or f.endswith(".env") or f.endswith(".env.local")]
    if forbidden:
        raise RuntimeError(f"ABORT: forbidden secret file staged: {forbidden}")
    status = subprocess.run(["git", "status", "--porcelain"], cwd=project_dir, text=True, capture_output=True).stdout.strip()
    if status:
        run(["git", "commit", "-m", f"Initial commit: {repo_name} (MRFood Factory)"])
    run(["git", "push", "-u", "origin", "main"])
    print(f"GITHUB_OK: {html_url}")
    return html_url


def main() -> None:
    parser = argparse.ArgumentParser(description="Create GitHub repo and push a generated MRFood site.")
    parser.add_argument("--dir", required=True, help="Project directory path")
    parser.add_argument("--repo", required=True, help="GitHub repository name")
    parser.add_argument("--private", action="store_true", help="Create private repo")
    args = parser.parse_args()
    deploy_repo(args.dir, args.repo, private=args.private)


if __name__ == "__main__":
    main()
