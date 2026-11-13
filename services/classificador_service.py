import ollama
from config import Config

MODEL = Config.MODEL

# ══════════════════════════════════════════════════════════
# SERVICE — CLASSIFICADOR DE RESPOSTAS (DUAS CAMADAS)
# ══════════════════════════════════════════════════════════

def classificar_resposta(pergunta, resposta_usuario, contexto):
    """
    Classifica a resposta do usuário como CORRETO, PARCIALMENTE CORRETO
    ou INCORRETO. Usa duas camadas:
      1. Verificação determinística no backend (sem chamar o modelo)
      2. Classificador via IA, isolado do restante da conversa
    """
    resp_lower = resposta_usuario.lower().strip()
    perg_lower = pergunta.lower().strip()

    # ── Camada 1A: respostas de ignorância ──
    RESPOSTAS_INVALIDAS = [
        'não sei', 'nao sei', 'sei não', 'sei nao', 'n sei',
        'não tenho ideia', 'nao tenho ideia', 'sem ideia',
        'nenhuma ideia', 'ideia nenhuma', 'não lembro', 'nao lembro',
        'não lembro não', 'esqueci', 'não faço ideia', 'nao faco ideia',
        'não sei não', 'sei lá', 'sei la', 'talvez', 'acho que não',
        'não me lembro', 'não recordo', 'zero ideia', 'sem noção',
        'não tenho certeza', 'nao tenho certeza', 'não tenho conhecimento'
    ]
    for invalida in RESPOSTAS_INVALIDAS:
        if resp_lower == invalida or resp_lower.startswith(invalida + ' ') or resp_lower.startswith(invalida + ','):
            return 'INCORRETO'

    # ── Camada 1B: respostas fora do escopo da pergunta ──
    STOPWORDS = {'o', 'a', 'os', 'as', 'um', 'uma', 'de', 'do', 'da', 'dos', 'das',
                 'em', 'no', 'na', 'nos', 'nas', 'por', 'para', 'com', 'que', 'qual',
                 'quais', 'e', 'ou', 'se', 'ao', 'como', 'quando', 'onde',
                 'entre', 'sobre', 'sua', 'seu', 'ser', 'esta', 'sao', 'foi',
                 'tem', 'ter', 'diagrama', 'significado'}

    TERMOS_FORA_ESCOPO = [
        'banco de dados', 'database', 'mysql', 'postgresql', 'mongodb',
        'javascript', 'python', 'java', 'flutter', 'dart', 'react',
        'dba', 'sgbd', 'crud', 'select', 'insert', 'delete', 'update',
        'html', 'css', 'php', 'ruby', 'golang', 'kotlin', 'swift'
    ]

    palavras_perg = set(perg_lower.split()) - STOPWORDS
    palavras_resp = set(resp_lower.split()) - STOPWORDS
    resp_tem_termo_fora   = any(t in resp_lower for t in TERMOS_FORA_ESCOPO)
    resp_tem_palavra_perg = bool(palavras_perg & palavras_resp)

    if len(palavras_resp) <= 3 and not resp_tem_palavra_perg:
        if resp_tem_termo_fora and not resp_tem_palavra_perg:
            return 'INCORRETO'

    # ── Camada 2: classificador via IA, isolado ──
    msgs = [
        {
            "role": "system",
            "content": (
                "Você é um avaliador técnico rigoroso. "
                "Avalie APENAS se a resposta do usuário está correta com base no conteúdo.\n\n"
                f"CONTEÚDO:\n'''{contexto[:8000]}'''\n\n"
                "CLASSIFICAÇÕES:\n"
                "- CORRETO: tecnicamente precisa e completa.\n"
                "- PARCIALMENTE CORRETO: tem acerto mas incompleta ou imprecisa.\n"
                "- INCORRETO: errada, vaga, sem sentido técnico ou chute.\n\n"
                "Respostas vagas ou sem conhecimento = INCORRETO.\n"
                "Responda SOMENTE com uma dessas palavras:\n"
                "CORRETO\nPARCIALMENTE CORRETO\nINCORRETO"
            )
        },
        {"role": "user", "content": f"Pergunta: {pergunta}\nResposta do usuário: {resposta_usuario}"}
    ]
    try:
        result = ollama.chat(model=MODEL, messages=msgs)
        c = result['message']['content'].strip().upper()
        if 'PARCIALMENTE' in c:
            return 'PARCIALMENTE CORRETO'
        elif 'INCORRETO' in c:
            return 'INCORRETO'
        elif 'CORRETO' in c:
            return 'CORRETO'
        return 'INCORRETO'
    except:
        return 'INCORRETO'


def gerar_explicacao(pergunta, resposta_usuario, classificacao, contexto):
    """
    Gera a explicação da resposta com base na classificação JÁ DEFINIDA
    — o modelo não pode alterar o veredito, só explicá-lo.
    """
    instrucoes = {
        'CORRETO': (
            "A resposta está CORRETA. Escreva UMA frase curta confirmando o acerto. "
            "Fale APENAS sobre o que foi perguntado. NÃO antecipe o próximo assunto."
        ),
        'PARCIALMENTE CORRETO': (
            "A resposta está PARCIALMENTE CORRETA. Em no máximo 3 frases: "
            "diga o que está certo, corrija o que está errado. "
            "Use SOMENTE informações do conteúdo de referência."
        ),
        'INCORRETO': (
            "A resposta está INCORRETA. Em no máximo 3 frases: "
            "diga por que está errada e qual é a correta. "
            "Use SOMENTE informações do conteúdo de referência. "
            "NÃO invente detalhes que não estejam no texto."
        )
    }
    msgs = [
        {
            "role": "system",
            "content": (
                f"CONTEÚDO DE REFERÊNCIA:\n'''{contexto[:8000]}'''\n\n"
                f"INSTRUÇÃO: {instrucoes[classificacao]}\n\n"
                "PROIBIÇÕES:\n"
                "- Responda SEMPRE em português brasileiro.\n"
                "- NÃO faça perguntas.\n"
                "- NÃO use [CORRETO] ou similares.\n"
                "- NÃO elogie excessivamente."
            )
        },
        {"role": "user", "content": f"Pergunta: {pergunta}\nResposta: {resposta_usuario}"}
    ]
    try:
        result = ollama.chat(model=MODEL, messages=msgs)
        return result['message']['content'].strip()
    except:
        return "Não foi possível gerar a explicação."


def gerar_proxima_pergunta(historico, contexto):
    """Gera a próxima pergunta da sabatina, evitando repetir perguntas já feitas."""
    perguntas_feitas = []
    for m in historico:
        if m["role"] == "assistant":
            pura = m.get("pergunta_pura") or ""
            if pura:
                perguntas_feitas.append(pura[:200])
            else:
                linhas = m["content"].strip().split("\n")
                ultima = linhas[-1].strip() if linhas else ""
                if ultima.endswith("?"):
                    perguntas_feitas.append(ultima[:200])

    perguntas_str = "\n".join(f"- {p}" for p in perguntas_feitas) if perguntas_feitas else "Nenhuma ainda."

    msgs = [
        {
            "role": "system",
            "content": (
                f"CONTEÚDO DE REFERÊNCIA:\n'''{contexto[:8000]}'''\n\n"
                f"PERGUNTAS JÁ FEITAS (não repita):\n{perguntas_str}\n\n"
                "INSTRUÇÃO:\n"
                "- Use SEMPRE o português brasileiro.\n"
                "- Faça UMA pergunta técnica sobre UM único conceito.\n"
                "- Máximo 20 palavras. Termine com '?'.\n"
                "- NÃO use 'e' para unir dois conceitos.\n"
                "- Responda APENAS com a pergunta."
            )
        },
        {"role": "user", "content": "Faça a próxima pergunta."}
    ]
    try:
        result = ollama.chat(model=MODEL, messages=msgs)
        pergunta = result['message']['content'].strip()
        for prefix in ['1.', '2.', '3.', 'Pergunta:', 'P:']:
            if pergunta.startswith(prefix):
                pergunta = pergunta[len(prefix):].strip()
        if not pergunta.endswith('?'):
            pergunta += '?'
        return pergunta
    except:
        return "Qual outro conceito importante você aprendeu neste conteúdo?"
