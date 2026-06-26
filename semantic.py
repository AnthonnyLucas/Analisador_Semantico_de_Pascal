# =============================================================================
# ANALISADOR SEMÂNTICO
#
# Verifica a semântica do programa Pascal após a análise sintática.
#
# Verificações implementadas:
#   1. Variável não declarada
#   2. Variável declarada duplicada
#   3. Tipos incompatíveis em atribuição (integer ≠ string, etc.)
#   4. Divisão por zero literal
#   5. Variável não inicializada antes do uso (aviso)
#   6. Condição de IF/WHILE não é booleana
#   7. Operação aritmética com tipo string
# =============================================================================

from parser import (
    ProgramNode, VarDeclNode, AssignNode, IfNode, WhileNode, ForNode,
    WriteNode, ReadNode, BinOpNode, UnaryOpNode, NumberNode, StringNode,
    BoolNode, VarNode
)


# -------------------------------------------------------------------
# Tabela de Símbolos
# -------------------------------------------------------------------

class Symbol:
    def __init__(self, name, type_, line, initialized=False):
        self.name        = name
        self.type_       = type_
        self.line        = line          # linha onde foi declarada
        self.initialized = initialized   # já recebeu valor?

class SymbolTable:
    def __init__(self):
        self._table = {}

    def declare(self, name, type_, line):
        key = name.lower()
        if key in self._table:
            raise SemanticError(
                f"Linha {line}: variável '{name}' já foi declarada "
                f"(declaração anterior na linha {self._table[key].line})."
            )
        self._table[key] = Symbol(name, type_, line)

    def lookup(self, name, line):
        key = name.lower()
        if key not in self._table:
            raise SemanticError(
                f"Linha {line}: variável '{name}' usada sem ser declarada."
            )
        return self._table[key]

    def mark_initialized(self, name):
        key = name.lower()
        if key in self._table:
            self._table[key].initialized = True

    def __repr__(self):
        return '\n'.join(
            f"  {s.name}: {s.type_} (linha {s.line})"
            for s in self._table.values()
        )


# -------------------------------------------------------------------
# Erros e Avisos Semânticos
# -------------------------------------------------------------------

class SemanticError(Exception):
    pass

class SemanticWarning:
    def __init__(self, message):
        self.message = message

    def __str__(self):
        return f"[AVISO] {self.message}"


# -------------------------------------------------------------------
# Regras de compatibilidade de tipos
# -------------------------------------------------------------------

# Tipos que podem ser lidos/atribuídos sem conversão
COMPATIBLE_ASSIGN = {
    'integer': {'integer'},
    'real':    {'real', 'integer'},   # integer cabe em real (promoção)
    'string':  {'string'},
    'boolean': {'boolean'},
}

# Tipos que suportam operações aritméticas
NUMERIC_TYPES = {'integer', 'real'}

# Resultado de operação aritmética entre tipos
ARITH_RESULT = {
    ('integer', 'integer'): 'integer',
    ('integer', 'real'):    'real',
    ('real',    'integer'): 'real',
    ('real',    'real'):    'real',
}

COMPARISON_OPS  = {'=', '<>', '<', '>', '<=', '>='}
LOGICAL_OPS     = {'and', 'or'}
ARITHMETIC_OPS  = {'+', '-', '*', '/'}
INTEGER_ONLY_OPS = {'div', 'mod'}


# -------------------------------------------------------------------
# Analisador Semântico
# -------------------------------------------------------------------

class SemanticAnalyzer:
    def __init__(self):
        self.symbol_table = SymbolTable()
        self.errors       = []
        self.warnings     = []

    # ---- ponto de entrada ----

    def analyze(self, ast):
        self._visit_program(ast)

    # ---- visitantes ----

    def _visit_program(self, node):
        for decl in node.var_section:
            self._visit_var_decl(decl)
        for stmt in node.block:
            self._visit_stmt(stmt)

    def _visit_var_decl(self, node):
        for name in node.names:
            try:
                self.symbol_table.declare(name, node.type_, node.line)
            except SemanticError as e:
                self.errors.append(str(e))

    def _visit_stmt(self, node):
        if isinstance(node, list):
            for s in node:
                self._visit_stmt(s)
        elif isinstance(node, AssignNode):
            self._visit_assign(node)
        elif isinstance(node, IfNode):
            self._visit_if(node)
        elif isinstance(node, WhileNode):
            self._visit_while(node)
        elif isinstance(node, ForNode):
            self._visit_for(node)
        elif isinstance(node, WriteNode):
            for arg in node.args:
                self._infer_type(arg)
        elif isinstance(node, ReadNode):
            for arg in node.args:
                try:
                    sym = self.symbol_table.lookup(arg.name, arg.line)
                    self.symbol_table.mark_initialized(arg.name)
                except SemanticError as e:
                    self.errors.append(str(e))

    def _visit_assign(self, node):
        # 1. Verifica se a variável foi declarada
        try:
            sym = self.symbol_table.lookup(node.name, node.line)
        except SemanticError as e:
            self.errors.append(str(e))
            return

        # 2. Infere tipo da expressão
        expr_type = self._infer_type(node.expr)
        if expr_type is None:
            return

        # 3. Verifica compatibilidade de tipo
        allowed = COMPATIBLE_ASSIGN.get(sym.type_, set())
        if expr_type not in allowed:
            self.errors.append(
                f"Linha {node.line}: tipo incompatível na atribuição de '{node.name}' "
                f"— variável é '{sym.type_}', expressão é '{expr_type}'."
            )
            return

        # 4. Marca como inicializada
        self.symbol_table.mark_initialized(node.name)

    def _visit_if(self, node):
        cond_type = self._infer_type(node.condition)
        if cond_type and cond_type != 'boolean':
            self.errors.append(
                f"Linha {node.line}: condição do IF deve ser do tipo 'boolean', "
                f"mas é '{cond_type}'."
            )
        for s in node.then_block:
            self._visit_stmt(s)
        for s in node.else_block:
            self._visit_stmt(s)

    def _visit_while(self, node):
        cond_type = self._infer_type(node.condition)
        if cond_type and cond_type != 'boolean':
            self.errors.append(
                f"Linha {node.line}: condição do WHILE deve ser do tipo 'boolean', "
                f"mas é '{cond_type}'."
            )
        for s in node.block:
            self._visit_stmt(s)

    def _visit_for(self, node):
        try:
            sym = self.symbol_table.lookup(node.var, node.line)
            if sym.type_ != 'integer':
                self.errors.append(
                    f"Linha {node.line}: variável de controle do FOR '{node.var}' "
                    f"deve ser do tipo 'integer', mas é '{sym.type_}'."
                )
        except SemanticError as e:
            self.errors.append(str(e))

        self._infer_type(node.start)
        self._infer_type(node.end)
        for s in node.block:
            self._visit_stmt(s)

    # ---- inferência de tipos ----

    def _infer_type(self, node):
        """
        Retorna o tipo inferido da expressão ou None se houver erro.
        """
        if isinstance(node, NumberNode):
            return node.num_type

        elif isinstance(node, StringNode):
            return 'string'

        elif isinstance(node, BoolNode):
            return 'boolean'

        elif isinstance(node, VarNode):
            try:
                sym = self.symbol_table.lookup(node.name, node.line)
                # Aviso de variável não inicializada
                if not sym.initialized:
                    self.warnings.append(SemanticWarning(
                        f"Linha {node.line}: variável '{node.name}' pode ser usada "
                        f"sem ter sido inicializada."
                    ))
                return sym.type_
            except SemanticError as e:
                self.errors.append(str(e))
                return None

        elif isinstance(node, UnaryOpNode):
            operand_type = self._infer_type(node.operand)
            if node.op == '-':
                if operand_type not in NUMERIC_TYPES:
                    self.errors.append(
                        f"Linha {node.line}: operador unário '-' não pode ser "
                        f"aplicado ao tipo '{operand_type}'."
                    )
                    return None
                return operand_type
            elif node.op.lower() == 'not':
                if operand_type != 'boolean':
                    self.errors.append(
                        f"Linha {node.line}: operador 'not' requer tipo 'boolean', "
                        f"mas encontrou '{operand_type}'."
                    )
                    return None
                return 'boolean'

        elif isinstance(node, BinOpNode):
            return self._infer_binop(node)

        return None

    def _infer_binop(self, node):
        left_type  = self._infer_type(node.left)
        right_type = self._infer_type(node.right)
        op         = node.op.lower()

        if left_type is None or right_type is None:
            return None

        # --- Verificação de divisão por zero literal ---
        if op in ('/', 'div', 'mod'):
            if isinstance(node.right, NumberNode) and node.right.value == 0:
                self.errors.append(
                    f"Linha {node.line}: divisão por zero detectada."
                )
                return None

        # --- Operações lógicas ---
        if op in LOGICAL_OPS:
            if left_type != 'boolean' or right_type != 'boolean':
                self.errors.append(
                    f"Linha {node.line}: operador '{op}' requer dois operandos "
                    f"booleanos, mas encontrou '{left_type}' e '{right_type}'."
                )
                return None
            return 'boolean'

        # --- Comparações ---
        if op in COMPARISON_OPS:
            if left_type != right_type:
                # Permite comparar integer com real
                if not ({left_type, right_type} <= NUMERIC_TYPES):
                    self.errors.append(
                        f"Linha {node.line}: comparação entre tipos incompatíveis "
                        f"'{left_type}' e '{right_type}'."
                    )
                    return None
            return 'boolean'

        # --- Operações aritméticas ---
        if op in ARITHMETIC_OPS:
            # Concatenação de strings com '+'
            if op == '+' and left_type == 'string' and right_type == 'string':
                return 'string'
            if left_type not in NUMERIC_TYPES or right_type not in NUMERIC_TYPES:
                self.errors.append(
                    f"Linha {node.line}: operação aritmética '{op}' não pode ser "
                    f"aplicada aos tipos '{left_type}' e '{right_type}'."
                )
                return None
            return ARITH_RESULT.get((left_type, right_type), 'real')

        # --- DIV e MOD (apenas inteiros) ---
        if op in INTEGER_ONLY_OPS:
            if left_type != 'integer' or right_type != 'integer':
                self.errors.append(
                    f"Linha {node.line}: operador '{op}' requer dois inteiros, "
                    f"mas encontrou '{left_type}' e '{right_type}'."
                )
                return None
            return 'integer'

        return None


# -------------------------------------------------------------------
# Função pública de análise
# -------------------------------------------------------------------

def analyze(ast):
    """
    Recebe a AST gerada pelo parser e executa análise semântica.
    Retorna (erros, avisos, tabela_de_simbolos).
    """
    analyzer = SemanticAnalyzer()
    analyzer.analyze(ast)
    return analyzer.errors, analyzer.warnings, analyzer.symbol_table
