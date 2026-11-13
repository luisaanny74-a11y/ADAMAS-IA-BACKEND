from datetime import datetime
from extensions import db

# ══════════════════════════════════════════════════════════
# MODEL — SESSÃO DE SABATINA
# ══════════════════════════════════════════════════════════

class SessaoSabatina(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    documento_id = db.Column(db.Integer, db.ForeignKey('documento.id'), nullable=False)
    data         = db.Column(db.DateTime, default=datetime.utcnow)
    total        = db.Column(db.Integer, default=0)
    correto      = db.Column(db.Integer, default=0)
    parcial      = db.Column(db.Integer, default=0)
    incorreto    = db.Column(db.Integer, default=0)
    percentual   = db.Column(db.Float, default=0.0)
    avaliacao    = db.Column(db.String(100), default='')
    detalhes     = db.Column(db.Text, default='[]')
