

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
