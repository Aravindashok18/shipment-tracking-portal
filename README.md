# ShipTrack: Shipment Tracking Portal

A courier portal where customers book shipments and follow each consignment through six stages on a live timeline. Branch staff record progress at their own branch, and admins manage branches and user roles.

**Stack:** React 19 (Vite) · Django 4.2 · Django REST Framework · PostgreSQL · JWT (SimpleJWT)

---

## Features

- **Booking.** Customers pick origin and destination branches, a service level (Standard or Express) and add up to 20 items. The API calculates the total weight, charge and expected delivery date, and returns a tracking number such as `SP2609A1B2C3`.
- **Six-stage timeline.** Booked → Picked up → In transit → Reached destination branch → Out for delivery → Delivered. Each stage records the time, branch, staff member and an optional note.
- **Live updates.** The dashboard, shipment detail and public tracking pages poll every 15 seconds while the tab is visible and show when they last refreshed.
- **Public tracking.** Anyone can check a tracking number at `/track` without logging in. The response leaves out names, phone numbers and addresses and is rate-limited.
- **Role-based access** for three roles:

  | Role     | Can do                                                                                                   |
  |----------|----------------------------------------------------------------------------------------------------------|
  | Customer | Register, book shipments, see only their own shipments                                                   |
  | Staff    | See shipments leaving from or arriving at their branch; record only the stages that happen at their branch |
  | Admin    | See everything, manage branches, promote users to staff or admin, record any stage                       |

- **Status rules on the server.** Stages can't be skipped or reversed. *Picked up* and *In transit* can only be recorded by origin-branch staff, and the last three stages only by destination-branch staff. The update locks the shipment row (`select_for_update`) so two people can't record the same stage at once.

## Data model: 5 PostgreSQL tables

```
users            custom user (email login) + role + branch (for staff)
branches         code, name, city, address, phone, is_active
shipments        tracking number, customer, origin/destination branch, sender & receiver,
                 service, status, weight, charge, expected delivery
shipment_items   description, quantity, weight per item
status_history   one row per stage reached: status, branch, note, updated_by, timestamp
```

`status_history` has a unique constraint on `(shipment, status)`, and `shipments` is indexed on `(origin_branch, status)` and `(destination_branch, status)` for the staff dashboard filters.

## Dashboard query optimisation

The dashboard returns stage counts and the ten most recent shipments, each with its customer, both branches, item count and latest status update.

Written the straightforward way, every row lazily loads its customer, both branches, its items and its history. On the demo data that came to **79 queries** per request. The current version runs **4**, however many shipments there are:

| # | Query                                                                                        |
|---|----------------------------------------------------------------------------------------------|
| 1 | Load the authenticated user from the JWT                                                     |
| 2 | One `aggregate()` with a filtered `Count` per stage                                          |
| 3 | Shipments with `select_related("customer", "origin_branch", "destination_branch")` and `annotate(item_count=Count("items"))` |
| 4 | `prefetch_related(Prefetch("history", queryset=StatusUpdate.objects.select_related("branch", "updated_by")))` |

This is enforced by `test_dashboard_uses_four_queries` and `test_query_count_does_not_grow_with_data` (`assertNumQueries(4)`). You can compare both versions yourself:

```bash
python manage.py seed_demo
python manage.py dashboard_queries
# Lazy loading:                      79 queries
# select_related + prefetch_related: 4 queries
```

## REST API: 15 endpoints

All endpoints are under `/api/`. Everything except register, login, refresh and public tracking needs an `Authorization: Bearer <access token>` header.

| #  | Method | Endpoint                       | Access            | Description                                    |
|----|--------|--------------------------------|-------------------|------------------------------------------------|
| 1  | POST   | `/auth/register/`              | Public            | Create a customer account, returns JWTs        |
| 2  | POST   | `/auth/login/`                 | Public            | Email + password → access & refresh tokens     |
| 3  | POST   | `/auth/refresh/`               | Public            | New access token from a refresh token          |
| 4  | GET    | `/auth/me/`                    | Signed in         | Current user                                   |
| 5  | GET    | `/users/?role=`                | Admin             | List users                                     |
| 6  | PATCH  | `/users/{id}/`                 | Admin             | Change role, branch or active flag             |
| 7  | GET    | `/branches/`                   | Signed in         | List branches (inactive ones hidden from non-admins) |
| 8  | POST   | `/branches/`                   | Admin             | Create a branch                                |
| 9  | PATCH  | `/branches/{id}/`              | Admin             | Update or deactivate a branch                  |
| 10 | GET    | `/shipments/`                  | Signed in         | Shipments visible to the caller, with `status`, `search`, `direction` filters and pagination |
| 11 | POST   | `/shipments/`                  | Customer          | Book a shipment                                |
| 12 | GET    | `/shipments/{id}/`             | Signed in         | Full details, items and timeline               |
| 13 | POST   | `/shipments/{id}/status/`      | Staff / Admin     | Advance to the next stage                      |
| 14 | GET    | `/track/{tracking_number}/`    | Public            | Public timeline, no personal details           |
| 15 | GET    | `/dashboard/`                  | Signed in         | Stage counts + recent shipments (4 queries)    |

Login returns the user along with the tokens. The access token also carries `role` and `name` claims:

```json
{
  "user": { "id": 3, "email": "staff.chn@shipment.dev", "role": "STAFF", "branch": { "code": "CHN", ... } },
  "tokens": { "access": "eyJ...", "refresh": "eyJ..." }
}
```

On the front end, an Axios interceptor catches a `401`, swaps the refresh token for a new access token once (concurrent requests share the same refresh call), and then replays the original request.

## Running locally

### 1. Database

```bash
docker compose up -d          # PostgreSQL 16 on localhost:5432
```

### 2. Backend

```bash
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python manage.py migrate
python manage.py seed_demo    # optional demo data
python manage.py runserver    # http://localhost:8000
```

`seed_demo` creates 5 branches, 30 shipments spread across every stage, and these logins:

| Role     | Email                                    | Password       |
|----------|------------------------------------------|----------------|
| Admin    | `admin@shipment.dev`                     | `Admin@12345`  |
| Staff    | `staff.chn@shipment.dev` (one per branch: chn, blr, mum, del, hyd) | `Staff@12345`  |
| Customer | `priya@example.com`, `rahul@example.com` | `Customer@123` |

### 3. Frontend

```bash
cd frontend
npm install
npm run dev                   # http://localhost:5173, /api is proxied to :8000
```

### Tests

```bash
cd backend
python manage.py test
```

There are 44 API tests covering registration and login, role permissions, booking validation, shipment visibility per role, the stage-by-stage status rules, public tracking and the dashboard query count. To run them on a machine without PostgreSQL, set `USE_SQLITE=1`:

```bash
USE_SQLITE=1 python manage.py test
```

## Project structure

```
backend/
  config/            settings, root URLs, test helpers
  accounts/          custom User model, JWT login/register, role permissions, admin user management
  branches/          Branch model and endpoints
  shipments/
    models.py        Shipment, ShipmentItem, StatusUpdate, status flow and pricing
    services.py      role-based querysets, dashboard queries, status transition rules
    serializers.py   list/detail/create/public serializers
    views.py         API views
    management/      seed_demo and dashboard_queries commands
frontend/
  src/api/           Axios client with token refresh
  src/context/       Auth context
  src/components/    Navbar, StatusTimeline, StageProgress, LiveIndicator, ProtectedRoute
  src/pages/         Dashboard, Shipments, BookShipment, ShipmentDetail, Track, admin/*
```
