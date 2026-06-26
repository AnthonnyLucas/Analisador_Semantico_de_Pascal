# =============================================================================
# AST PRINTER
# Renderiza a AST serializada (dict) como uma árvore visual no terminal,
# usando conectores Unicode para facilitar a leitura.
#
# A entrada é sempre o dict gerado pelo ast_serializer — nunca o nó da AST
# diretamente. Isso garante que o mesmo dado alimente terminal e frontend.
# =============================================================================

# Cores ANSI
RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[96m"
YELLOW = "\033[93m"
GREEN  = "\033[92m"
PURPLE = "\033[95m"
BLUE   = "\033[94m"
GRAY   = "\033[90m"
WHITE  = "\033[97m"
RED    = "\033[91m"

# Conectores da árvore
PIPE      = "│   "
TEE       = "├── "
LAST      = "└── "
BLANK     = "    "


# ── Rótulos e cores por tipo de nó ───────────────────────────────────────────

def _node_color(node_type):
    colors = {
        "ProgramNode":  CYAN,
        "VarDeclNode":  BLUE,
        "AssignNode":   GREEN,
        "IfNode":       YELLOW,
        "WhileNode":    YELLOW,
        "ForNode":      YELLOW,
        "WriteNode":    PURPLE,
        "ReadNode":     PURPLE,
        "BinOpNode":    WHITE,
        "UnaryOpNode":  WHITE,
        "NumberNode":   GREEN,
        "StringNode":   GREEN,
        "BoolNode":     GREEN,
        "VarNode":      CYAN,
    }
    return colors.get(node_type, GRAY)


def _node_label(node):
    """
    Gera o rótulo principal de cada nó — o que aparece na linha da árvore.
    """
    t = node.get("type", "?")
    color = _node_color(t)

    labels = {
        "ProgramNode":  lambda n: f"{color}{BOLD}Program{RESET}  {GRAY}'{n['name']}'{RESET}",
        "VarDeclNode":  lambda n: (
            f"{color}VarDecl{RESET}  "
            f"{GRAY}linha {n['line']}{RESET}  "
            f"{CYAN}{', '.join(n['variables'])}{RESET} "
            f"{GRAY}:{RESET} {YELLOW}{n['var_type']}{RESET}"
        ),
        "AssignNode":   lambda n: (
            f"{color}Assign{RESET}  "
            f"{GRAY}linha {n['line']}{RESET}  "
            f"{CYAN}{n['name']}{RESET} {GRAY}:={RESET}"
        ),
        "IfNode":       lambda n: f"{color}If{RESET}  {GRAY}linha {n['line']}{RESET}",
        "WhileNode":    lambda n: f"{color}While{RESET}  {GRAY}linha {n['line']}{RESET}",
        "ForNode":      lambda n: (
            f"{color}For{RESET}  "
            f"{GRAY}linha {n['line']}{RESET}  "
            f"{CYAN}{n['var']}{RESET}"
        ),
        "WriteNode":    lambda n: f"{color}Writeln{RESET}  {GRAY}linha {n['line']}{RESET}",
        "ReadNode":     lambda n: f"{color}Readln{RESET}  {GRAY}linha {n['line']}{RESET}",
        "BinOpNode":    lambda n: (
            f"{color}BinOp{RESET}  "
            f"{GRAY}linha {n['line']}{RESET}  "
            f"{WHITE}{BOLD}'{n['operator']}'{RESET}"
        ),
        "UnaryOpNode":  lambda n: (
            f"{color}UnaryOp{RESET}  "
            f"{GRAY}linha {n['line']}{RESET}  "
            f"{WHITE}{BOLD}'{n['operator']}'{RESET}"
        ),
        "NumberNode":   lambda n: (
            f"{color}Number{RESET}  "
            f"{GREEN}{BOLD}{n['value']}{RESET}  "
            f"{GRAY}({n['var_type']}){RESET}"
        ),
        "StringNode":   lambda n: (
            f"{color}String{RESET}  "
            f"{GREEN}'{n['value']}'{RESET}"
        ),
        "BoolNode":     lambda n: (
            f"{color}Bool{RESET}  "
            f"{GREEN}{BOLD}{str(n['value']).lower()}{RESET}"
        ),
        "VarNode":      lambda n: (
            f"{color}Var{RESET}  "
            f"{CYAN}{n['name']}{RESET}  "
            f"{GRAY}linha {n['line']}{RESET}"
        ),
    }

    fn = labels.get(t)
    if fn:
        return fn(node)
    return f"{GRAY}{t}{RESET}"


# ── Geração dos filhos de cada nó ─────────────────────────────────────────────

def _children(node):
    """
    Retorna lista de tuplas (rótulo_contexto, nó_filho) para cada filho.
    O rótulo_contexto aparece antes do nó filho (ex: 'condição', 'then').
    """
    t = node.get("type", "")
    children = []

    if t == "ProgramNode":
        for d in node.get("var_section", []):
            children.append((None, d))
        for s in node.get("block", []):
            children.append((None, s))

    elif t == "AssignNode":
        children.append(("valor", node.get("value")))

    elif t == "IfNode":
        children.append(("condição", node.get("condition")))
        for s in node.get("then_block", []):
            children.append(("then", s))
        for s in node.get("else_block", []):
            children.append(("else", s))

    elif t == "WhileNode":
        children.append(("condição", node.get("condition")))
        for s in node.get("block", []):
            children.append(("do", s))

    elif t == "ForNode":
        children.append(("início", node.get("start")))
        children.append(("fim",    node.get("end")))
        for s in node.get("block", []):
            children.append(("do", s))

    elif t in ("WriteNode", "ReadNode"):
        for a in node.get("args", []):
            children.append(("arg", a))

    elif t == "BinOpNode":
        children.append(("esq", node.get("left")))
        children.append(("dir", node.get("right")))

    elif t == "UnaryOpNode":
        children.append(("operando", node.get("operand")))

    # Nós folha (Number, String, Bool, Var, VarDecl) não têm filhos
    return [(label, child) for label, child in children if child is not None]


# ── Renderizador recursivo ────────────────────────────────────────────────────

def _render(node, prefix="", is_last=True, context_label=None):
    """
    Renderiza recursivamente um nó e seus filhos.
    """
    lines = []

    connector = LAST if is_last else TEE
    label     = _node_label(node)

    # Rótulo de contexto (ex: "[condição]", "[then]")
    ctx = f"{GRAY}[{context_label}] {RESET}" if context_label else ""

    lines.append(f"{prefix}{connector}{ctx}{label}")

    children  = _children(node)
    child_prefix = prefix + (BLANK if is_last else PIPE)

    for i, (ctx_label, child) in enumerate(children):
        is_last_child = (i == len(children) - 1)
        lines.extend(_render(child, child_prefix, is_last_child, ctx_label))

    return lines


# ── Ponto de entrada público ──────────────────────────────────────────────────

def print_ast(serialized_ast):
    """
    Recebe o dict gerado pelo ast_serializer e imprime a árvore no terminal.
    """
    import sys
    if sys.platform == "win32":
        import os
        os.system("")   # ativa ANSI no Windows

    print(f"\n  {BOLD}{CYAN}Árvore Sintática Abstrata (AST){RESET}")
    print(f"  {GRAY}{'─' * 46}{RESET}\n")

    # A raiz não tem conector de pai — começa direto
    label = _node_label(serialized_ast)
    print(f"  {label}")

    children = _children(serialized_ast)
    for i, (ctx_label, child) in enumerate(children):
        is_last = (i == len(children) - 1)
        lines = _render(child, prefix="  ", is_last=is_last, context_label=ctx_label)
        for line in lines:
            print(line)

    print()
