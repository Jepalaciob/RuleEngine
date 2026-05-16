# ─────────────────────────────────────────────────────────────
# Módulo: lexer.py
# Rol: Análisis léxico del lenguaje de reglas
#
# Responsabilidades:
#   - Reconocer y clasificar tokens del programa
#   - Ignorar espacios en blanco y líneas en blanco
#   - Reportar errores léxicos con posición (línea, columna)
#
# Tokens del lenguaje:
#   Palabras clave  → rule, if, then, AND
#   Operadores      → >, <, =
#   Separadores     → :
#   Identificadores → letras minúsculas, dígitos, guiones bajos
#   Valores         → enteros en base 10 (≥ 0)
# ─────────────────────────────────────────────────────────────

import re
from enum import Enum, auto
from dataclasses import dataclass

# ─────────────────────────────────────────────────────────────
# Tipos de tokens reconocidos por el analizador léxico
# ─────────────────────────────────────────────────────────────
class TokenType(Enum):
    # Palabras clave (case-sensitive)
    RULE   = auto()
    IF     = auto()
    THEN   = auto()
    AND    = auto()

    # Operadores relacionales
    GT     = auto()   # >
    LT     = auto()   # <
    EQ     = auto()   # =

    # Separadores
    COLON  = auto()   # :

    # Literales y nombres
    ID     = auto()   # identificador: [a-z][a-z0-9_]*
    VALUE  = auto()   # entero: [0-9]+

    # Fin de entrada
    EOF    = auto()


# ─────────────────────────────────────────────────────────────
# Representación de un token con su tipo, lexema y posición
# ─────────────────────────────────────────────────────────────
@dataclass
class Token:
    type:    TokenType
    lexeme:  str
    line:    int
    column:  int

    def __repr__(self):
        return f"Token({self.type.name}, {self.lexeme!r}, {self.line}:{self.column})"


# ─────────────────────────────────────────────────────────────
# Excepción lanzada cuando el lexer encuentra un carácter
# o secuencia inválida en la entrada
# ─────────────────────────────────────────────────────────────
class LexError(Exception):
    def __init__(self, msg: str, line: int, column: int):
        super().__init__(f"[LexError] {msg} at line {line}, column {column}")
        self.line   = line
        self.column = column


# ─────────────────────────────────────────────────────────────
# Tabla de palabras clave → tipo de token
# Las keywords son case-sensitive según la especificación
# ─────────────────────────────────────────────────────────────
_KEYWORDS: dict[str, TokenType] = {
    "rule": TokenType.RULE,
    "if":   TokenType.IF,
    "then": TokenType.THEN,
    "AND":  TokenType.AND,
}

# ─────────────────────────────────────────────────────────────
# Tabla de caracteres simples → tipo de token
# ─────────────────────────────────────────────────────────────
_SINGLE_CHARS: dict[str, TokenType] = {
    ">": TokenType.GT,
    "<": TokenType.LT,
    "=": TokenType.EQ,
    ":": TokenType.COLON,
}


# ─────────────────────────────────────────────────────────────
# Analizador léxico (tokenizador)
#
# Recibe el texto fuente completo y produce una lista de tokens.
# Ignora espacios, tabulaciones y saltos de línea.
# Detecta identificadores, valores, keywords y operadores.
# ─────────────────────────────────────────────────────────────
class Lexer:

    def __init__(self, source: str):
        # Texto fuente completo
        self._source  = source
        # Posición actual en el texto
        self._pos     = 0
        # Línea y columna actuales (base 1)
        self._line    = 1
        self._column  = 1

    # ─────────────────────────────────────────────────────────
    # Retorna el carácter actual sin avanzar
    # ─────────────────────────────────────────────────────────
    def _peek(self) -> str:
        if self._pos < len(self._source):
            return self._source[self._pos]
        return ""

    # ─────────────────────────────────────────────────────────
    # Avanza una posición y actualiza línea/columna
    # ─────────────────────────────────────────────────────────
    def _advance(self) -> str:
        ch = self._source[self._pos]
        self._pos    += 1
        if ch == "\n":
            self._line  += 1
            self._column  = 1
        else:
            self._column += 1
        return ch

    # ─────────────────────────────────────────────────────────
    # Salta espacios en blanco (espacio, tab, saltos de línea)
    # ─────────────────────────────────────────────────────────
    def _skip_whitespace(self):
        while self._peek() in (" ", "\t", "\n", "\r"):
            self._advance()

    # ─────────────────────────────────────────────────────────
    # Tokeniza un identificador o palabra clave.
    # Identificadores: [a-z][a-z0-9_]*
    # Keywords exactas: rule, if, then, AND
    # ─────────────────────────────────────────────────────────
    def _read_id_or_keyword(self) -> Token:
        line, col = self._line, self._column
        buf = []
        # El primer carácter puede ser minúscula o 'A' (para AND)
        while self._peek() and (self._peek().isalnum() or self._peek() == "_"):
            buf.append(self._advance())
        lexeme = "".join(buf)
        ttype  = _KEYWORDS.get(lexeme, TokenType.ID)

        # Identificadores deben comenzar con letra minúscula
        if ttype == TokenType.ID and not lexeme[0].islower():
            raise LexError(
                f"Invalid identifier '{lexeme}' (must start with a lowercase letter)",
                line, col
            )
        return Token(ttype, lexeme, line, col)

    # ─────────────────────────────────────────────────────────
    # Tokeniza un valor entero (dígitos decimales)
    # ─────────────────────────────────────────────────────────
    def _read_value(self) -> Token:
        line, col = self._line, self._column
        buf = []
        while self._peek().isdigit():
            buf.append(self._advance())
        return Token(TokenType.VALUE, "".join(buf), line, col)

    # ─────────────────────────────────────────────────────────
    # Punto de entrada público: Tokeniza toda la entrada
    # Retorna lista de tokens terminada con EOF
    # ─────────────────────────────────────────────────────────
    def tokenize(self) -> list[Token]:
        tokens = []
        while True:
            self._skip_whitespace()
            if self._pos >= len(self._source):
                tokens.append(Token(TokenType.EOF, "", self._line, self._column))
                break

            line, col = self._line, self._column
            ch = self._peek()

            # Carácter único reconocido directamente
            if ch in _SINGLE_CHARS:
                self._advance()
                tokens.append(Token(_SINGLE_CHARS[ch], ch, line, col))

            # Identificador o keyword
            elif ch.isalpha() or ch == "_":
                tokens.append(self._read_id_or_keyword())

            # Valor entero
            elif ch.isdigit():
                tokens.append(self._read_value())

            # Carácter desconocido — error léxico
            else:
                raise LexError(f"Unexpected character '{ch}'", line, col)

        return tokens
