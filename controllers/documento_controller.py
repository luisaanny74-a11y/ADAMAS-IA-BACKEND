import os
from flask import Blueprint, request, jsonify
from flask_login import login_required

import state
from extensions import db
from config import Config
from models import Documento
from services.documento_service import get_doc, limpar_mensagens
from services.extracao_service import extrair_texto
from services.sabatina_service import placar_por_documento

# ══════════════════════════════════════════════════════════
# CONTROLLER — DOCUMENTOS
# Upload, troca de contexto, exclusão e reset
# ══════════════════════════════════════════════════════════

documento_bp = Blueprint('documento', __name__)


@documento_bp.route('/reset', methods=['POST'])
@login_required
def reset():
    doc = get_doc(state.documento_atual_nome)
    if doc:
        limpar_mensagens(doc)
        doc.modo = 'consulta'
        db.session.commit()
    placar_por_documento[state.documento_atual_nome] = {
        'correto': 0, 'parcial': 0, 'incorreto': 0, 'detalhes': []
    }
    state.contexto_atual = ""
    return jsonify({"message": "Protocolo de purga concluído."})


@documento_bp.route('/clear-context', methods=['POST'])
@login_required
def clear_context():
    doc = get_doc(state.documento_atual_nome)
    if doc:
        limpar_mensagens(doc)
        doc.modo = 'consulta'
        db.session.commit()
    state.contexto_atual = ""
    return jsonify({"message": "Fragmento desconectado."})


@documento_bp.route('/upload', methods=['POST'])
@login_required
def upload():
    if 'file' not in request.files:
        return jsonify({"error": "Nenhum arquivo"}), 400

    file     = request.files['file']
    filepath = os.path.join(Config.UPLOAD_FOLDER, file.filename)
    file.save(filepath)
    texto = extrair_texto(filepath)

    if texto:
        state.contexto_atual       = texto
        state.documento_atual_nome = file.filename

        doc = get_doc(file.filename)
        if not doc:
            doc = Documento(nome=file.filename, conteudo=texto, modo='consulta')
            db.session.add(doc)
            db.session.commit()
            chat_history = []
        else:
            doc.conteudo = texto
            doc.modo     = 'consulta'
            db.session.commit()
            chat_history = [
                {"role": m.role, "content": m.content}
                for m in doc.mensagens
                if m.role in ('user', 'assistant')
            ]

        os.remove(filepath)
        return jsonify({
            "text":              "Documento indexado!",
            "filename":          file.filename,
            "extracted_content": texto,
            "chat_history":      chat_history
        })
    else:
        if os.path.exists(filepath):
            os.remove(filepath)
        return jsonify({"error": "Erro ao ler arquivo."}), 400


@documento_bp.route('/switch-context', methods=['POST'])
@login_required
def switch_context():
    data     = request.json
    content  = data.get("content", "").strip()
    filename = data.get("filename", "").strip()
    if not content:
        return jsonify({"ok": False, "error": "Conteúdo vazio."}), 400

    state.contexto_atual       = content
    state.documento_atual_nome = filename

    doc = get_doc(filename)
    if not doc:
        doc = Documento(nome=filename, conteudo=content, modo='consulta')
        db.session.add(doc)
        db.session.commit()
        chat_history = []
    else:
        doc.conteudo = content
        doc.modo     = 'consulta'
        db.session.commit()
        chat_history = [
            {"role": m.role, "content": m.content}
            for m in doc.mensagens
            if m.role in ('user', 'assistant')
        ]

    return jsonify({"ok": True, "chat_history": chat_history, "modo": "consulta"})


@documento_bp.route('/delete-doc', methods=['POST'])
@login_required
def delete_doc():
    data     = request.json
    filename = data.get("filename", "").strip()
    if not filename:
        return jsonify({"ok": False, "error": "Nome inválido."}), 400

    doc = get_doc(filename)
    if doc:
        db.session.delete(doc)
        db.session.commit()

    if state.documento_atual_nome == filename:
        state.contexto_atual       = ""
        state.documento_atual_nome = ""
        placar_por_documento.pop(filename, None)

    return jsonify({"ok": True})
