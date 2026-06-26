# =============================================================================
# ANALISADOR SINTÁTICO (PARSER)
# Consome os tokens gerados pelo Lexer e constrói uma AST (Árvore Sintática
# Abstrata) que representa a estrutura do programa Pascal.
# =============================================================================

from lexer import tokenize, Token


# -------------------------------------------------------------------
# Nós da AST
# -------------------------------------------------------------------

class Node:
    """Classe base para todos os nós da AST."""
    pass


class ProgramNode(Node):
    def __init__(self, name, var_section, block):
        self.name        = name        # nome do programa
        self.var_section = var_section # lista de VarDeclNode
        self.block       = block       # lista de Statement

class VarDeclNode(Node):
    def __init__(self, names, type_, line):
        self.names = names   # lista de identificadores
        self.type_ = type_   # 'integer', 'real', 'string', 'boolean'
        self.line  = line

class AssignNode(Node):
    def __init__(self, name, expr, line):
        self.name = name
        self.expr = expr
        self.line = line

class IfNode(Node):
    def __init__(self, condition, then_block, else_block, line):
        self.condition  = condition
        self.then_block = then_block
        self.else_block = else_block
        self.line       = line

class WhileNode(Node):
    def __init__(self, condition, block, line):
        self.condition = condition
        self.block     = block
        self.line      = line

class ForNode(Node):
    def __init__(self, var, start, end, block, line):
        self.var   = var
        self.start = start
        self.end   = end
        self.block = block
        self.line  = line

class WriteNode(Node):
    def __init__(self, args, line):
        self.args = args
        self.line = line

class ReadNode(Node):
    def __init__(self, args, line):
        self.args = args
        self.line = line

class BinOpNode(Node):
    def __init__(self, left, op, right, line):
        self.left  = left
        self.op    = op
        self.right = right
        self.line  = line

class UnaryOpNode(Node):
    def __init__(self, op, operand, line):
        self.op      = op
        self.operand = operand
        self.line    = line

class NumberNode(Node):
    def __init__(self, value, num_type, line):
        self.value    = value
        self.num_type = num_type   # 'integer' ou 'real'
        self.line     = line

class StringNode(Node):
    def __init__(self, value, line):
        self.value = value
        self.line  = line

class BoolNode(Node):
    def __init__(self, value, line):
        self.value = value   # True ou False
        self.line  = line

class VarNode(Node):
    def __init__(self, name, line):
        self.name = name
        self.line = line


# -------------------------------------------------------------------
# Erros de parsing
# -------------------------------------------------------------------

class ParseError(Exception):
    pass


# -------------------------------------------------------------------
# Parser
# -------------------------------------------------------------------

class Parser:
    def __init__(self, tokens):
        self.tokens = tokens
        self.pos    = 0

    # ---- utilitários ----

    def current(self):
        if self.pos < len(self.tokens):
            return self.tokens[self.pos]
        return Token('EOF', '', -1)

    def peek(self, offset=1):
        idx = self.pos + offset
        if idx < len(self.tokens):
            return self.tokens[idx]
        return Token('EOF', '', -1)

    def consume(self, expected_type=None):
        tok = self.current()
        if expected_type and tok.type != expected_type:
            raise ParseError(
                f"Linha {tok.line}: esperava '{expected_type}', encontrou '{tok.type}' ('{tok.value}')"
            )
        self.pos += 1
        return tok

    def match(self, *types):
        return self.current().type in types

    # ---- regras gramaticais ----

    def parse(self):
        node = self.parse_program()
        self.consume('DOT')
        return node

    def parse_program(self):
        self.consume('PROGRAM')
        name = self.consume('ID').value
        self.consume('SEMICOLON')

        var_section = []
        if self.match('VAR'):
            var_section = self.parse_var_section()

        self.consume('BEGIN')
        block = self.parse_statement_list()
        self.consume('END')

        return ProgramNode(name, var_section, block)

    def parse_var_section(self):
        self.consume('VAR')
        decls = []
        while self.match('ID'):
            decls.extend(self.parse_var_decl())
        return decls

    def parse_var_decl(self):
        line  = self.current().line
        names = [self.consume('ID').value]
        while self.match('COMMA'):
            self.consume('COMMA')
            names.append(self.consume('ID').value)
        self.consume('COLON')
        type_ = self.parse_type()
        self.consume('SEMICOLON')
        return [VarDeclNode(names, type_, line)]

    def parse_type(self):
        tok = self.current()
        if tok.type in ('INTEGER', 'REAL', 'STRING', 'BOOLEAN'):
            self.pos += 1
            return tok.value.lower()
        raise ParseError(f"Linha {tok.line}: tipo inválido '{tok.value}'")

    def parse_statement_list(self):
        stmts = []
        while not self.match('END', 'ELSE', 'EOF'):
            stmt = self.parse_statement()
            if stmt:
                stmts.append(stmt)
            if self.match('SEMICOLON'):
                self.consume('SEMICOLON')
        return stmts

    def parse_statement(self):
        tok = self.current()

        if tok.type == 'ID':
            return self.parse_assign()
        elif tok.type == 'IF':
            return self.parse_if()
        elif tok.type == 'WHILE':
            return self.parse_while()
        elif tok.type == 'FOR':
            return self.parse_for()
        elif tok.type in ('WRITELN', 'WRITE'):
            return self.parse_write()
        elif tok.type in ('READLN', 'READ'):
            return self.parse_read()
        elif tok.type == 'BEGIN':
            self.consume('BEGIN')
            block = self.parse_statement_list()
            self.consume('END')
            return block
        return None

    def parse_assign(self):
        line = self.current().line
        name = self.consume('ID').value
        self.consume('ASSIGN')
        expr = self.parse_expr()
        return AssignNode(name, expr, line)

    def parse_if(self):
        line = self.current().line
        self.consume('IF')
        cond = self.parse_expr()
        self.consume('THEN')

        then_block = self.parse_statement()
        if isinstance(then_block, list):
            pass
        else:
            then_block = [then_block] if then_block else []

        else_block = []
        if self.match('ELSE'):
            self.consume('ELSE')
            eb = self.parse_statement()
            else_block = eb if isinstance(eb, list) else ([eb] if eb else [])

        return IfNode(cond, then_block, else_block, line)

    def parse_while(self):
        line = self.current().line
        self.consume('WHILE')
        cond = self.parse_expr()
        self.consume('DO')
        body = self.parse_statement()
        block = body if isinstance(body, list) else ([body] if body else [])
        return WhileNode(cond, block, line)

    def parse_for(self):
        line = self.current().line
        self.consume('FOR')
        var = self.consume('ID').value
        self.consume('ASSIGN')
        start = self.parse_expr()
        self.consume('TO')
        end = self.parse_expr()
        self.consume('DO')
        body = self.parse_statement()
        block = body if isinstance(body, list) else ([body] if body else [])
        return ForNode(var, start, end, block, line)

    def parse_write(self):
        line = self.current().line
        self.consume()   # WRITE ou WRITELN
        args = []
        if self.match('LPAREN'):
            self.consume('LPAREN')
            args.append(self.parse_expr())
            while self.match('COMMA'):
                self.consume('COMMA')
                args.append(self.parse_expr())
            self.consume('RPAREN')
        return WriteNode(args, line)

    def parse_read(self):
        line = self.current().line
        self.consume()   # READ ou READLN
        args = []
        if self.match('LPAREN'):
            self.consume('LPAREN')
            args.append(VarNode(self.consume('ID').value, line))
            while self.match('COMMA'):
                self.consume('COMMA')
                args.append(VarNode(self.consume('ID').value, line))
            self.consume('RPAREN')
        return ReadNode(args, line)

    # ---- expressões (precedência correta) ----

    def parse_expr(self):
        return self.parse_or_expr()

    def parse_or_expr(self):
        left = self.parse_and_expr()
        while self.match('OR'):
            op   = self.consume().value
            right = self.parse_and_expr()
            left = BinOpNode(left, op, right, left.line if hasattr(left, 'line') else -1)
        return left

    def parse_and_expr(self):
        left = self.parse_not_expr()
        while self.match('AND'):
            op    = self.consume().value
            right = self.parse_not_expr()
            left  = BinOpNode(left, op, right, left.line if hasattr(left, 'line') else -1)
        return left

    def parse_not_expr(self):
        if self.match('NOT'):
            line = self.current().line
            op   = self.consume().value
            return UnaryOpNode(op, self.parse_comparison(), line)
        return self.parse_comparison()

    def parse_comparison(self):
        left = self.parse_additive()
        while self.match('EQ', 'NEQ', 'LT', 'GT', 'LTE', 'GTE'):
            op    = self.consume().value
            right = self.parse_additive()
            left  = BinOpNode(left, op, right, left.line if hasattr(left, 'line') else -1)
        return left

    def parse_additive(self):
        left = self.parse_multiplicative()
        while self.match('PLUS', 'MINUS'):
            op    = self.consume().value
            right = self.parse_multiplicative()
            left  = BinOpNode(left, op, right, left.line if hasattr(left, 'line') else -1)
        return left

    def parse_multiplicative(self):
        left = self.parse_unary()
        while self.match('MULTIPLY', 'DIVIDE', 'DIV', 'MOD'):
            op    = self.consume().value
            right = self.parse_unary()
            left  = BinOpNode(left, op, right, left.line if hasattr(left, 'line') else -1)
        return left

    def parse_unary(self):
        if self.match('MINUS'):
            line = self.current().line
            op   = self.consume().value
            return UnaryOpNode(op, self.parse_primary(), line)
        return self.parse_primary()

    def parse_primary(self):
        tok = self.current()

        if tok.type == 'INT_NUM':
            self.consume()
            return NumberNode(int(tok.value), 'integer', tok.line)

        elif tok.type == 'REAL_NUM':
            self.consume()
            return NumberNode(float(tok.value), 'real', tok.line)

        elif tok.type == 'STRING_LIT':
            self.consume()
            return StringNode(tok.value[1:-1], tok.line)   # remove aspas

        elif tok.type == 'TRUE':
            self.consume()
            return BoolNode(True, tok.line)

        elif tok.type == 'FALSE':
            self.consume()
            return BoolNode(False, tok.line)

        elif tok.type == 'ID':
            self.consume()
            return VarNode(tok.value, tok.line)

        elif tok.type == 'LPAREN':
            self.consume('LPAREN')
            expr = self.parse_expr()
            self.consume('RPAREN')
            return expr

        raise ParseError(f"Linha {tok.line}: expressão inválida '{tok.value}'")


def parse(source_code):
    tokens = tokenize(source_code)
    parser = Parser(tokens)
    return parser.parse()
