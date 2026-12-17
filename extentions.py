from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_wtf.csrf import CSRFProtect
import smtplib
from email.mime.text import MIMEText

MY_GMAIL = "ishrajkumar781@gmail.com"
APP_PASSWORD = "xcvq ctag eiew uoic"

csrf = CSRFProtect()

limiter = Limiter(
        key_func=get_remote_address,
        default_limits=["200 per day", "50 per hour"],
        )
