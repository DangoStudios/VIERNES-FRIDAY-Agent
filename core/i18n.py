"""Sistema de internacionalización (i18n) para FRIDAY."""
from core.config import CFG

# Diccionario de traducciones: español -> inglés
TRADUCCIONES = {
    # --- UI General ---
    "VIERNES": "FRIDAY",
    "AGENTE": "AGENT",
    "Auto-aprobar": "Auto-approve",
    "Ver debate": "View debate",
    "AUTO": "AUTO",
    "Proveedores": "Providers",
    "Nuevo chat": "New chat",
    "Carpeta": "Folder",
    "Copiar": "Copy",
    "Enviar": "Send",
    "Archivo": "File",
    "Detener": "Stop",
    "Cerrar": "Close",
    "Guardar": "Save",
    "Guardar y probar": "Save & Test",
    "Quitar key": "Remove key",
    "Actualizar": "Refresh",
    "Renombrar": "Rename",
    "Borrar": "Delete",
    "Añadir": "Add",
    "Idioma": "Language",
    "Español": "Spanish",
    "English": "English",
    "Plan": "Plan",
    "Chats": "Chats",
    "Proveedores de IA": "AI Providers",
    "Estado PC": "PC Status",
    "Portapapeles": "Clipboard",
    "Investigar": "Research",
    "Sin archivo": "No file",
    "Adjunto": "Attached",
    # --- Comandos / y MCP ---
    "Comandos disponibles:": "Available commands:",
    "esta ayuda": "this help",
    "servidores MCP": "MCP servers",
    "lista las skills instaladas": "list installed skills",
    "gestiona skills": "manage skills",
    "muestra la carpeta de trabajo": "show the working folder",
    "empieza un chat nuevo": "start a new chat",
    "proveedor, modelo y MCP": "provider, model and MCP",
    "Comando '{}' no reconocido.\n\n{}": "Unknown command '{}'.\n\n{}",
    "Uso: /mcp [list|tools|reload|on|off] [servidor]": "Usage: /mcp [list|tools|reload|on|off] [server]",
    "Uso: /mcp on|off <servidor>": "Usage: /mcp on|off <server>",
    "Servidor MCP '{}' no está en config.json.": "MCP server '{}' is not in config.json.",
    "No se pudo guardar config.json: {}": "Could not save config.json: {}",
    "Cargando MCP...": "Loading MCP...",
    "Actualizando...": "Refreshing...",
    "No hay servidores MCP configurados.\nAñade «mcp_servers» en config.json y usa /mcp reload.": "No MCP servers configured.\nAdd «mcp_servers» to config.json and use /mcp reload.",
    "Usa /mcp tools [servidor] para ver las herramientas.": "Use /mcp tools [server] to list the tools.",
    "SDK MCP no instalado. Instala: pip install mcp\n({})": "MCP SDK not installed. Install it with: pip install mcp\n({})",
    "Servidor MCP '{}' no encontrado o no conectado.": "MCP server '{}' not found or not connected.",
    "🔌 MCP — {} servidor(es) · {} herramienta(s)": "🔌 MCP — {} server(s) · {} tool(s)",
    "🔧 {} — {} herramienta(s)": "🔧 {} — {} tool(s)",
    "🔌 MCP: {} herramienta(s)": "🔌 MCP: {} tool(s)",
    "OK · {} herramienta(s)": "OK · {} tool(s)",
    "ERROR · {}": "ERROR · {}",
    "desactivado": "disabled",
    "no conectado": "not connected",
    "configuración inválida": "invalid configuration",
    "cerrado": "closed",
    "transporte SSE no disponible en este SDK": "SSE transport not available in this SDK",
    "falta «command» o «url» en la configuración": "missing «command» or «url» in configuration",
    "tiempo de espera agotado al conectar": "timed out while connecting",
    "Error: ": "Error: ",
    "(sin salida)": "(no output)",
    "ninguno": "none",
    "Herramienta MCP: {}": "MCP tool: {}",
    "(sin herramientas)": "(no tools)",
    "Error: herramienta MCP '{}' no existe.": "Error: MCP tool '{}' does not exist.",
    "Error: el servidor MCP '{}' no está disponible ({})": "Error: MCP server '{}' is not available ({})",
    "Error enviando la llamada a '{}': {}": "Error sending the call to '{}': {}",
    "Error ejecutando '{}': {}": "Error running '{}': {}",
    "Carpeta →": "Folder →",
    "Adjunto →": "Attached →",
    "Sin plan activo.": "No active plan.",
    "Aún no hay chats guardados.": "No saved chats yet.",
    "Nuevo nombre del chat:": "New chat name:",
    "Renombrar chat": "Rename chat",
    "Borrar chat": "Delete chat",
    "¿Borrar «{}»?\nNo se puede deshacer.": "Delete \"{}\"?\nCannot be undone.",
    "Chat nuevo.": "New chat.",
    "Chat borrado.": "Chat deleted.",
    "No se pudo abrir ese chat.": "Could not open that chat.",
    "Espera a que termine la respuesta para cambiar de chat.": "Wait for the response to finish before switching chats.",
    "Copiado ✓": "Copied ✓",
    "Detenido.": "Stopped.",
    "Deteniendo...": "Stopping...",
    "Esperando permiso...": "Waiting for permission...",
    "Auto-aprobar ON.": "Auto-approve ON.",
    "Auto-aprobar OFF.": "Auto-approve OFF.",
    "VIERNES · permiso": "FRIDAY · permission",
    "Peligroso: ": "Dangerous: ",
    "Permitir": "Allow",
    "Siempre": "Always",
    "Denegar": "Deny",
    "Error: no se pudo leer": "Error: could not read",
    "(no se pudo leer)": "(could not read)",
    "[Adjunto: {}]\n{}": "[Attached: {}]\n{}",
    "[Archivo: {}]\n{}\n\n{}": "[File: {}]\n{}\n\n{}",
    "💻 Estado PC": "💻 PC Status",
    "Revisa el estado de mi PC (disco, RAM, CPU) y dame un resumen.": "Check my PC status (disk, RAM, CPU) and give me a summary.",
    "📋 Portapapeles": "📋 Clipboard",
    "Lee mi portapapeles y resúmelo.": "Read my clipboard and summarize it.",
    "🔎 Investigar": "🔎 Research",
    "Investiga en internet: ": "Research on the internet: ",
    "🧹 Nuevo chat": "🧹 New chat",
    "＋ Nuevo chat": "＋ New chat",
    "📁 Carpeta": "📁 Folder",
    "⚙ Proveedores": "⚙ Providers",
    "⚙ Ajustes": "⚙ Settings",

    # --- Estados ---
    "Listo": "Ready",
    "Ocupado": "Busy",
    "Esperando permiso...": "Waiting for permission...",
    "Respuesta simple...": "Simple response...",
    "Analizando...": "Analyzing...",
    "Detenido": "Stopped",
    "Conectado": "Connected",
    "Sin archivo": "No file",

    # --- Mensajes de sistema ---
    "Tus API keys antiguas se movieron al almacén seguro de Windows.":
        "Your old API keys were moved to the Windows secure store.",
    "Para empezar, pega tu API key en «⚙ Proveedores».":
        "To start, paste your API key in \"⚙ Providers\".",
    "Skills cargadas: {}": "Skills loaded: {}",
    "Idioma actual: {}": "Current language: {}",
    "Proveedores verificados: {}": "Providers verified: {}",
    "Chat nuevo": "New chat",
    "Chat «{}» reabierto. Puedes continuar donde lo dejaste.":
        "Chat \"{}\" reopened. You can continue where you left off.",
    "Chat borrado.": "Chat deleted.",
    "No se pudo abrir ese chat.": "Could not open that chat.",
    "Aún no hay chats guardados.": "No saved chats yet.",
    "Carpeta → {}": "Folder → {}",
    "Adjunto → {}": "Attached → {}",
    "Relevo guardado -> {}": "Handoff saved -> {}",
    "No se pudo guardar el relevo: {}": "Could not save handoff: {}",
    "Relevo tomado: {}": "Handoff taken: {}",
    "Relevo {} -> {} ({}). Sigo con el testigo.":
        "Handoff {} -> {} ({}). Continuing with the baton.",
    "Relevo {} sin destinatario ({}). Queda en inbox.":
        "Handoff {} with no recipient ({}). Stays in inbox.",
    "Relevo no disponible: {}": "Handoff not available: {}",
    "Tus API keys": "Your API keys",
    "Se guardan cifradas en el Administrador de credenciales de Windows, solo en tu cuenta. Nunca se escriben en un archivo ni se envían a nadie más que al proveedor que elijas.":
        "They are stored encrypted in the Windows Credential Manager, only in your account. Never written to a file or sent to anyone other than the provider you choose.",
    "Pega aquí tu API key": "Paste your API key here",
    "API key (opcional)": "API key (optional)",
    "guardada — déjalo vacío para conservarla": "saved — leave empty to keep it",
    "Modelo": "Model",
    "URL": "URL",
    "Activo": "Active",
    "Probar": "Test",
    "Estado de Proveedores": "Provider Status",
    "Skills (.md)": "Skills (.md)",
    "Skills disponibles:": "Available skills:",
    "No hay skills en la carpeta skills/.": "No skills in the skills/ folder.",
    "Añadir nueva skill": "Add new skill",
    "Nombre de la skill": "Skill name",
    "Descripción (opcional)": "Description (optional)",
    "Ya existe, avisar": "Already exists, notify",
    "Información del sistema": "System Information",
    "Configurado (modo en internet)": "Configured (online mode)",
    "Pega tu API key en ⚙ Proveedores → {}.": "Paste your API key in ⚙ Providers → {}.",
    "Servidor detectado en {}.": "Server detected at {}.",
    "El servidor está activo y listo para usar.": "Server is active and ready to use.",
    "No hay nada en {}.": "Nothing at {}.",
    "Abre FreeLLMAPI en tu PC y asegúrate de que está corriendo.": "Open FreeLLMAPI on your PC and make sure it's running.",
    "No tiene API key configurada.": "No API key configured.",
    "Falta la API key.": "Missing API key.",
    "La API key no es válida o fue revocada.": "The API key is invalid or was revoked.",
    "El modelo «{}» no existe en este servicio. Revisa el nombre.":
        "The model \"{}\" does not exist in this service. Check the name.",
    "Límite de uso o saldo agotado en este servicio.": "Usage limit or balance exhausted in this service.",
    "El servicio tardó demasiado en responder.": "The service took too long to respond.",
    "No se pudo conectar. Revisa tu internet o la URL.": "Could not connect. Check your internet or the URL.",
    "Conectado ({} ms).": "Connected ({} ms).",
    "Este modelo no usa herramientas: solo servirá para chat.": "This model doesn't use tools: it will only work for chat.",
    "Probando…": "Testing…",
    "Windows no dejó guardar la key: solo vale hasta que cierres la app.":
        "Windows wouldn't save the key: it only lasts until you close the app.",
    "Key eliminada de este equipo.": "Key removed from this computer.",
    "Servidor local detectado.": "Local server detected.",
    "No hay nada escuchando en {}. Abre {} primero.":
        "Nothing listening at {}. Open {} first.",
    "Compartir estadísticas anónimas de uso": "Share anonymous usage statistics",
    "Solo cuenta qué proveedor usas, si funcionó y qué tipo de error ocurrió. Nunca envía tus mensajes, archivos, rutas, comandos ni API keys.":
        "Only counts which provider you used, whether it worked, and what type of error occurred. Never sends your messages, files, paths, commands, or API keys.",
    "Ayúdanos a mejorar FRIDAY": "Help us improve FRIDAY",
    "¿Compartir estadísticas anónimas?": "Share anonymous statistics?",
    "Nos ayuda a saber qué proveedores funcionan y qué errores se repiten.": "Helps us know which providers work and which errors repeat.",
    "Se envía: un ID aleatorio, versión de la app y de Windows, qué proveedor usaste, si funcionó y el tipo de error.":
        "Sent: a random ID, app and Windows version, which provider you used, whether it worked, and the error type.",
    "Nunca se envía: tus mensajes, archivos, rutas, comandos ni tus API keys.":
        "Never sent: your messages, files, paths, commands, or your API keys.",
    "Puedes cambiarlo cuando quieras en «⚙ Proveedores».": "You can change it anytime in \"⚙ Providers\".",
    "No, gracias": "No, thanks",
    "Sí, ayudar": "Yes, help",

    # --- Errores y avisos ---
    "Error": "Error",
    "Aviso": "Warning",
    "Error al ejecutar {}: {}": "Error executing {}: {}",
    "El usuario denegó la acción.": "The user denied the action.",
    "Argumentos inválidos: {}": "Invalid arguments: {}",
    "Herramienta '{}' no existe.": "Tool '{}' does not exist.",
    "Todos fallaron: {}": "All failed: {}",
    "Ningún proveedor respondió": "No provider responded",
    "Debate vacío": "Empty debate",
    "Me quedé bloqueado y dejé el relevo en disco ({}). Último error: {}. Di «continúa» y lo retomo desde ahí.":
        "I got stuck and left the handoff on disk ({}). Last error: {}. Say \"continue\" and I'll resume from there.",
    "Todavía no configuraste ninguna IA. Abre «⚙ Proveedores», pega tu API key de DeepSeek o Gemini (o abre FreeLLMAPI) y pulsa Probar.":
        "You haven't configured any AI yet. Open \"⚙ Providers\", paste your DeepSeek or Gemini API key (or open FreeLLMAPI) and click Test.",
    "Las IAs activas solo sirven para chat (no usan herramientas). Para actuar en tu PC activa DeepSeek o Gemini en «⚙ Proveedores».":
        "Active AIs only work for chat (no tools). To act on your PC, activate DeepSeek or Gemini in \"⚙ Providers\".",
    "{} no respondió. Sigo con {} con el mismo contexto de este chat.":
        "{} didn't respond. Continuing with {} with the same chat context.",
    "{} llegó a su límite o se quedó sin cuota. Sigo con {} con el mismo contexto de este chat.":
        "{} hit its limit or ran out of quota. Continuing with {} with the same chat context.",
    "{} falló. Sigo con {} con el mismo contexto de este chat.":
        "{} failed. Continuing with {} with the same chat context.",
    "{} falló tras {} acciones: {}": "{} failed after {} actions: {}",
    "revisar el estado real en disco antes de reintentar": "check the actual state on disk before retrying",
    "continuar desde la última acción registrada": "continue from the last recorded action",
    "agotó {} pasos. Última acción: {}": "exhausted {} steps. Last action: {}",
    "respuesta vacía": "empty response",
    "Plan actualizado ({} tareas).": "Plan updated ({} tasks).",
    "Sin plan activo.": "No active plan.",
    "Copiado ✓": "Copied ✓",
    "Espera a que termine la respuesta para cambiar de chat.": "Wait for the response to finish before switching chats.",
    "No se pudo guardar el chat: {}": "Could not save chat: {}",
    "relevo: {}": "handoff: {}",

    # --- Etiquetas de chat ---
    "Tú": "You",
    "VIERNES": "FRIDAY",
    "Error": "Error",
    "💭": "💭",
    "⚙": "⚙",
    "↳": "↳",
    "⚖": "⚖",
    "└": "└",
    "⚠": "⚠",
    "☑": "☑",
    "▶": "▶",
    "☐": "☐",
    "●": "●",
    "○": "○",
    "!": "!",
    "?": "?",

    # --- Mensajes de herramientas ---
    "Estado PC": "PC Status",
    "Revisa el estado de mi PC (disco, RAM, CPU) y dame un resumen.": "Check my PC status (disk, RAM, CPU) and give me a summary.",
    "Portapapeles": "Clipboard",
    "Lee mi portapapeles y resúmelo.": "Read my clipboard and summarize it.",
    "Investigar": "Research",
    "Investiga en internet: ": "Research on the internet: ",

    # --- System prompt additions ---
    "Responde en español, directo. Usa markdown ligero.": "Answer in English, direct. Use light markdown.",
    "ENTORNO": "ENVIRONMENT",
    "Carpeta de trabajo": "Working folder",
    "Usuario": "User",
    "Fecha": "Date",
    "MEMORIA": "MEMORY",
    "RELEVO DE OTRO AGENTE": "HANDOFF FROM ANOTHER AGENT",
    "Si el system prompt incluye un bloque \"RELEVO DE OTRO AGENTE\", significa que otro agente (u otro modelo) se quedó a medias y te dejó el estado en disco. Antes de tocar nada: comprueba tú mismo las rutas con list_dir/read_file/powershell. No te fíes del texto del relevo, fíate del disco. Continúa desde \"siguiente\", no repitas lo que está en \"no repetir\", y si hay \"PREGUNTA AL USUARIO\" pregúntale antes de actuar. Cuando termines ese trabajo, dilo claramente en tu respuesta. Si tú te quedas bloqueado o sin pasos, usa handoff_emitir para dejar el relevo.":
        "If the system prompt includes a \"HANDOFF FROM ANOTHER AGENT\" block, it means another agent (or another model) got stuck and left the state on disk. Before doing anything: verify paths yourself with list_dir/read_file/powershell. Don't trust the handoff text, trust the disk. Continue from \"next\", don't repeat what's in \"don't repeat\", and if there's \"ASK USER\" ask them before acting. When you finish that task, say so clearly in your response. If you get stuck or run out of steps, use handoff_emitir to leave a handoff.",
    "PREGUNTA AL USUARIO": "ASK USER",
    "no repetir": "don't repeat",
    "siguiente": "next",

    # --- Debate ---
    "Debate entre modelos. Propón solución completa sin herramientas.": "Debate between models. Propose a complete solution without tools.",
    "Debate: mejora tu propuesta.": "Debate: improve your proposal.",
    "Otras propuestas:": "Other proposals:",
    "Escribe VERSIÓN MEJORADA:": "Write IMPROVED VERSION:",
    "VERSIÓN MEJORADA:": "IMPROVED VERSION:",
    "Sintetiza y ejecuta con herramientas si hace falta. No menciones el debate.": "Synthesize and execute with tools if needed. Don't mention the debate.",

    # --- Clasificación ---
    "Responde SOLO: SIMPLE, ACCION o COMPLEJA.": "Respond ONLY: SIMPLE, ACTION or COMPLEX.",
    "SIMPLE": "SIMPLE",
    "ACCION": "ACTION",
    "COMPLEJA": "COMPLEX",
    "[[ACCION]]": "[[ACTION]]",

    # --- Permisos ---
    "VIERNES · permiso": "FRIDAY · permission",
    "Peligroso: ": "Dangerous: ",
    "Permitir": "Allow",
    "Siempre": "Always",
    "Denegar": "Deny",
    "Auto-aprobar ON.": "Auto-approve ON.",
    "Auto-aprobar OFF.": "Auto-approve OFF.",

    # --- Skills ---
    "Skill '{}' no encontrada.": "Skill '{}' not found.",
    "Pedido del usuario: {}": "User request: {}",

    # --- Ajustes ---
    "Ajustes - VIERNES": "Settings - FRIDAY",
    "Idioma / Language": "Language / Idioma",
    "Estado de Proveedores": "Provider Status",
    "Información del sistema": "System Information",
    "Visuales": "Visuals",
    "Animaciones": "Animations",
    "Activar animaciones": "Enable animations",
    "Desactiva las transiciones y efectos visuales para mejor rendimiento": "Disable transitions and visual effects for better performance",
    "Estilo de interfaz": "Interface style",
    "Modo compacto": "Compact mode",
    "Reduce el espaciado y tamaño de elementos": "Reduce spacing and element sizes",

    # --- Agent system prompt ---
    "Entiende el objetivo. Si puedes avanzar con una suposición razonable, avanza.": "Understand the goal. If you can proceed with a reasonable assumption, proceed.",
    "Explora antes de actuar (list_dir, read_file, glob, grep, powershell).": "Explore before acting (list_dir, read_file, glob, grep, powershell).",
    "Tareas largas: usa todo_write y actualiza estados.": "Long tasks: use todo_write and update states.",
    "Verifica después de actuar.": "Verify after acting.",
    "Responde en el idioma del usuario, directo. Usa markdown ligero.": "Answer in the user's language, direct. Use light markdown.",
    "MEMORIA: con `recordar` guarda datos estables del usuario (su nombre, preferencias, proyectos) cuando los mencione. Nunca guardes contraseñas ni API keys.": "MEMORY: use `recordar` to save stable user data (name, preferences, projects) when mentioned. Never save passwords or API keys.",
    "RELEVO ENTRE AGENTES": "HANDOFF BETWEEN AGENTS",
    "Si el system prompt incluye un bloque \"RELEVO DE OTRO AGENTE\", significa que otro agente (u otro modelo) se quedó a medias y te dejó el estado en disco. Antes de tocar nada: comprueba tú mismo las rutas con list_dir/read_file/powershell. No te fíes del texto del relevo, fíate del disco. Continúa desde \"siguiente\", no repitas lo que está en \"no repetir\", y si hay \"PREGUNTA AL USUARIO\" pregúntale antes de actuar. Cuando termines ese trabajo, dilo claramente en tu respuesta. Si tú te quedas bloqueado o sin pasos, usa handoff_emitir para dejar el relevo.": "If the system prompt includes a \"HANDOFF FROM ANOTHER AGENT\" block, it means another agent (or another model) got stuck and left the state on disk. Before doing anything: verify paths yourself with list_dir/read_file/powershell. Don't trust the handoff text, trust the disk. Continue from \"next\", don't repeat what's in \"don't repeat\", and if there's \"ASK USER\" ask them before acting. When you finish that task, say so clearly in your response. If you get stuck or run out of steps, use handoff_emitir to leave a handoff.",

    # --- Agent error messages ---
    "El agente en curso no puede continuar y hay que pasar el testigo.": "The current agent cannot continue and must pass the baton.",
    "No es un error fatal: el estado ya quedó en disco (handoff) y el siguiente participante de la cadena lo recibe inyectado en su system prompt.": "Not a fatal error: the state is already on disk (handoff) and the next participant in the chain receives it injected in their system prompt.",
    "Cerebro del agente; la UI le pasa callbacks de estado/permisos.": "Agent brain; UI passes state/permission callbacks.",
    "Los que están en pausa por cuota pasan al final (no se descartan).": "Those paused for quota go to the end (not discarded).",
    "Retoma un chat guardado: la IA que responda sigue con ese contexto.": "Resume a saved chat: the AI that responds continues with that context.",
    "Guarda evidencia verificable de cada acción, para el handoff.": "Save verifiable evidence of each action, for the handoff.",
    "Marca como tomados los relevos pendientes (una vez por turno).": "Mark pending handoffs as taken (once per turn).",
    "Se llama cuando el agente ya ha empezado a actuar de verdad: a partir de ahí el testigo es suyo y el handoff no debe reinyectarse en cada turno.": "Called when the agent has started acting for real: from then on the baton is theirs and the handoff must not be re-injected each turn.",
    "Deja constancia en disco de dónde se quedó, para que otro agente siga.": "Leave a record on disk of where it got stuck, so another agent can continue.",
    "Cadena de relevo: si uno se bloquea, el siguiente hereda el testigo.": "Handoff chain: if one gets stuck, the next inherits the baton.",
    "El relevo no se deja en el cajón para el turno siguiente: se emite en disco y se inyecta en el system prompt del siguiente participante dentro del mismo turno.": "The handoff isn't left for the next turn: it's emitted to disk and injected into the next participant's system prompt within the same turn.",
    "El agente se quedó sin pasos: no es un fallo del proveedor.": "The agent ran out of steps: not a provider failure.",
    "llegó a su límite o se quedó sin cuota": "hit its limit or ran out of quota",
    "falló": "failed",
    "Falló DESPUÉS de tocar la PC: el estado real ya no es el inicial.": "Failed AFTER touching the PC: the real state is no longer the initial one.",
    "args deben ser objeto": "args must be object",
    "(sin respuesta)": "(no response)",
    "(tarea sin título)": "(untitled task)",
    "ninguna": "none",
    "Ejecutando {}...": "Executing {}...",
    "{} piensa...": "{} thinking...",

    # --- Chat messages ---
    "Esperando permiso...": "Waiting for permission...",
    "Auto-aprobar ON.": "Auto-approve ON.",
    "Auto-aprobar OFF.": "Auto-approve OFF.",
    "VIERNES · permiso": "FRIDAY · permission",
    "Peligroso: ": "Dangerous: ",
    "Permitir": "Allow",
    "Siempre": "Always",
    "Denegar": "Deny",

    # --- Tools ---
    "comando": "command",
    "ruta": "path",
    "patron": "pattern",
    "consulta": "query",
    "url": "url",
    "accion": "action",
    "titulo": "title",
    "hecho": "fact",
    "nombre_skill": "skill_name",
    "task": "task",

    # --- Provider messages ---
    "Configurado (modo en internet)": "Configured (online mode)",
    "Pega tu API key en ⚙ Proveedores → {}.": "Paste your API key in ⚙ Providers → {}.",
    "Servidor detectado en {}.": "Server detected at {}.",
    "El servidor está activo y listo para usar.": "Server is active and ready to use.",
    "No hay nada en {}.": "Nothing at {}.",
    "Abre FreeLLMAPI en tu PC y asegúrate de que está corriendo.": "Open FreeLLMAPI on your PC and make sure it's running.",
    "No tiene API key configurada.": "No API key configured.",
    "Falta la API key.": "Missing API key.",
    "La API key no es válida o fue revocada.": "The API key is invalid or was revoked.",
    "El modelo «{}» no existe en este servicio. Revisa el nombre.": "The model \"{}\" does not exist in this service. Check the name.",
    "Límite de uso o saldo agotado en este servicio.": "Usage limit or balance exhausted in this service.",
    "El servicio tardó demasiado en responder.": "The service took too long to respond.",
    "No se pudo conectar. Revisa tu internet o la URL.": "Could not connect. Check your internet or the URL.",
    "Conectado ({} ms).": "Connected ({} ms).",
    "Este modelo no usa herramientas: solo servirá para chat.": "This model doesn't use tools: it will only work for chat.",
    "Probando…": "Testing…",
    "Windows no dejó guardar la key: solo vale hasta que cierres la app.": "Windows wouldn't save the key: it only lasts until you close the app.",
    "Key eliminada de este equipo.": "Key removed from this computer.",
    "Servidor local detectado.": "Local server detected.",
    "No hay nada escuchando en {}. Abre {} primero.": "Nothing listening at {}. Open {} first.",

    # --- Telemetry ---
    "Compartir estadísticas anónimas de uso": "Share anonymous usage statistics",
    "Solo cuenta qué proveedor usas, si funcionó y qué tipo de error ocurrió. Nunca envía tus mensajes, archivos, rutas, comandos ni API keys.": "Only counts which provider you used, whether it worked, and what type of error occurred. Never sends your messages, files, paths, commands, or API keys.",
    "Ayúdanos a mejorar FRIDAY": "Help us improve FRIDAY",
    "¿Compartir estadísticas anónimas?": "Share anonymous statistics?",
    "Nos ayuda a saber qué proveedores funcionan y qué errores se repiten.": "Helps us know which providers work and which errors repeat.",
    "Se envía: un ID aleatorio, versión de la app y de Windows, qué proveedor usaste, si funcionó y el tipo de error.": "Sent: a random ID, app and Windows version, which provider you used, whether it worked, and the error type.",
    "Nunca se envía: tus mensajes, archivos, rutas, comandos ni tus API keys.": "Never sent: your messages, files, paths, commands, or your API keys.",
    "Puedes cambiarlo cuando quieras en «⚙ Proveedores».": "You can change it anytime in \"⚙ Providers\".",
    "No, gracias": "No, thanks",
    "Sí, ayudar": "Yes, help",

    # --- Tool parameters ---
    "Ejecuta PowerShell en la carpeta de trabajo.": "Executes PowerShell in the working folder.",
    "Lee un archivo de texto.": "Reads a text file.",
    "Crea o sobrescribe un archivo.": "Creates or overwrites a file.",
    "Reemplaza texto exacto en un archivo.": "Replaces exact text in a file.",
    "Lista una carpeta.": "Lists a folder.",
    "Busca archivos por patrón.": "Searches files by pattern.",
    "Busca texto en archivos.": "Searches text in files.",
    "Busca en internet.": "Searches the internet.",
    "Lee el texto de una URL.": "Reads the text from a URL.",
    "Lee o escribe el portapapeles.": "Reads or writes the clipboard.",
    "Notificación de Windows.": "Windows notification.",
    "Guarda un hecho en memoria.": "Saves a fact to memory.",
    "Borra hechos de memoria.": "Deletes facts from memory.",
    "Actualiza el plan de tareas (lista completa).": "Updates the task plan (full list).",
    "Lista skills .md disponibles.": "Lists available .md skills.",
    "Carga una skill por nombre; parametro opcional.": "Loads a skill by name; optional parameter.",
    "Muestra los relevos pendientes que dejó otro agente (Coarena), verificados contra el disco.": "Shows pending handoffs left by another agent (Coarena), verified against disk.",
    "Deja un relevo en disco para que otro agente continúe. Separa varios elementos con '|'.": "Leaves a handoff on disk for another agent to continue. Separate multiple elements with '|'.",

    # --- Handoff messages ---
    "RELEVO PENDIENTE de {} -> {}": "PENDING HANDOFF from {} -> {}",
    "archivo: {} | motivo: {} | {}": "file: {} | reason: {} | {}",
    "tarea: {}": "task: {}",
    "estado declarado: {}": "declared state: {}",
    "contexto: {}": "context: {}",
    "hecho: {} -> {}": "done: {} -> {}",
    "fallo: {} -> {}": "failed: {} -> {}",
    "verificacion en disco:": "disk verification:",
    "FALTA": "MISSING",
    "AVISO: rutas declaradas que NO existen. Ese estado no es fiable; vuelve a comprobar antes de actuar.": "WARNING: declared paths that DO NOT exist. That state is not reliable; verify again before acting.",
    "RELEVO DE OTRO AGENTE (leelo antes de actuar; viene de disco y ya fue verificado contra el sistema de archivos)": "HANDOFF FROM ANOTHER AGENT (read before acting; comes from disk and was verified against the filesystem)",
    "Relevo: sin handoffs pendientes.": "Handoff: no pending handoffs.",
    "Relevo: {} pendiente(s) -> {}": "Handoff: {} pending -> {}",
    "Relevo: {} ({})": "Handoff: {} ({})",
    "({} ilegible)": "({} unreadable)",
    "Error: no existe {}": "Error: {} does not exist",
    "Error al reclamar: {}": "Error claiming: {}",
    "Reclamado: {} (hash {})": "Claimed: {} (hash {})",

    # --- Chat title generation ---
    "Da un título de 2 a 5 palabras para este chat, en el mismo idioma del mensaje. Responde SOLO el título, sin comillas ni punto final.": "Give a 2-5 word title for this chat, in the same language as the message. Respond ONLY the title, no quotes or period.",

    # --- Provider messages (PRESETS ayuda) ---
    "Servicio compatible con OpenAI: pega tu key de Coarena": "OpenAI-compatible service: paste your Coarena key",
    "Key en platform.deepseek.com": "Key at platform.deepseek.com",
    "Key gratis en aistudio.google.com/apikey": "Free key at aistudio.google.com/apikey",
    "Servidor local: debe estar abierto en tu PC. La key es opcional.": "Local server: must be running on your PC. Key is optional.",

    # --- Provider validation ---
    "La URL debe empezar con https://": "URL must start with https://",
    "La URL no puede llevar usuario ni contraseña.": "URL cannot contain username or password.",
    "Por seguridad, solo se permite http:// hacia 127.0.0.1/localhost. Usa https:// para servicios en internet.": "For security, only http:// to 127.0.0.1/localhost is allowed. Use https:// for internet services.",

    # --- Provider test results ---
    "No hay nada escuchando en {}. Abre {} en tu PC y vuelve a probar.": "Nothing listening at {}. Open {} on your PC and try again.",

    # --- App UI additional ---
    "Ajustes: {}": "Settings: {}",
    "Carpeta: {}": "Folder: {}",
    "Archivo: {}": "File: {}",
    "⏹ Detener": "⏹ Stop",
    "Error: no se pudo leer": "Error: could not read",
    "(no se pudo leer)": "(could not read)",
    "El usuario denegó la acción.": "The user denied the action.",
    "[código": "[exit code",
    "El usuario": "The user",

    # --- Agent additional messages ---
    "Sin herramientas. Si hace falta actuar en la PC, responde solo [[ACCION]]. Si es charla, responde normal.": "No tools. If PC action is needed, respond only [[ACTION]]. If it's chat, respond normally.",
    "Sin herramientas: solo conversas. Si te piden actuar en la PC, explica que para eso el usuario debe activar DeepSeek o Gemini en «⚙ Proveedores».": "No tools: chat only. If asked to act on the PC, explain that the user must activate DeepSeek or Gemini in \"⚙ Providers\".",
    "Respuesta simple...": "Simple response...",
    "Analizando...": "Analyzing...",
    "{} no respondió. Sigo con {} con el mismo contexto de este chat.": "{} didn't respond. Continuing with {} with the same chat context.",
    "{} llegó a su límite o se quedó sin cuota. Sigo con {} con el mismo contexto de este chat.": "{} hit its limit or ran out of quota. Continuing with {} with the same chat context.",
    "{} falló. Sigo con {} con el mismo contexto de este chat.": "{} failed. Continuing with {} with the same chat context.",
    "{} falló tras {} acciones: {}": "{} failed after {} actions: {}",
    "revisar el estado real en disco antes de reintentar": "check the actual state on disk before retrying",
    "continuar desde la última acción registrada": "continue from the last recorded action",
    "agotó {} pasos. Última acción: {}": "exhausted {} steps. Last action: {}",
    "respuesta vacía": "empty response",
    "Plan actualizado ({} tareas).": "Plan updated ({} tasks).",
    "Sin plan activo.": "No active plan.",
    "Copiado ✓": "Copied ✓",
    "Espera a que termine la respuesta para cambiar de chat.": "Wait for the response to finish before switching chats.",
    "No se pudo guardar el chat: {}": "Could not save chat: {}",
    "relevo: {}": "handoff: {}",
    "Todavía no configuraste ninguna IA. Abre «⚙ Proveedores», pega tu API key de DeepSeek o Gemini (o abre FreeLLMAPI) y pulsa Probar.": "You haven't configured any AI yet. Open \"⚙ Providers\", paste your DeepSeek or Gemini API key (or open FreeLLMAPI) and click Test.",
    "Las IAs activas solo sirven para chat (no usan herramientas). Para actuar en tu PC activa DeepSeek o Gemini en «⚙ Proveedores».": "Active AIs only work for chat (no tools). To act on your PC, activate DeepSeek or Gemini in \"⚙ Providers\".",
    "Me quedé bloqueado y dejé el relevo en disco ({}). Último error: {}. Di «continúa» y lo retomo desde ahí.": "I got stuck and left the handoff on disk ({}). Last error: {}. Say \"continue\" and I'll resume from there.",
    "Todos fallaron: {}": "All failed: {}",
    "Ningún proveedor respondió": "No provider responded",
    "Debate vacío": "Empty debate",
    "El agente en curso no puede continuar y hay que pasar el testigo.": "The current agent cannot continue and must pass the baton.",
    "No es un error fatal: el estado ya quedó en disco (handoff) y el siguiente participante de la cadena lo recibe inyectado en su system prompt.": "Not a fatal error: the state is already on disk (handoff) and the next participant in the chain receives it injected in their system prompt.",
    "Cerebro del agente; la UI le pasa callbacks de estado/permisos.": "Agent brain; UI passes state/permission callbacks.",
    "Los que están en pausa por cuota pasan al final (no se descartan).": "Those paused for quota go to the end (not discarded).",
    "Retoma un chat guardado: la IA que responda sigue con ese contexto.": "Resume a saved chat: the AI that responds continues with that context.",
    "Guarda evidencia verificable de cada acción, para el handoff.": "Save verifiable evidence of each action, for the handoff.",
    "Marca como tomados los relevos pendientes (una vez por turno).": "Mark pending handoffs as taken (once per turn).",
    "Se llama cuando el agente ya ha empezado a actuar de verdad: a partir de ahí el testigo es suyo y el handoff no debe reinyectarse en cada turno.": "Called when the agent has started acting for real: from then on the baton is theirs and the handoff must not be re-injected each turn.",
    "Deja constancia en disco de dónde se quedó, para que otro agente siga.": "Leave a record on disk of where it got stuck, so another agent can continue.",
    "Cadena de relevo: si uno se bloquea, el siguiente hereda el testigo.": "Handoff chain: if one gets stuck, the next inherits the baton.",
    "El relevo no se deja en el cajón para el turno siguiente: se emite en disco y se inyecta en el system prompt del siguiente participante dentro del mismo turno.": "The handoff isn't left for the next turn: it's emitted to disk and injected into the next participant's system prompt within the same turn.",
    "El agente se quedó sin pasos: no es un fallo del proveedor.": "The agent ran out of steps: not a provider failure.",
    "llegó a su límite o se quedó sin cuota": "hit its limit or ran out of quota",
    "falló": "failed",
    "Falló DESPUÉS de tocar la PC: el estado real ya no es el inicial.": "Failed AFTER touching the PC: the real state is no longer the initial one.",
    "args deben ser objeto": "args must be object",
    "(sin respuesta)": "(no response)",
    "(tarea sin título)": "(untitled task)",
    "ninguna": "none",
    "Ejecutando {}...": "Executing {}...",
    "{} piensa...": "{} thinking...",

    # --- Error messages ---
    "Error": "Error",
    "Aviso": "Warning",
    "Error al ejecutar {}: {}": "Error executing {}: {}",
    "El usuario denegó la acción.": "The user denied the action.",
    "Argumentos inválidos: {}": "Invalid arguments: {}",
    "Herramienta '{}' no existe.": "Tool '{}' does not exist.",
    "Todos fallaron: {}": "All failed: {}",
    "Ningún proveedor respondió": "No provider responded",
    "Debate vacío": "Empty debate",

    # --- Errores de herramientas / proveedores ---
    "El modelo devolvió las herramientas como texto en vez de usarlas. Reintento sin herramientas; para acciones en el PC activa DeepSeek o Gemini.":
        "The model wrote tool calls as text instead of using them. Retrying without tools; to act on the PC activate DeepSeek or Gemini.",
    "Este modelo no admite herramientas. Se usará solo para chat; para actuar en el PC activa DeepSeek o Gemini en «⚙ Ajustes».":
        "This model does not support tools. It will be used for chat only; to act on the PC activate DeepSeek or Gemini in \"⚙ Settings\".",
    "El servicio tardó demasiado en responder. Prueba otra vez o elige otro proveedor.":
        "The service took too long to respond. Try again or choose another provider.",
    "No se pudo conectar con el proveedor. Revisa tu internet o que FreeLLMAPI siga abierto.":
        "Could not connect to the provider. Check your internet or that FreeLLMAPI is still running.",
    "Límite de uso o saldo agotado en este servicio. Espera un momento o cambia de proveedor.":
        "Usage limit or balance exhausted in this service. Wait a moment or switch providers.",
    "El modelo no devolvió ninguna respuesta. Prueba otra vez con otra pregunta.":
        "The model returned no response. Try again with another question.",
    "El modelo configurado no existe o el proveedor no está disponible. Revisa «⚙ Ajustes».":
        "The configured model does not exist or the provider is unavailable. Check \"⚙ Settings\".",
    "El proveedor tuvo un fallo interno. Inténtalo de nuevo en unos segundos.":
        "The provider had an internal failure. Try again in a few seconds.",
    "IMPORTANTE: en este turno NO tienes herramientas disponibles. No escribas tool_calls ni etiquetas <function>. Si la tarea requiere tocar el PC, explica brevemente que el proveedor actual no puede y que active DeepSeek o Gemini en «⚙ Ajustes».":
        "IMPORTANT: you have NO tools available this turn. Do not write tool_calls or <function> tags. If the task requires touching the PC, briefly explain that the current provider cannot and that they should activate DeepSeek or Gemini in \"⚙ Settings\".",
    "{} no pudo usar herramientas. Sigo en modo chat.":
        "{} could not use tools. Continuing in chat mode.",
    "Este modelo no usa herramientas: solo servirá para chat.":
        "This model doesn't use tools: it will only work for chat.",
    " No pude comprobar si usa herramientas (tardó demasiado).":
        " I could not verify whether it uses tools (it took too long).",
    "No hay catálogo de skills configurado. Añade «catalogo_skills» en config.json.":
        "No skill catalog configured. Add \"catalogo_skills\" to config.json.",
    "Error borrando skill: {}": "Error deleting skill: {}",
    "Uso: /skill install|list|remove <nombre>": "Usage: /skill install|list|remove <name>",
    "Uso: /skill install <nombre>": "Usage: /skill install <name>",
    "Uso: /skill remove <nombre>": "Usage: /skill remove <name>",
    "📋 Skills instaladas:": "📋 Installed skills:",
    "📦 Skills disponibles para instalar:": "📦 Skills available to install:",
}


def _traducir(texto: str) -> str:
    """Traduce un texto al idioma actual si existe traducción."""
    idioma = CFG.get("idioma", "Español")
    if idioma == "English":
        return TRADUCCIONES.get(texto, texto)
    return texto


def t(texto: str) -> str:
    """Función corta para traducir. Uso: t('Texto en español')"""
    return _traducir(texto)


def t_fmt(texto: str, *args, **kwargs) -> str:
    """Traduce y formatea. Uso: t_fmt('Chat {} reabierto', nombre)"""
    return _traducir(texto).format(*args, **kwargs)


# Para compatibilidad con código existente que usa CFG.get("idioma")
def obtener_idioma() -> str:
    return CFG.get("idioma", "Español")


def es_ingles() -> bool:
    return obtener_idioma() == "English"


def es_espanol() -> bool:
    return obtener_idioma() == "Español"


# --- Reactive language switching ---
_cambio_idioma_callbacks = []


def registrar_cambio_idioma(callback):
    """Registra un callback que se llama cuando cambia el idioma."""
    _cambio_idioma_callbacks.append(callback)


def notificar_cambio_idioma():
    """Notifica a todos los callbacks registrados que el idioma cambió."""
    for cb in _cambio_idioma_callbacks:
        try:
            cb()
        except Exception:
            pass