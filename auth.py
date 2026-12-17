from flask import(
        Blueprint,
        render_template,
        request,
        session,
        flash,
        url_for,
        redirect,
        abort
        )

from werkzeug.security import(
        generate_password_hash,
        check_password_hash
        )

from mysql.connector import IntegrityError
import bleach
import re
from email_validator import validate_email, EmailNotValidError
from db import get_conn
from extentions import limiter
from decorators import guest_only, login_required

auth_bp = Blueprint("auth", __name__)

DUMMY_HASH = generate_password_hash("dummy_password")

@auth_bp.route("/register", methods=["GET"])
@guest_only
def register_get():

    return render_template("register.html")

@auth_bp.route("/register", methods=["POST"])
@limiter.limit("5 per minute")
def register_post():

    name = (request.form.get("name") or "").strip().lower()
    raw_age = (request.form.get("age") or "").strip()
    city = (request.form.get("city") or "").strip().lower()
    email = (request.form.get("email") or "").strip().lower()
    raw_password = request.form.get("password") or ""
    raw_confirm_password = request.form.get("confirm_password") or ""

    if not name or not raw_age or not city or not email or not raw_password or not raw_confirm_password:
        flash("All fields are required!", "error")
        return redirect(url_for("auth.register_get"))

    if len(raw_password) < 8:
        flash("Password should be 8 charactor!", "error")
        return redirect(url_for("auth.register_get"))

    if len(raw_password) > 128:
        flash("Password is too big", "error")
        return redirect(url_for("auth.register_get"))

    if raw_password != raw_confirm_password:
        flash("Password do not match!", "error")
        return redirect(url_for("auth.register_get"))

    name = bleach.clean(name, tags=[], strip = True)
    city = bleach.clean(city, tags=[], strip = True)
    email = bleach.clean(email, tags=[], strip = True)

    if not re.fullmatch(r"[A-Za-z ]{2,50}", name):
        flash("Invalid name!", "error")
        return redirect(url_for("auth.register_get"))

    if not re.fullmatch(r"[A-Za-z ]{2,50}", city):
        flash("Invalid city name!", "error")
        return redirect(url_for("auth.register_get"))

    if not re.fullmatch(r"\d{1,3}", raw_age):
        flash("Invalid age!", "error")
        return redirect(url_for("auth.register_get"))

    age = int(raw_age)

    if age > 120 or age < 1:
        flash("Invalid age!", "error")
        return redirect(url_for("auth.register_get"))

    try:
        valid = validate_email(email)
        email = valid.normalized

    except EmailNotValidError:
        flash("Invalid email!", "error")
        return redirect(url_for("auth.register_get"))

    password_hash = generate_password_hash(raw_password)

    conn = get_conn()
    cursor = conn.cursor()

    try:
        cursor.execute("INSERT INTO users(name, age, city, email , password) VALUES(%s, %s, %s, %s, %s)", (name, age, city, email, password_hash))
        conn.commit()
        flash("Register succesful, please login!", "success")
        return redirect(url_for("auth.login_get"))

    except IntegrityError:
        flash("Email already exists!", "error")
        return redirect(url_for("auth.register_get"))

    finally:
        cursor.close()
        conn.close()

@auth_bp.route("/login", methods=["GET"])
@guest_only
def login_get():

    return render_template("login.html")

@auth_bp.route("/login", methods=["POST"])
@limiter.limit("5 per minute")
def login_post():
    email = (request.form.get("email") or "").strip().lower()
    raw_password = request.form.get("password") or ""

    if not email or not raw_password:
        flash("All fields are required!", "error")
        return redirect(url_for("auth.login_get"))

    conn = get_conn()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM users WHERE email = %s", (email,))
    user = cursor.fetchone()
    cursor.close()
    conn.close()

    if not user:
        check_password_hash(DUMMY_HASH, raw_password)
        flash("Invalid email or password!", "error")
        return redirect(url_for("auth.login_get"))

    if not check_password_hash(user["password"], raw_password):
        flash("Invalid email or password!", "error")
        return redirect(url_for("auth.login_get"))


    session.clear()
    session.permanent = True
    session['user'] = user["email"]
    flash("Login succesfull!", "success")
    return redirect(url_for("main.dashboard"))

@auth_bp.route("/change_password", methods=["GET"])
@login_required
def change_pass_get():
    if "user" not in session:
        abort(404)

    return render_template("change_pass.html")

@auth_bp.route("/change_password", methods=["POST"])
@limiter.limit("5 per minute")
def change_pass_post():
    if "user" not in session:
        abort(404)

    raw_current_password = request.form.get("current_password") or ""
    raw_new_password = request.form.get("new_password") or ""
    raw_confirm_password = request.form.get("confirm_password") or ""

    if not raw_current_password or not raw_new_password or not raw_confirm_password:
        flash("All fields are required!", "error")
        return redirect(url_for("auth.change_pass_get"))

    conn = get_conn()
    cursor = conn.cursor(dictionary=True)

    try:

        cursor.execute("SELECT * FROM users WHERE email = %s", (session["user"],))
        user = cursor.fetchone()

    finally:
        cursor.close()
        conn.close()

    if not user:
        session.clear()
        return redirect(url_for("main.home"))

    if not check_password_hash(user["password"], raw_current_password):
        flash("Current password is wrong!", "error")
        return redirect(url_for("auth.change_pass_get"))

    if len(raw_new_password) < 8:
        flash("Password should be minimun 8 charactors!", "error")
        return redirect(url_for("auth.change_pass_get"))

    if raw_new_password != raw_confirm_password:
        flash("New and confirm password do not match!", "error")
        return redirect(url_for("auth.change_pass_get"))

    if check_password_hash(user["password"], raw_new_password):
        flash("New and old password can't be same!", "error")
        return redirect(url_for("auth.change_pass_get"))

    new_password_hash = generate_password_hash(raw_new_password)

    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("UPDATE users SET password = %s WHERE email = %s", (new_password_hash, session["user"]))
    conn.commit()
    cursor.close()
    conn.close()
    session.clear()
    flash("Password changed succesfully, please login!", "success")
    return redirect(url_for("auth.login_get"))

@auth_bp.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Logout succesfully!", "success")
    return redirect(url_for("main.home"))






