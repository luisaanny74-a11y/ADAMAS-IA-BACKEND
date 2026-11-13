# ══════════════════════════════════════════════════════════
# GATILHOS — palavras-chave que ativam/encerram modos
# e detectam saudações
# ══════════════════════════════════════════════════════════

GATILHOS_SABATINA = [
    'sabatina', 'sabatinar', 'me teste', 'me testa', 'quero ser testado',
    'quero ser avaliado', 'faz uma prova', 'fazer prova', 'modo sabatina',
    'iniciar sabatina', 'comecar sabatina', 'quero prova', 'me avalie',
    'teste meu conhecimento', 'avalie meu conhecimento'
]

GATILHOS_FIM_SABATINA = [
    'fim', 'pare', 'chega', 'encerrar', 'encerra', 'parar', 'stop',
    'fechar', 'fechar sabatina', 'encerrar sabatina', 'parar sabatina',
    'sair da sabatina', 'sair do modo', 'voltar ao normal',
    'chega de sabatina', 'fim da sabatina', 'finalizar sabatina',
    'terminar sabatina', 'terminar', 'acabar', 'acabar sabatina',
    'quero sair', 'sair', 'cancelar', 'cancelar sabatina',
    'encerrar modo', 'fechar modo', 'parar modo'
]

SAUDACOES = [
    'olá', 'ola', 'oi', 'hey', 'hello', 'bom dia', 'boa tarde', 'boa noite',
    'e aí', 'e ai', 'tudo bem', 'tudo bom', 'salve', 'opa'
]


def detectar_modo(msg, modo_atual):
    """
    Decide se a mensagem do usuário deve manter, iniciar ou encerrar
    o modo sabatina — sem depender do modelo de IA para essa decisão.
    """
    msg_lower = msg.lower().strip()
    palavras  = msg_lower.split()

    if modo_atual == 'sabatina':
        # Só encerra se a mensagem for EXCLUSIVAMENTE o gatilho de fim
        # (evita que uma resposta longa contendo "fim" encerre por engano)
        if len(palavras) <= 5:
            for g in GATILHOS_FIM_SABATINA:
                if msg_lower == g or msg_lower.startswith(g + ' ') or msg_lower.endswith(' ' + g):
                    return 'consulta'
    else:
        for g in GATILHOS_FIM_SABATINA:
            if g in msg_lower:
                return 'consulta'

    for g in GATILHOS_SABATINA:
        if g in msg_lower:
            return 'sabatina'

    return modo_atual


def eh_saudacao(msg):
    """Retorna True se a mensagem for apenas uma saudação sem pergunta técnica."""
    msg_lower = msg.lower().strip()
    for s in SAUDACOES:
        if msg_lower.startswith(s) and len(msg_lower.split()) <= 6:
            return True
    return False


def resposta_saudacao():
    """Resposta fixa para saudações — não aciona o modelo."""
    return (
        "Olá! ADAMAS a seu dispor!\n"
        "Envie sua dúvida ou peça uma explicação sobre o conteúdo do arquivo.\n"
        "Digite 'sabatina' quando quiser ser testado."
    )
