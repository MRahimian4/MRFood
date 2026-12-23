---
name: mrfood-factory
description: Autonomous end-to-end MRFood restaurant digital QR menu generator. Whenever Mehran gives a Snappfood restaurant link (and optional name), automatically extract the menu/reviews/images, scaffold the site from the MRFood master template, create the GitHub repo & push, set up Supabase (schema + explicit GRANTs + superadmin/admin accounts), deploy to Vercel (3 Serverless Functions, Legacy JWT env vars), seed the live menu, generate final QR posters (SVG/PNG), and run full E2E verification with zero manual work for Mehran.
---

# MRFood Autonomous Factory Workflow

When Mehran supplies a Snappfood restaurant URL (e.g. `https://snappfood.ir/restaurant/menu/...-r-XXXXXX`) and project name:

## Pipeline (Execute End-to-End Automatically)

1. **Scaffold & Extract (Iran IP / Local)**:
   ```powershell
   cd "D:\Py Codes\MRFood"
   python scripts/create_restaurant_site.py "<SNAPPFOOD_URL>" --name "<ProjectName>"
   ```
   - Extracts categories, unique products (BASE prices only — no Snappfood discounts), logo, cover, food images, address, lat/lng, rating & comments.
   - Clones `template/` (already hardened: 3 Vercel Serverless Functions, `logAction` param fix, `RLS`, explicit `GRANT`s, daily visit stats, full edit diff history, username-only login, footer credit `Developed by Mehran Rahimian · +989124147247`).

2. **Create Public GitHub Repo & Push**:
   ```powershell
   python scripts/deploy_github.py --dir "D:\Py Codes\<ProjectName>" --repo "<slug>-menu"
   ```

3. **Provision Supabase (Browser Subagent if Management API token absent)**:
   - Create a new project in `MR.Organization` (region: `Europe`, `Enable Data API`: ON, `Enable RLS on new tables automatically`: ON, `Grant API access automatically`: OFF — handled by explicit `GRANT`s in `schema.sql`).
   - Run `template/supabase/schema.sql` in SQL Editor (creates `tordfit_menu`, `tordfit_admins`, `tordfit_audit_log`, `tordfit_menu_visits`, `increment_menu_visit`, storage bucket `tordfit-images`, and all explicit `GRANT`s).
   - Create `superadmin` and `admin` in `Authentication -> Users` (Auto Confirm ON) and insert rows into `public.tordfit_admins`.

4. **Deploy to Vercel (Browser Subagent)**:
   - Import `<owner>/<slug>-menu` on `https://vercel.com/new`.
   - Set **Legacy JWT** keys + URL + bucket in Environment Variables (`Production` & `Preview`):
     - `SUPABASE_URL`
     - `SUPABASE_ANON_KEY` (unmasked Legacy JWT `anon` key)
     - `SUPABASE_SERVICE_ROLE_KEY` (unmasked Legacy JWT `service_role` key)
     - `SUPABASE_STORAGE_BUCKET=tordfit-images`
   - Deploy and confirm `Ready` (pause only if Vercel asks Mehran for `2FA` code).

5. **Seed Live Menu & Verify End-to-End**:
   - Seed `tordfit_menu` via authenticated `POST /api/admin/save-menu` using `superadmin`.
   - Run:
     ```powershell
     python scripts/verify_live_site.py "https://<slug>-menu.vercel.app"
     ```
   - Confirm: storefront credit, `source=supabase`, `VISIT_TRACK: 200`, `BAD_LOGIN: 401`, `SUPERADMIN_LOGIN: 200`, `SUPER_STATS: 200`, `SUPER_ADMINS: 200` with non-zero logs, and `ADMIN_RBAC_BLOCK: 403 403`.

6. **Generate Final QR Posters & Push**:
   ```powershell
   python scripts/generate_qr_posters.py --dir "D:\Py Codes\<ProjectName>" --url "https://<slug>-menu.vercel.app/" --name-fa "<PersianName>" --brand-en "<EnglishName>" --tagline "<Tagline>"
   ```
   - Update `qrUrl` in `data/menu-data.json` and `data/menu-data.js`, commit, and push.

## Security Rules
- NEVER leak or print `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_ANON_KEY`, or user passwords in chat or Git.
- NEVER exceed 3 Vercel Serverless Functions (`api/menu.js`, `api/admin/[action].js`, `api/super/[action].js`).
- Keep Snappfood reviews sync (`sync_snappfood_reviews.py --push-live`) strictly Super Admin + local Iran IP only.
