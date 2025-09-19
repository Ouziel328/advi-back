from flask import Flask
from .extensions import db, jwt, migrate
from flask_cors import CORS
from app.routes.property_images import roles_required

# Import des routes
from app.routes.users import users_bp
from app.routes.properties import props_bp
from app.routes.property_images import images_bp
from app.routes.auth import auth_bp
from app.routes.admin import admin_bp
from app.routes.property_types import types_bp
from app.utils import init_mail
# from .routes.admin import settings_bp

def create_app():
    app = Flask(__name__)
    app.config.from_object("app.config.Config")
    init_mail(app)
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    
    CORS(app,  supports_credentials=True)  # autorise le front Next.js

    
    # Enregistrement des Blueprints
    app.register_blueprint(users_bp, url_prefix="/api/users")
    app.register_blueprint(props_bp, url_prefix="/api/properties")
    app.register_blueprint(images_bp, url_prefix="/api/images_properties")
    app.register_blueprint(auth_bp, url_prefix="/api/auth")
    app.register_blueprint(admin_bp, url_prefix="/api/admin")
    app.register_blueprint(types_bp, url_prefix="/api/property-types")
    # app.register_blueprint(settings_bp, url_prefix="/api/settings")
    return app


