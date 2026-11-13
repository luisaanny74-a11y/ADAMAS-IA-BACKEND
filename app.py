import os
from flask import Flask
from flask_cors import CORS

from config import Config
from extensions import db, login_manager
from models import Usuario

# ══════════════════════════════════════════════════════════
# FÁBRICA DA APLICAÇÃO
# ══════════════════════════════════════════════════════════

def create_app():
    app = Flask(
        __name__,
        template_folder='../frontend-adamas-ia/templates',
        static_folder='../frontend-adamas-ia/static'
    )
    CORS(app)
    app.config.from_object(Config)

    db.init_app(app)
    login_manager.init_app(app)

    if not os.path.exists(Config.UPLOAD_FOLDER):
        os.makedirs(Config.UPLOAD_FOLDER)

    with app.app_context():
        db.create_all()

    # ── Registro dos Blueprints (Controllers) ──
    from controllers.auth_controller import auth_bp
    from controllers.principal_controller import principal_bp
    from controllers.documento_controller import documento_bp
    from controllers.chat_controller import chat_bp
    from controllers.dashboard_controller import dashboard_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(principal_bp)
    app.register_blueprint(documento_bp)
    app.register_blueprint(chat_bp)
    app.register_blueprint(dashboard_bp)

    return app


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, port=5000, threaded=True)
