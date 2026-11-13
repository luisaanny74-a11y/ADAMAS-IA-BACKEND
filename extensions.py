from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

# ══════════════════════════════════════════════════════════
# EXTENSÕES COMPARTILHADAS
# Instanciadas aqui e inicializadas em app.py com init_app()
# para evitar importação circular entre models e controllers
# ══════════════════════════════════════════════════════════

db = SQLAlchemy()
login_manager = LoginManager()
login_manager.login_view = 'auth.login_page'
