from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import PropertyType, User
from flask_jwt_extended import jwt_required, get_jwt_identity
from app.utils import roles_required

types_bp = Blueprint("property-types", __name__)

# -----------------------------
# Liste des types
# -----------------------------
@types_bp.route("/get", methods=["GET"])
def list_types():
    types = PropertyType.query.all()
    return jsonify([{"id": t.id, "label": t.label, "description": t.description} for t in types]), 200


# -----------------------------
# Créer un type de propriété
# -----------------------------
@types_bp.route("/create", methods=["POST"])
@jwt_required()
@roles_required("admin", "editor")
def create_type():
    # Récupérer l'utilisateur depuis le JWT
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"msg": "Utilisateur non trouvé"}), 401

    data = request.get_json() or {}
    label = data.get("label")
    description = data.get("description")

    if not label:
        return jsonify({"msg": "Le label est requis"}), 400

    # Création du type
    t = PropertyType(label=label, description=description, created_by=user.id)
    db.session.add(t)
    db.session.commit()

    return jsonify({"id": t.id, "label": t.label, "description": t.description}), 201


# -----------------------------
# Modifier un type
# -----------------------------
@types_bp.route("/<int:id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "editor")
def update_type(id):
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"msg": "Utilisateur non trouvé"}), 401

    t = PropertyType.query.get_or_404(id)
    data = request.get_json() or {}

    if "label" in data:
        t.label = data["label"]
    if "description" in data:
        t.description = data["description"]

    # Optionnel : journaliser qui a modifié
    t.updated_by = user.id
    db.session.commit()

    return jsonify({"msg": "updated"}), 200


# -----------------------------
# Supprimer un type
# -----------------------------
@types_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "editor")  # Seul admin peut supprimer
def delete_type(id):
    user_id = int(get_jwt_identity())
    user = db.session.get(User, user_id)

    if not user:
        return jsonify({"msg": "Utilisateur non trouvé"}), 401

    t = PropertyType.query.get_or_404(id)
    db.session.delete(t)
    db.session.commit()

    return jsonify({"msg": "deleted"}), 200
