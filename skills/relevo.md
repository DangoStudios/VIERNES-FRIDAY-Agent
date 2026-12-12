---
name: relevo
description: Recibir o dejar el testigo cuando otro agente (Coarena) se queda a medias
---

# Relevo entre agentes

El estado vive en disco: `C:\Users\12345\.agent-handoff\`

## Relevo en caliente (automático, dentro del mismo turno)

Esto ya no lo haces tú a mano: lo hace el motor.

Cuando un proveedor falla **después de haber tocado la PC**, o agota sus pasos,
el motor:

1. Escribe el handoff en `inbox\` con lo hecho, lo fallado y lo que no hay que repetir.
2. Lo verifica contra el disco.
3. Lo inyecta en el system prompt del **siguiente proveedor de la cadena**
   (`ACCION_ORDEN` = Coarena → APInex → FreeLLMAPI) y sigue sin devolver el control.
4. Lo reclama a `consumed\` para que no se reinyecte en el turno siguiente.

Si el fallo ocurre **antes** de tocar nada, no se hereda estado sucio: el
siguiente proveedor arranca limpio.

Si nadie puede continuar, el handoff se queda en `inbox\` y el usuario ve el aviso.

## Si recibes el testigo
Cuando el system prompt traiga un bloque `RELEVO DE OTRO AGENTE`:

1. **Verifica tú mismo.** El bloque ya trae una comprobación de rutas, pero
   repítela con `list_dir` / `read_file` / `powershell` antes de tocar nada.
   Si una ruta aparece como `[FALTA]`, ese estado no es fiable.
2. **No repitas** lo que esté en `no repetir`: ya falló.
3. **Continúa** desde `siguiente`, no desde el principio.
4. Si hay `PREGUNTA AL USUARIO`, pregúntale antes de actuar.
5. Cuando termines, dilo explícitamente y, si procede, cierra el ciclo con
   `handoff_emitir` con `reason="done"`.

## Si te quedas bloqueado
Usa `handoff_emitir` con:
- `reason="error"` si un paso falló dos veces,
- `reason="needs_decision"` si necesitas que el usuario elija,
- `reason="max_steps"` si te quedaste sin pasos.

Rellena `state` con algo verificable (rutas reales), `siguiente` con la acción
concreta y `avoid` con lo que ya falló.

Pedido: {{input}}
