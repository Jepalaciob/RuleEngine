# ─────────────────────────────────────────────────────────────
# Módulo: interpreter.py
# Rol: Intérprete del lenguaje de reglas (evaluación semántica)
#
# Modelo de ejecución (punto fijo):
#   1. Inicializar hechos activos con el estado inicial
#   2. Repetir hasta que no se agreguen nuevos hechos:
#      a. Evaluar todas las reglas
#      b. Colectar acciones cuya condición sea verdadera
#      c. Agregar hechos resultantes (sin duplicados)
#   3. El resultado es el conjunto final de hechos activos
#
# Evaluación de condiciones:
#   CmpAtom(x, op, v) → compara el valor de la variable x con v
#   FactAtom(x)       → verdadera si x está en los hechos activos
#   AndCond(c1, c2)   → verdadera si ambas c1 y c2 son verdaderas
#
# La evaluación es determinista: independiente del orden de reglas.
# ─────────────────────────────────────────────────────────────

from .ast_nodes import (
    Program, Rule, Condition,
    CmpAtom, FactAtom, AndCond, Action
)

# ─────────────────────────────────────────────────────────────
# Representación del entorno de ejecución (estado del programa)
# Separa variables (valores enteros) de hechos activos (conjunto).
# ─────────────────────────────────────────────────────────────
class Environment:

    def __init__(self,
                 variables: dict[str, int] | None = None,
                 facts:     set[str]       | None = None):
        # Mapa de variables a sus valores enteros
        self.variables: dict[str, int] = variables or {}
        # Conjunto de hechos activos
        self.facts:     set[str]       = facts     or set()

    def __repr__(self):
        return (
            f"Environment(variables={self.variables}, "
            f"facts={sorted(self.facts)})"
        )


# ─────────────────────────────────────────────────────────────
# Evaluador de condiciones
#
# Recibe una condición (nodo AST) y un entorno, retorna bool.
# ─────────────────────────────────────────────────────────────
def eval_condition(cond: Condition, env: Environment) -> bool:

    # Comparación: variable valor
    if isinstance(cond, CmpAtom):
        var_val = env.variables.get(cond.identifier)
        if var_val is None:
            # Variable no definida en el estado → condición falsa
            return False
        if cond.operator == ">":
            return var_val > cond.value
        if cond.operator == "<":
            return var_val < cond.value
        if cond.operator == "=":
            return var_val == cond.value
        return False   # operador desconocido (no debería ocurrir)

    # Hecho: verdadero si el identificador está activo
    if isinstance(cond, FactAtom):
        return cond.identifier in env.facts

    # Conjunción: ambas subcondiciones deben ser verdaderas
    if isinstance(cond, AndCond):
        return (
            eval_condition(cond.left,  env) and
            eval_condition(cond.right, env)
        )

    # Tipo desconocido (no debería ocurrir con un AST bien formado)
    raise TypeError(f"Unknown condition node type: {type(cond)}")


# ─────────────────────────────────────────────────────────────
# Intérprete del programa completo
#
# Ejecuta las reglas sobre el entorno hasta alcanzar el punto fijo.
# Retorna la lista de hechos activados en orden lexicográfico.
# ─────────────────────────────────────────────────────────────
class Interpreter:

    def __init__(self, program: Program):
        # AST del programa a ejecutar
        self._program = program

    # ─────────────────────────────────────────────────────────
    # Ejecuta el programa sobre el entorno inicial dado.
    # Retorna el conjunto de hechos activados al final.
    # ─────────────────────────────────────────────────────────
    def run(self, env: Environment) -> set[str]:

        # Estado mutable de hechos activos durante la ejecución
        active_facts = set(env.facts)

        # Iteración hasta punto fijo
        changed = True
        while changed:
            changed = False

            # Evaluar cada regla con el estado actual
            for rule in self._program.rules:

                # Entorno de evaluación con los hechos actuales
                current_env = Environment(
                    variables = env.variables,
                    facts     = active_facts,
                )

                # Si la condición es verdadera, aplicar la acción
                if eval_condition(rule.condition, current_env):
                    new_fact = rule.action.fact_name

                    # Solo agregar si el hecho no estaba ya activo
                    if new_fact not in active_facts:
                        active_facts.add(new_fact)
                        changed = True   # hubo cambio → continuar

        return active_facts


# ─────────────────────────────────────────────────────────────
# Función de conveniencia: ejecuta y formatea la salida
#
# Retorna la representación textual canónica:
#   - Un hecho por línea, en orden lexicográfico
#   - "(no output)" si no hay hechos activos
# ─────────────────────────────────────────────────────────────
def run_program(program: Program, env: Environment) -> str:
    interp    = Interpreter(program)
    all_facts = interp.run(env)

    # Solo reportar hechos activados por reglas (excluir hechos iniciales)
    activated = all_facts - env.facts

    if not activated:
        return "(no output)"

    return "\n".join(sorted(activated))
