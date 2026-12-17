# SmartTask – Smart To-Do Management System

A secure, multi-user task management web application built with Django and Bootstrap 5. Users register, log in and manage their own tasks with categories, priorities, deadlines, search, filters and a progress dashboard.

![Dashboard](docs/screenshots/dashboard.png)

## Screenshots

![My Tasks](docs/screenshots/tasks.png)
![Categories](docs/screenshots/categories.png)
![Login](docs/screenshots/login.png)

<img src="docs/screenshots/mobile.png" alt="Mobile view" width="300">

## Features

- **Authentication:** registration, login, logout, password change, hashed passwords, session management
- **Task management:** create, view, edit, delete and complete tasks, with a delete confirmation dialog
- **Task fields:** title, description, category, priority (High/Medium/Low), status (Pending/In Progress/Completed), due date and optional due time
- **Categories:** six defaults (Personal, Education, Work, Shopping, Health, Other) plus custom categories
- **Dashboard:** total, completed, pending and overdue counts, completion progress, today's, upcoming and recent tasks, and quick add
- **Views:** All Tasks, Today, Upcoming, Completed, Categories, Settings
- **Search and filters:** search by title; filter by priority, status, category and due date; sort by newest, oldest, priority or due date
- **Responsive UI:** sidebar becomes a slide-out menu on phones and tablets
- **Feedback:** success and error messages, empty states and form validation

## Tech stack

| Layer | Technology |
|---|---|
| Backend | Python 3, Django |
| Frontend | HTML5, CSS3, Bootstrap 5, JavaScript, Bootstrap Icons |
| Database | SQLite (development), PostgreSQL-ready (production) |
| Production | Gunicorn, WhiteNoise |
| Tools | Git, GitHub, VS Code |

## Security

- Every task and category query is filtered by the logged-in user, so users cannot reach each other's data by editing URLs or form values (other users' records return 404)
- Category choices on the task form are limited to the user's own categories
- CSRF protection on all forms; delete and toggle actions accept POST only
- Open-redirect protection on the `next` parameter
- Secrets are read from environment variables and never committed
- Production settings enable secure cookies, HTTPS redirect and HSTS when `DEBUG=False`

## Getting started (Windows)

**Prerequisites:** Python 3.10+, Git

```bash
git clone https://github.com/dileepkumar-gith/smarttask.git
cd smarttask
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt
```

Create a `.env` file in the project root:

```
SECRET_KEY=your-long-random-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

Generate a key with:

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Then set up the database and start the server:

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000/ and register an account.

## Running the tests

```bash
python manage.py test
```

The suite has 33 tests covering authentication, task CRUD, completion, search, filters, sorting, categories, due-date handling, dashboard statistics and user data isolation.

## Project structure

```
smarttask/
├── manage.py
├── requirements.txt
├── .env.example
├── config/          # settings, root URLs, WSGI/ASGI
├── accounts/        # registration, login, profile, password change
├── tasks/           # Task and Category models, forms, views, URLs
├── templates/       # base layouts, partials, page templates
├── static/          # CSS and JavaScript
└── docs/screenshots/
```

## Configuration

| Variable | Purpose |
|---|---|
| `SECRET_KEY` | Django signing key (keep private) |
| `DEBUG` | `True` locally, `False` in production |
| `ALLOWED_HOSTS` | Comma-separated hostnames |
| `CSRF_TRUSTED_ORIGINS` | Comma-separated HTTPS origins (production) |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | PostgreSQL settings. Leave `DB_NAME` empty to use SQLite |

## Deployment

The app is production-ready (Gunicorn, WhiteNoise, PostgreSQL support, secure settings) but is not yet deployed. A cloud deployment is planned for a later phase.

## Roadmap

- Deploy to AWS
- Task reminders and notifications
- Calendar view
- Dark mode

## Author

Built by [dileepkumar-gith](https://github.com/dileepkumar-gith) as a full-stack portfolio project.