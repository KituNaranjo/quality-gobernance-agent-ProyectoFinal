---
description: Genera un report.html visual (tres pilares, badges PASS/FAIL, trazabilidad FR→estado) a partir del verification.json ya escrito por `quality verify`.
argument-hint: <ruta-del-proyecto>
---

# quality generate-report

`$PROYECTO` = `$ARGUMENTS` es la raíz del proyecto Spring Boot ya verificado.

Genera un reporte HTML **a partir de la evidencia existente** — no vuelves a correr nada,
no inventas números, no cambias el veredicto. Solo **presentas** lo que dice el gate.

## Paso 1 — Cargar la evidencia

- Lee `$PROYECTO/quality-output/verification.json`. Si **no existe**, detente y pide correr
  primero `/quality:verify $PROYECTO`. No lo fabriques.

## Paso 2 — Recalcular los veredictos con la MISMA lógica del gate

No adivines PASS/FAIL: aplícalo igual que `quality-gate.py`.

- **Umbral de cobertura:** `QUALITY_MIN_COVERAGE` (si está en entorno) → si no,
  `coverage.threshold` → si no, `80.0`.
- **Pruebas:** PASS ⟺ `tests.failed == 0` **y** `coverage.percentage >= umbral`.
- **Seguridad:** PASS ⟺ `security.critical_count == 0` **y** `security.secrets_count == 0`.
- **Criterios:** PASS ⟺ `criteria.fr_covered == criteria.total_fr` (y `uncovered_fr` vacío).
- **Veredicto global:** APROBADO ⟺ los tres pilares PASS; si no, BLOQUEADO.

## Paso 3 — Escribir `$PROYECTO/quality-output/report.html`

Crea la carpeta si no existe. El HTML debe ser **autónomo** (CSS inline, sin recursos
externos) e incluir:

- **Encabezado** con el veredicto global como badge grande: verde **APROBADO** o rojo
  **BLOQUEADO**, y la ruta del proyecto + fecha de generación.
- **Tres tarjetas**, una por pilar (**Pruebas**, **Seguridad**, **Criterios**), cada una con:
  - un **badge PASS/FAIL** (verde/rojo),
  - el detalle numérico que sustenta el veredicto:
    - Pruebas: `passed/total`, `failed`, `cobertura % (umbral %)`.
    - Seguridad: `críticas`, `secretos`.
    - Criterios: `FR cubiertos / total`.
- **Tabla de trazabilidad FR → estado:** una fila por cada FR. Los `uncovered_fr` van como
  ✗ **SIN COBERTURA** (rojo); el resto como ✓ **CUBIERTO** (verde). Deriva la lista total de
  FR de `total_fr` y `uncovered_fr` (los cubiertos = total − sin cobertura). Si el JSON trae
  un bloque `notes` con los IDs de FR, úsalo para nombrar las filas cubiertas.
- Un **pie** que aclare: *"Veredicto emitido por `quality-gate.py`; este reporte solo lo
  presenta. El gate manda, no el modelo."*

Diseño: limpio, legible, con colores semáforo (verde `#16a34a`, rojo `#dc2626`, ámbar para
`desconocido`). Responsive básico. Sin JavaScript necesario.

## Paso 4 — Confirmar

Indica la ruta del archivo generado (`$PROYECTO/quality-output/report.html`) y el veredicto
global que refleja. No alteres `verification.json`.
