from extensions import db
from models import Documento, Mensagem

# ══════════════════════════════════════════════════════════
# SERVICE — HELPERS DE DOCUMENTO E HISTÓRICO DE MENSAGENS
# ══════════════════════════════════════════════════════════

def get_doc(nome):
    return Documento.query.filter_by(nome=nome).first()


def historico_para_lista(doc):
    return [
        {"role": m.role, "content": m.content, "pergunta_pura": m.pergunta_pura}
        for m in doc.mensagens
    ]


def salvar_mensagem(doc, role, content, pergunta_pura=None):
    m = Mensagem(role=role, content=content,
                 pergunta_pura=pergunta_pura, documento_id=doc.id)
    db.session.add(m)


def limpar_mensagens(doc):
    Mensagem.query.filter_by(documento_id=doc.id).delete()
