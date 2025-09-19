from flask import Blueprint, request, jsonify, current_app, session
from werkzeug.security import generate_password_hash
from app import db
from datetime import datetime, timedelta
from app.utils import send_email
from app.models import User
import jwt
from flask_jwt_extended import (
    create_access_token, create_refresh_token,
    jwt_required, get_jwt_identity,
    set_access_cookies, set_refresh_cookies,
    unset_jwt_cookies
)

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/login", methods=["POST"])
def login():
    data = request.get_json() or {}
    email = data.get("email")
    password = data.get("password")

    if not email or not password:
        return jsonify({"msg": "email and password required"}), 400

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        return jsonify({"msg": "Identifiants incorrecte"}), 401

    # Claims : identifiant et rôle
    identity = str(user.id)
    session.permanent = True  # <-- rend la session permanente
    access_token = create_access_token(identity=identity, additional_claims={"role": user.role.value})
    refresh_token = create_refresh_token(identity=identity)

    # Marquer comme connecté
    user.is_connected = True
    db.session.commit()

    user = User.query.filter_by(email=email).first()

    # Réponse + cookies
    resp = jsonify({
        "user": {
            "id": user.id,
            "email": user.email,
            "firstname": user.firstname,
            "lastname": user.lastname,
            "role": user.role.value,
        }
    })
    # print(User.query.filter_by(id=user.id).first().is_connected)

    if isinstance(access_token, bytes):
        access_token = access_token.decode("utf-8")
    if isinstance(refresh_token, bytes):
        refresh_token = refresh_token.decode("utf-8")

    set_access_cookies(resp, access_token)   # 🍪 place access_token_cookie
    set_refresh_cookies(resp, refresh_token) # 🍪 place refresh_token_cookie

    # print("access_token type:", type(access_token))
    # print("refresh_token type:", type(refresh_token))

    return resp, 200

@auth_bp.route("/logout", methods=["POST"])
@jwt_required()
def logout():
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)
    if user:
        session.clear()  # supprime toutes les infos de session
        user.is_connected = False
        db.session.commit()


    resp = jsonify({"msg": "Déconnexion réussie"})
    unset_jwt_cookies(resp)  # supprime access + refresh cookies
    return resp, 200


@auth_bp.route("/refresh", methods=["POST"])
@jwt_required(refresh=True)
def refresh():
    identity = int(get_jwt_identity())
    user = User.query.filter_by(id=identity).first()

    access_token = create_access_token(identity=identity, additional_claims={"role": user.role.value})
    refresh_token = create_refresh_token(identity=identity)

    resp = jsonify({"message": "Token rafraîchi"})

    if isinstance(access_token, bytes):
        access_token = access_token.decode("utf-8")
    if isinstance(refresh_token, bytes):
        refresh_token = refresh_token.decode("utf-8")

    set_access_cookies(resp, access_token)   # 🍪 place access_token_cookie
    set_refresh_cookies(resp, refresh_token) # 🍪 place refresh_token_cookie

    # print("DEBUG REFRESH:", {"message": "Token rafraîchi"})
    return resp,200


@auth_bp.route("/me", methods=["GET"])
@jwt_required()
def me():
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"msg": "Utilisateur non trouvé"}), 404

    return jsonify({
        "id": user.id,
        "firstname": user.firstname,
        "lastname": user.lastname,
        "email": user.email,
        "role": user.role.value,
    }), 200

# ----------------------------
# 1️⃣ Forgot Password
# ----------------------------
@auth_bp.route("/forgot-password", methods=["POST"])
def forgot_password():
    data = request.get_json() or {}
    email = data.get("email")
    
    if not email:
        return jsonify({"msg": "Email requis"}), 400

    user = User.query.filter_by(email=email).first()
    
    # Toujours renvoyer un message générique pour la sécurité
    msg_text = "Si cet email existe, un lien de réinitialisation a été envoyé."

    if user:
        try:
            # Générer token temporaire 15 min
            payload = {
                "user_id": user.id,
                "exp": datetime.utcnow() + timedelta(minutes=current_app.config.get("JWT_RESET_PASSWORD_EXPIRATION_MINUTES", 15))
            }
            token = jwt.encode(
                payload,
                current_app.config.get("JWT_RESET_PASSWORD_SECRET", current_app.config["JWT_SECRET_KEY"]),
                algorithm="HS256"
            )

            # Lien pour frontend React
            reset_link = f"http://localhost:3000/reset-password/{token}"

            # Envoyer email
            send_email(
                to=user.email,
                subject="Réinitialisation de votre mot de passe",
                html=f"<p>Cliquez <a href='{reset_link}'>ici</a> pour réinitialiser votre mot de passe. Ce lien expire dans 15 minutes.</p>"
            )
        except Exception as e:
            print(e)

    return jsonify({"msg": msg_text})


# ----------------------------
# 2️⃣ Reset Password
# ----------------------------
@auth_bp.route("/reset-password/<token>", methods=["POST"])
def reset_password(token):
    data = request.get_json() or {}
    new_password = data.get("newPassword")

    if not new_password:
        return jsonify({"msg": "Nouveau mot de passe requis"}), 400

    try:
        payload = jwt.decode(
            token,
            current_app.config.get("JWT_RESET_PASSWORD_SECRET", current_app.config["JWT_SECRET_KEY"]),
            algorithms=["HS256"]
        )
        user_id = payload.get("user_id")
        user = db.session.get(User, user_id)
        if not user:
            return jsonify({"msg": "Utilisateur non trouvé"}), 404

        # Hash et update du mot de passe
        user.password = generate_password_hash(new_password)
        db.session.commit()

        return jsonify({"msg": "Mot de passe réinitialisé avec succès"}), 200

    except jwt.ExpiredSignatureError:
        return jsonify({"msg": "Lien expiré"}), 400
    except jwt.InvalidTokenError:
        return jsonify({"msg": "Lien invalide"}), 400