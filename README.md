# FRIDAY (VIERNES) para Windows 11

## Usar en desarrollo
    pip install -r requirements.txt
    python main.py
La primera vez abre «⚙ Proveedores»: pega tu API key (DeepSeek o Gemini) o abre FreeLLMAPI y pulsa **Guardar y probar**.

En un clon nuevo no hay `config.json`: la app lo crea al guardar los ajustes. Si prefieres partir de una plantilla, copia `config.example.json` a `config.json`.

## Dónde queda cada cosa
- Chats guardados: `chats\\` dentro de `%APPDATA%\\FRIDAY` (un archivo por chat). Se reabren desde la barra lateral.
- Memoria permanente (datos del usuario que la IA guarda con `recordar`): `viernes_memoria.json`, compartida por todos los chats.
- API keys: Administrador de credenciales de Windows (nunca en archivos).
- Ajustes sin secretos / memoria / audio: `%APPDATA%\FRIDAY` (en el .exe) o la carpeta del proyecto (en desarrollo).

## Servidores MCP (opcional)
FRIDAY puede usar herramientas de cualquier **servidor MCP** (Model Context Protocol): filesystem, GitHub, bases de datos, navegador, etc. Se configuran en `config.json`:

```json
"mcp_servers": {
  "filesystem": {
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-filesystem", "C:\\Users\\12345\\Desktop"],
    "env": {},
    "activo": true,
    "timeout": 60
  },
  "remoto": {
    "url": "https://ejemplo.com/mcp",
    "headers": {"Authorization": "Bearer ..."},
    "transporte": "streamable-http"
  }
}
```

Transportes: **stdio** (`command` + `args` + `env`) y **HTTP** (`url`, y opcionalmente `transporte: "sse"` para servidores SSE clásicos).
Sus herramientas aparecen como `mcp__servidor__herramienta`, pasan por la misma autorización que `powershell` y se pueden activar/desactivar por servidor.

Comandos:
- `/mcp` o `/mcp list` — estado de los servidores
- `/mcp tools [servidor]` — herramientas que expone cada uno
- `/mcp reload` — reconecta tras editar `config.json`
- `/mcp off <servidor>` / `/mcp on <servidor>` — activa o desactiva un servidor

## Generar el instalador (en tu PC con Windows)
Doble clic en `construir.bat`. Al terminar queda `installer\Output\FRIDAY-Setup-0.1.0.exe`.
Para publicarlo: ponlo en la carpeta `public/downloads/` de tu web y usa el botón de `pagina/boton-descarga.html`.

## Telemetría (opcional y apagada por defecto)
1. Copia `netlify/functions/telemetry.js` a tu proyecto web de Netlify (`netlify/functions/`) e instala `npm i @netlify/blobs` allí.
2. En `core/telemetry.py` cambia `ENDPOINT` por la URL de tu sitio.
Hasta que lo cambies, la telemetría queda desactivada y no se muestra la pregunta al usuario.
