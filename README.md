# ◈ ADAMAS-IA — Backend

Backend do **ADAMAS-IA**, assistente de estudos técnico com IA que avalia o conhecimento do usuário com rigor
(modos **consulta** e **sabatina**). Este módulo contém a API e toda a regra de negócio, organizada em camadas
(**MVC + Services**).

> Faz parte do projeto **ADAMAS-IA**. A interface está em [`../frontend-adamas-ia`](../frontend-adamas-ia)
> (ou no repositório *ADAMAS-IA-Frontend*). O repositório *ADAMAS-IA-FullStack* reúne os dois.

---

## ✦ Stack

- **Python 3.10+** · **Flask**
- **SQLAlchemy** (SQLite) · **Flask-Login** + **bcrypt**
- **Ollama** (Mistral 7B), IA 100% local
- **pypdf** e **python-docx** para extração de texto

## ✦ Estrutura

```
backend-adamas-ia/
├── app.py            # Fábrica da aplicação e registro dos Blueprints
├── config.py         # Configurações (SECRET_KEY, banco, modelo, uploads)
├── extensions.py     # Instâncias compartilhadas (db, login_manager)
├── state.py          # Estado em memória (documento/contexto ativo)
├── models/           # MODEL: Usuario, Documento, Mensagem, SessaoSabatina
├── controllers/      # CONTROLLER: auth, principal, documento, chat, dashboard
├── services/         # Regras de negócio: IA, classificador, sabatina, extração
├── utils/            # Gatilhos de modo e detecção de saudação
├── tests/            # Smoke tests de integração
├── temp_files/       # Uploads temporários
├── requirements.txt
└── .env.exemplo
```

## ✦ Instalação e execução

Pré-requisitos: Python 3.10+ e [Ollama](https://ollama.com/download) em execução.

```bash
pip install -r requirements.txt
ollama pull mistral
```

Defina a `SECRET_KEY` como **variável de ambiente** (gere com `python -c "import secrets; print(secrets.token_hex(32))"`):

```bash
export SECRET_KEY="sua_chave"          # Linux / macOS
```
```powershell
$env:SECRET_KEY = "sua_chave"          # Windows (PowerShell)
```

> O arquivo `.env` **não é carregado automaticamente** nesta versão; o `.env.exemplo` é apenas referência.
> Sem a variável definida, é usada uma chave padrão pública (somente para desenvolvimento).

Execute **de dentro desta pasta** (`temp_files/` é relativa ao diretório de execução):

```bash
python app.py        # http://127.0.0.1:5000
```

### Dependência do frontend

O backend serve a interface a partir de **`../frontend-adamas-ia/`** (`templates/` e `static/`).
Ao usar este repositório isoladamente, clone o frontend **ao lado**, com exatamente este nome de pasta:

```
pasta-do-projeto/
├── <este-repositório>/        # backend
└── frontend-adamas-ia/        # clone de ADAMAS-IA-Frontend
```

Sem o frontend, a API de dados funciona, mas as páginas HTML (`/` e `/login`) não são renderizadas.

## ✦ Rotas

| Rota                 | Método    | Descrição                                      |
|----------------------|-----------|------------------------------------------------|
| `/`                  | GET       | Página principal (exige login)                 |
| `/login`             | GET/POST  | Tela de login / autenticação                   |
| `/cadastro`          | POST      | Criação de conta                               |
| `/logout`            | POST      | Encerra a sessão                               |
| `/me`                | GET       | Dados do usuário autenticado                   |
| `/upload`            | POST      | Envio de documento (PDF, DOCX, TXT, código)    |
| `/switch-context`    | POST      | Troca o documento ativo                        |
| `/delete-doc`        | POST      | Exclui um documento                            |
| `/reset`             | POST      | Limpa a conversa do documento atual            |
| `/clear-context`     | POST      | Desconecta o documento atual                   |
| `/chat`              | POST      | Mensagens (consulta e sabatina)                |
| `/get-chat-history`  | POST      | Histórico de um documento                      |
| `/dashboard`         | GET       | Histórico de desempenho por documento          |

## ✦ Testes

```bash
python -m unittest discover -s tests -v
```

A IA é simulada, o banco é em memória e os uploads vão para pasta temporária: nenhum modelo precisa estar
instalado e seus dados não são tocados. Os testes que dependem do frontend são ignorados automaticamente
quando `../frontend-adamas-ia` não existe.

## ✦ Licença

MIT. Veja [LICENSE](LICENSE).
