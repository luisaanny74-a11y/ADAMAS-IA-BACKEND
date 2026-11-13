import json

from extensions import db
from models import SessaoSabatina
from services.classificador_service import gerar_explicacao, gerar_proxima_pergunta

# ══════════════════════════════════════════════════════════
# SERVICE — MONTAGEM DE RESPOSTA E RESUMO DA SABATINA
# Placar mantido em memória, por documento, durante a sessão
# ══════════════════════════════════════════════════════════

placar_por_documento = {}


def montar_resposta_sabatina(pergunta, resposta_usuario, classificacao,
                              historico, contexto, doc_nome, prox_pergunta_ref=None):
    """
    Monta a resposta final da sabatina: o backend escreve o prefixo
    de classificação — o modelo nunca controla esse formato.
    """
    prefixos = {
        'CORRETO':              '[CORRETO]',
        'PARCIALMENTE CORRETO': '[PARCIALMENTE CORRETO]',
        'INCORRETO':            '[INCORRETO]'
    }

    if doc_nome not in placar_por_documento:
        placar_por_documento[doc_nome] = {
            'correto': 0, 'parcial': 0, 'incorreto': 0, 'detalhes': []
        }

    placar = placar_por_documento[doc_nome]
    if classificacao == 'CORRETO':
        placar['correto'] += 1
    elif classificacao == 'PARCIALMENTE CORRETO':
        placar['parcial'] += 1
    else:
        placar['incorreto'] += 1

    placar['detalhes'].append({
        'pergunta':      pergunta[:200],
        'resposta':      resposta_usuario[:200],
        'classificacao': classificacao
    })

    explicacao    = gerar_explicacao(pergunta, resposta_usuario, classificacao, contexto)
    prox_pergunta = gerar_proxima_pergunta(historico, contexto)

    if prox_pergunta_ref is not None:
        prox_pergunta_ref[0] = prox_pergunta

    return f"{prefixos[classificacao]} — {explicacao}\n\n{prox_pergunta}"


def gerar_resumo_final(doc_nome, doc_obj):
    """
    Gera o resumo final da sabatina com base no placar REAL acumulado
    no backend, e persiste a sessão no banco para o dashboard histórico.
    """
    if doc_nome not in placar_por_documento:
        return "Sabatina encerrada. Nenhuma pergunta foi respondida."

    placar = placar_por_documento[doc_nome]
    total  = placar['correto'] + placar['parcial'] + placar['incorreto']

    if total == 0:
        return "Sabatina encerrada. Nenhuma pergunta foi respondida."

    pct = round((placar['correto'] / total) * 100)
    if pct >= 80:
        avaliacao = "Desempenho sólido. Domínio adequado do conteúdo."
    elif pct >= 50:
        avaliacao = "Desempenho parcial. Revise os pontos incorretos antes da prova."
    else:
        avaliacao = "Desempenho insuficiente. Recomenda-se rever o material completo."

    sessao = SessaoSabatina(
        documento_id=doc_obj.id, total=total,
        correto=placar['correto'], parcial=placar['parcial'],
        incorreto=placar['incorreto'], percentual=pct,
        avaliacao=avaliacao,
        detalhes=json.dumps(placar['detalhes'], ensure_ascii=False)
    )
    db.session.add(sessao)

    linhas = ["◈ RESUMO DA SABATINA\n"]
    linhas.append(f"Total de perguntas: {total}")
    linhas.append(f"✓ Corretas:              {placar['correto']}")
    linhas.append(f"~ Parcialmente corretas: {placar['parcial']}")
    linhas.append(f"✗ Incorretas:            {placar['incorreto']}\n")

    if placar['detalhes']:
        linhas.append("Detalhes:")
        for i, d in enumerate(placar['detalhes'], 1):
            s = '✓' if d['classificacao'] == 'CORRETO' else ('~' if d['classificacao'] == 'PARCIALMENTE CORRETO' else '✗')
            linhas.append(f"{i}. [{s}] {d['pergunta']}")
            linhas.append(f"    Resposta: {d['resposta']}")
            linhas.append(f"    Resultado: {d['classificacao']}\n")

    linhas.append(f"Avaliação: {avaliacao}")
    linhas.append("\nModo consulta reativado.")

    placar_por_documento[doc_nome] = {'correto': 0, 'parcial': 0, 'incorreto': 0, 'detalhes': []}
    return "\n".join(linhas)
