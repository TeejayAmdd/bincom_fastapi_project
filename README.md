# Bincom Election Results — FastAPI

Implementation of the three questions in the supplied Bincom programming test.

## Prerequisites
- Python 3.10+ (Python 3.12 recommended)
- XAMPP or another MySQL server
- VS Code

## 1. Import the supplied SQL database
1. Start MySQL in XAMPP.
2. Open `http://localhost/phpmyadmin`.
3. Create database `bincomphptest`.
4. Select it → Import → select `bincom_test.sql` → Go.
5. Confirm tables such as `polling_unit`, `lga`, `ward`, `party`, and `announced_pu_results` exist.

If your SQL dump contains `CREATE DATABASE`/`USE` statements, importing while the database is selected is fine.

## 2. Open the project in VS Code
Extract this ZIP, open the `bincom_fastapi_project` folder, then place the original `bincom_test.sql` nearby if needed for importing.

## 3. Create a virtual environment (PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```
If PowerShell blocks activation, run:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 4. Configure database credentials
Copy `.env.example` to `.env`. Set your MySQL username/password and database:
```env
DB_HOST=127.0.0.1
DB_PORT=3306
DB_NAME=bincomphptest
DB_USER=root
DB_PASSWORD=
```
Use the actual password if your MySQL root account has one.

## 5. Run FastAPI
In the activated terminal:
```powershell
uvicorn main:app --reload
```
Open:
- Homepage: http://127.0.0.1:8000
- Question 1: http://127.0.0.1:8000/question1
- Question 2: http://127.0.0.1:8000/question2
- Question 3: http://127.0.0.1:8000/question3
- API documentation: http://127.0.0.1:8000/docs

## Test requirements implemented
- Q1 joins polling-unit records to `announced_pu_results`.
- Q2 sums `announced_pu_results` for polling units in the selected LGA; it does **not** read `announced_lga_results`.
- Q3 inserts a polling unit and party results in one transaction, using the parties in the `party` table.
- Pages restrict listed LGAs/polling units to `state_id = 25` as specified in the prompt.

## Notes
- SQL statements use parameter binding.
- This is a local test project, not production election software.
- On a DB error, inspect the VS Code terminal for the traceback. The browser intentionally does not expose database details.
