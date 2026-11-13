import json
from flask import Blueprint, jsonify
from flask_login import login_required

from models import Documento, SessaoSabatina

# ══════════════════════════════════════════════════════════
# CONTROLLER — DASHBOARD DE DESEMPENHO HISTÓRICO
# ══════════════════════════════════════════════════════════

dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/dashboard', methods=['GET'])
@login_required
def dashboard():
    documentos = Documento.query.all()
    resultado  = []
    for doc in documentos:
        sessoes = (SessaoSabatina.query
                   .filter_by(documento_id=doc.id)
                   .order_by(SessaoSabatina.data.asc())
                   .all())
        if not sessoes:
            continue
        sessoes_data = []
        for s in sessoes:
            try:
                detalhes = json.loads(s.detalhes) if s.detalhes else []
            except:
                detalhes = []
            sessoes_data.append({
                "id": s.id, "data": s.data.strftime('%d/%m/%Y %H:%M'),
                "total": s.total, "correto": s.correto,
                "parcial": s.parcial, "incorreto": s.incorreto,
                "percentual": s.percentual, "avaliacao": s.avaliacao,
                "detalhes": detalhes
            })
        resultado.append({"documento": doc.nome, "sessoes": sessoes_data})
    return jsonify({"ok": True, "dados": resultado})
