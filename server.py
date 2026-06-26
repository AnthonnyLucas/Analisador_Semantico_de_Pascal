# =============================================================================
# SERVER.PY — Servidor HTTP local para o Pascal Analyzer
#
# Uso (via main.py):
#   python main.py --serve
#
# O servidor:
#   - Serve os arquivos estáticos da pasta frontend/
#   - Expõe o endpoint POST /analyze que roda o compilador e devolve JSON
#   - Lista os arquivos .pas disponíveis em GET /files
#   - Abre o navegador automaticamente
# =============================================================================

import json
import os
import sys
import webbrowser
import threading
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

# Garante que os módulos do compilador sejam encontrados
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE_DIR)

from lexer          import tokenize, LexerError
from parser         import parse,    ParseError
from semantic       import analyze
from ast_serializer import serialize

HOST = 'localhost'
PORT = 8765

# Cores ANSI para o terminal
CYAN  = "\033[96m"
GREEN = "\033[92m"
YELLOW = "\033[93m"
RED   = "\033[91m"
BOLD  = "\033[1m"
RESET = "\033[0m"

if sys.platform == "win32":
    os.system("")


# ── Núcleo do compilador (reutiliza a lógica do main.py) ─────────────────────

def compile_file(filepath):
    """
    Recebe o caminho de um arquivo .pas e retorna o dict completo
    com os resultados das três fases — o mesmo contrato do --json.
    """
    result = {
        "source_file": filepath,
        "phases": {
            "lexical":   {"success": False, "tokens": [],   "error": None},
            "syntactic": {"success": False, "ast":    None, "error": None},
            "semantic":  {"success": False, "errors": [],   "warnings": [], "symbol_table": []},
        }
    }

    # Caminho absoluto relativo ao BASE_DIR
    abs_path = os.path.join(BASE_DIR, filepath)

    if not os.path.isfile(abs_path):
        result["error"] = f"Arquivo '{filepath}' não encontrado."
        return result

    with open(abs_path, 'r', encoding='utf-8') as f:
        source = f.read()

    result["source_code"] = source

    # Fase 1 — Léxica
    try:
        tokens = tokenize(source)
        result["phases"]["lexical"]["success"] = True
        result["phases"]["lexical"]["tokens"]  = [
            {"type": t.type, "value": t.value, "line": t.line}
            for t in tokens
        ]
    except LexerError as e:
        result["phases"]["lexical"]["error"] = str(e)
        return result

    # Fase 2 — Sintática
    try:
        ast        = parse(source)
        serialized = serialize(ast)
        result["phases"]["syntactic"]["success"] = True
        result["phases"]["syntactic"]["ast"]     = serialized
    except ParseError as e:
        result["phases"]["syntactic"]["error"] = str(e)
        return result

    # Fase 3 — Semântica
    errors, warnings, symbol_table = analyze(ast)

    result["phases"]["semantic"]["success"]      = len(errors) == 0
    result["phases"]["semantic"]["errors"]       = errors
    result["phases"]["semantic"]["warnings"]     = [str(w) for w in warnings]
    result["phases"]["semantic"]["symbol_table"] = [
        {
            "name":        sym.name,
            "type":        sym.type_,
            "line":        sym.line,
            "initialized": sym.initialized,
        }
        for sym in symbol_table._table.values()
    ]

    return result


def list_pas_files():
    """
    Varre BASE_DIR e a pasta exemplos/ em busca de arquivos .pas.
    Retorna uma lista de caminhos relativos ao BASE_DIR.
    """
    files = []
    for root, dirs, filenames in os.walk(BASE_DIR):
        # Ignora pastas ocultas e __pycache__
        dirs[:] = [d for d in dirs if not d.startswith('.') and d != '__pycache__']
        for name in filenames:
            if name.endswith('.pas'):
                rel = os.path.relpath(os.path.join(root, name), BASE_DIR)
                files.append(rel.replace('\\', '/'))
    return sorted(files)


# ── Handler HTTP ──────────────────────────────────────────────────────────────

FRONTEND_DIR = os.path.join(BASE_DIR, 'frontend')

MIME_TYPES = {
    '.html': 'text/html; charset=utf-8',
    '.css':  'text/css; charset=utf-8',
    '.js':   'application/javascript; charset=utf-8',
    '.json': 'application/json; charset=utf-8',
    '.ico':  'image/x-icon',
}


class PascalHandler(BaseHTTPRequestHandler):

    # Silencia os logs padrão do HTTPServer (usamos os nossos)
    def log_message(self, format, *args):
        pass

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False, indent=2).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.end_headers()
        self.wfile.write(body)

    def _send_error_json(self, message, status=400):
        self._send_json({"error": message}, status)

    def _serve_static(self, path):
        """Serve um arquivo estático da pasta frontend/."""
        # Rota raiz → index.html
        if path in ('/', ''):
            path = '/index.html'

        filepath = os.path.join(FRONTEND_DIR, path.lstrip('/'))

        # Segurança: impede path traversal
        if not os.path.abspath(filepath).startswith(os.path.abspath(FRONTEND_DIR)):
            self._send_error_json('Acesso negado.', 403)
            return

        if not os.path.isfile(filepath):
            self._send_error_json('Arquivo não encontrado.', 404)
            return

        ext      = os.path.splitext(filepath)[1]
        mimetype = MIME_TYPES.get(ext, 'application/octet-stream')

        with open(filepath, 'rb') as f:
            content = f.read()

        self.send_response(200)
        self.send_header('Content-Type', mimetype)
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    # ── GET ───────────────────────────────────────────────────────────────────

    def do_GET(self):
        parsed = urlparse(self.path)
        path   = parsed.path

        # Lista de arquivos .pas disponíveis
        if path == '/files':
            files = list_pas_files()
            self._send_json({"files": files})
            print(f"  {CYAN}GET{RESET} /files → {len(files)} arquivo(s)")
            return

        # Análise via GET (query string: /analyze?file=exemplos/correto.pas)
        if path == '/analyze':
            qs   = parse_qs(parsed.query)
            file = qs.get('file', [None])[0]
            if not file:
                self._send_error_json("Parâmetro 'file' obrigatório.")
                return
            print(f"  {CYAN}GET{RESET} /analyze → {file}")
            result = compile_file(file)
            self._send_json(result)
            status = "✔" if result["phases"]["semantic"].get("success") else "✘"
            color  = GREEN if status == "✔" else RED
            print(f"  {color}{status}{RESET} {file}")
            return

        # Arquivos estáticos
        self._serve_static(path)

    # ── POST ──────────────────────────────────────────────────────────────────

    def do_POST(self):
        parsed = urlparse(self.path)

        if parsed.path == '/analyze':
            # Lê o body JSON: { "file": "exemplos/correto.pas" }
            length = int(self.headers.get('Content-Length', 0))
            try:
                body = json.loads(self.rfile.read(length))
            except Exception:
                self._send_error_json("Body JSON inválido.")
                return

            filepath = body.get('file', '').strip()
            if not filepath:
                self._send_error_json("Campo 'file' obrigatório.")
                return

            print(f"  {CYAN}POST{RESET} /analyze → {filepath}")
            result = compile_file(filepath)
            self._send_json(result)

            status = "✔" if result["phases"]["semantic"].get("success") else "✘"
            color  = GREEN if status == "✔" else RED
            print(f"  {color}{status}{RESET} {filepath}")
            return

        self._send_error_json('Rota não encontrada.', 404)

    # ── OPTIONS (CORS preflight) ───────────────────────────────────────────────

    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin',  '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()


# ── Inicialização ─────────────────────────────────────────────────────────────

def open_browser():
    """Abre o navegador após um pequeno delay para o servidor subir."""
    import time
    time.sleep(0.8)
    webbrowser.open(f'http://{HOST}:{PORT}')


def run():
    server = HTTPServer((HOST, PORT), PascalHandler)

    print(f"""
{CYAN}{BOLD}╔══════════════════════════════════════════════════╗
║     Pascal Analyzer — Servidor Local            ║
╚══════════════════════════════════════════════════╝{RESET}

  {GREEN}✔{RESET} Servidor rodando em {BOLD}http://{HOST}:{PORT}{RESET}
  {YELLOW}⚡{RESET} Abrindo navegador automaticamente…
  {YELLOW}✦{RESET} Pressione {BOLD}Ctrl+C{RESET} para encerrar

  {CYAN}Endpoints:{RESET}
    GET  /files              → lista arquivos .pas
    GET  /analyze?file=...   → analisa um arquivo
    POST /analyze            → analisa (body JSON)
""")

    # Abre o navegador em thread separada
    threading.Thread(target=open_browser, daemon=True).start()

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print(f"\n  {YELLOW}Servidor encerrado.{RESET}\n")
        server.server_close()
