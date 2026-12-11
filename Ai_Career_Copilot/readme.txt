SETUP (PowerShell, in the project folder)

1. .\venv\Scripts\Activate.ps1
2. python -m pip install -r requirements.txt
3. copy .env.example .env      (then open .env and fill in your values)
4. python app.py
5. Open http://127.0.0.1:5000

To make a SECRET_KEY:
python -c "import secrets; print(secrets.token_hex(32))"
