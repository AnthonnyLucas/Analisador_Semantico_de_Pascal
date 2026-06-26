# =============================================================================
# MAIN — Ponto de entrada do Analisador Semântico de Pascal
#
# Uso:
#   python main.py <arquivo.pas>           → análise normal
#   python main.py <arquivo.pas> --debug   → análise normal + AST no terminal
#   python main.py <arquivo.pas> --json    → saída completa em JSON (para frontend)
# =============================================================================

import sys
import os
import json

from lexer          import tokenize,    LexerError
from parser         import parse,       ParseError
from semantic       import analyze
from ast_serializer import serialize
from ast_printer    import print_ast


# Cores ANSI
GREEN  = "\033[92m"
RED    = "\033[91m"
YELLOW = "\033[93m"
CYAN   = "\033[96m"
BOLD   = "\033[1m"
GRAY   = "\033[90m"
RESET  = "\033[0m"

if sys.platform == "win32":
    os.system("")


# ── Helpers ───────────────────────────────────────────────────────────────────

def banner():
    print(f"""
{CYAN}{BOLD}╔══════════════════════════════════════════════════╗
║     Analisador Semântico de Pascal — v1.0        ║
║     Disciplina: Compiladores                     ║
╚══════════════════════════════════════════════════╝{RESET}
""")

def section(title):
    print(f"\n{BOLD}{CYAN}{'─'*50}")
    print(f"  {title}")
    print(f"{'─'*50}{RESET}")


# ── Modo normal / debug ───────────────────────────────────────────────────────

def run_normal(filename, debug=False):
    banner()

    if not os.path.isfile(filename):
        print(f"{RED}Erro: arquivo '{filename}' não encontrado.{RESET}")
        sys.exit(1)

    with open(filename, 'r', encoding='utf-8') as f:
        source = f.read()

    print(f"{BOLD}Arquivo:{RESET} {filename}")
    if debug:
        print(f"{YELLOW}{BOLD}Modo:{RESET}{YELLOW} --debug (AST será exibida){RESET}")

    # Código-fonte
    section("Código-Fonte")
    for i, line in enumerate(source.splitlines(), 1):
        print(f"  {i:3d} │ {line}")

    # ── Fase 1: Léxica ────────────────────────────────────────────────────────
    section("Fase 1 — Análise Léxica")
    try:
        tokens = tokenize(source)
        print(f"  {GREEN}✔ {len(tokens)} tokens gerados com sucesso.{RESET}")
        for tok in tokens:
            print(f"    Linha {tok.line:3d} │ {tok.type:<12} │ {tok.value!r}")
    except LexerError as e:
        print(f"  {RED}✘ Erro léxico: {e}{RESET}")
        sys.exit(1)

    # ── Fase 2: Sintática ─────────────────────────────────────────────────────
    section("Fase 2 — Análise Sintática")
    try:
        ast = parse(source)
        print(f"  {GREEN}✔ Árvore sintática construída com sucesso.{RESET}")
    except ParseError as e:
        print(f"  {RED}✘ Erro sintático: {e}{RESET}")
        sys.exit(1)

    # AST visual (somente no modo --debug)
    if debug:
        serialized = serialize(ast)
        print_ast(serialized)

    # ── Fase 3: Semântica ─────────────────────────────────────────────────────
    section("Fase 3 — Análise Semântica")
    errors, warnings, symbol_table = analyze(ast)

    print(f"\n  {BOLD}Tabela de Símbolos:{RESET}")
    st_str = str(symbol_table)
    print(f"{st_str}" if st_str else "  (vazia)")

    if warnings:
        print(f"\n  {BOLD}{YELLOW}Avisos ({len(warnings)}):{RESET}")
        for w in warnings:
            print(f"  {YELLOW}  ⚠  {w}{RESET}")

    if errors:
        print(f"\n  {BOLD}{RED}Erros Semânticos ({len(errors)}):{RESET}")
        for err in errors:
            print(f"  {RED}  ✘  {err}{RESET}")
        print(f"\n{RED}{BOLD}  ✘ Análise semântica FALHOU — {len(errors)} erro(s) encontrado(s).{RESET}\n")
        sys.exit(1)
    else:
        print(f"\n{GREEN}{BOLD}  ✔ Análise semântica concluída com SUCESSO — nenhum erro encontrado.{RESET}\n")


# ── Modo JSON (contrato para o frontend) ──────────────────────────────────────

def run_json(filename):
    """
    Emite um JSON completo com o resultado das três fases.
    Esse é o contrato que o frontend vai consumir.
    """
    result = {
        "source_file": filename,
        "phases": {
            "lexical":   {"success": False, "tokens": [],   "error": None},
            "syntactic": {"success": False, "ast":    None, "error": None},
            "semantic":  {"success": False, "errors": [],   "warnings": [], "symbol_table": []},
        }
    }

    if not os.path.isfile(filename):
        result["error"] = f"Arquivo '{filename}' não encontrado."
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(1)

    with open(filename, 'r', encoding='utf-8') as f:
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
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(1)

    # Fase 2 — Sintática
    try:
        ast = parse(source)
        serialized = serialize(ast)
        result["phases"]["syntactic"]["success"] = True
        result["phases"]["syntactic"]["ast"]     = serialized
    except ParseError as e:
        result["phases"]["syntactic"]["error"] = str(e)
        print(json.dumps(result, ensure_ascii=False, indent=2))
        sys.exit(1)

    # Fase 3 — Semântica
    errors, warnings, symbol_table = analyze(ast)

    result["phases"]["semantic"]["success"] = len(errors) == 0
    result["phases"]["semantic"]["errors"]   = errors
    result["phases"]["semantic"]["warnings"] = [str(w) for w in warnings]
    result["phases"]["semantic"]["symbol_table"] = [
        {
            "name":        sym.name,
            "type":        sym.type_,
            "line":        sym.line,
            "initialized": sym.initialized,
        }
        for sym in symbol_table._table.values()
    ]

    print(json.dumps(result, ensure_ascii=False, indent=2))

    if errors:
        sys.exit(1)


# ── Ponto de entrada ──────────────────────────────────────────────────────────

if __name__ == '__main__':
    args  = sys.argv[1:]
    flags = set(args)

    if not args:
        print(f"Uso:")
        print(f"  python main.py --serve                 → inicia o servidor + abre o navegador")
        print(f"  python main.py <arquivo.pas>           → análise normal no terminal")
        print(f"  python main.py <arquivo.pas> --debug   → análise + AST visual")
        print(f"  python main.py <arquivo.pas> --json    → saída JSON (para frontend)")
        print(f"\nExemplos disponíveis em: exemplos\\")
        sys.exit(1)

    # Modo servidor — não precisa de arquivo .pas
    if "--serve" in flags:
        from server import run
        run()
        sys.exit(0)

    filename = args[0]
    flags    = set(args[1:])

    if "--json" in flags:
        run_json(filename)
    elif "--debug" in flags:
        run_normal(filename, debug=True)
    else:
        run_normal(filename, debug=False)
