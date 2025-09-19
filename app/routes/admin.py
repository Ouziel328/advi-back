from flask import Blueprint, request, jsonify
from app import db
from app.models import User, ContactMessage, Setting, RoleEnum, Property, PropertyType
from sqlalchemy import func
from app.utils import roles_required
from flask_jwt_extended import jwt_required

admin_bp = Blueprint("admin", __name__)


@admin_bp.route("/stats", methods=["GET"])
def get_dashboard_stats():
    try:
        # Compter les enregistrements principaux
        total_properties = db.session.query(Property).count()
        total_users = db.session.query(User).count()
        total_messages = db.session.query(ContactMessage).count()

        # Propriétés par type
        properties_by_type = (
            db.session.query(PropertyType.label, func.count(Property.id))
            .join(Property)
            .group_by(PropertyType.label)
            .all()
        )
        properties_by_type_dict = {label: count for label, count in properties_by_type}

        # Propriétés publiées vs non publiées
        published_count = db.session.query(Property).filter_by(is_published=True).count()
        unpublished_count = total_properties - published_count

        # Utilisateurs par rôle
        users_by_role = (
            db.session.query(User.role, func.count(User.id))
            .group_by(User.role)
            .all()
        )
        users_by_role_dict = {role.value: count for role, count in users_by_role}

        # Messages récents (5 derniers)
        recent_messages = (
            db.session.query(ContactMessage)
            .order_by(ContactMessage.created_at.desc())
            .limit(5)
            .all()
        )
        recent_messages_list = [
            {
                "id": msg.id,
                "name": msg.name,
                "email": msg.email,
                "phone": msg.phone,
                "message": msg.message,
                "created_at": msg.created_at.isoformat()
            }
            for msg in recent_messages
        ]

        stats = {
            "total_properties": total_properties,
            "total_users": total_users,
            "total_messages": total_messages,
            "properties_by_type": properties_by_type_dict,
            "published_vs_unpublished": {
                "published": published_count,
                "unpublished": unpublished_count
            },
            "users_by_role": users_by_role_dict,
            "recent_messages": recent_messages_list
        }

        return jsonify(stats)

    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération des stats: {str(e)}")
        return jsonify({"error": "Erreur interne du serveur"}), 500
# -------------------------
# Users
# -------------------------
@admin_bp.route("/users", methods=["GET"])
@jwt_required()
@roles_required("admin")
def list_users():
    users = User.query.all()
    return jsonify([{
        "id": u.id,
        "email": u.email,
        "name": u.name,
        "role": u.role.value,
        "is_active": u.is_active
    } for u in users])

@admin_bp.route("/users", methods=["POST"])
@jwt_required()
@roles_required("admin")
def create_user():
    data = request.get_json() or {}
    if not data.get("email") or not data.get("password"):
        return jsonify({"msg": "email and password required"}), 400
    user = User(email=data["email"], name=data.get("name"), role=RoleEnum.agent)
    user.set_password(data["password"])
    db.session.add(user)
    db.session.commit()
    return jsonify({"id": user.id}), 201

@admin_bp.route("/users/<int:user_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin")
def update_user(user_id):
    user = User.query.get_or_404(user_id)
    data = request.get_json() or {}
    if "name" in data:
        user.name = data["name"]
    if "role" in data and data["role"] in RoleEnum.__members__:
        user.role = RoleEnum[data["role"]]
    if "is_active" in data:
        user.is_active = data["is_active"]
    db.session.commit()
    return jsonify({"msg": "updated"})

@admin_bp.route("/users/<int:user_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin")
def delete_user(user_id):
    user = User.query.get_or_404(user_id)
    db.session.delete(user)
    db.session.commit()
    return jsonify({"msg": "deleted"})

# -------------------------
# Contact Messages
# -------------------------
@admin_bp.route("/messages", methods=["GET"])
@jwt_required()
@roles_required("admin", "editor")
def list_messages():
    msgs = ContactMessage.query.order_by(ContactMessage.created_at.desc()).all()
    return jsonify([{
        "id": m.id,
        "name": m.name,
        "email": m.email,
        "phone": m.phone,
        "message": m.message,
        "created_at": m.created_at.isoformat()
    } for m in msgs])

@admin_bp.route("/messages/<int:msg_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin")
def delete_message(msg_id):
    msg = ContactMessage.query.get_or_404(msg_id)
    db.session.delete(msg)
    db.session.commit()
    return jsonify({"msg": "deleted"})

# -------------------------
# Site Settings
# -------------------------
@admin_bp.route("/settings", methods=["GET"])
@jwt_required()
@roles_required("admin")
def get_settings():
    settings = Setting.query.all()
    return jsonify({s.key: s.value for s in settings})

@admin_bp.route("/settings", methods=["POST"])
@jwt_required()
@roles_required("admin")
def update_settings():
    data = request.get_json() or {}
    for k, v in data.items():
        s = Setting.query.filter_by(key=k).first()
        if s:
            s.value = v
        else:
            s = Setting(key=k, value=v)
            db.session.add(s)
    db.session.commit()
    return jsonify({"msg": "settings updated"})
