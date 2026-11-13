"""
Smoke tests do ADAMAS-IA (backend).

Executar a partir da pasta backend-adamas-ia/:

    python -m unittest discover -s tests -v

Garantias de isolamento:
  - A IA (Ollama) é SIMULADA: nenhum modelo precisa estar instalado.
  - O banco é SQLite em memória: seus dados reais não são tocados.
  - Os uploads vão para uma pasta temporária descartável.

Os testes que dependem do frontend (templates/static) são ignorados
automaticamente quando a pasta ../frontend-adamas-ia não existe
(ex.: repositório de backend isolado).
"""
import io
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

BACKEND_DIR  = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
FRONTEND_DIR = os.path.abspath(os.path.join(BACKEND_DIR, '..', 'frontend-adamas-ia'))
TEM_FRONTEND = os.path.isdir(os.path.join(FRONTEND_DIR, 'templates'))

sys.path.insert(0, BACKEND_DIR)

# Isolamento: ajustar a configuração ANTES de criar a aplicação.
from config import Config  # noqa: E402

Config.SQLALCHEMY_DATABASE_URI = 'sqlite:///:memory:'
_UPLOADS_TMP = tempfile.mkdtemp(prefix='adamas_uploads_')
Config.UPLOAD_FOLDER = _UPLOADS_TMP

import app as adamas_app  # noqa: E402  (cria a aplicação com a config isolada)
from utils.gatilhos import detectar_modo, eh_saudacao, resposta_saudacao  # noqa: E402
from services.classificador_service import classificar_resposta  # noqa: E402


ROTAS_ESPERADAS = {
    ('/', 'GET'), ('/login', 'GET'), ('/login', 'POST'), ('/cadastro', 'POST'),
    ('/logout', 'POST'), ('/me', 'GET'), ('/reset', 'POST'),
    ('/clear-context', 'POST'), ('/upload', 'POST'), ('/switch-context', 'POST'),
    ('/delete-doc', 'POST'), ('/dashboard', 'GET'),
    ('/get-chat-history', 'POST'), ('/chat', 'POST'),
}


def _ia_simulada(model=None, messages=None, **_kwargs):
    """Substitui ollama.chat com respostas determinísticas."""
    messages = messages or []
    sistema = next((m['content'] for m in messages if m['role'] == 'system'), '')
    usuario = messages[-1]['content'].strip() if messages else ''

    if 'avaliador técnico rigoroso' in sistema:          # classificador
        texto = 'CORRETO'
    elif usuario == 'Inicie a sabatina.':                  # primeira pergunta
        texto = 'Qual é o conceito de herança?'
    elif usuario == 'Faça a próxima pergunta.':            # perguntas seguintes
        texto = 'Qual é o papel da composição?'
    elif 'A resposta está' in sistema:                     # explicação
        texto = 'Explicação gerada pelo modelo simulado.'
    else:                                                  # modo consulta
        texto = 'Resposta simulada do modo consulta.'
    return {'message': {'content': texto}}


class SmokeTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls._patcher = mock.patch('ollama.chat', side_effect=_ia_simulada)
        cls.chat_mock = cls._patcher.start()
        cls.app = adamas_app.app
        cls.app.config['TESTING'] = True

    @classmethod
    def tearDownClass(cls):
        cls._patcher.stop()
        shutil.rmtree(_UPLOADS_TMP, ignore_errors=True)

    # ── helpers ────────────────────────────────────────────
    def _cadastrar(self, client, email, nome='Tester', senha='123456'):
        return client.post('/cadastro', json={'nome': nome, 'email': email, 'senha': senha})

    def _chat(self, client, msg):
        r = client.post('/chat', json={'message': msg})
        self.assertEqual(r.status_code, 200, f'/chat falhou para: {msg!r}')
        return r.get_json()

    # ── 01. A aplicação sobe e expõe exatamente as rotas esperadas ──
    def test_01_rotas_registradas(self):
        registradas = {
            (r.rule, m)
            for r in self.app.url_map.iter_rules() if r.endpoint != 'static'
            for m in (r.methods - {'HEAD', 'OPTIONS'})
        }
        self.assertEqual(registradas, ROTAS_ESPERADAS)

    # ── 02. Tela de login (depende do frontend) ──
    @unittest.skipUnless(TEM_FRONTEND, 'frontend-adamas-ia ausente (backend isolado)')
    def test_02_pagina_de_login(self):
        r = self.app.test_client().get('/login')
        self.assertEqual(r.status_code, 200)
        self.assertIn('ADAMAS', r.get_data(as_text=True))

    # ── 03. Rotas protegidas exigem autenticação ──
    def test_03_rotas_protegidas_redirecionam(self):
        c = self.app.test_client()
        for metodo, rota in [('get', '/'), ('get', '/dashboard'), ('get', '/me'),
                             ('post', '/chat'), ('post', '/upload'), ('post', '/reset')]:
            r = getattr(c, metodo)(rota)
            self.assertEqual(r.status_code, 302, f'{metodo.upper()} {rota} deveria redirecionar')
            self.assertIn('/login', r.headers['Location'])

    # ── 04. Fluxo de autenticação ──
    def test_04_fluxo_de_autenticacao(self):
        c = self.app.test_client()
        self.assertEqual(self._cadastrar(c, 'a@adamas.test', senha='123').status_code, 400)   # senha curta
        self.assertEqual(c.post('/cadastro', json={}).status_code, 400)                        # vazio
        self.assertEqual(self._cadastrar(c, 'auth@adamas.test').status_code, 200)
        self.assertEqual(self._cadastrar(c, 'auth@adamas.test').status_code, 409)              # duplicado
        self.assertEqual(c.get('/me').get_json()['email'], 'auth@adamas.test')
        self.assertEqual(c.post('/logout').status_code, 200)
        self.assertEqual(c.get('/me').status_code, 302)                                        # deslogado
        self.assertEqual(c.post('/login', json={'email': 'auth@adamas.test', 'senha': 'errada'}).status_code, 401)
        self.assertEqual(c.post('/login', json={'email': 'auth@adamas.test', 'senha': '123456'}).status_code, 200)

    # ── 05. Fluxo completo: upload → consulta → sabatina → resumo → dashboard ──
    def test_05_fluxo_completo_sabatina(self):
        c = self.app.test_client()
        self._cadastrar(c, 'fluxo@adamas.test')

        r = c.post('/upload', content_type='multipart/form-data', data={
            'file': (io.BytesIO('Herança reutiliza atributos e métodos. Composição é relação todo-parte forte.'.encode('utf-8')),
                     'apostila.txt')})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.get_json()['filename'], 'apostila.txt')

        # Saudação: resposta fixa, o modelo NÃO deve ser chamado
        chamadas_antes = self.chat_mock.call_count
        j = self._chat(c, 'Olá Adamas!')
        self.assertEqual(j['reply'], resposta_saudacao())
        self.assertEqual(j['modo'], 'consulta')
        self.assertEqual(self.chat_mock.call_count, chamadas_antes, 'saudação não deve acionar a IA')

        # Consulta
        j = self._chat(c, 'O que é herança?')
        self.assertEqual(j['reply'], 'Resposta simulada do modo consulta.')

        # Entra na sabatina
        j = self._chat(c, 'modo sabatina')
        self.assertEqual(j['modo'], 'sabatina')
        self.assertTrue(j['reply'].endswith('?'))

        # "não sei" => INCORRETO por regra determinística
        j = self._chat(c, 'não sei')
        self.assertEqual(j['modo'], 'sabatina')
        self.assertTrue(j['reply'].startswith('[INCORRETO]'))
        self.assertEqual(j['placar'], {'correto': 0, 'parcial': 0, 'incorreto': 1, 'total': 1})

        # Resposta aceita pelo classificador (simulado)
        j = self._chat(c, 'Reutilização de atributos e métodos')
        self.assertTrue(j['reply'].startswith('[CORRETO]'))
        self.assertEqual(j['placar'], {'correto': 1, 'parcial': 0, 'incorreto': 1, 'total': 2})

        # Encerra e gera o resumo
        j = self._chat(c, 'fim')
        self.assertEqual(j['modo'], 'consulta')
        self.assertIn('RESUMO DA SABATINA', j['reply'])
        self.assertIn('Total de perguntas: 2', j['reply'])

        # Sessão persistida e visível no dashboard
        dash = c.get('/dashboard').get_json()
        self.assertTrue(dash['ok'])
        doc = next(d for d in dash['dados'] if d['documento'] == 'apostila.txt')
        sessao = doc['sessoes'][0]
        self.assertEqual((sessao['total'], sessao['correto'], sessao['incorreto']), (2, 1, 1))
        self.assertEqual(sessao['percentual'], 50)

        # Histórico e exclusão
        self.assertTrue(c.post('/get-chat-history', json={'filename': 'apostila.txt'}).get_json()['ok'])
        self.assertTrue(c.post('/delete-doc', json={'filename': 'apostila.txt'}).get_json()['ok'])
        dash = c.get('/dashboard').get_json()
        self.assertFalse(any(d['documento'] == 'apostila.txt' for d in dash['dados']))

    # ── 06. Regras determinísticas (sem IA) ──
    def test_06_regras_deterministicas(self):
        self.assertEqual(detectar_modo('modo sabatina', 'consulta'), 'sabatina')
        self.assertEqual(detectar_modo('Fechar sabatina', 'sabatina'), 'consulta')
        # Respostas longas que COMEÇAM ou TERMINAM com um gatilho de fim não podem encerrar a sabatina
        respostas_longas = [
            'retorna os registros que ficam no fim da tabela esquerda e não aparecem na direita',
            'fim da tabela é onde os registros terminam e não aparecem na tabela direita',
            'o aplicativo deve permitir ao usuário a qualquer momento sair',
        ]
        for resposta_longa in respostas_longas:
            self.assertEqual(detectar_modo(resposta_longa, 'sabatina'), 'sabatina',
                             f'resposta longa não pode encerrar a sabatina: {resposta_longa!r}')
        self.assertTrue(eh_saudacao('Olá Adamas!'))
        self.assertFalse(eh_saudacao('Explique herança em detalhes por favor agora mesmo'))

        with mock.patch('ollama.chat') as m:
            self.assertEqual(classificar_resposta('O que é herança?', 'não sei', 'ctx'), 'INCORRETO')
            self.assertEqual(classificar_resposta('Qual tecnologia orquestra microsserviços?',
                                                  'Banco de Dados', 'ctx'), 'INCORRETO')
            self.assertEqual(m.call_count, 0, 'camada 1 deve decidir sem chamar o modelo')

    # ── 07. Integridade do frontend (depende do frontend) ──
    @unittest.skipUnless(TEM_FRONTEND, 'frontend-adamas-ia ausente (backend isolado)')
    def test_07_integridade_do_frontend(self):
        with open(os.path.join(FRONTEND_DIR, 'templates', 'index.html'), encoding='utf-8') as f:
            index = f.read()
        with open(os.path.join(FRONTEND_DIR, 'static', 'script.js'), encoding='utf-8') as f:
            js = f.read()

        # Todo ID buscado pelo JavaScript precisa existir no HTML
        ids_js   = set(re.findall(r"getElementById\(\s*['\"]([^'\"]+)['\"]\s*\)", js))
        ids_html = set(re.findall(r'\bid=["\']([^"\']+)["\']', index))
        ausentes = sorted(ids_js - ids_html)
        self.assertEqual(ausentes, [], f'IDs usados no script.js e ausentes no index.html: {ausentes}')

        # Arquivos estáticos referenciados são servidos
        c = self.app.test_client()
        for caminho in ('/static/script.js', '/static/style.css'):
            resp = c.get(caminho)
            self.assertEqual(resp.status_code, 200, caminho)
            resp.close()

        # Sintaxe do JavaScript (se o Node estiver disponível)
        node = shutil.which('node')
        if node:
            r = subprocess.run([node, '--check', os.path.join(FRONTEND_DIR, 'static', 'script.js')],
                               capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == '__main__':
    unittest.main(verbosity=2)
