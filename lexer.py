# =============================================================================
# ANALISADOR LÉXICO (LEXER)
# Responsável por transformar o código-fonte Pascal em uma lista de tokens.
# =============================================================================

import re

# -------------------------------------------------------------------
# Definição dos tipos de tokens
# -------------------------------------------------------------------
TOKEN_TYPES = [
    # Palavras reservadas
    ('PROGRAM',     r'\bprogram\b'),
    ('VAR',         r'\bvar\b'),
    ('BEGIN',       r'\bbegin\b'),
    ('END',         r'\bend\b'),
    ('INTEGER',     r'\binteger\b'),
    ('REAL',        r'\breal\b'),
    ('STRING',      r'\bstring\b'),
    ('BOOLEAN',     r'\bboolean\b'),
    ('IF',          r'\bif\b'),
    ('THEN',        r'\bthen\b'),
    ('ELSE',        r'\belse\b'),
    ('WHILE',       r'\bwhile\b'),
    ('DO',          r'\bdo\b'),
    ('FOR',         r'\bfor\b'),
    ('TO',          r'\bto\b'),
    ('WRITELN',     r'\bwriteln\b'),
    ('WRITE',       r'\bwrite\b'),
    ('READLN',      r'\breadln\b'),
    ('READ',        r'\bread\b'),
    ('TRUE',        r'\btrue\b'),
    ('FALSE',       r'\bfalse\b'),
    ('DIV',         r'\bdiv\b'),
    ('MOD',         r'\bmod\b'),
    ('AND',         r'\band\b'),
    ('OR',          r'\bor\b'),
    ('NOT',         r'\bnot\b'),

    # Literais
    ('REAL_NUM',    r'\d+\.\d+'),
    ('INT_NUM',     r'\d+'),
    ('STRING_LIT',  r"'[^']*'"),

    # Operadores e pontuação
    ('ASSIGN',      r':='),
    ('NEQ',         r'<>'),
    ('LTE',         r'<='),
    ('GTE',         r'>='),
    ('LT',          r'<'),
    ('GT',          r'>'),
    ('EQ',          r'='),
    ('PLUS',        r'\+'),
    ('MINUS',       r'-'),
    ('MULTIPLY',    r'\*'),
    ('DIVIDE',      r'/'),
    ('LPAREN',      r'\('),
    ('RPAREN',      r'\)'),
    ('SEMICOLON',   r';'),
    ('COLON',       r':'),
    ('COMMA',       r','),
    ('DOT',         r'\.'),

    # Identificadores (deve vir DEPOIS das palavras reservadas)
    ('ID',          r'[a-zA-Z_][a-zA-Z0-9_]*'),

    # Ignorados
    ('NEWLINE',     r'\n'),
    ('SKIP',        r'[ \t]+'),
    ('COMMENT',     r'\{[^}]*\}'),
    ('COMMENT2',    r'\(\*.*?\*\)'),
]

# Compilar padrões — case insensitive para Pascal
MASTER_PATTERN = '|'.join(f'(?P<{name}>{pattern})' for name, pattern in TOKEN_TYPES)
compiled = re.compile(MASTER_PATTERN, re.IGNORECASE | re.DOTALL)


class Token:
    def __init__(self, type_, value, line):
        self.type  = type_
        self.value = value
        self.line  = line

    def __repr__(self):
        return f'Token({self.type}, {self.value!r}, linha={self.line})'


class LexerError(Exception):
    pass


def tokenize(source_code):
    """
    Recebe o código-fonte Pascal como string e retorna uma lista de Token.
    Lança LexerError se encontrar caractere inválido.
    """
    tokens = []
    line   = 1

    for mo in compiled.finditer(source_code):
        kind  = mo.lastgroup
        value = mo.group()

        if kind == 'NEWLINE':
            line += 1
            continue
        elif kind in ('SKIP', 'COMMENT', 'COMMENT2'):
            # Contabiliza quebras de linha dentro de comentários de bloco
            line += value.count('\n')
            continue
        else:
            tokens.append(Token(kind, value, line))

    # Verificar caracteres não reconhecidos
    matched_len = sum(len(mo.group()) for mo in compiled.finditer(source_code))
    if matched_len != len(source_code):
        raise LexerError("Caractere inválido encontrado no código-fonte.")

    return tokens
