import ollama
from flask import Blueprint, request, jsonify
from flask_login import login_required

import state
from extensions import db
from config import Config
from models import Mensagem
from services.documento_service import get_doc, historico_para_lista, salvar_mensagem, limpar_mensagens
from services.ia_service import prompt_consulta, prompt_inicio_sabatina
from services.classificador_service import classificar_resposta
from services.sabatina_service import montar_resposta_sabatina, gerar_resumo_final, placar_por_documento
from utils.gatilhos import detectar_modo, eh_saudacao, resposta_saudacao

MODEL = Config.MODEL

# ══════════════════════════════════════════════════════════
# CONTROLLER — CHAT (consulta e sabatina)
# ══════════════════════════════════════════════════════════

chat_bp = Blueprint('chat', __name__)


@chat_bp.route('/get-chat-history', methods=['POST'])
@login_required
def get_chat_history():
    data     = request.json
    filename = data.get("filename", "")
    if not filename:
        return jsonify({"ok": False, "history": []})
    doc = get_doc(filename)
    if not doc:
        return jsonify({"ok": True, "history": []})
    history = [
        {"role": m.role, "content": m.content}
        for m in doc.mensagens if m.role in ('user', 'assistant')
    ]
    return jsonify({"ok": True, "history": history})


@chat_bp.route('/chat', methods=['POST'])
@login_required
def chat():
    data = request.json
    msg  = data.get("message", "")

    if not state.contexto_atual:
        return jsonify({"reply": "Aguardando sincronização de fragmento técnico (PDF/DOCX)."})

    doc = get_doc(state.documento_atual_nome)
    if not doc:
        return jsonify({"reply": "Documento não encontrado no banco."})

    modo_anterior = doc.modo
    novo_modo     = detectar_modo(msg, modo_anterior)
    doc.modo      = novo_modo
    historico     = historico_para_lista(doc)
    reply         = ""

    # ── TRANSIÇÃO: consulta → sabatina ──
    if novo_modo == 'sabatina' and modo_anterior != 'sabatina':
        limpar_mensagens(doc)
        historico = []
        placar_por_documento[state.documento_atual_nome] = {
            'correto': 0, 'parcial': 0, 'incorreto': 0, 'detalhes': []
        }
        msgs_ollama = [
            {"role": "system", "content": prompt_inicio_sabatina(state.contexto_atual)},
            {"role": "user",   "content": "Inicie a sabatina."}
        ]
        try:
            result = ollama.chat(model=MODEL, messages=msgs_ollama)
            reply  = result['message']['content'].strip()
            if not reply.endswith('?'):
                reply += '?'
            salvar_mensagem(doc, 'assistant', reply, pergunta_pura=reply)
        except:
            reply = "Erro ao iniciar sabatina."

    # ── TRANSIÇÃO: sabatina → consulta ──
    elif novo_modo == 'consulta' and modo_anterior == 'sabatina':
        reply = gerar_resumo_final(state.documento_atual_nome, doc)
        limpar_mensagens(doc)
        salvar_mensagem(doc, 'assistant', reply)

    # ── MODO SABATINA: classificação em duas etapas ──
    elif novo_modo == 'sabatina':
        ultima_msg = (Mensagem.query
                      .filter_by(documento_id=doc.id, role='assistant')
                      .order_by(Mensagem.id.desc()).first())
        ultima_pergunta = ""
        if ultima_msg:
            ultima_pergunta = ultima_msg.pergunta_pura or ultima_msg.content

        classificacao = classificar_resposta(ultima_pergunta, msg, state.contexto_atual)
        salvar_mensagem(doc, 'user', msg)
        historico = historico_para_lista(doc)

        prox_ref = [None]
        reply = montar_resposta_sabatina(
            ultima_pergunta, msg, classificacao,
            historico, state.contexto_atual, state.documento_atual_nome, prox_ref
        )
        salvar_mensagem(doc, 'assistant', reply, pergunta_pura=prox_ref[0])

    # ── MODO CONSULTA ──
    else:
        if eh_saudacao(msg):
            reply = resposta_saudacao()
            salvar_mensagem(doc, 'user', msg)
            salvar_mensagem(doc, 'assistant', reply)
        else:
            msgs_ollama = [{"role": "system", "content": prompt_consulta(state.contexto_atual)}]
            for m in historico:
                if m["role"] in ('user', 'assistant'):
                    msgs_ollama.append({"role": m["role"], "content": m["content"]})
            msgs_ollama.append({"role": "user", "content": msg})
            try:
                result = ollama.chat(model=MODEL, messages=msgs_ollama)
                reply  = result['message']['content']
            except:
                reply = "Erro no núcleo ADAMAS."
            salvar_mensagem(doc, 'user', msg)
            salvar_mensagem(doc, 'assistant', reply)

    db.session.commit()

    placar_atual = None
    if novo_modo == 'sabatina' and state.documento_atual_nome in placar_por_documento:
        pl = placar_por_documento[state.documento_atual_nome]
        placar_atual = {
            "correto":   pl["correto"],
            "parcial":   pl["parcial"],
            "incorreto": pl["incorreto"],
            "total":     pl["correto"] + pl["parcial"] + pl["incorreto"]
        }

    return jsonify({"reply": reply, "modo": novo_modo, "placar": placar_atual})
