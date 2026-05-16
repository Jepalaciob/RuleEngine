# ──────────────────────────────────────────────────────────────
# Módulo: state_parser.py
# Rol: Parseo del estado inicial del programa
#
# El estado inicial es una sección separada del cuerpo de reglas
# con el siguiente formato (una entrada por línea):
#
#   id = integer   →  asignación de variable
#   id             →  hecho activo
#
# Restricciones:
#   - Los identificadores siguen las mismas reglas que en el lenguaje.
#   - Los enteros son base-10 y pueden ser cero o positivos.
#   - Las líneas vacías y espacios extra se ignoran.
#   - Las palabras clave (rule, if, then, AND) se permiten como
#     hechos si el usuario los especifica (uso no recomendado).
# ──────────────────────────────────────────────────────────────

import re
from dataclasses import dataclass, field

# ──────────────────────────────────────────────────────────────
# Representación del estado inicial parseado
# ──────────────────────────────────────────────────────────────
@dataclass
class InitialState:
    variables: dict[str, int] = field(default_factory=dict)
    facts:     set[str]       = field(default_factory=set)

    def __repr__(self):
        return (
            f"InitialState(variables={self.variables}, "
            f"facts={sorted(self.facts)})"
        )


# ──────────────────────────────────────────────────────────────
# Excepción de error al parsear el estado inicial
# ──────────────────────────────────────────────────────────────
class StateParseError(Exception):
    def __init__(self, msg: str, line_num: int):
        super().__init__(f"[StateParseError] {msg} (line {line_num})")
        self.line_num = line_num


# Expresión regular para detectar asignación: id = integer
_ASSIGN_RE = re.compile(r"^([a-z][a-z0-9_]*)\s*=\s*(\d+)$")

# Expresión regular para detectar un hecho simple: id
_FACT_RE   = re.compile(r"^([a-z][a-z0-9_]*)$")


# ──────────────────────────────────────────────────────────────
# Parsea el texto del estado inicial línea a línea
#
# Retorna un InitialState con las variables y hechos encontrados.
# Lanza StateParseError si una línea no es válida.
# ──────────────────────────────────────────────────────────────
def parse_initial_state(text: str) -> InitialState:
    state = InitialState()

    for line_num, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()

        # Ignorar líneas vacías
        if not line:
            continue

        # Intentar asignación: id = value
        m_assign = _ASSIGN_RE.match(line)
        if m_assign:
            var_name  = m_assign.group(1)
            var_value = int(m_assign.group(2))
            state.variables[var_name] = var_value
            continue

        # Intentar hecho simple: id
        m_fact = _FACT_RE.match(line)
        if m_fact:
            state.facts.add(m_fact.group(1))
            continue

        # Línea inválida
        raise StateParseError(
            f"Cannot parse state line: '{line}'", line_num
        )

    return state
