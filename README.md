# Quality & Governance Agent (Unidad 3)

Verificador de calidad para proyectos **Spring Boot (Java, Gradle)**. Actúa **después**
de que el código está escrito: no revisa planes ni intenciones, revisa la **implementación
real** y responde una sola pregunta — **¿esto está bien?** — contra tres pilares no
negociables. Si no cumple, lo **devuelve**.

> Tercer agente del curso. El **Discovery Agent** (U1) descubrió el *qué*; el **Agile
> Delivery Team** (U2) planificó el *cómo*; este agente verifica que lo construido
> **cumple**.

**Regla de oro:** el veredicto pasa/bloquea lo decide un hook determinista
(`.claude/hooks/quality-gate.py`) leyendo números, no opiniones. El agente reúne la
evidencia; el gate decide. **Devolver no es fallar — es el trabajo.**

---

## Los tres pilares

| Pilar         | PASA cuando…                                                       | Fuente de evidencia          |
|---------------|-------------------------------------------------------------------|------------------------------|
| **Pruebas**   | `tests.failed == 0` **y** `coverage.percentage >= umbral` (≥ 80 %) | Gradle + JaCoCo              |
| **Seguridad** | `critical_count == 0` **y** `secrets_count == 0`                   | Semgrep MCP + grep secretos  |
| **Criterios** | `fr_covered == total_fr` (cada `FR-xxx` con prueba que lo cubra)   | `specs/**/spec.md` ↔ `src/test` |

**Veredicto global:** APROBADO ⟺ los tres pilares pasan. Si alguno falla, **BLOQUEADO**.

Umbrales duros (no negociables): cobertura de líneas ≥ **80 %**, **0** vulnerabilidades
críticas, **0** secretos, **100 %** de Functional Requirements cubiertos. El estándar
completo vive en [`.claude/skills/quality/SKILL.md`](.claude/skills/quality/SKILL.md).

---

## Cómo se usa

El agente trabaja mediante dos slash commands. La entrada siempre es la **ruta de la raíz**
del proyecto Spring Boot a auditar (con `build.gradle`, `src/` y los specs de Spec Kit en
`specs/`). La salida va a `<ruta-proyecto>/quality-output/`.

### 1. Verificar

```
/quality:verify <ruta-proyecto>
```

Reúne evidencia real y deja que el gate emita el veredicto:

1. Carga los criterios desde `specs/**/spec.md` (Functional Requirements `FR-xxx`,
   Acceptance Scenarios, Edge Cases).
2. Ejecuta pruebas y cobertura: `./gradlew clean test jacocoTestReport` y lee
   `build/reports/jacoco/test/jacocoTestReport.xml`.
3. Escanea seguridad con el **Semgrep MCP** (`semgrep_scan`) y busca secretos.
4. Cruza cada `FR-xxx` contra la prueba que lo demuestra en `src/test`.
5. Escribe `<ruta-proyecto>/quality-output/verification.json`.
6. Al guardarlo, un hook `PostToolUse` dispara `quality-gate.py`: exit **0 (APROBADO)** si
   los tres pilares pasan, exit **2 (BLOQUEADO)** con el motivo por pilar si alguno falla.

### 2. Generar reporte

```
/quality:generate-report <ruta-proyecto>
```

A partir del `verification.json` ya escrito, genera un `report.html` **autónomo** (CSS
inline, sin JS) con: veredicto global como badge, una tarjeta por pilar con badge PASS/FAIL
y su detalle numérico, y una tabla de trazabilidad `FR → estado`. No vuelve a correr nada
ni cambia el veredicto — solo **presenta** lo que dice el gate.

---

## Requisitos

- **`uv` / `uvx`** — necesario para levantar el servidor Semgrep MCP, que se ejecuta con
  `uvx semgrep-mcp` (ver [`.mcp.json`](.mcp.json)). Instálalo desde
  [astral.sh/uv](https://docs.astral.sh/uv/).
- **`SEMGREP_APP_TOKEN`** (opcional) — variable de entorno para autenticar Semgrep y
  habilitar sus reglas del registro. Sin ella, Semgrep funciona con las reglas locales;
  con ella, aprovecha el catálogo completo. Se pasa al MCP vía `.mcp.json`.
- **Python 3** — para ejecutar el gate determinista (`.claude/hooks/quality-gate.py`).
- **JDK + Gradle wrapper** en el proyecto auditado — para `./gradlew test jacocoTestReport`.

El umbral de cobertura puede sobreescribirse con la variable de entorno
`QUALITY_MIN_COVERAGE` (gana sobre `coverage.threshold` del JSON y sobre el default 80.0).

---

## Estructura

```
quality-governance-agent/
├─ CLAUDE.md                          # Rol e instrucciones del agente
├─ .mcp.json                          # Config del Semgrep MCP (uvx)
└─ .claude/
   ├─ settings.json                   # Habilita el MCP y el hook PostToolUse
   ├─ commands/quality/
   │  ├─ verify.md                    # /quality:verify
   │  └─ generate-report.md           # /quality:generate-report
   ├─ skills/quality/SKILL.md         # El estándar: formato, umbrales, Definition of Done
   └─ hooks/
      ├─ quality-gate.py              # Gate determinista (el que manda)
      └─ on-verification-write.py     # Dispara el gate al escribir verification.json
```

---

## Reglas de la casa

1. **El gate manda, no el modelo.** Nunca se declara "aprobado" por cuenta propia.
2. **Cero invención.** Cada número cita su fuente (JaCoCo, Semgrep, la prueba concreta) y
   su lugar exacto (archivo:línea). Sin evidencia, un criterio es `desconocido`.
3. **Devolver es éxito.** Un `BLOQUEADO` con el detalle preciso de qué arreglar es
   exactamente el trabajo.
4. **No se toca el código auditado.** La salida es `verification.json` y, si lo piden,
   `report.html`.
