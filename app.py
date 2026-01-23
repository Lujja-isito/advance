import os
import sqlite3
from datetime import datetime, timezone
from urllib.parse import quote

from flask import Flask, g, jsonify, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash


BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "site.db")


def create_app():
    app = Flask(__name__)
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-this-secret")

    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(DB_PATH)
            g.db.row_factory = sqlite3.Row
        return g.db

    def init_db():
        db = get_db()
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS visits (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                visited_at TEXT NOT NULL,
                ip TEXT NOT NULL,
                user_agent TEXT NOT NULL,
                path TEXT NOT NULL
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS leads (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                submitted_at TEXT NOT NULL,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                company TEXT,
                message TEXT NOT NULL
            )
            """
        )
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS logins (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                logged_in_at TEXT NOT NULL,
                ip TEXT NOT NULL,
                user_agent TEXT NOT NULL,
                username TEXT NOT NULL,
                success INTEGER NOT NULL
            )
            """
        )
        db.commit()

    @app.before_request
    def track_visit():
        if request.method != "GET":
            return
        if request.endpoint == "static":
            return
        db = get_db()
        db.execute(
            """
            INSERT INTO visits (visited_at, ip, user_agent, path)
            VALUES (?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                request.headers.get("X-Forwarded-For", request.remote_addr),
                request.headers.get("User-Agent", "unknown"),
                request.path,
            ),
        )
        db.commit()

    @app.teardown_appcontext
    def close_db(exception):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def admin_credentials():
        username = os.getenv("ADMIN_USERNAME", "admin")
        password = os.getenv("ADMIN_PASSWORD", "admin123")
        password_hash = os.getenv("ADMIN_PASSWORD_HASH")
        if password_hash:
            return username, password_hash, True
        return username, password, False

    def record_login(username, success):
        db = get_db()
        db.execute(
            """
            INSERT INTO logins (logged_in_at, ip, user_agent, username, success)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                request.headers.get("X-Forwarded-For", request.remote_addr),
                request.headers.get("User-Agent", "unknown"),
                username,
                1 if success else 0,
            ),
        )
        db.commit()

    @app.route("/")
    def index():
        return render_template(
            "index.html",
            whatsapp_number=os.getenv("WHATSAPP_NUMBER", "15551234567"),
        )

    @app.route("/api/time")
    def api_time():
        now = datetime.now().astimezone()
        return jsonify(
            {
                "iso": now.isoformat(),
                "date": now.strftime("%B %d, %Y"),
                "time": now.strftime("%H:%M:%S"),
                "timezone": now.tzname(),
            }
        )

    @app.route("/lead", methods=["POST"])
    def lead():
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip()
        company = request.form.get("company", "").strip()
        message = request.form.get("message", "").strip()
        if not (name and email and message):
            return redirect(url_for("index"))

        db = get_db()
        db.execute(
            """
            INSERT INTO leads (submitted_at, name, email, company, message)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                datetime.now(timezone.utc).isoformat(),
                name,
                email,
                company,
                message,
            ),
        )
        db.commit()

        whatsapp_number = os.getenv("WHATSAPP_NUMBER", "15551234567")
        text = (
            f"Hello, I'm {name} from {company or 'my company'}."
            f" My email is {email}. {message}"
        )
        return redirect(f"https://wa.me/{whatsapp_number}?text={quote(text)}")

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if request.method == "POST":
            username_input = request.form.get("username", "").strip()
            password_input = request.form.get("password", "")
            username, password_hash, is_hash = admin_credentials()
            if username_input == username and (
                check_password_hash(password_hash, password_input)
                if is_hash
                else password_input == password_hash
            ):
                session["admin_user"] = username
                record_login(username_input, True)
                return redirect(url_for("crm"))

            record_login(username_input or "unknown", False)
            return render_template("login.html", error="Invalid credentials.")

        return render_template("login.html", error=None)

    @app.route("/logout")
    def logout():
        session.pop("admin_user", None)
        return redirect(url_for("index"))

    @app.route("/crm")
    def crm():
        if session.get("admin_user") is None:
            return redirect(url_for("login"))
        db = get_db()
        visits = db.execute(
            "SELECT * FROM visits ORDER BY visited_at DESC LIMIT 200"
        ).fetchall()
        leads = db.execute(
            "SELECT * FROM leads ORDER BY submitted_at DESC LIMIT 200"
        ).fetchall()
        logins = db.execute(
            "SELECT * FROM logins ORDER BY logged_in_at DESC LIMIT 200"
        ).fetchall()
        stats = {
            "visits": db.execute("SELECT COUNT(*) FROM visits").fetchone()[0],
            "leads": db.execute("SELECT COUNT(*) FROM leads").fetchone()[0],
            "successful_logins": db.execute(
                "SELECT COUNT(*) FROM logins WHERE success = 1"
            ).fetchone()[0],
        }
        return render_template(
            "crm.html", visits=visits, leads=leads, logins=logins, stats=stats
        )

    with app.app_context():
        init_db()

    return app


if __name__ == "__main__":
    create_app().run(host="0.0.0.0", port=8000, debug=False)
