from flask import(
        Flask,
        render_template,
        request,
        g
        )

from dotenv import load_dotenv
import os
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
from datetime import timedelta
from db import init_db
from auth import auth_bp
from routes import main_bp
from decorators import guest_only, load_user

load_dotenv()

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY")
app.config["PERMANENT_SESSION_LIFETIME"] = timedelta(minutes=60)
app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"
app.config["SESSION_COOKIE_SECURE"] = False

csrf = CSRFProtect(app)

limiter = Limiter(
        get_remote_address,
        app=app,
        default_limits = ["200 per day", "50 per hour"]
        )

app.register_blueprint(auth_bp)
app.register_blueprint(main_bp)

@app.before_request
def load_user_before():
    load_user()

@app.after_request
def add_security_headers(response):
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Content-Security-Policy"] = (
            "default-src 'self';"
            "style-src 'self' 'unsafe-inline';"
            "script-src 'self';"
            "img-src 'self' data:;"
            "font-src 'self';"
            )
    if request.is_secure:
        response.headers["Strict-Transport-Policy"] = "max-age=31536000; includeSubDomains"

    return response

@app.errorhandler(404)
def page_not_found(error):
    return render_template("404.html"), 404

@app.errorhandler(500)
def server_error(error):
    return render_template("500.html"), 500

@app.errorhandler(400)
def bad_request(error):
    return render_template("400.html"), 400

@app.errorhandler(429)
def rate_limitor(error):
    return render_template("429.html"), 429

if __name__ == "__main__":
    init_db()
    app.run(host="0.0.0.0", debug=True, port=5000)

