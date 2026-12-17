from flask import(
        Blueprint,
        render_template,
        session,
        url_for,
        redirect,
        jsonify,
        flash,
        abort,
        g
        )

from db import get_conn
from decorators import login_required, admin_required, get_current_user

main_bp = Blueprint("main", __name__)

def get_all_users():
    conn = get_conn()
    cursor = conn.cursor(dictionary=True)

    try:
        cursor.execute("SELECT id, name, age, city, email, role, created_at FROM users")
        users = cursor.fetchall()
        return users

    finally:
        cursor.close()
        conn.close()

@main_bp.route("/")
def home():
    return render_template("index.html")

@main_bp.route("/dashboard")
@login_required
def dashboard():
    user = get_current_user()

    if not user:
        session.clear()
        return redirect(url_for("main.home"))

    role = g.current_user.get("role")
    
    if role == "user":
        return render_template("user_dash.html", user=user["name"])

    if role == "admin":
        return render_template("admin_dash.html", user=user["name"])

    session.clear()
    return redirect(url_for("main.home"))

@main_bp.route("/all_users")
@admin_required
def all_users():
    role = g.current_user.get("role")

    if role == "user":
        abort(404)

    if role == "admin":
        all_users = get_all_users()
        return render_template("all_users.html", users = all_users)

    session.clear()
    return redirect(url_for("main.home"))

@main_bp.route("/api_users")
@admin_required
def api_users():
    role = g.current_user.get("role")

    if role == "user":
        abort(404)

    if role == "admin":
        api_users = get_all_users()
        return jsonify(api_users)

    session.clear()
    return redirect(url_for("main.home"))












