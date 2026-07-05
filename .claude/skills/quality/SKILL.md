---
name: quality
description: Estándar de verificación de calidad — formato de verification.json, umbrales duros (cobertura 80%, 0 críticas, 0 secretos, 100% FR) y Definition of Done contra los tres pilares.
---

# Skill: Quality & Governance — el estándar

Este skill define **el estándar** que verifica el agente de calidad. Los umbrales duros se
comprueban en **código** (`.claude/hooks/quality-gate.py`), no por opinión del modelo:
**el gate manda**. Aquí se documenta qué comprueba, con qué números y en qué formato.

---

## Los tres pilares

| Pilar        | PASA cuando…                                                        |
|--------------|---------------------------------------------------------------------|
| **Pruebas**  | `tests.failed == 0` **y** `coverage.percentage >= umbral`           |
| **Seguridad**| `security.critical_count == 0` **y** `security.secrets_count == 0`   |
| **Criterios**| `criteria.fr_covered == criteria.total_fr` (`uncovered_fr` vacío)    |

Veredicto global: **APROBADO** ⟺ los tres pilares pasan. Si alguno falla, **BLOQUEADO**.

---

## Umbrales (no negociables)

- **Cobertura de líneas:** ≥ **80.0 %** (global, de JaCoCo `line-rate`).
- **Vulnerabilidades críticas:** exactamente **0**.
- **Secretos en el código:** exactamente **0**.
- **Functional Requirements cubiertos:** **100 %** (cada `FR-xxx` con una prueba que lo
  demuestre, incluidos casos de error y concurrencia).

### Precedencia del umbral de cobertura

1. Variable de entorno `QUALITY_MIN_COVERAGE` (si está definida, gana).
2. Campo `coverage.threshold` del `verification.json`.
3. Default del gate: **80.0**.

---

## Formato de `verification.json`

Vive en `$PROYECTO/quality-output/verification.json`. Es la **única** entrada del gate.
Estructura exacta (todos los campos numéricos deben venir de output real, cero invención):

```json
{
  "tests": {
    "total":  42,
    "passed": 42,
    "failed": 0
  },
  "coverage": {
    "percentage": 84.3,
    "threshold":  80.0
  },
  "security": {
    "critical_count": 0,
    "secrets_count":  0
  },
  "criteria": {
    "total_fr":     8,
    "fr_covered":   8,
    "uncovered_fr": []
  }
}
```

| Campo                     | Tipo        | Fuente de la evidencia                                  |
|---------------------------|-------------|---------------------------------------------------------|
| `tests.total/passed/failed` | int       | Output de `./gradlew test` (+ `build/test-results/`)    |
| `coverage.percentage`     | float       | `jacocoTestReport.xml`, `<counter type="LINE">` global  |
| `coverage.threshold`      | float       | Opcional; default 80.0 en el gate                       |
| `security.critical_count` | int         | Semgrep MCP (`semgrep_scan`), severidad ERROR/HIGH      |
| `security.secrets_count`  | int         | grep de patrones de secretos, tras filtrar falsos pos.  |
| `criteria.total_fr`       | int         | Nº de `FR-xxx` en `specs/**/spec.md`                    |
| `criteria.fr_covered`     | int         | `total_fr - len(uncovered_fr)`                          |
| `criteria.uncovered_fr`   | list[str]   | IDs `FR-xxx` sin prueba que los cubra                   |

Se permite un bloque opcional `"notes"` (fuentes, archivo:línea, IDs de FR cubiertos, etc.);
**el gate lo ignora**, pero el reporte lo puede usar.

---

## Reglas de evidencia (cero invención)

- Cada número cita su **fuente** (JaCoCo, Semgrep, la prueba concreta) y su **lugar**
  (archivo:línea).
- Sin evidencia, un criterio es **`desconocido`**, nunca `cumple`.
- No se convierte un `BLOQUEADO` en `APROBADO` editando un número para que pase.
- No se toca el código auditado: la salida es `verification.json` y, si lo piden, `report.html`.

---

## Definition of Done

Una historia / feature está **terminada** solo si, sobre la **implementación real**:

1. **Pruebas** — la suite completa pasa (`failed == 0`) y la cobertura global de líneas
   alcanza el umbral acordado (≥ 80 %). Una funcionalidad sin una prueba que la respalde
   **no está terminada**.
2. **Seguridad** — cero vulnerabilidades críticas, cero secretos en el código, y los
   endpoints exigen autenticación donde corresponde.
3. **Criterios** — cada `FR-xxx` del `spec.md` (y sus edge cases / casos de error) está
   cubierto por una prueba que lo demuestra; la Definition of Done de la historia se cumple.
4. **Gate** — `quality-gate.py` sobre el `verification.json` devuelve **exit 0 (APROBADO)**.

Si el gate devuelve **exit 2 (BLOQUEADO)**, el código **se devuelve** con el detalle preciso
de qué arreglar. Devolver no es fallar — es el trabajo.
