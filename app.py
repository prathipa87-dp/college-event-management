import os, secrets, sqlite3
from datetime import date
from flask import Flask, g, render_template, request, redirect, url_for, session, flash, abort

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY") or secrets.token_hex(16)
app.config["DATABASE"] = "events.db"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "admin123")  # change before deploying

def db():
    if "db" not in g:
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
        g.db.executescript("""
        PRAGMA foreign_keys = ON;
        CREATE TABLE IF NOT EXISTS events(
          id INTEGER PRIMARY KEY, title TEXT NOT NULL, event_date TEXT NOT NULL,
          venue TEXT NOT NULL, description TEXT);
        CREATE TABLE IF NOT EXISTS registrations(
          id INTEGER PRIMARY KEY,
          event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE CASCADE,
          name TEXT NOT NULL, email TEXT NOT NULL, department TEXT NOT NULL,
          UNIQUE(event_id, email));
        """)
    return g.db

@app.teardown_appcontext
def close_db(_):
    if "db" in g:
        g.pop("db").close()

@app.before_request
def csrf_check():
    session.setdefault("csrf", secrets.token_hex(16))
    if request.method == "POST" and request.form.get("csrf") != session["csrf"]:
        abort(400)

def require_admin():
    if not session.get("admin"):
        abort(403)

def get_event(event_id):
    event = db().execute("SELECT * FROM events WHERE id=?", (event_id,)).fetchone()
    return event or abort(404)

def fields(*names):
    return [request.form.get(n, "").strip() for n in names]

@app.route("/")
def index():
    events = db().execute("SELECT * FROM events ORDER BY event_date").fetchall()
    return render_template("index.html", events=events)

@app.route("/register/<int:event_id>", methods=["GET", "POST"])
def register(event_id):
    event = get_event(event_id)
    if request.method == "POST":
        name, email, dept = fields("name", "email", "department")
        if not (name and email and dept):
            flash("Please fill in all fields.")
        else:
            try:
                with db() as con:
                    con.execute("INSERT INTO registrations(event_id,name,email,department) VALUES(?,?,?,?)",
                                (event_id, name, email.lower(), dept))
                flash(f"You are registered for {event['title']}.")
                return redirect(url_for("index"))
            except sqlite3.IntegrityError:
                flash("This email is already registered for the event.")
    return render_template("register.html", event=event)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        if request.form.get("password") == ADMIN_PASSWORD:
            session["admin"] = True
            return redirect(url_for("index"))
        flash("Wrong password.")
    return render_template("login.html")

@app.post("/logout")
def logout():
    session.pop("admin", None)
    return redirect(url_for("index"))

@app.post("/add")
def add_event():
    require_admin()
    title, day, venue, desc = fields("title", "event_date", "venue", "description")
    try:
        date.fromisoformat(day)
        if not (title and venue):
            raise ValueError
    except ValueError:
        flash("Title, a valid date and venue are required.")
    else:
        with db() as con:
            con.execute("INSERT INTO events(title,event_date,venue,description) VALUES(?,?,?,?)",
                        (title, day, venue, desc))
        flash("Event added.")
    return redirect(url_for("index"))

@app.post("/delete/<int:event_id>")
def delete_event(event_id):
    require_admin()
    with db() as con:
        con.execute("DELETE FROM events WHERE id=?", (event_id,))
    flash("Event deleted.")
    return redirect(url_for("index"))

@app.route("/participants/<int:event_id>")
def participants(event_id):
    require_admin()
    rows = db().execute("SELECT * FROM registrations WHERE event_id=?", (event_id,)).fetchall()
    return render_template("participants.html", event=get_event(event_id), rows=rows)

if __name__ == "__main__":
    app.run(debug=os.environ.get("FLASK_DEBUG") == "1")
