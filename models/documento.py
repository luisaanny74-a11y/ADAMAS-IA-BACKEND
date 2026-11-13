from extensions import db

# ══════════════════════════════════════════════════════════
# MODEL — DOCUMENTO
# ══════════════════════════════════════════════════════════

class Documento(db.Model):
    id        = db.Column(db.Integer, primary_key=True)
    nome      = db.Column(db.String(500), unique=True, nullable=False)
    conteudo  = db.Column(db.Text, nullable=False)
    modo      = db.Column(db.String(20), default='consulta')
    mensagens = db.relationship('Mensagem', backref='documento',
                                cascade='all, delete-orphan', lazy=True)
    sessoes   = db.relationship('SessaoSabatina', backref='documento',
                                cascade='all, delete-orphan', lazy=True)
