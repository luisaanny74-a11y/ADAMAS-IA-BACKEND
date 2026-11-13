from extensions import db

# ══════════════════════════════════════════════════════════
# MODEL — MENSAGEM
# ══════════════════════════════════════════════════════════

class Mensagem(db.Model):
    id            = db.Column(db.Integer, primary_key=True)
    role          = db.Column(db.String(20), nullable=False)
    content       = db.Column(db.Text, nullable=False)
    pergunta_pura = db.Column(db.Text, nullable=True)
    documento_id  = db.Column(db.Integer, db.ForeignKey('documento.id'), nullable=False)
