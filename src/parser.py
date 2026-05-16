# ─────────────────────────────────────────────────────────────
# Módulo: parser.py
# Rol: Análisis sintáctico LL(1) del lenguaje de reglas
#
# Gramática LL(1) (transformada para eliminar ambigüedad en AND):
#
#   Program   → RuleList
#   RuleList  → Rule RuleList | ε
#   Rule      → rule id : if Cond then Action
#   Cond      → Atom CondRest
#   CondRest  → AND Atom CondRest | ε
#   Atom      → id AtomRest
#   AtomRest  → RelOp value | ε
#   RelOp     → > | < | =
#   Action    → id
#
# La transformación elimina la recursión izquierda en Cond y
# convierte la gramática en LL(1). Las conjunciones múltiples
# se asocian por la izquierda: a AND b AND c → And(And(a,b),c)
#
# El parser construye el AST canónico definido en ast_nodes.py
# ─────────────────────────────────────────────────────────────

from .lexer     import Token, TokenType, Lexer, LexError
from .ast_nodes import (
    Program, Rule, Action,
    CmpAtom, FactAtom, AndCond,
    Condition
)

# ─────────────────────────────────────────────────────────────
# Excepción de error sintáctico con información de posición
# ─────────────────────────────────────────────────────────────
class ParseError(Exception):
    def __init__(self, msg: str, token: Token):
        super().__init__(
            f"[ParseError] {msg} — got {token.type.name}({token.lexeme!r}) "
            f"at line {token.line}, col {token.column}"
        )
        self.token = token


# ─────────────────────────────────────────────────────────────
# Parser LL(1) descendente recursivo
#
# Mantiene un cursor sobre la lista de tokens producida por el Lexer.
# Cada método privado corresponde a un no-terminal de la gramática.
# ─────────────────────────────────────────────────────────────
class Parser:

    def __init__(self, tokens: list[Token]):
        # Lista de tokens del programa (sin modificar)
        self._tokens  = tokens
        # Índice del token actual
        self._pos     = 0

    # ─────────────────────────────────────────────────────────
    # Devuelve el token actual sin consumirlo
    # ─────────────────────────────────────────────────────────
    def _peek(self) -> Token:
        return self._tokens[self._pos]

    # ─────────────────────────────────────────────────────────
    # Consume el token actual y avanza al siguiente
    # ─────────────────────────────────────────────────────────
    def _advance(self) -> Token:
        tok = self._tokens[self._pos]
        if tok.type != TokenType.EOF:
            self._pos += 1
        return tok

    # ─────────────────────────────────────────────────────────
    # Consume el token actual si su tipo coincide con expected.
    # Lanza ParseError en caso contrario.
    # ─────────────────────────────────────────────────────────
    def _expect(self, expected: TokenType) -> Token:
        tok = self._peek()
        if tok.type != expected:
            raise ParseError(
                f"Expected {expected.name}", tok
            )
        return self._advance()

    # ─────────────────────────────────────────────────────────
    # Program → RuleList
    # Punto de entrada del parser
    # ─────────────────────────────────────────────────────────
    def parse(self) -> Program:
        rules = self._parse_rule_list()
        self._expect(TokenType.EOF)
        return Program(rules=rules)

    # ─────────────────────────────────────────────────────────
    # RuleList → Rule RuleList | ε
    # FIRST(Rule) = {rule}
    # ─────────────────────────────────────────────────────────
    def _parse_rule_list(self) -> list[Rule]:
        rules = []
        while self._peek().type == TokenType.RULE:
            rules.append(self._parse_rule())
        return rules

    # ─────────────────────────────────────────────────────────
    # Rule → rule id : if Cond then Action
    # ─────────────────────────────────────────────────────────
    def _parse_rule(self) -> Rule:
        self._expect(TokenType.RULE)

        # Nombre de la regla (identificador)
        name_tok = self._expect(TokenType.ID)

        self._expect(TokenType.COLON)
        self._expect(TokenType.IF)

        condition = self._parse_cond()

        self._expect(TokenType.THEN)

        action = self._parse_action()

        return Rule(
            name      = name_tok.lexeme,
            condition = condition,
            action    = action,
        )

    # ─────────────────────────────────────────────────────────
    # Cond    → Atom CondRest
    # CondRest → AND Atom CondRest | ε
    #
    # Construye la condición de izquierda a derecha:
    # a AND b AND c → And(And(a, b), c)
    # ─────────────────────────────────────────────────────────
    def _parse_cond(self) -> Condition:
        left = self._parse_atom()

        # CondRest: mientras haya AND, seguimos acumulando
        while self._peek().type == TokenType.AND:
            self._advance()            # consume AND
            right = self._parse_atom()
            left  = AndCond(left=left, right=right)

        return left

    # ─────────────────────────────────────────────────────────
    # Atom    → id AtomRest
    # AtomRest → RelOp value | ε
    #
    # Si tras el identificador aparece un operador relacional
    # se construye CmpAtom; de lo contrario se construye FactAtom.
    # ─────────────────────────────────────────────────────────
    def _parse_atom(self) -> Condition:
        id_tok = self._expect(TokenType.ID)

        # AtomRest: operador relacional presente → comparación
        if self._peek().type in (TokenType.GT, TokenType.LT, TokenType.EQ):
            op_tok  = self._advance()
            val_tok = self._expect(TokenType.VALUE)
            return CmpAtom(
                identifier = id_tok.lexeme,
                operator   = op_tok.lexeme,
                value      = int(val_tok.lexeme),
            )

        # Sin operador → hecho (fact)
        return FactAtom(identifier=id_tok.lexeme)

    # ─────────────────────────────────────────────────────────
    # Action → id
    # La acción es el identificador del hecho a activar
    # ─────────────────────────────────────────────────────────
    def _parse_action(self) -> Action:
        tok = self._expect(TokenType.ID)
        return Action(fact_name=tok.lexeme)


# ─────────────────────────────────────────────────────────────
# Función de conveniencia: lexar + parsear texto fuente
# Retorna el AST o propaga LexError / ParseError
# ─────────────────────────────────────────────────────────────
def parse_source(source: str) -> Program:
    lexer  = Lexer(source)
    tokens = lexer.tokenize()
    parser = Parser(tokens)
    return parser.parse()
