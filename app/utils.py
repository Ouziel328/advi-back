from functools import wraps
from flask import jsonify, request, current_app as app
from .extensions import mail
import jwt
from flask_jwt_extended import verify_jwt_in_request, get_jwt
from flask_mail import Message
from .config import Config

def roles_required(*roles):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            role = claims.get("role")  # doit être exactement ce que tu mets dans create_access_token
            if role not in roles:
                return jsonify({"msg":"forbidden"}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator

def init_mail(app):
    """Appelle cette fonction dans app.py après la création de l'app Flask"""
    mail.init_app(app)

def send_email(to: str, subject: str, html: str = None, body: str = None):
    """
    Envoie un email via Flask-Mail.
    
    :param to: adresse du destinataire
    :param subject: sujet du mail
    :param html: contenu HTML
    :param body: contenu texte brut
    """
    if not body and not html:
        raise ValueError("body ou html requis pour l'email")
    
    msg = Message(
        subject=subject,
        sender=Config.MAIL_DEFAULT_SENDER,
        recipients=[to],
        body=body,
        html=html
    )
    try:
        mail.send(msg)
        print(f"[INFO] Email envoyé à {to} - sujet: {subject}")
    except Exception as e:
        print(f"[ERROR] Impossible d'envoyer l'email à {to}: {e}")