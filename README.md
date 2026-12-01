# ClientSync — Client Portal & Project Management (`PY-CRM-005`)

A full-stack **Client Portal & Project Management** web application built with **Django**, **Django REST Framework**, **MySQL 8.x / SQLite**, **Bootstrap 5**, and **ReportLab PDF export**.

## Key Features
- **Project Management**: Full CRUD with auto-generated project codes (`PRJ-YYYY-NNN`), budgets, timelines, priorities, and team member assignment.
- **Milestone Tracking & Progress Calculation**: Track project milestones and completion percentages; overall project progress is dynamically computed from milestones (or tasks).
- **Task Management**: Kanban board and table list views, task assignment, deadlines, priority levels, and AJAX status switching.
- **Document Sharing**: Upload versioned project documents with categories, client-visibility toggles, and secure download endpoints.
- **Client Communication**: Threaded project discussion boards with file attachments and internal team-only note visibility.
- **Client Invoicing & PDF Export**: Generate multi-line-item invoices with tax calculation, status tracking (`Draft`, `Sent`, `Paid`, `Overdue`, `Cancelled`), and downloadable ReportLab PDF invoices.
- **Time Tracking & Reporting**: Log billable/non-billable hours per project/task, view analytics breakdowns, and export CSV reports.
- **REST API & Admin Import/Export**: DRF endpoints under `/api/` and `django-import-export` integration in `/admin/`.
  

## Quick Start (Visual studio code)

### 1. Clone the repository

```bash
git clone https://github.com/Subiramaniofficial78/clientsync-portal.git
cd clientsync-portal
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the virtual environment

```
.\.venv\Scripts\Activate.ps1
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Run database migrations

```bash
python manage.py migrate
```

### 6. Load demo data

```bash
python manage.py seed_demo_data
```

### 7. Start the development server

```bash
python manage.py runserver
```

Open your browser:

http://127.0.0.1:8000/


### Demo Accounts (from `seed_demo_data`)
| Role | Username | Password |
| :--- | :--- | :--- |
| Administrator | `admin` | `Admin@123` |
| Project Manager | `manager` | `Manager@123` |
| Team Member | `developer` | `Dev@123` |
| Client | `acme_client` | `Client@123` |

## MySQL 8.x Configuration
1. Run `mysql_setup.sql` in MySQL:
   ```sql
   SOURCE mysql_setup.sql;
   ```
2. Copy `.env.example` to `.env` and set `DB_ENGINE=mysql` with your MySQL credentials (`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT`).
3. Run `python manage.py migrate`.

## Testing & Static Files (Production Prep)
```powershell
python manage.py test
python manage.py collectstatic --noinput
```
