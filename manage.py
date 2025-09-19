# from app import create_app, db
# from app.models import User, RoleEnum
# app = create_app()

# with app.app_context():
#     if not User.query.filter_by(email="ouzielolou@gmail.com").first():
#         u = User(email="ouzielolou@gmail.com", firstname="Olou", lastname='Ouziel', role=RoleEnum.admin)
#         u.set_password("ouzielolou123!")
#         advi_1!
#         db.session.add(u); 
#         db.session.commit()
#         print("Admin created")

from flask import send_from_directory, session, jsonify
from datetime import timedelta
from app import create_app
from app.config import Config
import os

app = create_app()
# app.permanent_session_lifetime = timedelta(hours=2)  # ex: 2h


@app.route('/uploads/<path:filename>')
def uploaded_file(filename):
    """
    Sert les fichiers depuis uploads/ ou uploads/properties/
    """
    # Chemin vers /uploads
    uploads_path = os.path.join(os.path.abspath(os.path.dirname(__file__)), "uploads")
    print(uploads_path)

    # Vérifie d’abord si le fichier existe dans uploads/properties
    properties_path = os.path.join(uploads_path, "properties")
    prop_file = os.path.join(properties_path, filename)
    if os.path.exists(prop_file):
        return send_from_directory(properties_path, filename)

    # Sinon, essaie directement dans uploads/
    file_path = os.path.join(uploads_path, filename)
    if os.path.exists(file_path):
        return send_from_directory(uploads_path, filename)

    # Sinon 404
    return {"error": "File not found"}, 404


# @app.route("/profile")
# def profile():
#     user_id = session.get("user_id")
#     if not user_id:
#         return jsonify({"error": "Session expirée"}), 401
    
#     user = User.query.get(user_id)
#     return jsonify({"id": user.id, "email": user.email})

if __name__ == "__main__":
    app.run(debug=True)
