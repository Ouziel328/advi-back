import os
from dotenv import load_dotenv
from datetime import timedelta

load_dotenv()
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
print(BASE_DIR)


class Config:
    # --------------------
    # ⚡️ Général
    # --------------------
    SECRET_KEY = os.getenv("SECRET_KEY", "ouziel-11/45")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///app.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 1*1024*1024*1024))  # 16MB

    # --------------------
    # ⚡️ JWT
    # --------------------
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "ouziel-secret-13-ln(1)*n")  # utilisé pour encode/decode JWT
    JWT_TOKEN_LOCATION = ["cookies"]        # Lire les tokens dans cookies
    JWT_COOKIE_SECURE = False               # True seulement en prod HTTPS
    JWT_COOKIE_CSRF_PROTECT = False         # True si tu gères CSRF
    JWT_COOKIE_SAMESITE = "Lax"             # "None" si frontend ≠ backend
    JWT_ACCESS_COOKIE_PATH = "/"            # où le cookie est disponible
    JWT_ACCESS_COOKIE_NAME = "access_token_cookie"
    JWT_REFRESH_COOKIE_NAME = "refresh_token_cookie"
    JWT_REFRESH_COOKIE_PATH = "api/auth/refresh"
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(minutes=int(os.getenv("JWT_ACCESS_TOKEN_EXPIRES", 15)))
    JWT_REFRESH_TOKEN_EXPIRES = timedelta(days=int(os.getenv("JWT_REFRESH_TOKEN_EXPIRES_DAYS", 30)))

    # --------------------
    # ⚡️ Mail pour Forgot Password
    # --------------------
    MAIL_SERVER = os.getenv("MAIL_SERVER", "smtp.gmail.com")
    MAIL_PORT = int(os.getenv("MAIL_PORT", 587))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "True") == "True"
    MAIL_USE_SSL = os.getenv("MAIL_USE_SSL", "False") == "True"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", MAIL_USERNAME)

    # --------------------
    # ⚡️ JWT reset password secret (optionnel)
    # --------------------
    JWT_RESET_PASSWORD_SECRET = os.getenv("JWT_RESET_PASSWORD_SECRET", JWT_SECRET_KEY)
    JWT_RESET_PASSWORD_EXPIRATION_MINUTES = int(os.getenv("JWT_RESET_PASSWORD_EXPIRATION_MINUTES", 15))

    # --------------------
    # ⚡️ Autres configs utiles
    # --------------------
    DEBUG = os.getenv("DEBUG", "True") == "True"
