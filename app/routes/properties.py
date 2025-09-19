from flask import Blueprint, request, jsonify, current_app, url_for
from app.extensions import db
from app.models import Property, PropertyType, PropertyImage, PropertyFeature, User
from app.utils import roles_required
from flask_jwt_extended import jwt_required, get_jwt_identity, get_jwt
from werkzeug.utils import secure_filename
import os
# import traceback
from datetime import datetime
from decimal import Decimal

# Blueprint pour les propriétés
props_bp = Blueprint("properties", __name__)

# Configuration pour l'upload d'images
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
UPLOAD_FOLDER = 'uploads/properties'

def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def ensure_upload_folder():
    """Créer le dossier d'upload s'il n'existe pas"""
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)

# ---------------------------------------------------------------------
# LISTER TOUTES LES PROPRIÉTÉS
# GET /api/properties
# ---------------------------------------------------------------------
@props_bp.route("/", methods=["GET"])
def list_properties():
    """
    Récupère toutes les propriétés avec pagination et filtres optionnels
    """
    try:
        # Paramètres de pagination
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        
        # Paramètres de filtrage
        city = request.args.get('city')
        property_type_id = request.args.get('type_id')
        is_published = request.args.get('published')
        agent_id = request.args.get('agent_id')
        min_price = request.args.get('min_price')
        max_price = request.args.get('max_price')
        
        # Construction de la query
        query = Property.query
        
        # Jointures pour récupérer les données liées
        query = query.join(PropertyType, Property.property_type_id == PropertyType.id, isouter=True)
        query = query.join(User, Property.agent_id == User.id, isouter=True)
        
        # Application des filtres
        if city:
            query = query.filter(Property.city.ilike(f'%{city}%'))
        
        if property_type_id:
            query = query.filter(Property.property_type_id == property_type_id)
        
        if is_published is not None:
            query = query.filter(Property.is_published == (is_published.lower() == 'true'))
        
        if agent_id:
            query = query.filter(Property.agent_id == agent_id)
        
        if min_price:
            query = query.filter(Property.price >= Decimal(min_price))
        
        if max_price:
            query = query.filter(Property.price <= Decimal(max_price))
        
        # Tri par date de création (plus récent en premier)
        query = query.order_by(Property.created_at.desc())
        
        # Pagination
        properties = query.paginate(
            page=page, 
            per_page=per_page, 
            error_out=False
        )
        
        # Formatage des résultats
        result = []
        images = []  # ✅ on initialise
        primary_image = None

        for prop in properties.items:
            # Récupération de l'image principale
            images = [url_for("uploaded_file", filename=img.filename, _external=True) for img in prop.images]
            for img in prop.images:
                if img.is_primary:
                    primary_image = url_for("uploaded_file", filename=img.filename, _external=True)
                    break
            if not primary_image and prop.images:
                primary_image = url_for("uploaded_file", filename=prop.images[0].filename, _external=True)
            
            print(images)
            # Récupération des features
            features_list = [feature.name for feature in prop.features]
            
            result.append({
                "id": prop.id,
                "title": prop.title if hasattr(prop, 'title') else f"{prop.property_type.label if prop.property_type else prop.type} - {prop.city}",
                "type": prop.type,
                "description": prop.description,
                "price": float(prop.price) if prop.price else None,
                "map_location": prop.map_location,
                "address": prop.address,
                "city": prop.city,
                "rooms": prop.rooms,
                "bathrooms": prop.bathrooms,
                "parking_spaces": prop.parking_spaces,
                "area": prop.area,
                "year": prop.year,
                "is_published": prop.is_published,
                "delay": prop.delay.isoformat() if prop.delay else None,
                "created_at": prop.created_at.isoformat(),
                "updated_at": prop.updated_at.isoformat() if prop.updated_at else None,
                "primary_image": primary_image,
                "images": images,
                "features": features_list,
                "property_type": {
                    "id": prop.property_type.id,
                    "label": prop.property_type.label
                } if prop.property_type else None,
                "agent": {
                    "id": prop.agent.id,
                    "name": f"{prop.agent.firstname} {prop.agent.lastname}".strip() or prop.agent.label,
                    "email": prop.agent.email
                } if prop.agent else None
            })
        
        return jsonify({
            "data": result,
            "total": properties.total,
            "pages": properties.pages,
            "current_page": properties.page,
            "per_page": properties.per_page,
            "has_next": properties.has_next,
            "has_prev": properties.has_prev
        })
        
    except Exception as e:
        # traceback.print_exc()
        current_app.logger.error(f"Erreur lors de la récupération des propriétés: {str(e)}")
        return jsonify({"error": "Erreur interne du serveur"}), 500


# ---------------------------------------------------------------------
# RÉCUPÉRER UNE PROPRIÉTÉ SPÉCIFIQUE
# GET /api/properties/<id>
# ---------------------------------------------------------------------
@props_bp.route("/<int:id>", methods=["GET"])
def get_property(id):
    """
    Récupère une propriété spécifique par son ID
    """
    try:
        prop = Property.query.get_or_404(id)
        
        # Images de la propriété
        images = []

        # for prop in properties.items:
        #     # Récupération de l'image principale
        #     images = [url_for("uploaded_file", filename=img.filename, _external=True) for img in prop.images]
        #     for img in prop.images:
        #         if img.is_primary:
        #             primary_image = url_for("uploaded_file", filename=img.filename, _external=True)
        #             break
        #     if not primary_image and prop.images:
        #         primary_image = url_for("uploaded_file", filename=prop.images[0].filename, _external=True)
            
        #     print(images)
        #     # Récupération des features
            
        for img in prop.images:
            images.append({
                "id": img.id,
                "filename": img.filename,
                "url": url_for("uploaded_file", filename=img.filename, _external=True),
                "is_primary": img.is_primary,
                "uploaded_at": img.uploaded_at.isoformat()
            })
        
        # Features de la propriété
        features = [{"id": f.id, "name": f.name} for f in prop.features]
        
        result = {
            "id": prop.id,
            "title": prop.title if hasattr(prop, 'title') else f"{prop.property_type.label if prop.property_type else prop.type} - {prop.city}",
            "type": prop.type,
            "description": prop.description,
            "price": float(prop.price) if prop.price else None,
            "map_location": prop.map_location,
            "address": prop.address,
            "city": prop.city,
            "rooms": prop.rooms,
            "bathrooms": prop.bathrooms,
            "parking_spaces": prop.parking_spaces,
            "area": prop.area,
            "year": prop.year,
            "is_published": prop.is_published,
            "delay": prop.delay.isoformat() if prop.delay else None,
            "created_at": prop.created_at.isoformat(),
            "updated_at": prop.updated_at.isoformat() if prop.updated_at else None,
            "images": images,
            "features": features,
            "property_type": {
                "id": prop.property_type.id,
                "label": prop.property_type.label,
                "description": prop.property_type.description
            } if prop.property_type else None,
            "agent": {
                "id": prop.agent.id,
                "name": f"{prop.agent.firstname} {prop.agent.lastname}".strip() or prop.agent.label,
                "email": prop.agent.email
            } if prop.agent else None
        }
        
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération de la propriété {id}: {str(e)}")
        return jsonify({"error": "Erreur interne du serveur"}), 500



# Ajoutez cette route à votre fichier de routes Flask existant

@props_bp.route("/popular", methods=["GET"])
def get_popular_properties():
    """
    Récupère les propriétés populaires (limité à 3 pour la section d'accueil)
    """
    try:
        # Récupération des 3 propriétés les plus récentes publiées
        query = Property.query.filter_by(is_published=True)
        
        # Jointures pour récupérer les données liées
        query = query.join(PropertyType, Property.property_type_id == PropertyType.id, isouter=True)
        query = query.join(User, Property.agent_id == User.id, isouter=True)
        
        # Tri par date de création (plus récent en premier) et limite à 3
        properties = query.order_by(Property.created_at.desc()).limit(3).all()
        
        # Formatage des résultats
        result = []
        
        for prop in properties:
            # Récupération de l'image principale
            primary_image = None
            for img in prop.images:
                if img.is_primary:
                    primary_image = url_for("uploaded_file", filename=img.filename, _external=True)
                    break
            if not primary_image and prop.images:
                primary_image = url_for("uploaded_file", filename=prop.images[0].filename, _external=True)
            
            # Format FCFA pour le prix
            formatted_price = f"{int(prop.price):,} FCFA".replace(',', ' ') if prop.price else "Prix sur demande"
            
            # Construction de la location (ville + pays)
            location = f"{prop.city}, Bénin" if prop.city else "Bénin"
            
            result.append({
                "id": prop.id,
                "title": prop.title if hasattr(prop, 'title') else f"{prop.property_type.label if prop.property_type else prop.type} - {prop.city}",
                "type": prop.property_type.label if prop.property_type else prop.type,
                "location": location,
                "price": formatted_price,
                "surface": f"{prop.area} m²" if prop.area else "Surface non précisée",
                "rooms": prop.rooms,
                "image": primary_image or "https://images.unsplash.com/photo-1560518883-ce09059eeffa?ixlib=rb-4.0.3&auto=format&fit=crop&w=1470&q=80"  # Image par défaut
            })
        
        return jsonify({
            "success": True,
            "data": result
        })
        
    except Exception as e:
        # traceback.print_exc()
        current_app.logger.error(f"Erreur lors de la récupération des propriétés populaires: {str(e)}")
        return jsonify({
            "success": False,
            "error": "Erreur interne du serveur"
        }), 500

# ---------------------------------------------------------------------
# CRÉER UNE NOUVELLE PROPRIÉTÉ
# POST /api/properties
# ---------------------------------------------------------------------
@props_bp.route("/", methods=["POST"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def create_property():
    """
    Crée une nouvelle propriété
    """
    try:
        # Récupération de l'utilisateur connecté
        identity = get_jwt_identity()
        user_id = int(identity)         # convertit en entier
        user = User.query.get(user_id)
        
        # Récupération des données du formulaire
        data = request.form.to_dict()
        print("Type de data:", type(data))
        print("Contenu de data:", data)

        files = request.files.getlist('images')
        
        # Validation des champs obligatoires
        required_fields = ['title', 'type', 'description', 'address', 'city', 'price', 'property_type_id']
        for field in required_fields:
            if not data.get(field):
                return jsonify({"error": f"Le champ '{field}' est obligatoire"}), 400
        
        # Vérification que le type de propriété existe
        property_type_id = int(data.get('property_type_id'))
        property_type = PropertyType.query.get(property_type_id)
        if not property_type:
            return jsonify({"error": "Type de propriété invalide"}), 400
        
        # Création de la nouvelle propriété
        new_property = Property(
            title=data.get('title'),
            type=data.get('type'),
            description=data.get('description'),
            price=Decimal(data.get('price')) if data.get('price') else None,
            map_location=data.get('map_location') or None,
            address=data.get('address'),
            city=data.get('city'),
            rooms=int(data.get('rooms')) if data.get('rooms') else None,
            bathrooms=int(data.get('bathrooms')) if data.get('bathrooms') else None,
            parking_spaces=int(data.get('parking_spaces')) if data.get('parking_spaces') else None,
            area=data.get('area') or None,
            year=int(data.get('year')) if data.get('year') else None,
            is_published=data.get('is_published', '').lower() == 'true',
            delay=datetime.fromisoformat(data.get('delay').replace('Z', '+00:00')) if data.get('delay') else None,
            agent_id=user_id,
            property_type_id=int(data.get('property_type_id'))
        )
        
        db.session.add(new_property)
        db.session.flush()  # Pour obtenir l'ID de la propriété
        
        # Traitement des images
        ensure_upload_folder()
        primary_image_index = int(data.get('primary_image_index', 0))
        
        for idx, file in enumerate(files):
            if file and allowed_file(file.filename):
                # Génération d'un nom de fichier unique
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                filename = f"{new_property.id}_{timestamp}_{idx}_{secure_filename(file.filename)}"
                
                # Sauvegarde du fichier
                file_path = os.path.join(UPLOAD_FOLDER, filename)
                file.save(file_path)
                
                # Création de l'enregistrement en base
                property_image = PropertyImage(
                    property_id=new_property.id,
                    filename=filename,
                    is_primary=(idx == primary_image_index)
                )
                db.session.add(property_image)
        
        # Traitement des features
        if data.get('features'):
            import json
            try:
                features_list = json.loads(data.get('features'))
                for feature_name in features_list:
                    if feature_name.strip():
                        feature = PropertyFeature(
                            property_id=new_property.id,
                            name=feature_name.strip()
                        )
                        db.session.add(feature)
            except json.JSONDecodeError:
                # Si ce n'est pas du JSON, traiter comme une chaîne séparée par des virgules
                features_list = [f.strip() for f in data.get('features').split(',') if f.strip()]
                for feature_name in features_list:
                    feature = PropertyFeature(
                        property_id=new_property.id,
                        name=feature_name
                    )
                    db.session.add(feature)
        
        db.session.commit()
        
        return jsonify({
            "id": new_property.id,
            "message": "Propriété créée avec succès"
        }), 201
        
    except Exception as e:
        db.session.rollback()
        # traceback.print_exc()
        current_app.logger.error(f"Erreur lors de la création de la propriété: {str(e)}")
        return jsonify({"error": f"Erreur lors de la création: {str(e)}"}), 500


# ---------------------------------------------------------------------
# MODIFIER UNE PROPRIÉTÉ
# PUT /api/properties/<id>
# ---------------------------------------------------------------------
@props_bp.route("/<int:id>", methods=["PUT"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def update_property(id):
    """
    Met à jour une propriété existante
    """
    try:
        prop = Property.query.get_or_404(id)
        
        # Vérification des droits (un agent ne peut modifier que ses propriétés)
        user_id = int(get_jwt_identity())
        # Récupère les claims du JWT (ici le rôle)
        claims = get_jwt()
        user_role = claims.get("role")  # "admin", "editor", "agent
        
        if user_role == "agent" and prop.agent_id != user_id:
            return jsonify({"error": "Vous n'avez pas le droit de modifier cette propriété"}), 403
        
        # Récupération des données
        data = request.form.to_dict()
        files = request.files.getlist('images')
        
        # Mise à jour des champs
        if 'title' in data:
            prop.title = data['title']
        if 'type' in data:
            prop.type = data['type']
        if 'description' in data:
            prop.description = data['description']
        if 'price' in data:
            prop.price = Decimal(data['price']) if data['price'] else None
        if 'map_location' in data:
            prop.map_location = data['map_location'] or None
        if 'address' in data:
            prop.address = data['address']
        if 'city' in data:
            prop.city = data['city']
        if 'rooms' in data:
            prop.rooms = int(data['rooms']) if data['rooms'] else None
        if 'bathrooms' in data:
            prop.bathrooms = int(data['bathrooms']) if data['bathrooms'] else None
        if 'parking_spaces' in data:
            prop.parking_spaces = int(data['parking_spaces']) if data['parking_spaces'] else None
        if 'area' in data:
            prop.area = data['area'] or None
        if 'year' in data:
            prop.year = int(data['year']) if data['year'] else None
        if 'is_published' in data:
            prop.is_published = data['is_published'].lower() == 'true'
        if 'delay' in data:
            prop.delay = datetime.fromisoformat(data['delay'].replace('Z', '+00:00')) if data['delay'] else None
        if 'property_type_id' in data:
            property_type = PropertyType.query.get(data['property_type_id'])
            if not property_type:
                return jsonify({"error": "Type de propriété invalide"}), 400
            prop.property_type_id = int(data['property_type_id'])
        
        prop.updated_at = datetime.utcnow()
        
        # Traitement des nouvelles images si fournies
        if files:
            ensure_upload_folder()
            primary_image_index = int(data.get('primary_image_index', 0))
            
            for idx, file in enumerate(files):
                if file and allowed_file(file.filename):
                    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                    filename = f"{prop.id}_{timestamp}_{idx}_{secure_filename(file.filename)}"
                    
                    file_path = os.path.join(UPLOAD_FOLDER, filename)
                    file.save(file_path)
                    
                    property_image = PropertyImage(
                        property_id=prop.id,
                        filename=filename,
                        is_primary=(idx == primary_image_index)
                    )
                    db.session.add(property_image)
        
        # Mise à jour des features si fournies
        if 'features' in data:
            # Supprimer les anciennes features
            PropertyFeature.query.filter_by(property_id=prop.id).delete()
            
            # Ajouter les nouvelles
            import json
            try:
                features_list = json.loads(data['features'])
                for feature_name in features_list:
                    if feature_name.strip():
                        feature = PropertyFeature(
                            property_id=prop.id,
                            name=feature_name.strip()
                        )
                        db.session.add(feature)
            except json.JSONDecodeError:
                features_list = [f.strip() for f in data['features'].split(',') if f.strip()]
                for feature_name in features_list:
                    feature = PropertyFeature(
                        property_id=prop.id,
                        name=feature_name
                    )
                    db.session.add(feature)
        
        db.session.commit()
        
        return jsonify({
            "id": prop.id,
            "message": "Propriété mise à jour avec succès"
        })
        
    except Exception as e:
        db.session.rollback()
        current_app.logger.error(f"Erreur lors de la mise à jour de la propriété {id}: {str(e)}")
        return jsonify({"error": f"Erreur lors de la mise à jour: {str(e)}"}), 500


# ---------------------------------------------------------------------
# SUPPRIMER UNE PROPRIÉTÉ
# DELETE /api/properties/<id>
# ---------------------------------------------------------------------
@props_bp.route("/<int:id>", methods=["DELETE"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def delete_property(id):
    """
    Supprime une propriété
    """
    try:
        prop = Property.query.get_or_404(id)
        
        # Vérification des droits
        user_id = int(get_jwt_identity())

        # Récupère les claims du JWT (ici le rôle)
        claims = get_jwt()
        user_role = claims.get("role")  # "admin", "editor", "agent", etc.
        
        if user_role == "agent" and prop.agent_id != user_id:
            return jsonify({"error": "Vous n'avez pas le droit de supprimer cette propriété"}), 403
        
        # Suppression des fichiers images
        for image in prop.images:
            file_path = os.path.join(UPLOAD_FOLDER, image.filename)
            if os.path.exists(file_path):
                os.remove(file_path)
        
        # Suppression en base (les relations sont supprimées automatiquement grâce au cascade)
        db.session.delete(prop)
        db.session.commit()
        
        return jsonify({"message": "Propriété supprimée avec succès"})
        
    except Exception as e:
        db.session.rollback()
        # traceback.print_exc()
        current_app.logger.error(f"Erreur lors de la suppression de la propriété {id}: {str(e)}")
        return jsonify({"error": f"Erreur lors de la suppression: {str(e)}"}), 500


# ---------------------------------------------------------------------
# STATISTIQUES DES PROPRIÉTÉS
# GET /api/properties/stats
# ---------------------------------------------------------------------
@props_bp.route("/stats", methods=["GET"])
@jwt_required()
@roles_required("admin", "editor", "agent")
def properties_stats():
    """
    Retourne les statistiques des propriétés
    """
    try:
        # Stats générales
        total_properties = Property.query.count()
        published_properties = Property.query.filter_by(is_published=True).count()
        draft_properties = total_properties - published_properties
        
        # Stats par type
        type_stats = db.session.query(
            PropertyType.label,
            db.func.count(Property.id).label('count')
        ).join(Property).group_by(PropertyType.label).all()
        
        # Stats par ville
        city_stats = db.session.query(
            Property.city,
            db.func.count(Property.id).label('count')
        ).group_by(Property.city).order_by(db.func.count(Property.id).desc()).limit(10).all()
        
        # Stats par agent
        agent_stats = db.session.query(
            User.firstname,
            User.lastname,
            db.func.count(Property.id).label('count')
        ).join(Property).group_by(User.id, User.firstname, User.lastname).all()
        
        # Prix moyens par type
        price_stats = db.session.query(
            PropertyType.label,
            db.func.avg(Property.price).label('avg_price'),
            db.func.min(Property.price).label('min_price'),
            db.func.max(Property.price).label('max_price')
        ).join(Property).filter(Property.price.isnot(None)).group_by(PropertyType.label).all()
        
        result = {
            "general": {
                "total": total_properties,
                "published": published_properties,
                "drafts": draft_properties
            },
            "by_type": [{"type": t[0], "count": t[1]} for t in type_stats],
            "by_city": [{"city": c[0], "count": c[1]} for c in city_stats],
            "by_agent": [{"agent": f"{a[0]} {a[1]}".strip(), "count": a[2]} for a in agent_stats],
            "prices": [
                {
                    "type": p[0], 
                    "avg_price": float(p[1]) if p[1] else 0,
                    "min_price": float(p[2]) if p[2] else 0,
                    "max_price": float(p[3]) if p[3] else 0
                } for p in price_stats
            ]
        }
        
        return jsonify(result)
        
    except Exception as e:
        current_app.logger.error(f"Erreur lors de la récupération des statistiques: {str(e)}")
        return jsonify({"error": "Erreur interne du serveur"}), 500