# ─────────────────────────────────────────────────────────────
# Módulo: test_cases.py
# Rol: Suite de pruebas con los casos oficiales del proyecto
#
# Cubre los 9 casos de prueba + pruebas unitarias de cada módulo del pipeline.
#
# Ejecución:
#   python -m pytest tests/test_cases.py -v
#   python tests/test_cases.py (sin pytest)
# ─────────────────────────────────────────────────────────────

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from src import (
    parse_source, parse_initial_state,
    run_program, analyze_program,
    Environment, LexError, ParseError,
)

# ─────────────────────────────────────────────────────────────
# Función auxiliar: ejecutar pipeline completo y retornar
# (output_str, analysis_list)
# ─────────────────────────────────────────────────────────────
def run(rules_text: str, state_text: str = "") -> tuple[str, list[str]]:
    program = parse_source(rules_text)
    init    = parse_initial_state(state_text) if state_text.strip() else None
    env     = Environment(
        variables = init.variables if init else {},
        facts     = init.facts     if init else set(),
    )
    output   = run_program(program, env)
    analysis = analyze_program(program,
                               initial_facts=env.facts,
                               variables=env.variables)
    return output, analysis


# ═════════════════════════════════════════════════════════════
# CASOS OFICIALES DEL PROYECTO
# ═════════════════════════════════════════════════════════════

def test_case_1():
    """Case 1: comparación simple, condición verdadera"""
    rules = "rule r1:\nif temp > 30 then alert"
    state = "temp = 35"
    out, ana = run(rules, state)
    assert out == "alert", f"Expected 'alert', got {out!r}"
    assert ana == []

def test_case_2():
    """Case 2: cadena de reglas (propagación de hechos)"""
    rules = "rule r1:\nif temp > 30 then alert\n\nrule r2:\nif alert then fan_on"
    state = "temp = 35"
    out, ana = run(rules, state)
    assert out == "alert\nfan_on", f"Expected 'alert\\nfan_on', got {out!r}"
    assert ana == []

def test_case_3():
    """Case 3: condición no satisfecha → sin salida"""
    rules = "rule r1:\nif temp > 30 then alert"
    state = "temp = 20"
    out, _ = run(rules, state)
    assert out == "(no output)", f"Expected '(no output)', got {out!r}"

def test_case_4():
    """Case 4: condición AND satisfecha"""
    rules = "rule r1:\nif temp > 30 AND humidity < 50 then alert"
    state = "temp = 35\nhumidity = 40"
    out, _ = run(rules, state)
    assert out == "alert"

def test_case_5():
    """Case 5: condición AND con una parte falsa"""
    rules = "rule r1:\nif temp > 30 AND humidity < 50 then alert"
    state = "temp = 35\nhumidity = 60"
    out, _ = run(rules, state)
    assert out == "(no output)"

def test_case_6():
    """Case 6: conflicto de acción"""
    rules = "rule r1:\nif temp > 30 then fan_on\n\nrule r2:\nif humidity < 50 then fan_on"
    state = "temp = 35\nhumidity = 40"
    out, ana = run(rules, state)
    assert out == "fan_on"
    assert any("fan_on" in m and "r1" in m and "r2" in m for m in ana), \
        f"Expected conflict message, got {ana}"

def test_case_7():
    """Case 7: reglas redundantes"""
    rules = "rule r1:\nif temp > 30 then alert\n\nrule r2:\nif temp > 30 then alert"
    out, ana = run(rules)
    assert any("Redundant" in m and "r1" in m and "r2" in m for m in ana), \
        f"Expected redundancy message, got {ana}"

def test_case_8():
    """Case 8: regla potencialmente inactiva"""
    rules = (
        "rule r1:\nif temp > 30 then alert\n\n"
        "rule r2:\nif alert then fan_on\n\n"
        "rule r3:\nif humidity < 20 then cooling"
    )
    state = "temp = 25\nhumidity = 50"
    out, ana = run(rules, state)
    assert out == "(no output)"
    assert any("r3" in m for m in ana), f"Expected r3 inactive, got {ana}"

def test_case_9():
    """Case 9: cadena larga de hechos"""
    rules = (
        "rule r1:\nif a then b\n\n"
        "rule r2:\nif b then c\n\n"
        "rule r3:\nif c then d\n\n"
        "rule r4:\nif d then e"
    )
    state = "a"
    out, _ = run(rules, state)
    assert out == "b\nc\nd\ne", f"Expected chain b-c-d-e, got {out!r}"


# ═════════════════════════════════════════════════════════════
# PRUEBAS UNITARIAS DEL LEXER
# ═════════════════════════════════════════════════════════════

def test_lexer_keywords():
    """El lexer reconoce las cuatro keywords case-sensitive"""
    from src.lexer import Lexer, TokenType
    tokens = Lexer("rule if then AND").tokenize()
    types  = [t.type for t in tokens if t.type.name != 'EOF']
    assert types == [TokenType.RULE, TokenType.IF, TokenType.THEN, TokenType.AND]

def test_lexer_operators():
    """El lexer reconoce los tres operadores relacionales"""
    from src.lexer import Lexer, TokenType
    tokens = Lexer("> < =").tokenize()
    types  = [t.type for t in tokens if t.type.name != 'EOF']
    assert types == [TokenType.GT, TokenType.LT, TokenType.EQ]

def test_lexer_invalid_char():
    """El lexer lanza LexError con carácter inválido"""
    try:
        from src.lexer import Lexer
        Lexer("@invalid").tokenize()
        assert False, "Should have raised LexError"
    except LexError:
        pass


# ═════════════════════════════════════════════════════════════
# PRUEBAS UNITARIAS DEL PARSER
# ═════════════════════════════════════════════════════════════

def test_parser_builds_ast():
    """El parser construye un AST con la estructura canónica"""
    from src.ast_nodes import Program, Rule, CmpAtom, Action
    prog = parse_source("rule r1:\nif temp > 30 then alert")
    assert isinstance(prog, Program)
    assert len(prog.rules) == 1
    rule = prog.rules[0]
    assert isinstance(rule, Rule)
    assert rule.name == "r1"
    assert isinstance(rule.condition, CmpAtom)
    assert rule.condition.identifier == "temp"
    assert rule.condition.operator   == ">"
    assert rule.condition.value      == 30
    assert isinstance(rule.action, Action)
    assert rule.action.fact_name == "alert"

def test_parser_and_condition():
    """El parser construye AndCond para condiciones con AND"""
    from src.ast_nodes import AndCond
    prog = parse_source("rule r1:\nif a > 1 AND b < 2 then x")
    assert isinstance(prog.rules[0].condition, AndCond)

def test_parser_fact_atom():
    """El parser construye FactAtom cuando no hay operador"""
    from src.ast_nodes import FactAtom
    prog = parse_source("rule r1:\nif my_flag then result")
    assert isinstance(prog.rules[0].condition, FactAtom)
    assert prog.rules[0].condition.identifier == "my_flag"


# ═════════════════════════════════════════════════════════════
# PRUEBAS UNITARIAS DEL INTÉRPRETE
# ═════════════════════════════════════════════════════════════

def test_fixed_point_determinism():
    """La evaluación es determinista (misma salida en diferente orden)"""
    rules1 = "rule r1:\nif a then b\n\nrule r2:\nif b then c"
    rules2 = "rule r2:\nif b then c\n\nrule r1:\nif a then b"
    state  = "a"
    out1, _ = run(rules1, state)
    out2, _ = run(rules2, state)
    assert out1 == out2, "Fixed-point must be order-independent"

def test_no_initial_state():
    """Sin estado inicial, las condiciones de hecho son falsas"""
    out, _ = run("rule r1:\nif flag then result")
    assert out == "(no output)"

def test_equality_operator():
    """El operador = funciona correctamente"""
    out, _ = run("rule r1:\nif x = 5 then done", "x = 5")
    assert out == "done"
    out2, _ = run("rule r1:\nif x = 5 then done", "x = 4")
    assert out2 == "(no output)"


# ═════════════════════════════════════════════════════════════
# Ejecución directa (sin pytest)
# ═════════════════════════════════════════════════════════════
if __name__ == "__main__":
    tests = [
        test_case_1, test_case_2, test_case_3, test_case_4,
        test_case_5, test_case_6, test_case_7, test_case_8,
        test_case_9,
        test_lexer_keywords, test_lexer_operators, test_lexer_invalid_char,
        test_parser_builds_ast, test_parser_and_condition, test_parser_fact_atom,
        test_fixed_point_determinism, test_no_initial_state, test_equality_operator,
    ]

    passed = failed = 0
    for t in tests:
        try:
            t()
            print(f"  [PASS] {t.__name__}")
            passed += 1
        except Exception as e:
            print(f"  [FAIL] {t.__name__}: {e}")
            failed += 1

    print(f"\n{'='*50}")
    print(f"  {passed} passed, {failed} failed")
    sys.exit(0 if failed == 0 else 1)
