import json
import os
import secrets
from functools import wraps

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from sqlalchemy.exc import IntegrityError
from werkzeug.security import check_password_hash, generate_password_hash

from ai import analyze_resume
from db import Base, SessionLocal, engine
from models import Report, User
from resume import extract_text

app = Flask(__name__)
app.secret_key = os.environ["SECRET_KEY"]
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024  # 5 MB upload limit

Base.metadata.create_all(engine)  # creates the tables if they don't exist


@app.before_request
def csrf_protect():
    """Reject form posts that did not come from our own pages."""
    if request.method == "POST":
        token = session.get("csrf_token")
        if not token or request.form.get("csrf_token") != token:
            abort(400, "Form expired. Go back, refresh the page and try again.")


def csrf_token():
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_hex(16)
    return session["csrf_token"]


app.jinja_env.globals["csrf_token"] = csrf_token


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped


def log_in(user):
    session.clear()
    session["user_id"] = user.id
    session["email"] = user.email


@app.route("/")
def home():
    return redirect(url_for("dashboard" if "user_id" in session else "signup"))


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        password = request.form["password"]

        if not email or len(email) > 100:
            flash("Enter a valid email address.")
        elif len(password) < 6:
            flash("Password must be at least 6 characters.")
        elif password != request.form["confirm_password"]:
            flash("Passwords do not match.")
        else:
            with SessionLocal() as db:
                user = User(email=email, password=generate_password_hash(password))
                db.add(user)
                try:
                    db.commit()
                except IntegrityError:
                    flash("That email is already registered. Please log in.")
                else:
                    log_in(user)
                    return redirect(url_for("dashboard"))

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"].strip().lower()
        with SessionLocal() as db:
            user = db.query(User).filter_by(email=email).first()
            if user and check_password_hash(user.password, request.form["password"]):
                log_in(user)
                return redirect(url_for("dashboard"))
        flash("Wrong email or password.")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


@app.route("/dashboard", methods=["GET", "POST"])
@login_required
def dashboard():
    result = None

    if request.method == "POST":
        role = request.form.get("target_role", "").strip()[:150]
        text = request.form.get("resume_text", "").strip()
        file = request.files.get("resume_file")

        try:
            if file and file.filename:
                text = extract_text(file).strip()
        except ValueError as error:
            flash(str(error))
            return render_template("dashboard.html", result=None)
        except Exception:
            app.logger.exception("Could not read the uploaded file")
            flash("Could not read that file. Try another one or paste the text.")
            return render_template("dashboard.html", result=None)

        text = text[:15000]  # keeps AI cost and database size under control

        if not role or not text:
            flash("Add your resume (paste or upload) and the role you want.")
        else:
            try:
                result = analyze_resume(text, role)
            except Exception:
                app.logger.exception("AI analysis failed")
                flash("AI analysis failed. Check the terminal for the reason.")
            else:
                with SessionLocal() as db:
                    db.add(Report(user_id=session["user_id"], target_role=role,
                                  resume_text=text, result=json.dumps(result)))
                    db.commit()

    return render_template("dashboard.html", result=result)


@app.route("/history")
@login_required
def history():
    with SessionLocal() as db:
        rows = (db.query(Report).filter_by(user_id=session["user_id"])
                .order_by(Report.id.desc()).all())
        reports = [{"role": r.target_role, "date": r.created_at,
                    "result": json.loads(r.result)} for r in rows]
    return render_template("history.html", reports=reports)


@app.errorhandler(413)
def too_large(error):
    return "File is too large (limit 5 MB). Go back and try a smaller one.", 413


if __name__ == "__main__":
    app.run(debug=True)
