from functools import wraps
from flask import session, redirect, url_for, abort, g
from db import get_conn

def get_current_user():

    if "user" not in session:
        return None

    conn = get_conn()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT name, role FROM users WHERE email = %s", (session["user"],),)
        return cursor.fetchone()

    finally:
        cursor.close()
        conn.close()

def load_user():
    if "user" in session:
        g.current_user = get_current_user()
    else:
        g.current_user = None

def guest_only(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" in session and g.get("current_user"):
            return redirect(url_for("main.dashboard"))

        return f(*args, **kwargs)
    
    return decorated
    
def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session:
            abort(404)

        if not g.get("current_user"):
            session.clear()
            return redirect(url_for("main.home"))

        return f(*args, **kwargs)
    
    return decorated

def admin_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if "user" not in session or not g.get("current_user"):
            abort(404)

        role = g.current_user.get("role")

        if role == "user":
            abort(404)

        if role == "admin":
            return f(*args, **kwargs)

        session.clear()
        return redirect(url_for("main.home"))

    return decorated

