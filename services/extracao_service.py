import docx
from pypdf import PdfReader

# ══════════════════════════════════════════════════════════
# SERVICE — EXTRAÇÃO DE TEXTO DE ARQUIVOS
# ══════════════════════════════════════════════════════════

def extrair_texto(caminho):
    """Extrai o texto de PDF, DOCX ou arquivos de texto simples."""
    ext = caminho.split('.')[-1].lower()
    try:
        if ext == 'docx':
            doc = docx.Document(caminho)
            return "\n".join([p.text for p in doc.paragraphs])
        elif ext == 'pdf':
            reader = PdfReader(caminho)
            return "\n".join([page.extract_text() for page in reader.pages if page.extract_text()])
        elif ext in ['txt', 'py', 'sql', 'html', 'css', 'js']:
            with open(caminho, 'r', encoding='utf-8') as f:
                return f.read()
        return ""
    except Exception as e:
        print(f"Erro na extração: {e}")
        return ""
