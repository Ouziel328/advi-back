from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import User, RoleEnum
from app.utils import roles_required
from flask_jwt_extended import jwt_required, get_jwt_identity, verify_jwt_in_request, get_jwt

# Déclaration du Blueprint pour les utilisateurs
users_bp = Blueprint("users", __name__)

# ---------------------------------------------------------------------
# LISTE DES UTILISATEURS
# GET /api/users/?role=agent&page=1&per=20
# ---------------------------------------------------------------------
@users_bp.route("/get", methods=["GET"])
@jwt_required()
@roles_required("admin")
def list_users():
    user_id = int(get_jwt_identity())
    q = User.query

    role = request.args.get("role")
    if role:
        q = q.filter_by(role=role)

    page = int(request.args.get("page", 1))
    per = int(request.args.get("per", 20))

    # paginate corrige : arguments nommés
    items = q.order_by(User.created_at.desc()).paginate(
        page=page,
        per_page=per,
        error_out=False
    )

    result = []
    for u in items.items:
        if u.id != user_id:
            result.append({
                "id": u.id,
                "email": u.email,
                "firstname": u.firstname,
                "lastname": u.lastname,
                "label": u.label,
                "role": u.role.value if isinstance(u.role, RoleEnum) else u.role,
                "is_active": u.is_active,
                "connected": u.is_connected,
                "created_at": u.created_at.isoformat()
            })

    return jsonify({"data": result, "total": items.total})


# ---------------------------------------------------------------------
# CRÉER UN UTILISATEUR
# POST /api/users/
# ---------------------------------------------------------------------
@users_bp.route("/create", methods=["POST"])
@jwt_required()
@roles_required("admin")  # Seul admin peut créer des utilisateurs
def create_user():
    """
    Crée un nouvel utilisateur.
    """
    data = request.get_json() or {}
    role = data.get("role")

    # Vérifie email obligatoire
    if not data.get("email") or not data.get("password"):
        return jsonify({"error": "Email et mot de passe sont requis"}), 400

    # Vérifie si email existe déjà
    if User.query.filter_by(email=data["email"]).first():
        return jsonify({"error": "Cet email est déjà utilisé"}), 400
    print("start")

    # Création de l’utilisateur
    u = User(
        email=data["email"],
        firstname=data.get("firstname"),
        lastname=data.get("lastname"),
        label=data.get("label"),
        role=RoleEnum(role),
        is_active=data.get("is_active", True),
    )
    u.set_password(data["password"])  # hash du mot de passe

    db.session.add(u)
    db.session.commit()

    return jsonify({"id": u.id}), 201


# ---------------------------------------------------------------------
# DÉTAIL D’UN UTILISATEUR
# GET /api/users/<id>
# ---------------------------------------------------------------------
@users_bp.route("/<int:id>", methods=["GET"])
@jwt_required()
@roles_required("admin")  # Seul admin peut voir les détails d’un user
def get_user(id):
    """
    Récupère les détails d’un utilisateur par son ID.
    """
    u = User.query.get_or_404(id)
    return jsonify({
        "id": u.id,
        "email": u.email,
        "firstname": u.firstname,
        "lastname": u.lastname,
        "label":u.label,
        "role": u.role.value if isinstance(u.role, RoleEnum) else u.role,
        "is_active": u.is_active,
        "created_at": u.created_at.isoformat()
    })


# ---------------------------------------------------------------------
# MODIFIER UN UTILISATEUR
# PUT /api/users/<id>
# ---------------------------------------------------------------------
@users_bp.route("/update/<int:id>", methods=["PUT"])
@jwt_required()
@roles_required("admin")  # Seul admin peut modifier un user
def update_user(id):
    """
    Met à jour un utilisateur (nom, prénom, rôle, actif, mot de passe).
    """
    u = User.query.get_or_404(id)
    data = request.get_json() or {}

    # Mise à jour des champs
    for field in ["firstname", "lastname", "label", "role", "is_active"]:
        if field in data:
            setattr(u, field, data[field])
        if "role" in data:
            setattr(u, "role", RoleEnum(data["role"]))

        

    # Mise à jour du mot de passe si fourni
    if "password" in data and data["password"]:
        u.set_password(data["password"])

    db.session.commit()
    return jsonify({"msg": "updated"})


# @users_bp.route("/<int:id>/reset_password", methods=["POST"])
# @jwt_required()
# @roles_required("admin")
# def reset_password(id):
#     data = request.get_json() or {}
#     new_password = data.get("new_password")
#     if not new_password:
#         return jsonify({"error": "new_password is required"}), 400

#     u = db.session.get(User, id)
#     if not u:
#         return jsonify({"error": "Utilisateur non trouvé"}), 404

#     u.set_password(new_password)  # utilise ta méthode qui hash
#     db.session.commit()

#     return jsonify({"msg": "Mot de passe mis à jour"}), 200


# ---------------------------------------------------------------------
# SUPPRIMER UN UTILISATEUR
# DELETE /api/users/<id>
# ---------------------------------------------------------------------
@users_bp.route("/delete/<int:id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin")  # Seul admin peut supprimer un utilisateur
def delete_user(id):
    """
    Supprime un utilisateur de la base.
    """
    u = User.query.get_or_404(id)
    if u.is_connected == True:
        return jsonify({"error": "Impossible de supprimer un administrateur"}), 400 
    
    db.session.delete(u)
    db.session.commit()
    return jsonify({"msg": "deleted"})


@users_bp.route("/debug", methods=["GET"])
@jwt_required()
def debug():
    claims = get_jwt()
    identity = get_jwt_identity()
    return {"jwt_claims": claims, "identity": identity}

