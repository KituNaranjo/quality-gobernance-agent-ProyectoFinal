#!/usr/bin/env python3
"""
quality-gate.py — El gate manda, no el modelo.

Lee un verification.json con la evidencia reunida por el agente de calidad y
decide, leyendo NÚMEROS (no opiniones), si el código pasa los tres pilares:

    1. Pruebas    — failed == 0  AND  coverage >= threshold
    2. Seguridad  — critical_count == 0  AND  secrets_count == 0
    3. Criterios  — fr_covered == total_fr  (uncovered_fr vacío)

Exit 0 => APROBADO   (los tres pilares pasan)
Exit 2 => BLOQUEADO  (al menos un pilar falla)
Exit 1 => ERROR      (no se pudo leer/parsear el JSON)

Umbral de cobertura:
    - default 80.0
    - o el que venga en coverage.threshold del JSON
    - o el de la variable de entorno QUALITY_MIN_COVERAGE (tiene prioridad)

Uso:
    python3 quality-gate.py <ruta/a/verification.json>
"""

import json
import os
import sys

DEFAULT_COVERAGE_THRESHOLD = 80.0

OK = "✓"    # ✓
BAD = "✗"   # ✗


def load_verification(path):
    """Carga el verification.json. Devuelve dict o termina con exit 1."""
    if not os.path.isfile(path):
        print(f"ERROR: no existe el archivo de evidencia: {path}")
        sys.exit(1)
    try:
        with open(path, "r", encoding="utf-8") as fh:
            return json.load(fh)
    except (json.JSONDecodeError, OSError) as exc:
        print(f"ERROR: no se pudo leer/parsear {path}: {exc}")
        sys.exit(1)


def resolve_threshold(coverage):
    """
    Prioridad del umbral de cobertura:
      1. QUALITY_MIN_COVERAGE (entorno)
      2. coverage.threshold (JSON)
      3. DEFAULT_COVERAGE_THRESHOLD (80.0)
    """
    env_val = os.environ.get("QUALITY_MIN_COVERAGE")
    if env_val is not None and env_val.strip() != "":
        try:
            return float(env_val)
        except ValueError:
            print(
                f"ERROR: QUALITY_MIN_COVERAGE no es numérico: {env_val!r}"
            )
            sys.exit(1)
    if isinstance(coverage.get("threshold"), (int, float)):
        return float(coverage["threshold"])
    return DEFAULT_COVERAGE_THRESHOLD


def check_tests(data, threshold):
    """Pilar Pruebas. Devuelve (passed_bool, lineas_resumen, motivos)."""
    tests = data.get("tests", {}) or {}
    coverage = data.get("coverage", {}) or {}

    total = tests.get("total", 0)
    passed = tests.get("passed", 0)
    failed = tests.get("failed", 0)
    pct = coverage.get("percentage")

    reasons = []
    tests_ok = failed == 0
    if not tests_ok:
        reasons.append(f"{failed} prueba(s) fallando (deben ser 0)")

    if isinstance(pct, (int, float)):
        cov_ok = float(pct) >= threshold
        if not cov_ok:
            reasons.append(
                f"cobertura {float(pct):.2f}% < umbral {threshold:.2f}%"
            )
        pct_txt = f"{float(pct):.2f}%"
    else:
        cov_ok = False
        reasons.append("cobertura desconocida (sin evidencia de JaCoCo)")
        pct_txt = "desconocida"

    passed_pillar = tests_ok and cov_ok
    mark = OK if passed_pillar else BAD
    summary = (
        f"  {mark} Pruebas    | tests {passed}/{total} pasan, "
        f"{failed} fallan | cobertura {pct_txt} (umbral {threshold:.2f}%)"
    )
    return passed_pillar, summary, reasons


def check_security(data):
    """Pilar Seguridad. Devuelve (passed_bool, lineas_resumen, motivos)."""
    security = data.get("security", {}) or {}
    critical = security.get("critical_count", 0)
    secrets = security.get("secrets_count", 0)

    reasons = []
    if critical != 0:
        reasons.append(f"{critical} vulnerabilidad(es) crítica(s) (deben ser 0)")
    if secrets != 0:
        reasons.append(f"{secrets} secreto(s) en el código (deben ser 0)")

    passed_pillar = critical == 0 and secrets == 0
    mark = OK if passed_pillar else BAD
    summary = (
        f"  {mark} Seguridad  | críticas {critical} | secretos {secrets}"
    )
    return passed_pillar, summary, reasons


def check_criteria(data):
    """Pilar Criterios. Devuelve (passed_bool, lineas_resumen, motivos)."""
    criteria = data.get("criteria", {}) or {}
    total_fr = criteria.get("total_fr", 0)
    fr_covered = criteria.get("fr_covered", 0)
    uncovered = criteria.get("uncovered_fr", []) or []

    reasons = []
    passed_pillar = fr_covered == total_fr and len(uncovered) == 0
    if not passed_pillar:
        if uncovered:
            reasons.append(
                "FR sin prueba que los cubra: " + ", ".join(str(x) for x in uncovered)
            )
        else:
            reasons.append(
                f"fr_covered ({fr_covered}) != total_fr ({total_fr})"
            )

    mark = OK if passed_pillar else BAD
    summary = (
        f"  {mark} Criterios  | FR cubiertos {fr_covered}/{total_fr}"
    )
    return passed_pillar, summary, reasons


def main():
    if len(sys.argv) != 2:
        print("Uso: python3 quality-gate.py <ruta/a/verification.json>")
        sys.exit(1)

    path = sys.argv[1]
    data = load_verification(path)
    threshold = resolve_threshold(data.get("coverage", {}) or {})

    tests_ok, tests_line, tests_reasons = check_tests(data, threshold)
    sec_ok, sec_line, sec_reasons = check_security(data)
    crit_ok, crit_line, crit_reasons = check_criteria(data)

    print("=" * 60)
    print("QUALITY GATE — veredicto por los tres pilares")
    print("  fuente:", path)
    print("=" * 60)
    print(tests_line)
    print(sec_line)
    print(crit_line)
    print("-" * 60)

    all_ok = tests_ok and sec_ok and crit_ok
    if all_ok:
        print("→ APROBADO")
        sys.exit(0)

    print("→ BLOQUEADO")
    if not tests_ok:
        for r in tests_reasons:
            print(f"    [Pruebas]   {r}")
    if not sec_ok:
        for r in sec_reasons:
            print(f"    [Seguridad] {r}")
    if not crit_ok:
        for r in crit_reasons:
            print(f"    [Criterios] {r}")
    sys.exit(2)


if __name__ == "__main__":
    main()
