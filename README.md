

\# ClinicDesk



ClinicDesk is a Django-based appointment booking application for a small clinic.



\## Technologies Used



\- Python 3.13

\- Django 5.2

\- SQLite

\- django-environ

\- Git and GitHub



\## Requirements



\- Python 3.12 or newer

\- pip

\- Git



\## Installation and Setup



\### 1. Clone the repository



```powershell

git clone https://github.com/susant123-hue/clinicdesk.git

cd clinicdesk

```



\### 2. Create a virtual environment



```powershell

python -m venv .venv

```



\### 3. Activate the virtual environment (Windows PowerShell)



```powershell

.venv\\Scripts\\Activate.ps1

```



\### 4. Install dependencies



```powershell

python -m pip install -r requirements.txt

```



\### 5. Create your environment file



Copy the example environment file:



```powershell

Copy-Item .env.example .env

```



Open `.env`:



```powershell

notepad .env

```



Generate a new Django secret key:



```powershell

python -c "from django.core.management.utils import get\_random\_secret\_key as k; print(k())"

```



Copy the generated key into `.env`, replacing the example value.



For local development, configure:



```env

SECRET\_KEY=your-generated-secret-key

DEBUG=True

ALLOWED\_HOSTS=127.0.0.1,localhost

```



\*\*Security notes:\*\*

\- Never commit `.env` to GitHub.

\- `.env.example` contains placeholder values only.

\- Use a unique, securely generated secret key.

\- Set `DEBUG=False` in production.

\- Set production environment variables securely.



\### 6. Run database migrations



```powershell

python manage.py migrate

```



\### 7. Start the development server



```powershell

python manage.py runserver

```



Open http://127.0.0.1:8000 in your browser.



\## Project Settings



\### Environment Variables



ClinicDesk uses `django-environ` to load configuration from environment variables and the local `.env` file.



The following variables are configured:



\- `SECRET\_KEY`: Django's secret key.

\- `DEBUG`: Enables or disables debug mode.

\- `ALLOWED\_HOSTS`: Specifies which hostnames can serve the application.



\### Time Zone



The project uses:



```python

TIME\_ZONE = "Asia/Kathmandu"

USE\_TZ = True

```



`Asia/Kathmandu` sets the project's default timezone to Nepal time.



`USE\_TZ = True` enables timezone-aware datetime handling. Django stores datetimes in UTC internally and converts them to the appropriate timezone when displaying them. This helps maintain consistent datetime handling across different locations.



\## Project Structure



```text

clinicdesk/

â”œâ”€â”€ accounts/

â”œâ”€â”€ clinic/

â”œâ”€â”€ config/

â”œâ”€â”€ .env.example

â”œâ”€â”€ .gitignore

â”œâ”€â”€ manage.py

â””â”€â”€ requirements.txt

```



\## Project Purpose



This project is developed as part of a Django developer internship.
All practice data must be fictional.

## PostgreSQL Development Database

ClinicDesk uses PostgreSQL 17 through Docker Compose.

### 1. Configure environment variables

If `.env` does not exist, create it:

    Copy-Item .env.example .env

Configure the following variables in `.env` using your own local credentials:

    POSTGRES_DB=clinicdesk
    POSTGRES_USER=clinicdesk
    POSTGRES_PASSWORD=your-local-password
    DATABASE_URL=postgresql://clinicdesk:your-local-password@127.0.0.1:5432/clinicdesk

Use matching credentials in both PostgreSQL and DATABASE_URL.

Never commit `.env` or expose its secrets.

### 2. Start PostgreSQL

    docker compose up -d
    docker compose ps

Wait until the database status is healthy.

### 3. Install dependencies

    python -m pip install -r requirements-dev.txt

### 4. Apply migrations

    python manage.py migrate

### 5. Run automated tests

    pytest

The test suite uses PostgreSQL through DATABASE_URL.

### 6. Inspect the custom user table

    docker compose exec -T db psql -U clinicdesk -d clinicdesk --pset=pager=off -c "\d accounts_user"

The case-insensitive unique email index is:

    accounts_user_email_ci_unique UNIQUE, btree (lower(email::text))

### 7. Test the health endpoint

Start the development server:

    python manage.py runserver

Open http://127.0.0.1:8000/healthz/

A successful database connection returns HTTP 200:

    {"status": "ok"}

A database failure returns HTTP 503:

    {"status": "error"}

The endpoint does not expose exception details and disables response caching.

### 8. Stop PostgreSQL

Stop containers while preserving database data:

    docker compose down

To also delete the local database volume:

    docker compose down -v

Warning: Removing the volume permanently deletes the local PostgreSQL data.
