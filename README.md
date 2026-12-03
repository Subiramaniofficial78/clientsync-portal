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

## 📱 Run Project on Mobile

### Step 1: Connect to the Same Wi-Fi
- Connect your PC and mobile phone to the same Wi-Fi network.

### Step 2: Open the Project Folder

Open PowerShell in the project directory:

```powershell
cd clientsync-portal
```

### Step 3: Configure Django Allowed Hosts

Set your PC's IPv4 address in the allowed hosts:

```powershell
$env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1,YOUR_PC_IP"
```

Replace `YOUR_PC_IP` with your PC's actual IPv4 address.

Example:

```powershell
$env:DJANGO_ALLOWED_HOSTS = "localhost,127.0.0.1,10.117.55.187"
```

### Step 4: Start the Django Development Server

```powershell
.\.venv\Scripts\python.exe manage.py runserver 0.0.0.0:8000
```

### Step 5: Open on Mobile

Find your PC's IPv4 address using:

```powershell
ipconfig
```

Open Chrome on your mobile phone and enter:

```text
http://YOUR_PC_IP:8000
```

Example:

```text
http://10.117.55.187:8000
```

Your ClientSync Portal will now be accessible on your mobile browser.

**Note:**
- PC and mobile must be connected to the same Wi-Fi network.
- Keep the Django development server running on your PC.
- If the page does not load, allow Python through Windows Firewall on your private network.
- This setup is intended for local testing only. Do not expose Django's development server directly to the internet.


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
## Live Demo

**Live Website:** https://subiramani.pythonanywhere.com

**Hosting Platform:** PythonAnywhere

**Deployment Status:** Successfully Deployed

**GitHub Repository:** https://github.com/Subiramaniofficial78/clientsync-portal
