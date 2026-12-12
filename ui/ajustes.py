"""Panel de ajustes consolidado: proveedores, idioma, skills, visuales, telemetría y logs."""
import os
import json
import shutil
import threading
import customtkinter as ctk
import pyperclip

from core import claves, providers, telemetry, logging as friday_logging
from core.config import CFG, SKILLS_USUARIO_DIR, guardar_config
from core.skills import cargar_skills, listar_skills
from core.i18n import t, t_fmt, notificar_cambio_idioma

# Enhanced color palette
C = {
    "bg": "#0a0e17",
    "panel": "#0d1421",
    "input": "#141b2d",
    "borde": "#1e2a3f",
    "borde_focus": "#00d4ff",
    "cyan": "#00d4ff",
    "cyan_dim": "#0096c7",
    "verde": "#00ff9d",
    "verde_dim": "#00cc7d",
    "texto": "#e0e6f0",
    "texto_secundario": "#a0aec0",
    "tenue": "#5a6577",
    "error": "#ff6b6b",
    "aviso": "#ffb454",
    "debate": "#b794f6",
    "hover": "#2a3a55",
    "active": "#3a4a65",
    "card": "#111827",
    "accent": "#00b4d8",
    "accent_hover": "#0096c7",
    "danger": "#c0392b",
    "danger_hover": "#a93226",
    "divider": "#1e2a3f",
}

# Design tokens
SPACING = {
    "xs": 4,
    "sm": 8,
    "md": 12,
    "lg": 16,
    "xl": 24,
    "xxl": 32,
}

RADIUS = {
    "sm": 6,
    "md": 10,
    "lg": 14,
    "xl": 18,
    "pill": 999,
}

TYPOGRAPHY = {
    "h1": ("Segoe UI Semibold", 24),
    "h2": ("Segoe UI Semibold", 18),
    "h3": ("Segoe UI Semibold", 14),
    "body": ("Segoe UI", 13),
    "body_sm": ("Segoe UI", 11),
    "mono": ("Consolas", 12),
    "mono_sm": ("Consolas", 11),
    "button": ("Segoe UI", 12),
    "button_sm": ("Segoe UI", 11),
}


def crear_boton_animado(parent, **kwargs):
    """Create a button with hover/tap animation if animations enabled."""
    btn = ctk.CTkButton(parent, **kwargs)

    if CFG.get("animaciones_activas", True):
        original_fg = kwargs.get("fg_color", C["input"])
        original_hover = kwargs.get("hover_color", C["hover"])
        original_text_color = kwargs.get("text_color", C["texto"])

        def on_enter(e):
            btn.configure(fg_color=original_hover)

        def on_leave(e):
            btn.configure(fg_color=original_fg)

        def on_press(e):
            btn.configure(fg_color=original_hover, text_color=C["cyan"])

        def on_release(e):
            btn.configure(fg_color=original_hover, text_color=original_text_color)

        btn.bind("<Enter>", on_enter)
        btn.bind("<Leave>", on_leave)
        btn.bind("<ButtonPress-1>", on_press)
        btn.bind("<ButtonRelease-1>", on_release)

    return btn


def _poner_al_frente(win, parent):
    win.transient(parent)
    win.after(100, lambda: (win.lift(), win.focus_force()))


def _section_header(parent, icono, titulo):
    """Crea un header de sección consistente."""
    header = ctk.CTkFrame(parent, fg_color="transparent")
    header.pack(fill="x", pady=(SPACING["md"], SPACING["sm"]))

    ctk.CTkLabel(header, text=icono, font=TYPOGRAPHY["h2"]).pack(side="left")
    ctk.CTkLabel(header, text=f"  {titulo}", font=TYPOGRAPHY["h2"],
                 text_color=C["cyan"]).pack(side="left")

    # Línea divisoria sutil
    ctk.CTkFrame(parent, fg_color=C["divider"], height=1).pack(fill="x", pady=(0, SPACING["md"]))


def _info_row(parent, icono, texto):
    """Crea una fila de información consistente."""
    fila = ctk.CTkFrame(parent, fg_color="transparent")
    fila.pack(fill="x", pady=SPACING["xs"])
    ctk.CTkLabel(fila, text=icono, font=TYPOGRAPHY["body"]).pack(side="left")
    ctk.CTkLabel(fila, text=f"  {texto}", font=TYPOGRAPHY["body"],
                 text_color=C["texto_secundario"]).pack(side="left")


def abrir_ajustes(app):
    """Abre el panel de ajustes consolidado."""
    win = ctk.CTkToplevel(app)
    win.title(t("Ajustes - VIERNES"))
    win.geometry("700x900")
    win.minsize(600, 700)
    win.configure(fg_color=C["bg"])
    _poner_al_frente(win, app)

    # Variable para el idioma seleccionado
    idioma_var = ctk.StringVar(value=CFG.get("idioma", "Español"))

    # Main scrollable container
    main_scroll = ctk.CTkScrollableFrame(win, fg_color="transparent")
    main_scroll.pack(fill="both", expand=True, padx=SPACING["lg"], pady=SPACING["lg"])

    # ============================================================
    # SECCIÓN 1: IDIOMA
    # ============================================================
    _section_header(main_scroll, "🌐", t("Idioma / Language"))

    frame_idioma = ctk.CTkFrame(main_scroll, fg_color=C["card"], corner_radius=RADIUS["md"])
    frame_idioma.pack(fill="x", pady=(0, SPACING["lg"]))

    def cambiar_idioma():
        nuevo_idioma = idioma_var.get()
        CFG["idioma"] = nuevo_idioma
        guardar_config(CFG)
        app.refrescar_proveedores()
        notificar_cambio_idioma()

    for i, nombre in enumerate(["Español", "English"]):
        radio = ctk.CTkRadioButton(
            frame_idioma, text=nombre, variable=idioma_var, value=nombre,
            fg_color=C["cyan"], border_color=C["borde"],
            text_color=C["texto"], font=TYPOGRAPHY["body"],
            command=cambiar_idioma,
            height=28,
        )
        radio.pack(anchor="w", padx=SPACING["lg"],
                   pady=(SPACING["md"] if i == 0 else SPACING["sm"], SPACING["sm"]))

    # ============================================================
    # SECCIÓN 2: PROVEEDORES DE IA (gestión completa con keys)
    # ============================================================
    _section_header(main_scroll, "🔌", t("Proveedores de IA"))

    ctk.CTkLabel(
        main_scroll, justify="left", wraplength=600, font=TYPOGRAPHY["body_sm"], text_color=C["tenue"],
        text=t("Configura tus API keys. Se guardan cifradas en el Administrador de credenciales "
              "de Windows, solo en tu cuenta. Nunca se escriben en un archivo ni se envían a "
              "nadie más que al proveedor que elijas."),
    ).pack(anchor="w", padx=SPACING["sm"], pady=(0, SPACING["lg"]))

    # Contenedor scrollable para proveedores
    frame_proveedores = ctk.CTkScrollableFrame(main_scroll, fg_color="transparent", height=400)
    frame_proveedores.pack(fill="x", pady=(0, SPACING["lg"]))

    filas_proveedores = {}

    def refrescar_proveedores_ui():
        """Recarga y reconstruye la lista de proveedores."""
        for widget in frame_proveedores.winfo_children():
            widget.destroy()
        filas_proveedores.clear()

        def construir_fila(d):
            pid = d["id"]
            marco = ctk.CTkFrame(frame_proveedores, fg_color=C["card"],
                                 border_color=C["borde"], border_width=1, corner_radius=RADIUS["md"])
            marco.pack(fill="x", padx=SPACING["sm"], pady=SPACING["sm"])

            cab = ctk.CTkFrame(marco, fg_color="transparent")
            cab.pack(fill="x", padx=SPACING["md"], pady=(SPACING["md"], SPACING["xs"]))
            ctk.CTkLabel(cab, text=d["nombre"], font=TYPOGRAPHY["h3"],
                         text_color=C["texto"]).pack(side="left")
            activo = ctk.BooleanVar(value=d["activo"])
            ctk.CTkSwitch(cab, text=t("Activo"), variable=activo, font=TYPOGRAPHY["body_sm"],
                          progress_color=C["verde"]).pack(side="right")

            ayuda = d.get("ayuda") or ""
            if ayuda:
                ctk.CTkLabel(marco, text=ayuda, font=TYPOGRAPHY["body_sm"], text_color=C["tenue"],
                             anchor="w", wraplength=550, justify="left").pack(fill="x", padx=SPACING["md"])

            entrada_clave = None
            if not d.get("local") or d.get("key_opcional"):
                if d["tiene_clave"]:
                    texto_ph = t("●●●●●●  guardada — déjalo vacío para conservarla")
                elif d.get("local"):
                    texto_ph = t("API key (opcional)")
                else:
                    texto_ph = t("Pega aquí tu API key")
                entrada_clave = ctk.CTkEntry(marco, show="•", placeholder_text=texto_ph,
                                             fg_color=C["input"], border_color=C["borde"],
                                             text_color=C["texto"], font=TYPOGRAPHY["body"],
                                             height=36, corner_radius=RADIUS["sm"])
                entrada_clave.pack(fill="x", padx=SPACING["md"], pady=(SPACING["sm"], 0))

            fila_mod = ctk.CTkFrame(marco, fg_color="transparent")
            fila_mod.pack(fill="x", padx=SPACING["md"], pady=(SPACING["sm"], 0))
            ctk.CTkLabel(fila_mod, text=t("Modelo"), width=60, anchor="w", font=TYPOGRAPHY["body_sm"],
                         text_color=C["tenue"]).pack(side="left")
            modelo = ctk.CTkEntry(fila_mod, fg_color=C["input"], border_color=C["borde"],
                                  text_color=C["texto"], font=TYPOGRAPHY["body"],
                                  height=36, corner_radius=RADIUS["sm"])
            modelo.insert(0, d["modelo"])
            modelo.pack(side="left", fill="x", expand=True)

            url = None
            if d.get("local") or pid not in providers.PRESETS():
                fila_url = ctk.CTkFrame(marco, fg_color="transparent")
                fila_url.pack(fill="x", padx=SPACING["md"], pady=(SPACING["sm"], 0))
                ctk.CTkLabel(fila_url, text=t("URL"), width=60, anchor="w", font=TYPOGRAPHY["body_sm"],
                             text_color=C["tenue"]).pack(side="left")
                url = ctk.CTkEntry(fila_url, fg_color=C["input"], border_color=C["borde"],
                                   text_color=C["texto"], font=TYPOGRAPHY["body"],
                                   height=36, corner_radius=RADIUS["sm"])
                url.insert(0, d["base_url"])
                url.pack(side="left", fill="x", expand=True)

            estado = ctk.CTkLabel(marco, text="", anchor="w", justify="left", wraplength=550,
                                  font=TYPOGRAPHY["body_sm"], text_color=C["tenue"])
            estado.pack(fill="x", padx=SPACING["md"], pady=(SPACING["sm"], 0))

            botones = ctk.CTkFrame(marco, fg_color="transparent")
            botones.pack(fill="x", padx=SPACING["md"], pady=(SPACING["sm"], SPACING["md"]))

            def decir(texto, color):
                # Puede venir de un hilo (probar/revisar). Si la ventana ya
                # se cerró, no hay nada que actualizar: ignorar.
                try:
                    win.after_idle(lambda: estado.configure(text=texto, text_color=color))
                except Exception:
                    pass

            def guardar():
                clave_nueva = entrada_clave.get().strip() if entrada_clave else None
                try:
                    persistente = providers.guardar_proveedor(
                        pid, base_url=url.get() if url else None, modelo=modelo.get(),
                        activo=activo.get(), clave=clave_nueva)
                except providers.ErrorProveedor as e:
                    decir(str(e), C["error"])
                    return False
                if entrada_clave and clave_nueva:
                    entrada_clave.delete(0, "end")
                    entrada_clave.configure(placeholder_text=t("●●●●●●  guardada — déjalo vacío para conservarla"))
                if not persistente:
                    decir(t("Windows no dejó guardar la key: solo vale hasta que cierres la app."),
                          C["aviso"])
                app.refrescar_proveedores()
                return True

            def probar():
                if not guardar():
                    return
                decir(t("Probando…"), C["aviso"])

                def hilo():
                    r = providers.probar(pid)
                    telemetry.evento("proveedor_probado", proveedor=providers.id_publico(d["nombre"]),
                                     ok=r["ok"], tools=bool(r.get("tools")))
                    color = C["verde"] if r["ok"] else C["error"]
                    if r["ok"] and not r.get("tools"):
                        color = C["aviso"]
                    decir(("✓ " if r["ok"] else "✗ ") + r["detalle"], color)
                    try:
                        win.after(0, refrescar_proveedores_ui)
                    except Exception:
                        pass
                threading.Thread(target=hilo, daemon=True).start()

            def quitar():
                providers.quitar_clave(pid)
                if entrada_clave:
                    entrada_clave.configure(placeholder_text=t("Pega aquí tu API key"))
                activo.set(False)
                decir(t("Key eliminada de este equipo."), C["tenue"])
                app.refrescar_proveedores()

            crear_boton_animado(botones, text=t("Guardar"), width=90, height=32,
                      fg_color=C["borde"], hover_color=C["hover"],
                      font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                      command=guardar).pack(side="left")
            crear_boton_animado(botones, text=t("Guardar y probar"), width=130, height=32,
                      fg_color=C["accent"], hover_color=C["accent_hover"],
                      font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                      text_color=C["bg"], command=probar).pack(side="left", padx=SPACING["sm"])
            if not d.get("local") or d.get("key_opcional"):
                crear_boton_animado(botones, text=t("Quitar key"), width=90, height=32,
                          fg_color=C["danger"], hover_color=C["danger_hover"],
                          font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                          text_color=C["texto"], command=quitar).pack(side="right")

            # FreeLLMAPI (local): decir si el servidor está abierto
            if d.get("local"):
                def revisar():
                    vivo = providers.servidor_local_activo(pid)
                    decir(t_fmt("● Servidor local detectado.") if vivo else
                          t_fmt("○ No hay nada escuchando en {}. Abre {} primero.", d['base_url'], d['nombre']),
                          C["verde"] if vivo else C["aviso"])
                threading.Thread(target=revisar, daemon=True).start()

            filas_proveedores[pid] = marco

        for d in providers.listar():
            construir_fila(d)

    # Cargar proveedores inicialmente
    refrescar_proveedores_ui()

    # ============================================================
    # SECCIÓN 3: SKILLS (.md)
    # ============================================================
    _section_header(main_scroll, "🧩", t("Skills (.md)"))

    # Contenedor scrollable para las skills
    frame_skills_container = ctk.CTkScrollableFrame(main_scroll, fg_color="transparent", height=250)
    frame_skills_container.pack(fill="x", pady=(0, SPACING["lg"]))

    def recargar_skills_motor():
        """Sincroniza las skills del motor sin reiniciar la app."""
        try:
            from core import agent as agent_mod
            agent_mod.SKILLS = cargar_skills()
        except Exception:
            pass

    def refrescar_skills():
        """Recargar y mostrar skills."""
        for widget in frame_skills_container.winfo_children():
            widget.destroy()

        skills = cargar_skills()

        if not skills:
            ctk.CTkLabel(
                frame_skills_container, text=t("No hay skills en la carpeta skills/."),
                font=TYPOGRAPHY["body"], text_color=C["tenue"],
            ).pack(anchor="w", padx=SPACING["md"], pady=SPACING["md"])
            return

        ctk.CTkLabel(
            frame_skills_container, text=t("Skills disponibles:"),
            font=TYPOGRAPHY["body"], text_color=C["texto"],
        ).pack(anchor="w", padx=SPACING["md"], pady=(SPACING["md"], SPACING["sm"]))

        for nombre, info in skills.items():
            marco = ctk.CTkFrame(frame_skills_container, fg_color=C["card"],
                                border_color=C["borde"], border_width=1, corner_radius=RADIUS["md"])
            marco.pack(fill="x", padx=SPACING["sm"], pady=SPACING["sm"])

            # Header con nombre y botón eliminar
            header = ctk.CTkFrame(marco, fg_color="transparent")
            header.pack(fill="x", padx=SPACING["md"], pady=(SPACING["md"], SPACING["xs"]))
            ctk.CTkLabel(
                header, text=f"• {nombre}", font=TYPOGRAPHY["h3"],
                text_color=C["texto"], anchor="w",
            ).pack(side="left")

            def eliminar_skill(n=nombre, info=info):
                try:
                    ruta = info.get("path", "")
                    if os.path.basename(ruta).lower() == "main.py":
                        # Skill de carpeta (installed/<nombre>/): borrar la
                        # carpeta entera, no solo main.py.
                        shutil.rmtree(os.path.dirname(ruta))
                    elif ruta and os.path.isfile(ruta):
                        os.remove(ruta)
                    recargar_skills_motor()
                    refrescar_skills()
                except Exception as e:
                    app.estado(t_fmt("Error borrando skill: {}", e), C["error"])

            if not info.get("_builtin"):
                crear_boton_animado(
                    header, text="🗑", width=28, height=28, corner_radius=RADIUS["sm"],
                    fg_color=C["danger"], hover_color=C["danger_hover"],
                    font=TYPOGRAPHY["button_sm"], text_color=C["texto"],
                    command=eliminar_skill,
                ).pack(side="right", padx=SPACING["xs"])

            # Descripción
            desc = info.get("description", "")
            if desc:
                ctk.CTkLabel(
                    marco, text=desc,
                    font=TYPOGRAPHY["body_sm"], text_color=C["tenue"], anchor="w",
                    wraplength=550, justify="left"
                ).pack(anchor="w", padx=SPACING["md"], pady=(0, SPACING["xs"]))

            # Mostrar path del archivo
            ctk.CTkLabel(
                marco, text=f"📄 {info['path']}",
                font=TYPOGRAPHY["mono_sm"], text_color=C["tenue"], anchor="w",
            ).pack(anchor="w", padx=SPACING["md"], pady=(0, SPACING["md"]))

    # Botón para recargar skills
    btn_refresh = crear_boton_animado(
        frame_skills_container, text=t("Actualizar"), width=100, height=32,
        fg_color=C["borde"], hover_color=C["hover"],
        font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
        command=refrescar_skills,
    )
    btn_refresh.pack(anchor="e", padx=SPACING["sm"], pady=SPACING["md"])

    # Formulario para añadir nueva skill
    _section_header(main_scroll, "➕", t("Añadir nueva skill"))

    frame_nueva_skill = ctk.CTkFrame(main_scroll, fg_color=C["card"], corner_radius=RADIUS["md"])
    frame_nueva_skill.pack(fill="x", pady=(0, SPACING["lg"]))

    inner_skill = ctk.CTkFrame(frame_nueva_skill, fg_color="transparent")
    inner_skill.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])

    nombre_skill = ctk.CTkEntry(
        inner_skill, placeholder_text=t("Nombre de la skill"),
        fg_color=C["input"], border_color=C["borde"], border_width=1,
        text_color=C["texto"], font=TYPOGRAPHY["body"],
        height=36, corner_radius=RADIUS["sm"]
    )
    nombre_skill.pack(side="left", fill="x", expand=True, padx=(0, SPACING["sm"]))

    descripcion_skill = ctk.CTkEntry(
        inner_skill, placeholder_text=t("Descripción (opcional)"),
        fg_color=C["input"], border_color=C["borde"], border_width=1,
        text_color=C["texto"], font=TYPOGRAPHY["body"],
        height=36, corner_radius=RADIUS["sm"]
    )
    descripcion_skill.pack(side="left", fill="x", expand=True, padx=(SPACING["sm"], 0))

    def guardar_nueva_skill():
        nombre = nombre_skill.get().strip()
        descripcion = descripcion_skill.get().strip()
        if not nombre:
            app.estado(t("Escribe un nombre para la skill"), C["aviso"])
            return

        # Crear archivo .md en la carpeta skills del usuario (escribible
        # incluso con la app empaquetada en Program Files).
        os.makedirs(SKILLS_USUARIO_DIR, exist_ok=True)
        ruta_skill = os.path.join(SKILLS_USUARIO_DIR, f"{nombre}.md")
        if os.path.exists(ruta_skill):
            app.estado(t_fmt("La skill '{}' ya existe", nombre), C["error"])
            return

        contenido = f"---\nname: {nombre}\ndescription: {descripcion}\n---\n\n"
        try:
            with open(ruta_skill, "w", encoding="utf-8") as f:
                f.write(contenido)
        except Exception as e:
            app.estado(t_fmt("Error guardando skill: {}", e), C["error"])
            return

        app.estado(t_fmt("Skill '{}' creada ✓", nombre), C["verde"])
        recargar_skills_motor()
        refrescar_skills()
        nombre_skill.delete(0, "end")
        descripcion_skill.delete(0, "end")

    crear_boton_animado(
        inner_skill, text=t("Guardar"), width=90, height=36,
        fg_color=C["accent"], hover_color=C["accent_hover"],
        font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
        text_color=C["bg"], command=guardar_nueva_skill,
    ).pack(side="left", padx=(SPACING["sm"], 0))

    # ============================================================
    # SECCIÓN 4: VISUALES
    # ============================================================
    _section_header(main_scroll, "🎨", t("Visuales"))

    frame_visuales = ctk.CTkFrame(main_scroll, fg_color=C["card"], corner_radius=RADIUS["md"])
    frame_visuales.pack(fill="x", pady=(0, SPACING["lg"]))

    inner_visuales = ctk.CTkFrame(frame_visuales, fg_color="transparent")
    inner_visuales.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])

    # Animaciones
    animaciones_var = ctk.BooleanVar(value=CFG.get("animaciones_activas", True))

    def cambiar_animaciones():
        CFG["animaciones_activas"] = animaciones_var.get()
        guardar_config(CFG)

    ctk.CTkSwitch(
        inner_visuales, text=t("Activar animaciones"), variable=animaciones_var,
        font=TYPOGRAPHY["body"], text_color=C["texto"],
        progress_color=C["cyan"], button_color=C["borde"],
        button_hover_color=C["hover"], command=cambiar_animaciones,
    ).pack(anchor="w", padx=SPACING["sm"], pady=(SPACING["md"], SPACING["xs"]))

    ctk.CTkLabel(
        inner_visuales, text=t("Desactiva las transiciones y efectos visuales para mejor rendimiento"),
        font=TYPOGRAPHY["body_sm"], text_color=C["tenue"], anchor="w", wraplength=550, justify="left"
    ).pack(anchor="w", padx=SPACING["sm"], pady=(0, SPACING["md"]))

    # Modo compacto
    compacto_var = ctk.BooleanVar(value=CFG.get("modo_compacto", False))

    def cambiar_compacto():
        CFG["modo_compacto"] = compacto_var.get()
        guardar_config(CFG)
        # Aplicar cambios inmediatamente
        app.aplicar_estilo_compacto()

    ctk.CTkSwitch(
        inner_visuales, text=t("Modo compacto"), variable=compacto_var,
        font=TYPOGRAPHY["body"], text_color=C["texto"],
        progress_color=C["cyan"], button_color=C["borde"],
        button_hover_color=C["hover"], command=cambiar_compacto,
    ).pack(anchor="w", padx=SPACING["sm"], pady=(SPACING["md"], SPACING["xs"]))

    ctk.CTkLabel(
        inner_visuales, text=t("Reduce el espaciado y tamaño de elementos"),
        font=TYPOGRAPHY["body_sm"], text_color=C["tenue"], anchor="w", wraplength=550, justify="left"
    ).pack(anchor="w", padx=SPACING["sm"], pady=(0, SPACING["md"]))

    # ============================================================
    # SECCIÓN 5: TELEMETRÍA
    # ============================================================
    _section_header(main_scroll, "📊", t("Telemetría"))

    frame_telemetria = ctk.CTkFrame(main_scroll, fg_color=C["card"], corner_radius=RADIUS["md"])
    frame_telemetria.pack(fill="x", pady=(0, SPACING["lg"]))

    inner_telemetria = ctk.CTkFrame(frame_telemetria, fg_color="transparent")
    inner_telemetria.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])

    if telemetry.configurada():
        tel = ctk.BooleanVar(value=telemetry.activa())
        ctk.CTkSwitch(
            inner_telemetria, text=t("Compartir estadísticas anónimas de uso"), variable=tel,
            font=TYPOGRAPHY["body"], text_color=C["texto"],
            progress_color=C["cyan"], button_color=C["borde"],
            button_hover_color=C["hover"], command=lambda: telemetry.activar(tel.get()),
        ).pack(anchor="w", padx=SPACING["sm"], pady=(SPACING["md"], SPACING["xs"]))
        ctk.CTkLabel(
            inner_telemetria, justify="left", wraplength=550, font=TYPOGRAPHY["body_sm"], text_color=C["tenue"],
            text=t("Solo cuenta qué proveedor usas, si funcionó y qué tipo de error ocurrió. "
                  "Nunca envía tus mensajes, archivos, rutas, comandos ni API keys."),
        ).pack(anchor="w", padx=SPACING["sm"], pady=(0, SPACING["md"]))
    else:
        ctk.CTkLabel(
            inner_telemetria, text=t("Telemetría no configurada"),
            font=TYPOGRAPHY["body"], text_color=C["tenue"],
        ).pack(anchor="w", padx=SPACING["sm"], pady=SPACING["md"])

    # ============================================================
    # SECCIÓN 6: LOGS Y REPORTES
    # ============================================================
    _section_header(main_scroll, "📋", t("Logs y Reportes"))

    frame_logs = ctk.CTkFrame(main_scroll, fg_color=C["card"], corner_radius=RADIUS["md"])
    frame_logs.pack(fill="x", pady=(0, SPACING["lg"]))

    inner_logs = ctk.CTkFrame(frame_logs, fg_color="transparent")
    inner_logs.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])

    def abrir_logs():
        """Abre ventana para ver logs y reportes de errores."""
        win_logs = ctk.CTkToplevel(win)
        win_logs.title(t("Logs y Reportes"))
        win_logs.geometry("800x600")
        win_logs.configure(fg_color=C["bg"])
        _poner_al_frente(win_logs, win)

        ctk.CTkLabel(
            win_logs, text=t("📋 Logs y Crash Reports"), font=TYPOGRAPHY["h2"], text_color=C["cyan"],
        ).pack(anchor="w", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING["sm"]))

        # Toolbar
        toolbar = ctk.CTkFrame(win_logs, fg_color="transparent")
        toolbar.pack(fill="x", padx=SPACING["lg"], pady=(0, SPACING["md"]))

        # Lista de archivos de log
        log_dir = friday_logging.obtener_logger().log_dir
        log_files = []
        try:
            if log_dir.exists():
                for f in sorted(log_dir.glob("*.log*"), reverse=True):
                    stat = f.stat()
                    size_mb = stat.st_size / (1024 * 1024)
                    log_files.append({
                        "name": f.name,
                        "path": f,
                        "size": f"{size_mb:.1f} MB" if size_mb >= 1 else f"{stat.st_size / 1024:.1f} KB",
                        "mtime": __import__("datetime").datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M")
                    })
        except Exception:
            pass

        lista = ctk.CTkScrollableFrame(win_logs, fg_color=C["panel"], border_color=C["borde"], border_width=1)
        lista.pack(fill="both", expand=True, padx=SPACING["md"], pady=(0, SPACING["md"]))

        if not log_files:
            ctk.CTkLabel(lista, text=t("No hay archivos de log todavía."), font=TYPOGRAPHY["body"],
                         text_color=C["tenue"]).pack(anchor="w", padx=SPACING["md"], pady=SPACING["md"])
        else:
            # Headers
            header = ctk.CTkFrame(lista, fg_color=C["input"])
            header.pack(fill="x", padx=SPACING["sm"], pady=SPACING["xs"])
            ctk.CTkLabel(header, text="Archivo", font=TYPOGRAPHY["body_sm"], width=200, anchor="w").pack(side="left", padx=SPACING["md"])
            ctk.CTkLabel(header, text="Tamaño", font=TYPOGRAPHY["body_sm"], width=80, anchor="w").pack(side="left")
            ctk.CTkLabel(header, text="Fecha", font=TYPOGRAPHY["body_sm"], width=140, anchor="w").pack(side="left")

            def ver_log(archivo):
                """Abre el log en una ventana de texto."""
                ver_win = ctk.CTkToplevel(win_logs)
                ver_win.title(f"Log: {archivo['name']}")
                ver_win.geometry("900x600")
                ver_win.configure(fg_color=C["bg"])
                _poner_al_frente(ver_win, win_logs)

                tb = ctk.CTkTextbox(ver_win, font=TYPOGRAPHY["mono_sm"], fg_color=C["input"], text_color=C["texto"])
                tb.pack(fill="both", expand=True, padx=SPACING["md"], pady=SPACING["md"])

                contenido = ""
                try:
                    with open(archivo["path"], "r", encoding="utf-8", errors="ignore") as f:
                        contenido = f.read()
                    tb.insert("1.0", contenido)
                except Exception as e:
                    tb.insert("1.0", f"Error leyendo log: {e}")
                tb.configure(state="disabled")

                crear_boton_animado(
                    ver_win, text=t("Copiar todo"), width=120, height=32,
                    fg_color=C["borde"], hover_color=C["hover"],
                    font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                    command=lambda: (pyperclip.copy(contenido), app.estado(t("Log copiado al portapapeles ✓"), C["verde"]))
                ).pack(side="right", padx=SPACING["lg"], pady=SPACING["md"])

            for lf in log_files:
                fila = ctk.CTkFrame(lista, fg_color="transparent")
                fila.pack(fill="x", padx=SPACING["sm"], pady=SPACING["xs"])
                ctk.CTkLabel(fila, text=lf["name"], font=TYPOGRAPHY["body_sm"], width=200, anchor="w").pack(side="left", padx=SPACING["md"])
                ctk.CTkLabel(fila, text=lf["size"], font=TYPOGRAPHY["body_sm"], width=80, anchor="w").pack(side="left")
                ctk.CTkLabel(fila, text=lf["mtime"], font=TYPOGRAPHY["body_sm"], width=140, anchor="w").pack(side="left")
                crear_boton_animado(fila, text=t("Ver"), width=60, height=28,
                          fg_color=C["borde"], hover_color=C["hover"],
                          font=TYPOGRAPHY["button_sm"], corner_radius=RADIUS["sm"],
                          command=lambda lf=lf: ver_log(lf)).pack(side="right", padx=SPACING["md"])

        # Botones de acción
        acciones = ctk.CTkFrame(win_logs, fg_color="transparent")
        acciones.pack(fill="x", padx=SPACING["lg"], pady=(0, SPACING["lg"]))

        def abrir_carpeta_logs():
            """Abre la carpeta de logs en el explorador."""
            try:
                os.startfile(log_dir)
            except Exception:
                pass

        def limpiar_logs():
            """Elimina todos los archivos de log."""
            try:
                for f in log_dir.glob("*.log*"):
                    f.unlink()
                app.estado(t("Logs eliminados."), C["verde"])
                win_logs.destroy()
                abrir_logs()
            except Exception as e:
                app.estado(t_fmt("Error limpiando logs: {}", e), C["error"])

        crear_boton_animado(acciones, text=t("📂 Abrir carpeta"), width=140, height=32,
                  fg_color=C["borde"], hover_color=C["hover"],
                  font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                  command=abrir_carpeta_logs).pack(side="left")
        crear_boton_animado(acciones, text=t("🗑 Limpiar logs"), width=130, height=32,
                  fg_color=C["danger"], hover_color=C["danger_hover"],
                  font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                  text_color=C["texto"], command=limpiar_logs).pack(side="right")
        crear_boton_animado(acciones, text=t("Cerrar"), width=100, height=32,
                  fg_color=C["borde"], hover_color=C["hover"],
                  font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                  command=win_logs.destroy).pack(side="right", padx=SPACING["md"])

    # Botones en la sección de logs
    btn_logs_frame = ctk.CTkFrame(inner_logs, fg_color="transparent")
    btn_logs_frame.pack(fill="x")
    crear_boton_animado(btn_logs_frame, text=t("📋 Ver Logs"), width=120, height=32,
              fg_color=C["borde"], hover_color=C["hover"],
              font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
              command=abrir_logs).pack(side="left")

    # ============================================================
    # SECCIÓN 7: INFORMACIÓN DEL SISTEMA
    # ============================================================
    _section_header(main_scroll, "ℹ️", t("Información del sistema"))

    frame_info = ctk.CTkFrame(main_scroll, fg_color=C["card"], corner_radius=RADIUS["md"])
    frame_info.pack(fill="x", pady=(0, SPACING["lg"]))

    inner_info = ctk.CTkFrame(frame_info, fg_color="transparent")
    inner_info.pack(fill="x", padx=SPACING["md"], pady=SPACING["md"])

    # Obtener WORKDIR
    try:
        from core.tools import WORKDIR
    except ImportError:
        WORKDIR = "—"

    # Contar skills
    skills_count = len(cargar_skills())
    _info_row(inner_info, "📚", t_fmt("Skills cargadas: {}", skills_count))
    _info_row(inner_info, "🌐", t_fmt("Idioma actual: {}", CFG.get('idioma', 'Español')))
    _info_row(inner_info, "🔌", t_fmt("Proveedores disponibles: {}", len(providers.ids())))
    _info_row(inner_info, "📁", t_fmt("Carpeta de trabajo: {}", WORKDIR))

    # Botón cerrar
    crear_boton_animado(
        main_scroll, text=t("Cerrar"), width=100, height=36,
        fg_color=C["borde"], hover_color=C["hover"],
        font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
        command=win.destroy,
    ).pack(anchor="e", pady=SPACING["md"])

    # Cargar skills inicialmente
    refrescar_skills()

    win.protocol("WM_DELETE_WINDOW", win.destroy)


def preguntar_telemetria(app, despues=None):
    """Diálogo de primera vez. Por defecto NO se activa nada."""
    win = ctk.CTkToplevel(app)
    win.title(t("Ayúdanos a mejorar FRIDAY"))
    win.geometry("520x300")
    win.configure(fg_color=C["bg"])
    _poner_al_frente(win, app)

    def elegir(valor):
        telemetry.activar(valor)
        win.destroy()
        if despues:
            despues()

    ctk.CTkLabel(win, text=t("¿Compartir estadísticas anónimas?"), font=TYPOGRAPHY["h2"],
                 text_color=C["cyan"]).pack(anchor="w", padx=SPACING["xl"], pady=(SPACING["xl"], SPACING["md"]))
    ctk.CTkLabel(
        win, justify="left", wraplength=470, font=TYPOGRAPHY["body"], text_color=C["texto"],
        text=t("Nos ayuda a saber qué proveedores funcionan y qué errores se repiten.\n\n"
              "• Se envía: un ID aleatorio, versión de la app y de Windows, qué proveedor "
              "usaste, si funcionó y el tipo de error.\n"
              "• Nunca se envía: tus mensajes, archivos, rutas, comandos ni tus API keys.\n\n"
              "Puedes cambiarlo cuando quieras en «⚙ Ajustes»."),
    ).pack(anchor="w", padx=SPACING["xl"])
    fila = ctk.CTkFrame(win, fg_color="transparent")
    fila.pack(side="bottom", pady=SPACING["xl"])
    crear_boton_animado(fila, text=t("No, gracias"), width=130, height=36,
                  fg_color=C["borde"], hover_color=C["hover"],
                  font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                  command=lambda: elegir(False)).pack(side="left", padx=SPACING["sm"])
    crear_boton_animado(fila, text=t("Sí, ayudar"), width=130, height=36,
                  fg_color=C["accent"], hover_color=C["accent_hover"],
                  font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                  text_color=C["bg"], command=lambda: elegir(True)).pack(side="left", padx=SPACING["sm"])
    win.protocol("WM_DELETE_WINDOW", lambda: elegir(False))
    return win