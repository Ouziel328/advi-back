from flask import Blueprint, request, jsonify, current_app
from app.extensions import db
from app.models import Property, PropertyImage
from app.utils import roles_required
from flask_jwt_extended import jwt_required
from werkzeug.utils import secure_filename
import os, uuid

# Déclaration du Blueprint pour les images
images_bp = Blueprint("property_images", __name__)

# ---------------------------------------------------------------------
# FONCTION UTILITAIRE POUR SAUVER UNE IMAGE
# ---------------------------------------------------------------------
def save_file(file):
    """
    Sauvegarde un fichier uploadé (ex: image) dans le dossier UPLOAD_FOLDER.
    - Génère un nouveau nom unique basé sur UUID
    - Retourne le nom du fichier sauvegardé
    """
    # Nettoyer le nom pour éviter les caractères dangereux
    name = secure_filename(file.filename)
    # Extraire l'extension (.jpg, .png, etc.)
    ext = os.path.splitext(name)[1]
    # Générer un nouveau nom unique
    newname = f"{uuid.uuid4().hex}{ext}"
    # Créer le dossier s’il n’existe pas
    folder = current_app.config['UPLOAD_FOLDER']
    os.makedirs(folder, exist_ok=True)
    # Construire le chemin complet
    path = os.path.join(folder, newname)
    # Sauvegarder le fichier
    file.save(path)
    return newname


# ---------------------------------------------------------------------
# LISTE DES IMAGES D’UNE PROPRIÉTÉ
# GET /api/properties/<id>/images/
# ---------------------------------------------------------------------
@images_bp.route("/<int:property_id>/images/", methods=["GET"])
@jwt_required()
def list_images(property_id):
    """
    Récupère toutes les images liées à une propriété.
    """
    prop = Property.query.get_or_404(property_id)
    return jsonify([
        {
            "id": img.id,
            "filename": img.filename,
            "is_primary": img.is_primary,
            "uploaded_at": img.uploaded_at.isoformat()
        } for img in prop.images
    ])


# ---------------------------------------------------------------------
# AJOUTER DES IMAGES À UNE PROPRIÉTÉ
# POST /api/properties/<id>/images/
# ---------------------------------------------------------------------
@images_bp.route("/<int:property_id>/images/", methods=["POST"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def add_images(property_id):
    """
    Upload et ajoute une ou plusieurs images à une propriété.
    La première image envoyée peut être définie comme principale.
    """
    prop = Property.query.get_or_404(property_id)
    files = request.files.getlist("images")

    if not files:
        return jsonify({"error": "Aucun fichier envoyé"}), 400

    for i, f in enumerate(files):
        fname = save_file(f)
        img = PropertyImage(
            property_id=prop.id,
            filename=fname,
            is_primary=(i == 0 and not prop.images)  # première image si aucune principale
        )
        db.session.add(img)

    db.session.commit()
    return jsonify({"msg": "images added"}), 201


# ---------------------------------------------------------------------
# METTRE À JOUR UNE IMAGE (changer is_primary)
# PUT /api/properties/images/<image_id>
# ---------------------------------------------------------------------
@images_bp.route("/images/<int:image_id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def update_image(image_id):
    """
    Met à jour une image (exemple : changer is_primary).
    """
    img = PropertyImage.query.get_or_404(image_id)
    data = request.get_json() or {}

    if "is_primary" in data and data["is_primary"]:
        # Réinitialiser les autres images principales
        PropertyImage.query.filter_by(
            property_id=img.property_id, is_primary=True
        ).update({"is_primary": False})

        img.is_primary = True

    db.session.commit()
    return jsonify({"msg": "updated"})


# ---------------------------------------------------------------------
# SUPPRIMER UNE IMAGE
# DELETE /api/properties/images/<image_id>
# ---------------------------------------------------------------------
@images_bp.route("/images/<int:image_id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def delete_image(image_id):
    """
    Supprime une image d’une propriété (et supprime aussi le fichier).
    """
    img = PropertyImage.query.get_or_404(image_id)

    # Supprime le fichier du disque si présent
    folder = current_app.config["UPLOAD_FOLDER"]
    filepath = os.path.join(folder, img.filename)
    if os.path.exists(filepath):
        os.remove(filepath)

    db.session.delete(img)
    db.session.commit()
    return jsonify({"msg": "deleted"})
