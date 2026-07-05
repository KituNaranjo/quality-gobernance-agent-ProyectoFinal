#!/usr/bin/env python3
"""
on-verification-write.py — despachador del hook PostToolUse.

Claude Code lo invoca tras cada Write/Edit. Lee el JSON del hook por stdin,
mira qué archivo se escribió y, SOLO si es un `verification.json`, dispara el
gate determinista `quality-gate.py` sobre ese archivo. Para cualquier otro
archivo no hace nada (exit 0 silencioso).

El veredicto del gate se devuelve al modelo (additionalContext) y se muestra
al usuario (systemMessage). El gate sigue siendo la única fuente de verdad:
este script no juzga, solo lo dispara.
"""

import json
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GATE = os.path.join(HERE, "quality-gate.py")


def emit(payload):
    print(json.dumps(payload))
    sys.exit(0)


def main():
    try:
        event = json.load(sys.stdin)
    except (json.JSONDecodeError, ValueError):
        sys.exit(0)  # sin payload utilizable: no molestar

    tool_input = event.get("tool_input", {}) or {}
    tool_response = event.get("tool_response", {}) or {}
    file_path = (
        tool_input.get("file_path")
        or tool_response.get("filePath")
        or ""
    )

    # Solo nos interesa cuando se escribe un verification.json.
    if os.path.basename(file_path) != "verification.json":
        sys.exit(0)

    if not os.path.isfile(GATE):
        emit({"systemMessage": f"quality-gate no encontrado en {GATE}"})

    proc = subprocess.run(
        [sys.executable, GATE, file_path],
        capture_output=True,
        text=True,
    )
    output = (proc.stdout or "") + (proc.stderr or "")
    aprobado = proc.returncode == 0
    veredicto = "APROBADO" if aprobado else "BLOQUEADO"

    payload = {
        "systemMessage": f"Quality gate → {veredicto}\n{output.strip()}",
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": (
                f"El quality-gate se disparó automáticamente sobre "
                f"{file_path} y devolvió {veredicto} "
                f"(exit {proc.returncode}). Reporta este veredicto tal cual; "
                f"el gate manda, no el modelo.\n\n{output.strip()}"
            ),
        },
    }
    # Si bloqueó, marca decisión block para que el veredicto se propague fuerte.
    if not aprobado:
        payload["decision"] = "block"
        payload["reason"] = (
            f"Quality gate BLOQUEADO sobre {file_path}. "
            f"Motivos:\n{output.strip()}"
        )
    emit(payload)


if __name__ == "__main__":
    main()
