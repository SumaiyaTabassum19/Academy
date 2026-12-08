MTNS Academy Counselling Implementation – Patch 01

This patch starts the Admin-managed counselling package model.

Included:
- New Alembic migration 0019_counseling_packages_and_modes.py
- Admin API to create/update/list counselling packages and list all packages for management
- New RBAC permissions: counseling:package:list and counseling:package:manage
- Instructor slot creation now selects an Admin-defined package, with Online/Offline mode
- Slot snapshots package name, duration, fee and currency so later package edits do not rewrite already-published slots
- Basic Admin package management page
- Public Counselling CTA points to the dashboard counselling route using NEXT_PUBLIC_DASHBOARD_URL (defaults to localhost:5173)

Apply by extracting this ZIP into the project root (C:\Projects\MTNS), preserving folders. Back up your project first.

Then run from PowerShell:
  cd C:\Projects\MTNS\mtns-academy-backend
  .\.venv\Scripts\python.exe -m alembic upgrade head
  docker restart mtns-dev-api

Frontend:
  cd C:\Projects\MTNS\mtns-academy-frontend
  npm run build

Public website environment:
  NEXT_PUBLIC_DASHBOARD_URL=http://localhost:5173

Important scope:
This is Phase 1 foundation only. It does not yet implement the public unauthenticated slot listing, Student counselling goal/note fields, counselling-specific SSLCommerz payment, refund flow, or meeting link release after approval. Those are follow-up batches. Existing course payment logic is not changed.

Verification performed in the patch preparation environment:
- Python compileall passed for changed backend module and migration.
- 38 existing counselling tests passed using a temporary uuid_utils compatibility shim because uuid_utils was not installed in this preparation environment.
- No live database migration or Docker integration test was run here.
