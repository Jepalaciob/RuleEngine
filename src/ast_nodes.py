# ─────────────────────────────────────────────────────────────
# Módulo: ast_nodes.py
# Rol: Definición de nodos del Árbol Sintáctico Abstracto (AST)
#
# Estructura canónica según la especificación del proyecto:
#
#   Program       → lista de Rule
#   Rule          → (name: str, condition: Condition, action: Action)
#   Condition     → AndCond(left, right) | AtomCond
#   AtomCond      → CmpAtom(id, op, value) | FactAtom(id)
#   Action        → Action(fact_name: str)
#
# Cada nodo implementa __repr__ para depuración y pretty_print
# para mostrar el árbol con indentación estructurada.
# ─────────────────────────────────────────────────────────────

from dataclasses import dataclass, field
from typing import Union

# ─────────────────────────────────────────────────────────────
# Nodo hoja: acción de una regla
# Activa el hecho identificado por fact_name.
# ─────────────────────────────────────────────────────────────
@dataclass
class Action:
    fact_name: str

    def __repr__(self):
        return f"Action({self.fact_name!r})"

    def pretty_print(self, indent: int = 0) -> str:
        return " " * indent + f"Action → activate '{self.fact_name}'"


# ─────────────────────────────────────────────────────────────
# Condición atómica: comparación entre variable y valor entero
# Ejemplo: temp > 30  →  CmpAtom("temp", ">", 30)
# ─────────────────────────────────────────────────────────────
@dataclass
class CmpAtom:
    identifier: str
    operator:   str   # ">", "<", "="
    value:      int

    def __repr__(self):
        return f"CmpAtom({self.identifier!r} {self.operator} {self.value})"

    def pretty_print(self, indent: int = 0) -> str:
        return " " * indent + f"Cmp: {self.identifier} {self.operator} {self.value}"


# ─────────────────────────────────────────────────────────────
# Condición atómica: hecho activo
# Es verdadera si el identificador está en el conjunto de hechos activos.
# Ejemplo: alert  →  FactAtom("alert")
# ─────────────────────────────────────────────────────────────
@dataclass
class FactAtom:
    identifier: str

    def __repr__(self):
        return f"FactAtom({self.identifier!r})"

    def pretty_print(self, indent: int = 0) -> str:
        return " " * indent + f"Fact: {self.identifier}"


# Tipo unión para cualquier condición atómica
AtomCond = Union[CmpAtom, FactAtom]


# ─────────────────────────────────────────────────────────────
# Condición compuesta: conjunción lógica (AND)
# Verdadera si y solo si left y right son ambas verdaderas.
# ─────────────────────────────────────────────────────────────
@dataclass
class AndCond:
    left:  "Condition"
    right: "Condition"

    def __repr__(self):
        return f"AndCond({self.left!r}, {self.right!r})"

    def pretty_print(self, indent: int = 0) -> str:
        lines = [" " * indent + "AND"]
        lines.append(self.left.pretty_print(indent + 2))
        lines.append(self.right.pretty_print(indent + 2))
        return "\n".join(lines)


# Tipo unión para cualquier condición
Condition = Union[AndCond, CmpAtom, FactAtom]


# ─────────────────────────────────────────────────────────────
# Nodo Rule: una regla del programa
# Contiene nombre, condición de disparo y acción a ejecutar.
# ─────────────────────────────────────────────────────────────
@dataclass
class Rule:
    name:      str
    condition: Condition
    action:    Action

    def __repr__(self):
        return f"Rule({self.name!r}, {self.condition!r}, {self.action!r})"

    def pretty_print(self, indent: int = 0) -> str:
        pad = " " * indent
        lines = [pad + f"Rule '{self.name}'"]
        lines.append(pad + "  Condition:")
        lines.append(self.condition.pretty_print(indent + 4))
        lines.append(pad + "  Action:")
        lines.append(self.action.pretty_print(indent + 4))
        return "\n".join(lines)


# ─────────────────────────────────────────────────────────────
# Nodo raíz: programa completo
# Contiene la lista ordenada de todas las reglas.
# ─────────────────────────────────────────────────────────────
@dataclass
class Program:
    rules: list[Rule] = field(default_factory=list)

    def __repr__(self):
        return f"Program({self.rules!r})"

    def pretty_print(self) -> str:
        lines = ["Program"]
        for rule in self.rules:
            lines.append(rule.pretty_print(indent=2))
        return "\n".join(lines)
