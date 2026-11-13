import os

# ══════════════════════════════════════════════════════════
# CONFIGURAÇÕES GERAIS DO ADAMAS
# ══════════════════════════════════════════════════════════

class Config:
    SQLALCHEMY_DATABASE_URI = 'sqlite:///adamas.db'
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SECRET_KEY = os.environ.get('SECRET_KEY', 'adamas-dev-key-mude-em-producao')

    UPLOAD_FOLDER = 'temp_files'
    MODEL = 'mistral'
