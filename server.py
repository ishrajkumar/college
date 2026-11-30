import os 
from dotenv import load_dotenv
load_dotenv()

from datetime import timedelta

from flask import (
        Flask,
        render_template,
        request,
        session,
        redirect,
        url_for,
        flash
        )

from werkzeug.security import generate_password_hash, check_password_hash

import mysql.connector
from mysql.connector import IntegrityError

app = Flask(__name__)
app.secret_key = "my-web"
app.config['SESSION_PERMANENT_LIFETIME'] = timedelta(minutes=5)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_SECURE'] = False

def get_conn():
    return mysql.connector.connect(
            host = os.getenv("DB_HOST"),
            user = os.getenv("DB_USER"),
            password = os.getenv("DB_PASSWORD"),
            database = os.getenv("DB_NAME")
            )

def init_db():

    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("""CREATE TABLE IF NOT EXISTS college_users(
    id INT PRIMARY KEY AUTO_INCREMENT,
    name VARCHAR(50) NOT NULL,
    age INT NOT NULL,
    city VARCHAR(50) NOT NULL,
    email VARCHAR(255) UNIQUE NOT NULL,
    password VARCHAR(255) NOT NULL
    )""")

    cursor.close()
    conn.commit()
    conn.close()

init_db()

@app.route("/")
def home():
    return render_template("home.html")

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "GET":
        return render_template("register.html")

    if request.method == "POST":

        name = request.form.get("name")
        age = request.form.get("age")
        city = request.form.get("city")
        email = request.form.get("email")
        password = request.form.get("password")
        confirm_password = request.form.get("confirm_password")

        if not name or not age or not city or not email or not password or not confirm_password:
            flash("Please Enter All Fields!", "error")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password minimum should be 8 charactor", "error")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("New Password do not match!", "error")
            return redirect(url_for("register"))

        hashed_password = generate_password_hash(password)

        conn = get_conn()
        cursor = conn.cursor()

        try:
            cursor.execute("INSERT INTO college_users (name, age, city, email, password) VALUES(%s, %s, %s, %s, %s)", (name, age, city, email, hashed_password))
            conn.commit()
            flash("Registered Succesfully Please Login!", "success")
            return redirect(url_for("login"))

        except mysql.connector.IntegrityError:
            flash("Email Already Exists!", "error")
            return redirect(url_for("register"))

        finally:
            cursor.close()
            conn.close()

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect(url_for("login"))

    conn = get_conn()
    cursor = conn.cursor()

    cursor.execute("SELECT name FROM college_users WHERE email = %s", (session["user"],))
    user = cursor.fetchone()

    cursor.close()
    conn.close()

    return render_template("dashboard.html", user=user)

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "GET":
        return render_template("login.html")

    if request.method == "POST":
        email = request.form.get("email")
        password = request.form.get("password")

        conn = get_conn()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT * FROM college_users WHERE email = %s", (email,))
        user = cursor.fetchone()

        if not user:
            cursor.close()
            conn.close()
            flash("Email not Registered!", "error")
            return redirect(url_for("login"))

        if not check_password_hash(user["password"], password):
            cursor.close()
            conn.close()
            flash("Wrong Email or Password", "error")
            return redirect(url_for("login"))

        else:
            session.permanent = True
            session["user"] = email
            cursor.close()
            conn.close()
            flash("Login Succesful!", "success")
            return redirect(url_for("dashboard"))

@app.route("/logout", methods=["POST"])
def logout():
    session.clear()
    flash("Log Out Succesfully!", "success")
    return redirect(url_for("login"))

@app.route("/change_password", methods=["GET", "POST"])
def change_password():

    if "user" not in session:
        flash("Please login", "error")
        return redirect(url_for("login"))

    if request.method == "POST":
        current_password = request.form.get("current_password")
        new_password = request.form.get("new_password")
        confirm_password = request.form.get("confirm_password")

        if not current_password or not new_password or not confirm_password:
            flash("All Fields Are Required!", "error")
            return redirect(url_for("change_password"))

        conn = get_conn()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM college_users where email = %s", (session["user"],))
        user = cursor.fetchone()

        if not user or not check_password_hash(user["password"], current_password):
            cursor.close()
            conn.close()
            flash("Current Password is Wrong!", "error")
            return redirect(url_for("change_password"))

        if new_password != confirm_password:
            cursor.close()
            conn.close()
            flash("New Password Do Not Match!", "error")
            return redirect(url_for("change_password"))

        if current_password == new_password:
            cursor.close()
            conn.close()
            flash("New anad Old Password Can't be Same!", "error")
            return redirect(url_for("change_password"))

        if len(new_password) < 8:
            cursor.close()
            conn.close()
            flash("Minimum 8 Length Password Is Requird!", "error")
            return redirect(url_for("change_password"))

        hashed_password = generate_password_hash(new_password)
        cursor.execute("UPDATE college_users SET password = %s WHERE email = %s", (hashed_password, session["user"]))
        conn.commit()
        cursor.close()
        conn.close()

        session.clear()
        flash("Password Changes Succesfully!", "succes")
        return redirect(url_for("login"))

    return render_template("change_password.html")

@app.route("/users")
def all_users():

    if "user" not in session:
        flash("Please Login!", "error")
        return redirect(url_for("login"))

    if session["user"] != "admin@gmail.com":
        flash("You Are Not Authorised Person!", "error")
        return redirect(url_for("dashboard"))

    conn = get_conn()
    cursor = conn.cursor(dictionary=True)
    
    cursor.execute("SELECT id, name, age, city, email FROM college_users")
    users = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template("users.html", users=users)


if __name__ == "__main__":
    app.run(debug=True, port=5000)

