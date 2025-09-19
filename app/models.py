from datetime import datetime
from app.extensions import db
from werkzeug.security import generate_password_hash, check_password_hash
import enum


# ----- Enumération des rôles -----
class RoleEnum(str, enum.Enum):
    admin = "admin"
    editor = "editor"
    agent = "agent"

# ----- Utilisateur -----
class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(180), unique=True, nullable=False)
    firstname = db.Column(db.String(120))
    lastname = db.Column(db.String(120))
    label = db.Column(db.String(120))  # Nom complet ou autre label
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.Enum(RoleEnum), default=RoleEnum.agent)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    is_connected = db.Column(db.Boolean, default=False)

    # Relation avec les propriétés
    properties = db.relationship("Property", back_populates="agent", cascade="all, delete-orphan")

    # Méthodes de gestion du mot de passe
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)


# ----- Propriété -----
class Property(db.Model):
    __tablename__ = "properties"

    id = db.Column(db.Integer, primary_key=True)
    type = db.Column(db.String(50), nullable=False)
    title = db.Column(db.String(50))
    description = db.Column(db.Text)
    price = db.Column(db.Numeric(precision=12, scale=2))
    map_location = db.Column(db.String(500))
    address = db.Column(db.String(255)) #
    city = db.Column(db.String(120))
    rooms = db.Column(db.Integer)
    bathrooms = db.Column(db.Integer)
    parking_spaces = db.Column(db.Integer)
    area = db.Column(db.String(50))  # m²
    year = db.Column(db.Integer)
    is_published = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, onupdate=datetime.utcnow)
    delay = db.Column(db.DateTime)

    # Relation avec l'agent
    agent_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    agent = db.relationship("User", back_populates="properties")

    # Relations avec images et features
    images = db.relationship("PropertyImage", back_populates="property", cascade="all, delete-orphan")
    features = db.relationship("PropertyFeature", back_populates="property", cascade="all, delete-orphan")

    # ... colonnes existantes ...
    property_type_id = db.Column(db.Integer, db.ForeignKey("property_types.id"), nullable=False)
    property_type = db.relationship("PropertyType", back_populates="properties")


# ----- Feature de propriété -----
class PropertyFeature(db.Model):
    __tablename__ = "property_features"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    property_id = db.Column(db.Integer, db.ForeignKey("properties.id"))
    property = db.relationship("Property", back_populates="features")


# ------------- Type de propriété -----
class PropertyType(db.Model):
    __tablename__ = "property_types"

    id = db.Column(db.Integer, primary_key=True)
    label = db.Column(db.String(100), nullable=False, unique=True)  # Ex: "Villa", "Studio"
    description = db.Column(db.Text, nullable=True)

    # Colonne pour savoir quel utilisateur a modifié le type
    created_by = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)

    # Relation avec Property
    properties = db.relationship("Property", back_populates="property_type")



# ----- Images de propriété -----
class PropertyImage(db.Model):
    __tablename__ = "property_images"

    id = db.Column(db.Integer, primary_key=True)
    property_id = db.Column(db.Integer, db.ForeignKey("properties.id"), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    is_primary = db.Column(db.Boolean, default=False)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow)

    property = db.relationship("Property", back_populates="images")


# ----- Messages de contact -----
class ContactMessage(db.Model):
    __tablename__ = "contact_messages"

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255))
    email = db.Column(db.String(255))
    phone = db.Column(db.String(50))
    message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# ----- Paramètres du site -----
class Setting(db.Model):
    __tablename__ = "settings"

    id = db.Column(db.Integer, primary_key=True)
    key = db.Column(db.String(120), unique=True, nullable=False)
    value = db.Column(db.Text)
