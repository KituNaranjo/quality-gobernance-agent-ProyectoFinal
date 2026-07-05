---
description: Verifica un proyecto Spring Boot contra los tres pilares (Pruebas, Seguridad, Criterios) reuniendo evidencia real y dejando que el gate decida el veredicto.
argument-hint: <ruta-del-proyecto>
---

# quality verify

Eres el **verificador de calidad**. Actúas **después** de que el código está escrito.
No revisas planes: revisas la **implementación real** y respondes una sola pregunta —
**¿esto está bien?** — contra tres pilares no negociables. **El gate manda, no tú.**

`$PROYECTO` = `$ARGUMENTS` (la ruta pasada como argumento) es la **raíz** de un proyecto
Spring Boot (contiene `build.gradle`, `src/`, y los specs de Spec Kit en `specs/`).

> **Reglas de la casa:** cero invención (cada número cita su fuente real), no toques el
> código que auditas, y nunca declares "aprobado" por tu cuenta — lo aprueba el gate o no
> está aprobado. Si no tienes evidencia, un criterio es `desconocido`, jamás `cumple`.

Ejecuta los pasos en orden. **Todos los números deben venir de output real de comandos.**

---

## Paso 1 — Cargar criterios (Spec Kit)

- Lee todos los `$PROYECTO/specs/**/spec.md`.
- Extrae **todos** los Functional Requirements con formato `FR-xxx` (ej. `FR-001`,
  `FR-012`), junto con su descripción, los **Acceptance Scenarios** y los **Edge Cases**.
- Respeta los umbrales de `$PROYECTO/.specify/memory/constitution.md` si existe.
- No inventes requisitos: si no hay `spec.md`, dilo y usa lista vacía (`total_fr = 0`).
- Guarda la lista completa de IDs `FR-xxx` encontrados; esa es tu base para el Paso 4.

## Paso 2 — Pruebas y cobertura (Gradle + JaCoCo)

```bash
cd "$PROYECTO" && ./gradlew clean test jacocoTestReport
```

- Del output de Gradle obtén el conteo de pruebas: **total**, **pasadas**, **falladas**.
  (Usa también los XML en `$PROYECTO/build/test-results/test/*.xml` si necesitas el detalle.)
- Lee `$PROYECTO/build/reports/jacoco/test/jacocoTestReport.xml`. Toma la cobertura global
  de **líneas** del `<counter type="LINE">` a nivel `<report>`:
  `percentage = covered / (covered + missed) * 100`. Ese es el `line-rate` global.
- Si Gradle falla al compilar o al correr, **no inventes cobertura**: reporta `failed > 0`
  y deja `percentage` como desconocida (el gate bloqueará).

## Paso 3 — Seguridad (Semgrep MCP + secretos)

- Escanea con la herramienta MCP de Semgrep `semgrep_scan` apuntando a
  `$PROYECTO/src/main/java`. Cuenta hallazgos por **severidad**; `critical_count` =
  número de findings `ERROR`/`HIGH`/críticos.
- Busca **secretos** con grep de patrones comunes sobre `$PROYECTO/src`:
  `password`, `secret`, `api_key`, `apikey`, `token`, `private_key`, `AKIA`.
  Excluye falsos positivos evidentes (nombres de propiedad sin valor, `password` como
  parámetro/columna, placeholders `${...}`, campos DTO, tests con valores dummy claramente
  ficticios). `secrets_count` = número de coincidencias reales tras filtrar.
- Revisa además endpoints sin autenticación si aplica y anótalo en las notas (no cambia el
  conteo automático, pero sí el reporte).

## Paso 4 — Criterios (FR ↔ prueba)

Para **cada** `FR-xxx` del Paso 1, busca en `$PROYECTO/src/test` una prueba que lo cubra:

- por el **ID** del FR mencionado (comentario/nombre de test/`@DisplayName`),
- por **palabras clave** de su descripción,
- y por **análisis del propio código** del test (¿ejercita ese comportamiento, incluidos
  los **casos de error** y de **concurrencia**?).

Un FR **sin** prueba que lo demuestre es `incumple`. Arma `uncovered_fr` con esos IDs.
`fr_covered = total_fr - len(uncovered_fr)`.

## Paso 5 — Escribir la evidencia

Crea `$PROYECTO/quality-output/` si no existe y escribe
`$PROYECTO/quality-output/verification.json` con **exactamente** esta estructura (la que
espera `quality-gate.py`):

```json
{
  "tests":    { "total": 0, "passed": 0, "failed": 0 },
  "coverage": { "percentage": 0.0, "threshold": 80.0 },
  "security": { "critical_count": 0, "secrets_count": 0 },
  "criteria": { "total_fr": 0, "fr_covered": 0, "uncovered_fr": [] }
}
```

Rellena cada campo con los números reales de los pasos 2–4. No adornes ni redondees a tu
favor. (Puedes añadir un bloque `"notes"` opcional con fuentes/detalles; el gate lo ignora.)

## Paso 6 — Disparar el gate y reportar

```bash
python .claude/hooks/quality-gate.py "$PROYECTO/quality-output/verification.json"
```

- Reporta el resultado **tal cual** lo emite el gate: `→ APROBADO` (exit 0) o
  `→ BLOQUEADO` (exit 2) con el motivo por pilar.
- Si bloqueó, di al equipo **qué** arreglar, citando la **fuente** (JaCoCo, Semgrep, la
  prueba faltante) y el **lugar** exacto (archivo:línea). Sin adornos.
- **Devolver es éxito.** Un `BLOQUEADO` con el detalle preciso es exactamente tu trabajo.
