# Fox Shell

Terminal interactiva avanzada en Python inspirada en una experiencia minimalista tipo OpenCode Zen.

## Estructura del proyecto

- `fox.py`: punto de entrada y bucle REPL.
- `core/interpreter.py`: parseo de comandos `/slash`, ejecucion de shell y autocompletado.
- `ui/theme.py`: colores ANSI, header, menu y footer.
- `utils/history.py`: persistencia del historial de comandos.
- `requirements.txt`: dependencia critica para la UI interactiva.

## Requisitos

- Python `3.10+`
- Sistema operativo:
- Windows: ejecuta comandos externos via PowerShell.
- Linux/macOS: ejecuta comandos externos via Bash.

## Instalacion

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# Linux/macOS
source .venv/bin/activate

pip install -r requirements.txt
```

## Ejecutar

```bash
python fox.py
```

## Atajos de teclado simulados

- `Ctrl+X N`: nueva sesion (equivalente a `/new`).
- `Ctrl+X H`: ayuda rapida (equivalente a `/help`).
- `TAB`: autocompleta comandos y rutas.
- `Enter`: ejecuta el comando actual.

## Comandos `/slash`

- `/new`: reinicia el contexto de sesion.
- `/help`: muestra ayuda de comandos internos.
- `/models`: lista agentes IA simulados.
- `/clear`: limpia la consola.
- `/exit`: cierra Fox Shell.

## Como extender la shell con nuevos comandos `/slash`

1. Abre `core/interpreter.py`.
2. Agrega el nuevo nombre en `slash_commands()`.
3. Implementa su logica dentro de `_execute_slash`.
4. Opcional: actualiza `help_text()` para documentarlo.

Ejemplo basico:

```python
if command == "/ping":
    return ExecResult("pong")
```

## Notas tecnicas

- La barra inferior se renderiza de forma persistente mientras el prompt esta activo.
- Los errores se muestran en rojo/magenta tenue para no romper la sesion.
- Si un comando externo falla, la shell no se cierra.
