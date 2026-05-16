# ─────────────────────────────────────────────────────────────
# Módulo: main.py
# Rol: Punto de entrada del sistema de reglas (CLI)
#
# Modos de operación:
#   1. Archivo de reglas + estado: python main.py rules.txt state.txt
#   2. Archivo combinado (reglas y estado separados por "---"):
#                                  python main.py program.txt
#   3. Servidor web interactivo:   python main.py --web [--port 8080]
#
# Formato de salida:
#   Línea 1...n : hechos activados (orden lexicográfico)
#   Línea n+1...: mensajes de análisis estático (si existen)
#
# Retorna exit code 0 en éxito, 1 en error de parsing.
# ─────────────────────────────────────────────────────────────

import sys
import argparse

from src import (
    parse_source,
    parse_initial_state,
    run_program,
    analyze_program,
    Environment,
    LexError,
    ParseError,
    StateParseError,
)

# ─────────────────────────────────────────────────────────────
# Parseo de argumentos de línea de comandos
# ─────────────────────────────────────────────────────────────
def build_arg_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        prog        = "rule_engine",
        description = "Rule-Based Language Interpreter — SI2002 / ST0270 / CM0081",
    )
    ap.add_argument(
        "rules_file",
        nargs   = "?",
        help    = "Path to the rules file (or combined program file)",
    )
    ap.add_argument(
        "state_file",
        nargs   = "?",
        help    = "Path to the initial state file (optional if embedded in rules_file)",
    )
    ap.add_argument(
        "--ast",
        action  = "store_true",
        help    = "Print the AST before execution",
    )
    ap.add_argument(
        "--web",
        action  = "store_true",
        help    = "Launch interactive web server",
    )
    ap.add_argument(
        "--port",
        type    = int,
        default = 8080,
        help    = "Port for the web server (default: 8080)",
    )
    return ap


# ─────────────────────────────────────────────────────────────
# Separa un programa combinado en (bloque_reglas, bloque_estado)
# usando "---" como delimitador entre secciones.
# Si no hay delimitador, se asume que todo es el bloque de reglas.
# ─────────────────────────────────────────────────────────────
def split_combined(text: str) -> tuple[str, str]:
    sep = "---"
    if sep in text:
        parts = text.split(sep, maxsplit=1)
        return parts[0].strip(), parts[1].strip()
    return text.strip(), ""


# ─────────────────────────────────────────────────────────────
# Ejecuta el pipeline completo sobre texto fuente + estado
#
# Pipeline:
#   1. Lexer    → lista de tokens
#   2. Parser   → AST (Program)
#   3. Interp   → conjunto de hechos activados
#   4. Analyzer → mensajes de análisis estático
#   5. Salida   → stdout
# ─────────────────────────────────────────────────────────────
def run_pipeline(rules_text: str,
                 state_text: str,
                 show_ast:   bool = False) -> int:
    # ── Fase 1 + 2: Análisis léxico y sintáctico ──────────────
    try:
        program = parse_source(rules_text)
    except LexError as e:
        print(f"Lexical error: {e}", file=sys.stderr)
        return 1
    except ParseError as e:
        print(f"Syntax error: {e}", file=sys.stderr)
        return 1

    # ── Mostrar AST si se solicitó ────────────────────────────
    if show_ast:
        print("=== AST ===")
        print(program.pretty_print())
        print("===========\n")

    # ── Fase 3: Parseo del estado inicial ─────────────────────
    try:
        init = parse_initial_state(state_text) if state_text.strip() else None
    except StateParseError as e:
        print(f"State error: {e}", file=sys.stderr)
        return 1

    env = Environment(
        variables = init.variables if init else {},
        facts     = init.facts     if init else set(),
    )

    # ── Fase 4: Ejecución (punto fijo) ────────────────────────
    output = run_program(program, env)
    print(output)

    # ── Fase 5: Análisis estático ─────────────────────────────
    messages = analyze_program(
        program,
        initial_facts = env.facts,
        variables     = env.variables,
    )
    for msg in messages:
        print(msg)

    return 0


# ─────────────────────────────────────────────────────────────
# Función principal
# ─────────────────────────────────────────────────────────────
def main() -> int:
    ap   = build_arg_parser()
    args = ap.parse_args()

    # Modo servidor web
    if args.web:
        from web_server import start_server
        start_server(port=args.port)
        return 0

    # Modo CLI: requiere al menos un archivo
    if not args.rules_file:
        ap.print_help()
        return 1

    # Leer archivo de reglas
    try:
        rules_raw = open(args.rules_file, encoding="utf-8").read()
    except FileNotFoundError:
        print(f"[ERROR] File not found: {args.rules_file}", file=sys.stderr)
        return 1

    # Resolver fuente de estado
    if args.state_file:
        # Estado en archivo separado
        try:
            state_raw = open(args.state_file, encoding="utf-8").read()
        except FileNotFoundError:
            print(f"[ERROR] File not found: {args.state_file}", file=sys.stderr)
            return 1
        rules_text = rules_raw
    else:
        # Archivo combinado: separar con "---"
        rules_text, state_raw = split_combined(rules_raw)

    return run_pipeline(rules_text, state_raw, show_ast=args.ast)


if __name__ == "__main__":
    sys.exit(main())
