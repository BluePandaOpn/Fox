# Fox Shell Engine v0.1.1 - Permisos y Ejecucion de Scripts

## Resumen

Fox Shell ejecuta scripts de forma inteligente con `/run [archivo]` y tambien puede invocar comandos directos en la shell del sistema.

## Politica por extension

- Windows:
- `.ps1`: se ejecuta con `powershell -ExecutionPolicy Bypass -File ...`
- `.bat`: se ejecuta con `cmd /c ...`
- Unix/Linux:
- `.sh`: se ejecuta con `bash ...`
- Global:
- `.js`: se ejecuta con `node ...`
- `.ts`: intenta `ts-node ...` y, si no existe, usa `npx ts-node ...`

## PowerShell ExecutionPolicy

Fox Shell usa `-ExecutionPolicy Bypass` para ejecuciones puntuales de scripts `.ps1`.
Esto evita bloquear la experiencia interactiva cuando el equipo tiene politicas restrictivas.

Puntos importantes:

1. El modo `Bypass` aplica solo al proceso que lanza Fox Shell para ese comando.
2. No cambia la politica global del equipo.
3. Si el entorno corporativo bloquea PowerShell por GPO, la ejecucion puede fallar igualmente.

## Recomendaciones de seguridad

1. Ejecutar solo scripts confiables.
2. Revisar el contenido de `.ps1`, `.sh`, `.bat`, `.js` y `.ts` antes de lanzarlos.
3. Evitar correr Fox Shell con privilegios de administrador salvo que sea necesario.
4. Usar repositorios versionados para auditar cambios en scripts ejecutables.

## Diagnostico rapido

- `/sys`: muestra informacion de sistema para validar entorno.
- Footer: muestra versiones detectadas de Node y PowerShell.
- Arranque: marca runtimes faltantes como `MISSING`.
