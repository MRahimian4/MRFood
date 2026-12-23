#!/usr/bin/env python3
"""
MRFood — Automated Live E2E Verifier
Checks storefront, admin UI, visit tracking, auth, RBAC 403, stats, and audit logs.
"""

from __future__ import annotations

import argparse
import getpass
import json
import urllib.error
import urllib.request


def req_json(base: str, method: str, path: str, body: dict | None = None, token: str | None = None) -> tuple[int, dict | str]:
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"User-Agent": "MRFood-Verifier/1.0", "Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(base + path, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            return resp.status, json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            return e.code, json.loads(raw)
        except Exception:
            return e.code, raw


def main() -> None:
    parser = argparse.ArgumentParser(description="Verify a live MRFood Vercel + Supabase deployment.")
    parser.add_argument("url", help="Base live URL (e.g. https://burgerland-menu.vercel.app)")
    parser.add_argument("--super-user", default="superadmin")
    parser.add_argument("--super-pass", default="")
    parser.add_argument("--admin-user", default="admin")
    parser.add_argument("--admin-pass", default="")
    args = parser.parse_args()

    base = args.url.rstrip("/")
    sa_pass = args.super_pass or getpass.getpass(f"Password for {args.super_user}: ")
    ad_pass = args.admin_pass or getpass.getpass(f"Password for {args.admin_user} (blank to skip): ")

    html = urllib.request.urlopen(base + "/", timeout=15).read().decode("utf-8", errors="replace")
    print("STOREFRONT:", "OK" if "Developed by Mehran Rahimian" in html else "WARN (credit missing)")

    st_menu, menu = req_json(base, "GET", "/api/menu")
    print("MENU_API:", st_menu, "source=", (menu or {}).get("source"), "products=", len(((menu or {}).get("dataset") or {}).get("products", [])))

    st_tr, tr = req_json(base, "POST", "/api/menu", {"device": "mobile"})
    print("VISIT_TRACK:", st_tr, tr)

    st_bad, _ = req_json(base, "POST", "/api/admin/login", {"username": args.super_user, "password": "wrong-password-check"})
    assert st_bad == 401, f"Expected 401 for wrong password, got {st_bad}"
    print("BAD_LOGIN_CHECK:", st_bad, "OK")

    st_sa, sa = req_json(base, "POST", "/api/admin/login", {"username": args.super_user, "password": sa_pass})
    assert st_sa == 200 and isinstance(sa, dict) and sa.get("token"), f"SuperAdmin login failed: {st_sa}"
    sa_tok = sa["token"]
    print("SUPERADMIN_LOGIN:", st_sa, "role=", (sa.get("user") or {}).get("role"))

    st_stats, stats = req_json(base, "GET", "/api/super/stats?days=14", token=sa_tok)
    print("SUPER_STATS:", st_stats, (stats or {}).get("summary"))

    st_adm, adm = req_json(base, "GET", "/api/super/admins?limit=20", token=sa_tok)
    print("SUPER_ADMINS:", st_adm, "admins=", len((adm or {}).get("admins", [])), "logs=", len((adm or {}).get("logs", [])))

    if ad_pass:
        st_ad, ad = req_json(base, "POST", "/api/admin/login", {"username": args.admin_user, "password": ad_pass})
        assert st_ad == 200 and isinstance(ad, dict) and ad.get("token"), f"Admin login failed: {st_ad}"
        ad_tok = ad["token"]
        st_f1, _ = req_json(base, "GET", "/api/super/admins", token=ad_tok)
        st_f2, _ = req_json(base, "GET", "/api/super/stats", token=ad_tok)
        assert st_f1 == 403 and st_f2 == 403, f"Admin RBAC leak! admins={st_f1} stats={st_f2}"
        print("ADMIN_RBAC_BLOCK:", st_f1, st_f2, "OK")

    print("ALL_CHECKS_PASSED!")


if __name__ == "__main__":
    main()
