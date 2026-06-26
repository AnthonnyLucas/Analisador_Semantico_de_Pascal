# =============================================================================
# AST SERIALIZER
# Converte a AST (Árvore Sintática Abstrata) gerada pelo parser em um
# dicionário Python serializável para JSON.
#
# Essa é a fonte de verdade que alimenta:
#   - a visualização no terminal (--debug)
#   - o frontend futuro (--json)
# =============================================================================

from parser import (
    ProgramNode, VarDeclNode, AssignNode, IfNode, WhileNode, ForNode,
    WriteNode, ReadNode, BinOpNode, UnaryOpNode, NumberNode, StringNode,
    BoolNode, VarNode
)


def serialize(node):
    """
    Ponto de entrada. Recebe qualquer nó da AST e retorna um dict.
    """
    if node is None:
        return None

    if isinstance(node, list):
        return [serialize(n) for n in node if n is not None]

    name = type(node).__name__

    handlers = {
        'ProgramNode':  _program,
        'VarDeclNode':  _var_decl,
        'AssignNode':   _assign,
        'IfNode':       _if,
        'WhileNode':    _while,
        'ForNode':      _for,
        'WriteNode':    _write,
        'ReadNode':     _read,
        'BinOpNode':    _binop,
        'UnaryOpNode':  _unary,
        'NumberNode':   _number,
        'StringNode':   _string,
        'BoolNode':     _bool,
        'VarNode':      _var,
    }

    handler = handlers.get(name)
    if handler:
        return handler(node)

    return {"type": name}


# ── Handlers por tipo de nó ───────────────────────────────────────────────────

def _program(node):
    return {
        "type":        "ProgramNode",
        "name":        node.name,
        "var_section": [serialize(d) for d in node.var_section],
        "block":       [serialize(s) for s in node.block if s is not None],
    }

def _var_decl(node):
    return {
        "type":      "VarDeclNode",
        "line":      node.line,
        "variables": node.names,
        "var_type":  node.type_,
    }

def _assign(node):
    return {
        "type":  "AssignNode",
        "line":  node.line,
        "name":  node.name,
        "value": serialize(node.expr),
    }

def _if(node):
    return {
        "type":       "IfNode",
        "line":       node.line,
        "condition":  serialize(node.condition),
        "then_block": [serialize(s) for s in node.then_block if s is not None],
        "else_block": [serialize(s) for s in node.else_block if s is not None],
    }

def _while(node):
    return {
        "type":      "WhileNode",
        "line":      node.line,
        "condition": serialize(node.condition),
        "block":     [serialize(s) for s in node.block if s is not None],
    }

def _for(node):
    return {
        "type":  "ForNode",
        "line":  node.line,
        "var":   node.var,
        "start": serialize(node.start),
        "end":   serialize(node.end),
        "block": [serialize(s) for s in node.block if s is not None],
    }

def _write(node):
    return {
        "type": "WriteNode",
        "line": node.line,
        "args": [serialize(a) for a in node.args],
    }

def _read(node):
    return {
        "type": "ReadNode",
        "line": node.line,
        "args": [serialize(a) for a in node.args],
    }

def _binop(node):
    return {
        "type":     "BinOpNode",
        "line":     node.line,
        "operator": node.op,
        "left":     serialize(node.left),
        "right":    serialize(node.right),
    }

def _unary(node):
    return {
        "type":     "UnaryOpNode",
        "line":     node.line,
        "operator": node.op,
        "operand":  serialize(node.operand),
    }

def _number(node):
    return {
        "type":     "NumberNode",
        "line":     node.line,
        "value":    node.value,
        "var_type": node.num_type,
    }

def _string(node):
    return {
        "type":  "StringNode",
        "line":  node.line,
        "value": node.value,
    }

def _bool(node):
    return {
        "type":  "BoolNode",
        "line":  node.line,
        "value": node.value,
    }

def _var(node):
    return {
        "type": "VarNode",
        "line": node.line,
        "name": node.name,
    }
