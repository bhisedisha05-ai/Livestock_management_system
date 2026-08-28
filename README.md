# SIH-2026007

## Project Setup & Run Guide

This project uses **Python, FastAPI, SQLAlchemy, and Uvicorn**, HTML , JS , CSS 

---

## 1. Prerequisites

Check Python:

```powershell
python --version
```

Check pip:

```powershell
pip --version
```

---

## 2. Create Virtual Environment

Create a Python virtual environment:

```powershell
python -m venv .venv
```
disha bhise
nikhil sutar

---

## 3. Activate Virtual Environment

### Windows PowerShell

```powershell
.\.venv\Scripts\Activate.ps1
```

After activation, you should see:

```text
(.venv)
```

at the beginning of your terminal.

### If PowerShell blocks activation

Run:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Then activate again:

```powershell
.\.venv\Scripts\Activate.ps1
```

---

## 4. Install Dependencies

If `requirements.txt' exists:

```powershell
pip install -r requirements.txt
```

If the project uses `uv`, install dependencies with:

```powershell
uv sync
```

Then activate the virtual environment if required:

```powershell
.\.venv\Scripts\Activate.ps1
```

---

## 5. Environment Variables

Create a `.env` file in the project root if the project requires environment variables.

Example:

```env
DATABASE_URL=your_database_url
SECRET_KEY=your_secret_key
```

> Do not commit `.env` to GitHub if it contains passwords, API keys, database credentials, or other secrets.

Add this to `.gitignore`:

```gitignore
.env
.venv/
__pycache__/
*.pyc
```

---

## 6. Run the FastAPI Server

From the project root directory, run:

```powershell
uvicorn main:app --reload
```

You should see something similar to:

```text
INFO:     Uvicorn running on http://127.0.0.1:8000
```

---

## 7. Open the Application

Open:

```text
http://127.0.0.1:8000
```

---

## 8. FastAPI Swagger Documentation

FastAPI automatically provides interactive API documentation.

### Swagger UI

```text
http://127.0.0.1:8000/docs
```

### ReDoc

```text
http://127.0.0.1:8000/redoc
```

---

## 12. Common Commands

### Activate virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### Install dependencies

```powershell
pip install -r requirements.txt
```

### Start server

```powershell
uvicorn main:app --reload
```

### Stop server

Press:

```text
CTRL + C
```

---

## 13. Troubleshooting

### `ModuleNotFoundError`

Make sure the virtual environment is activated:

```powershell
.\.venv\Scripts\Activate.ps1
```

Then install dependencies:

```powershell
pip install -r requirements.txt
```

---

### Uvicorn import error

Use:

```powershell
uvicorn main:app --reload
```

Make sure `main.py` contains:

```python
app = FastAPI()
```

---

## Quick Start

For an already configured project, the minimum commands are:

```powershell
cd SIH-2026007
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn main:app --reload
```

Then visit:

```text
http://127.0.0.1:8000/docs
```
