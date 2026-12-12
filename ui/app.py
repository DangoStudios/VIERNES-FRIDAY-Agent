import os
import json
import re
import threading
import time
import math
from typing import Callable, Optional

# Inicializar sistema de logging y reporte de errores
from core.logging import inicializar_logging, configurar_manejador_errores
from core.paths import datos_dir
inicializar_logging(os.path.join(datos_dir(), "logs"))
configurar_manejador_errores()

import customtkinter as ctk
from tkinter import filedialog, messagebox
from tkinterdnd2 import DND_FILES, TkinterDnD
import pyperclip

from core.agent import MotorAgente, Detenido
from core.tools import (
    WORKDIR, set_workdir, _ruta, _es_binario, CLAVE_RESUMEN, SEGURAS, RE_PELIGROSO,
)
from core.skills import SKILLS_DIR  # noqa: F401
from core.agent import SKILLS
from core import chats, providers, telemetry, mcp
from ui.ajustes import abrir_ajustes, crear_boton_animado, preguntar_telemetria
from core.i18n import t, t_fmt, registrar_cambio_idioma, es_ingles
from core.config import CFG, guardar_config, cargar_config

C = {
    # Main surfaces
    "bg": "#0a0e17",        # Deep dark background
    "panel": "#0d1421",     # Panel/card background
    "input": "#141b2d",     # Input field background
    "borde": "#1e2a3f",     # Border color
    "borde_focus": "#00d4ff",  # Focus border

    # Brand colors
    "cyan": "#00d4ff",      # Primary accent
    "cyan_dim": "#0096c7",  # Dimmed cyan
    "verde": "#00ff9d",     # Success/green
    "verde_dim": "#00cc7d", # Dimmed green

    # Text colors
    "texto": "#e0e6f0",     # Primary text
    "texto_secundario": "#a0aec0",  # Secondary text
    "tenue": "#5a6577",     # Muted text

    # Semantic colors
    "usuario": "#7aa2ff",   # User messages
    "debate": "#b794f6",    # Debate/purple
    "error": "#ff6b6b",     # Error/red
    "aviso": "#ffb454",     # Warning/amber
    "info": "#00d4ff",      # Info/cyan

    # Interactive states
    "hover": "#2a3a55",     # Hover state
    "active": "#3a4a65",    # Active/pressed state
    "card": "#111827",      # Card background
    "accent": "#00b4d8",    # Accent buttons
    "accent_hover": "#0096c7",  # Accent hover
    "danger": "#c0392b",    # Danger buttons
    "danger_hover": "#a93226",  # Danger hover
    "success": "#00ff9d",   # Success

    # Layout
    "shadow": "#000000",    # Shadow (for future use)
    "divider": "#1e2a3f",   # Divider lines
}


# ============================================================
# ANIMATION ENGINE - Easing functions and animation manager
# ============================================================

class Easing:
    """Easing functions for smooth animations."""
    @staticmethod
    def ease_out_cubic(t: float) -> float:
        return 1 - pow(1 - t, 3)

    @staticmethod
    def ease_out_quart(t: float) -> float:
        return 1 - pow(1 - t, 4)

    @staticmethod
    def ease_out_expo(t: float) -> float:
        return 1 - pow(2, -10 * t) if t < 1 else 1

    @staticmethod
    def ease_in_out_cubic(t: float) -> float:
        return 4 * t * t * t if t < 0.5 else 1 - pow(-2 * t + 2, 3) / 2

    @staticmethod
    def ease_out_back(t: float) -> float:
        c1 = 1.70158
        c3 = c1 + 1
        return 1 + c3 * pow(t - 1, 3) + c1 * pow(t - 1, 2)

    @staticmethod
    def ease_out_elastic(t: float) -> float:
        if t == 0:
            return 0
        if t == 1:
            return 1
        c4 = (2 * math.pi) / 3
        return pow(2, -10 * t) * math.sin((t * 10 - 0.75) * c4) + 1


class Animator:
    """High-performance animation manager using widget.after()."""

    def __init__(self):
        self._animations: dict[int, dict] = {}
        self._next_id = 0
        self._running = False

    def animate(
        self,
        widget,
        duration_ms: int,
        getter: Callable[[], float],
        setter: Callable[[float], None],
        easing=Easing.ease_out_cubic,
        on_complete: Optional[Callable] = None,
    ) -> int:
        """Start an animation.

        Args:
            widget: Widget to use for scheduling (uses its after())
            duration_ms: Animation duration in milliseconds
            getter: Function returning start value
            setter: Function to set animated value
            easing: Easing function
            on_complete: Callback when animation finishes
        Returns:
            Animation ID (for cancellation)
        """
        if not self._animaciones_activas():
            return -1

        start_value = getter()
        start_time = time.time()
        anim_id = self._next_id
        self._next_id += 1

        def step():
            if anim_id not in self._animations:
                return
            elapsed = (time.time() - start_time) * 1000
            progress = min(elapsed / duration_ms, 1.0)
            eased = easing(progress)
            # Correct animation formula: value = start + (end - start) * eased
            # For fade in (0->1): end = 1.0; for fade out (1->0): end = 0.0
            end_value = 1.0 if start_value < 1.0 else 0.0
            value = start_value + (end_value - start_value) * eased
            setter(value)
            if progress < 1.0:
                self._animations[anim_id]["after_id"] = widget.after(16, step)
            else:
                self._animations.pop(anim_id, None)
                if on_complete:
                    on_complete()

        self._animations[anim_id] = {"widget": widget, "after_id": None}
        widget.after(0, step)
        return anim_id

    def cancel(self, anim_id: int):
        """Cancel an animation by ID."""
        if anim_id in self._animations:
            anim = self._animations.pop(anim_id)
            if anim["after_id"]:
                try:
                    anim["widget"].after_cancel(anim["after_id"])
                except Exception:
                    pass

    def cancel_all(self, widget):
        """Cancel all animations for a widget."""
        to_cancel = [
            aid for aid, anim in self._animations.items()
            if anim["widget"] == widget
        ]
        for aid in to_cancel:
            self.cancel(aid)

    def _animaciones_activas(self) -> bool:
        """Check if animations are enabled in config."""
        return CFG.get("animaciones_activas", True)


# Global animator instance
animator = Animator()


def animar_entrada(widget, duracion=300, direccion="abajo", callback=None):
    """Animate widget entry (fade + slide)."""
    if not CFG.get("animaciones_activas", True):
        if callback:
            callback()
        return

    widget.update_idletasks()
    h = widget.winfo_reqheight() or 100
    w = widget.winfo_reqwidth() or 200

    if direccion == "abajo":
        start_y = -h - 20
    elif direccion == "arriba":
        start_y = h + 20
    elif direccion == "izquierda":
        start_x = -w - 20
        widget.place(x=start_x, y=widget.winfo_y())
        def set_x(v):
            widget.place(x=int(start_x + (0 - start_x) * v))
        animator.animate(widget, duracion, lambda: 0.0, set_x, Easing.ease_out_cubic, callback)
        return
    elif direccion == "derecha":
        start_x = w + 20
        widget.place(x=start_x, y=widget.winfo_y())
        def set_x(v):
            widget.place(x=int(start_x + (0 - start_x) * v))
        animator.animate(widget, duracion, lambda: 0.0, set_x, Easing.ease_out_cubic, callback)
        return
    else:
        if callback:
            callback()
        return

    widget.place(y=start_y, x=widget.winfo_x())

    def set_y(v):
        widget.place(y=int(start_y + (0 - start_y) * v))

    animator.animate(widget, duracion, lambda: 0.0, set_y, Easing.ease_out_cubic, callback)


def animar_salida(widget, duracion=200, direccion="abajo", callback=None):
    """Animate widget exit (fade + slide)."""
    if not CFG.get("animaciones_activas", True):
        if callback:
            callback()
        return

    widget.update_idletasks()
    h = widget.winfo_height() or 100
    w = widget.winfo_width() or 200
    start_y = widget.winfo_y()
    start_x = widget.winfo_x()

    if direccion == "abajo":
        end_y = start_y + h + 20
        def set_y(v):
            widget.place(y=int(start_y + (end_y - start_y) * v))
        animator.animate(widget, duracion, lambda: 0.0, set_y, Easing.ease_in_out_cubic, callback)
    elif direccion == "arriba":
        end_y = start_y - h - 20
        def set_y(v):
            widget.place(y=int(start_y + (end_y - start_y) * v))
        animator.animate(widget, duracion, lambda: 0.0, set_y, Easing.ease_in_out_cubic, callback)
    elif direccion == "izquierda":
        end_x = -w - 20
        def set_x(v):
            widget.place(x=int(start_x + (end_x - start_x) * v))
        animator.animate(widget, duracion, lambda: 0.0, set_x, Easing.ease_in_out_cubic, callback)
    elif direccion == "derecha":
        end_x = w + 20
        def set_x(v):
            widget.place(x=int(start_x + (end_x - start_x) * v))
        animator.animate(widget, duracion, lambda: 0.0, set_x, Easing.ease_in_out_cubic, callback)
    else:
        if callback:
            callback()


def animar_pulso(widget, escalar=1.05, duracion=150):
    """Pulse animation on click/hover."""
    if not CFG.get("animaciones_activas", True):
        return
    # CustomTkinter doesn't support transform, so we simulate with padding
    pass


def animar_mensaje_entrada(widget, duracion=250):
    """Animate a chat message entry with fade-in effect on the last inserted text."""
    if not CFG.get("animaciones_activas", True):
        return

    widget.update_idletasks()
    tb = widget._textbox

    # Get the range of the last inserted text (from end-1c linestart to end)
    # We'll tag the last paragraph and animate its color
    try:
        # Find the last line with content (excluding trailing newline)
        end_index = tb.index("end-1c")
        start_index = tb.index("end-1c linestart")

        # Create a unique tag for this animation
        tag_name = f"anim_fade_{id(widget)}_{time.time_ns()}"

        # Apply the tag to the last inserted line range
        tb.tag_add(tag_name, start_index, end_index)

        # Configure initial state (transparent/invisible)
        base_color = "#e0e6f0"  # Main text color
        tb.tag_configure(tag_name, foreground=base_color)

        pasos = 12
        step_duration = max(1, duracion // pasos)

        def fade_step(step=0):
            if step > pasos:
                # Clean up tag
                try:
                    tb.tag_delete(tag_name)
                except Exception:
                    pass
                return

            alpha = step / pasos
            # Interpolate from transparent (background) to full color
            # Background is #0a0e17, text is #e0e6f0
            bg_r, bg_g, bg_b = 0x0a, 0x0e, 0x17
            fg_r, fg_g, fg_b = 0xe0, 0xe6, 0xf0

            r = int(bg_r + (fg_r - bg_r) * alpha)
            g = int(bg_g + (fg_g - bg_g) * alpha)
            b = int(bg_b + (fg_b - bg_b) * alpha)

            color = f"#{r:02x}{g:02x}{b:02x}"

            try:
                tb.tag_configure(tag_name, foreground=color)
                widget.after(step_duration, lambda: fade_step(step + 1))
            except Exception:
                # Widget might be destroyed
                try:
                    tb.tag_delete(tag_name)
                except Exception:
                    pass

        fade_step(0)
    except Exception:
        # Silently fail if animation can't be applied
        pass


def animar_toggle(widget, mostrar: bool, duracion=250, callback=None):
    """Animate show/hide with slide + fade."""
    if not CFG.get("animaciones_activas", True):
        if mostrar:
            widget.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
        else:
            widget.pack_forget()
        if callback:
            callback()
        return

    if mostrar:
        widget.pack(fill="x", padx=SPACING["md"], pady=SPACING["sm"])
        animar_entrada(widget, duracion, "arriba", callback)
    else:
        animar_salida(widget, duracion, "abajo", lambda: (widget.pack_forget(), callback()) if callback else widget.pack_forget())


def animar_cambio_texto(label, nuevo_texto, duracion=150):
    """Cross-fade text change on label."""
    if not CFG.get("animaciones_activas", True):
        label.configure(text=nuevo_texto)
        return

    # Simple approach: quick fade out, change, fade in
    original_color = label.cget("text_color")
    pasos = 8

    def fade_out(step=0):
        if step >= pasos:
            label.configure(text=nuevo_texto)
            fade_in()
            return
        alpha = 1.0 - (step / pasos)
        r, g, b = int(original_color[1:3], 16), int(original_color[3:5], 16), int(original_color[5:7], 16)
        label.configure(text_color=f"#{int(r*alpha):02x}{int(g*alpha):02x}{int(b*alpha):02x}")
        label.after(16, lambda: fade_out(step + 1))

    def fade_in(step=0):
        if step >= pasos:
            label.configure(text_color=original_color)
            return
        alpha = step / pasos
        r, g, b = int(original_color[1:3], 16), int(original_color[3:5], 16), int(original_color[5:7], 16)
        label.configure(text_color=f"#{int(r*alpha):02x}{int(g*alpha):02x}{int(b*alpha):02x}")
        label.after(16, lambda: fade_in(step + 1))

    fade_out()


# ============================================================
# SPACING & TYPOGRAPHY (existing)
# ============================================================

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

def _atajos():
    """Atajos con su texto base en español (clave estable de traducción).

    Se traducen en el momento de dibujarlos y al cambiar de idioma; así el
    texto guardado no depende del idioma con el que arrancó la app.
    """
    return [
        ("💻 Estado PC", "Revisa el estado de mi PC (disco, RAM, CPU) y dame un resumen.", True),
        ("📋 Portapapeles", "Lee mi portapapeles y resúmelo.", True),
        ("🔎 Investigar", "Investiga en internet: ", False),
    ]

class Viernes(ctk.CTk, TkinterDnD.DnDWrapper):
    def __init__(self):
        super().__init__()
        self.TkdndVersion = TkinterDnD._require(self)
        self.title(t("VIERNES"))
        self.geometry("1200x820")
        self.minsize(900, 620)
        self.configure(fg_color=C["bg"])
        ctk.set_appearance_mode("dark")

        self.motor = MotorAgente(self)
        self.chat_actual = chats.nuevo()
        self.archivo_actual = None
        self.proveedor = ctk.StringVar(value="AUTO")
        self.ver_debate = ctk.BooleanVar(value=False)
        self.auto_var = ctk.BooleanVar(value=False)
        self.ocupado = False
        self.ultima_respuesta = ""
        self._perm_cb = None

        # Registrar callback para cambio de idioma reactivo
        registrar_cambio_idioma(self._actualizar_ui_idioma)

        self._header()
        self._cuerpo()
        self._barra()
        self.drop_target_register(DND_FILES)
        self.dnd_bind("<<Drop>>", self.soltar_archivo)

        msg = t_fmt("Listo. Skills: {}.", len(SKILLS))
        self.escribir_sistema(msg)

        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self.after(400, self._primer_arranque)

        # Preconectar servidores MCP en segundo plano (si hay configurados).
        threading.Thread(target=mcp.iniciar, name="mcp-warmup", daemon=True).start()

        # Relevos pendientes de otro agente: se avisan al arrancar.
        try:
            from core import handoff
            self.escribir_sistema(handoff.resumen())
        except Exception as e:
            self.escribir_sistema(t_fmt("Relevo no disponible: {}", e))

    def _abrir_panel_ajustes(self):
        """Panel de ajustes consolidado: proveedores, idioma, skills, visuales, telemetría y logs."""
        abrir_ajustes(self)

    def refrescar_proveedores(self):
        """Actualiza el selector de modo cuando cambian los proveedores activos."""
        valores = ["AUTO"] + providers.nombres_activos()
        self.seg.configure(values=valores)
        if self.proveedor.get() not in valores:
            self.proveedor.set("AUTO")

    def _primer_arranque(self):
        try:
            if providers.migrar_config_antigua():
                self.escribir_aviso(t("Tus API keys antiguas se movieron al almacén seguro de Windows."))
            self.refrescar_proveedores()
        except Exception as e:
            self.escribir_aviso(t_fmt("Ajustes: {}", e))

        def paso_telemetria():
            if telemetry.configurada() and not telemetry.decidido():
                preguntar_telemetria(self, despues=telemetry.iniciar)
            else:
                telemetry.iniciar()

        if not providers.participantes():
            self.escribir_sistema(t("Para empezar, pega tu API key en «⚙ Ajustes»."))
            abrir_ajustes(self)
        paso_telemetria()

    def _cerrar(self):
        try:
            telemetry.cerrar()
        except Exception:
            pass
        try:
            mcp.detener()
        except Exception:
            pass
        self.destroy()

    def aplicar_estilo_compacto(self):
        """Aplica o quita el modo compacto en toda la UI."""
        compacto = CFG.get("modo_compacto", False)

        # Ajustar espaciados y tamaños según modo
        if compacto:
            # Modo compacto: reducir padding, márgenes, alturas
            new_spacing = {"xs": 2, "sm": 4, "md": 8, "lg": 12, "xl": 16, "xxl": 24}
            new_radius = {"sm": 4, "md": 8, "lg": 10, "xl": 12, "pill": 999}
        else:
            # Modo normal
            new_spacing = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "xxl": 32}
            new_radius = {"sm": 6, "md": 10, "lg": 14, "xl": 18, "pill": 999}

        # Actualizar constantes globales (se usan en nuevos widgets)
        globals()["SPACING"].update(new_spacing)
        globals()["RADIUS"].update(new_radius)

        # Reconstruir UI principal para aplicar cambios
        self._reconstruir_ui_estilo()

    def _reconstruir_ui_estilo(self):
        """Reconstruye la UI principal aplicando el estilo actual."""
        # Guardar estado actual
        chat_anterior = self.chat_actual
        chat_actual_id = self.chat_actual["id"]
        proveedor_actual = self.proveedor.get()
        auto_actual = self.auto_var.get()
        ver_debate_actual = self.ver_debate.get()
        archivo_actual = self.archivo_actual
        ocupado = self.ocupado
        try:
            borrador = self.entrada.get("1.0", "end").rstrip("\n")
        except Exception:
            borrador = ""

        # Destruir solo los frames principales. No tocar CTkToplevel (por
        # ejemplo, la ventana de Ajustes que está ejecutando este cambio).
        for widget in self.winfo_children():
            if isinstance(widget, ctk.CTkToplevel):
                continue
            widget.destroy()

        # Reconstruir UI
        self._header()
        self._cuerpo()
        self._barra()

        # Restaurar estado
        self.proveedor.set(proveedor_actual)
        self.auto_var.set(auto_actual)
        self.ver_debate.set(ver_debate_actual)
        self.archivo_actual = archivo_actual
        self.ocupado = ocupado

        # Recargar chat actual. Si aún no se había guardado en disco (chat
        # nuevo sin mensajes), chats.cargar() devuelve None: conservamos el que
        # teníamos en memoria para no dejar self.chat_actual vacío.
        self.chat_actual = chats.cargar(chat_actual_id) or chat_anterior
        self.motor.cargar_historial(self.chat_actual.get("mensajes", []))
        self._limpiar_vista()
        for m in self.chat_actual.get("mensajes", []):
            if m.get("role") == "user":
                self.escribir_usuario(m.get("content", ""))
            else:
                self.escribir_ia(m.get("content", ""))
        if self.chat_actual.get("mensajes"):
            self.escribir_sistema(t_fmt("Chat «{}» reabierto.", self.chat_actual['titulo']))
        self.refrescar_lista_chats()

        # Devolver al usuario el texto que estaba escribiendo, si lo había.
        if borrador:
            self.entrada.insert("1.0", borrador)

        # Actualizar etiquetas
        if self.archivo_actual:
            self.lbl_archivo.configure(text=t_fmt("   ·   {}", os.path.basename(self.archivo_actual)), text_color=C["cyan"])
        else:
            self.lbl_archivo.configure(text=t("   ·   Sin archivo"), text_color=C["tenue"])
        self.lbl_cwd.configure(text=t_fmt("📁 {}", WORKDIR))

    def _actualizar_ui_idioma(self):
        """Actualiza todos los textos de la UI cuando cambia el idioma - actualiza en lugar de recrear."""
        # Actualizar título de la ventana
        self.title(t("VIERNES"))

        # Actualizar header
        self._actualizar_header_idioma()

        # Actualizar cuerpo (panel lateral, plan, chats)
        self._actualizar_cuerpo_idioma()

        # Actualizar barra inferior (chips, entrada, botones)
        self._actualizar_barra_idioma()

        # Actualizar lista de chats
        self.refrescar_lista_chats()

        # Actualizar estado
        if self.ocupado:
            self.estado(t("Esperando permiso..."))
        else:
            self.lbl_estado.configure(text="")

        self.refrescar_proveedores()

    def _actualizar_header_idioma(self):
        """Actualiza textos del header."""
        if hasattr(self, "lbl_titulo"):
            self.lbl_titulo.configure(text=t("VIERNES"))
        if hasattr(self, "lbl_agente"):
            self.lbl_agente.configure(text="● " + t("AGENTE"))
        if hasattr(self, "sw_auto"):
            self.sw_auto.configure(text=t("Auto-aprobar"))
        if hasattr(self, "sw_debate"):
            self.sw_debate.configure(text=t("Ver debate"))

    def _actualizar_cuerpo_idioma(self):
        """Actualiza textos del cuerpo central."""
        for widget in self.winfo_children():
            if isinstance(widget, ctk.CTkFrame) and widget != self.winfo_children()[0]:  # No el header
                self._actualizar_widgets_recursivo(widget)

        # Actualizar etiquetas específicas conocidas
        if hasattr(self, 'lbl_cwd'):
            self.lbl_cwd.configure(text=t_fmt("📁 {}", WORKDIR))
        if hasattr(self, 'lbl_archivo'):
            if self.archivo_actual:
                self.lbl_archivo.configure(text=t_fmt("   ·   {}", os.path.basename(self.archivo_actual)), text_color=C["cyan"])
            else:
                self.lbl_archivo.configure(text=t("   ·   Sin archivo"), text_color=C["tenue"])
        if hasattr(self, 'btn_enviar'):
            self.btn_enviar.configure(text=t("Detener") if self.ocupado else t("Enviar"))

    def _actualizar_barra_idioma(self):
        """Actualiza textos de la barra inferior (chips y botones)."""
        for btn, clave in getattr(self, "_botones_atajo", []):
            try:
                btn.configure(text=t(clave))
            except Exception:
                pass
        for attr, clave in (
            ("btn_nuevo_chat", "🧹 Nuevo chat"),
            ("btn_carpeta", "📁 Carpeta"),
            ("btn_ajustes", "⚙ Ajustes"),
            ("btn_archivo", "Archivo"),
            ("btn_copiar", "Copiar"),
        ):
            widget = getattr(self, attr, None)
            if widget is not None:
                try:
                    widget.configure(text=t(clave))
                except Exception:
                    pass
        if hasattr(self, "btn_enviar"):
            self.btn_enviar.configure(text=t("Detener") if self.ocupado else t("Enviar"))

    def _actualizar_widgets_recursivo(self, widget):
        """Actualiza recursivamente textos de labels y botones conocidos."""
        try:
            if isinstance(widget, ctk.CTkLabel):
                txt = widget.cget("text")
                if "PLAN" in txt:
                    widget.configure(text=t("PLAN"))
                elif "CHATS" in txt:
                    widget.configure(text=t("CHATS"))
                elif "Nuevo chat" in txt or "＋" in txt:
                    widget.configure(text=t("＋ Nuevo chat"))
            elif isinstance(widget, ctk.CTkButton):
                txt = widget.cget("text")
                if "Nuevo chat" in txt or "＋" in txt:
                    widget.configure(text=t("＋ Nuevo chat"))
        except Exception:
            pass

        for child in widget.winfo_children():
            self._actualizar_widgets_recursivo(child)

    def _restaurar_chat_despues_cambio_idioma(self):
        """Restaura el contenido del chat después de cambiar el idioma."""
        # Restaurar mensajes del chat actual
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")

        # Re-escribir todos los mensajes del historial con el nuevo idioma
        for m in self.chat_actual["mensajes"]:
            if m.get("role") == "user":
                self.escribir_usuario(m.get("content", ""))
            else:
                self.escribir_ia(m.get("content", ""))

        self.chat.configure(state="disabled")
        self.chat.see("end")

        # Restaurar plan actual (si hay uno en el motor)
        if hasattr(self.motor, 'acciones') and self.motor.acciones:
            # El plan se actualiza automáticamente via actualizar_plan cuando se usan herramientas
            pass

        # Restaurar etiqueta de archivo adjunto
        if self.archivo_actual:
            self.lbl_archivo.configure(
                text=t_fmt("   ·   {}", os.path.basename(self.archivo_actual)),
                text_color=C["cyan"]
            )
        else:
            self.lbl_archivo.configure(text=t("   ·   Sin archivo"), text_color=C["tenue"])

        # Restaurar carpeta de trabajo
        self.lbl_cwd.configure(text=t_fmt("📁 {}", WORKDIR))

        # Refrescar lista de chats para actualizar textos
        self.refrescar_lista_chats()

    def _header(self):
        h = ctk.CTkFrame(self, fg_color=C["panel"], height=64, corner_radius=0)
        h.pack(fill="x")
        h.pack_propagate(False)

        # Left: App title and status
        left_frame = ctk.CTkFrame(h, fg_color="transparent")
        left_frame.pack(side="left", padx=(SPACING["lg"], 0), pady=SPACING["sm"])
        self.lbl_titulo = ctk.CTkLabel(left_frame, text=t("VIERNES"), font=TYPOGRAPHY["h2"],
                     text_color=C["cyan"])
        self.lbl_titulo.pack(side="left")
        self.lbl_agente = ctk.CTkLabel(left_frame, text="● " + t("AGENTE"), font=TYPOGRAPHY["body_sm"],
                     text_color=C["verde"])
        self.lbl_agente.pack(side="left", padx=(SPACING["sm"], 0))

        # Right: Controls
        right_frame = ctk.CTkFrame(h, fg_color="transparent")
        right_frame.pack(side="right", padx=(0, SPACING["lg"]), pady=SPACING["sm"])

        self.sw_auto = ctk.CTkSwitch(right_frame, text=t("Auto-aprobar"), variable=self.auto_var, command=self._sync_auto,
                      font=TYPOGRAPHY["body"], text_color=C["texto_secundario"],
                      progress_color=C["aviso"], button_color=C["borde"],
                      button_hover_color=C["hover"])
        self.sw_auto.pack(side="right", padx=SPACING["md"])
        self.sw_debate = ctk.CTkSwitch(right_frame, text=t("Ver debate"), variable=self.ver_debate,
                      font=TYPOGRAPHY["body"], text_color=C["texto_secundario"],
                      progress_color=C["cyan"], button_color=C["borde"],
                      button_hover_color=C["hover"])
        self.sw_debate.pack(side="right", padx=SPACING["md"])
        self.seg = ctk.CTkSegmentedButton(
            right_frame, values=["AUTO"] + providers.nombres_activos(), variable=self.proveedor,
            font=TYPOGRAPHY["button"], fg_color=C["input"], selected_color=C["accent"],
            selected_hover_color=C["accent_hover"], unselected_color=C["input"],
            unselected_hover_color=C["borde"], text_color=C["texto"],
            corner_radius=RADIUS["md"], height=32,
        )
        self.seg.pack(side="right", padx=SPACING["md"])

    def _cuerpo(self):
        cuerpo = ctk.CTkFrame(self, fg_color="transparent")
        cuerpo.pack(fill="both", expand=True)

        # Right panel: PLAN
        panel = ctk.CTkFrame(cuerpo, width=280, fg_color=C["panel"], corner_radius=0)
        panel.pack(side="right", fill="y")
        panel.pack_propagate(False)

        # Plan header with icon
        plan_header = ctk.CTkFrame(panel, fg_color="transparent")
        plan_header.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING["sm"]))
        ctk.CTkLabel(plan_header, text="📋", font=TYPOGRAPHY["h3"]).pack(side="left")
        ctk.CTkLabel(plan_header, text=t("PLAN"), font=TYPOGRAPHY["h3"],
                     text_color=C["cyan"]).pack(side="left", padx=(SPACING["sm"], 0))

        self.plan_items = ctk.CTkScrollableFrame(panel, fg_color=C["card"], corner_radius=RADIUS["md"])
        self.plan_items.pack(fill="both", expand=True, padx=SPACING["md"], pady=(0, SPACING["md"]))
        self.actualizar_plan([], inmediato=True)

        # Left sidebar: CHATS
        lateral = ctk.CTkFrame(cuerpo, width=260, fg_color=C["panel"], corner_radius=0)
        lateral.pack(side="left", fill="y")
        lateral.pack_propagate(False)

        chat_header = ctk.CTkFrame(lateral, fg_color="transparent")
        chat_header.pack(fill="x", padx=SPACING["lg"], pady=(SPACING["lg"], SPACING["sm"]))
        ctk.CTkLabel(chat_header, text="💬", font=TYPOGRAPHY["h3"]).pack(side="left")
        ctk.CTkLabel(chat_header, text=t("CHATS"), font=TYPOGRAPHY["h3"],
                     text_color=C["cyan"]).pack(side="left", padx=(SPACING["sm"], 0))

        crear_boton_animado(lateral, text=t("＋ Nuevo chat"), height=36, fg_color=C["accent"],
                      hover_color=C["accent_hover"], text_color=C["bg"],
                      font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                      command=self.nuevo_chat).pack(fill="x", padx=SPACING["md"], pady=(0, SPACING["md"]))
        self.lista_chats = ctk.CTkScrollableFrame(lateral, fg_color=C["card"], corner_radius=RADIUS["md"])
        self.lista_chats.pack(fill="both", expand=True, padx=SPACING["md"], pady=(0, SPACING["md"]))

        # Center: Chat area
        chat_container = ctk.CTkFrame(cuerpo, fg_color=C["bg"], corner_radius=0)
        chat_container.pack(side="left", fill="both", expand=True, padx=(SPACING["sm"], SPACING["sm"]))

        self.chat = ctk.CTkTextbox(chat_container, font=TYPOGRAPHY["body"], fg_color=C["bg"],
                                   text_color=C["texto"], wrap="word", corner_radius=0,
                                   border_width=0)
        self.chat.pack(fill="both", expand=True, padx=SPACING["md"], pady=SPACING["md"])
        tb = self.chat._textbox
        for tag, kw in {
            "u_nombre": dict(foreground=C["usuario"], font=("Segoe UI Semibold", 11), spacing1=12),
            "v_nombre": dict(foreground=C["cyan"], font=("Segoe UI Semibold", 11), spacing1=12),
            "d_nombre": dict(foreground=C["debate"], font=("Segoe UI Semibold", 11), spacing1=8),
            "e_nombre": dict(foreground=C["error"], font=("Segoe UI Semibold", 11), spacing1=12),
            "u_texto": dict(foreground=C["texto"], lmargin1=14, lmargin2=14),
            "v_texto": dict(foreground=C["texto"], lmargin1=14, lmargin2=14),
            "s_texto": dict(foreground="#8a96ab", lmargin1=14, lmargin2=14),
            "d_texto": dict(foreground="#c9b8f0", lmargin1=14, lmargin2=14),
            "e_texto": dict(foreground="#ff9a9a", lmargin1=14, lmargin2=14),
            "pensando": dict(foreground="#7d8ba3", font=("Segoe UI", 12, "italic"), lmargin1=14, spacing1=6),
            "t_nombre": dict(foreground=C["aviso"], font=("Segoe UI Semibold", 11), lmargin1=14, spacing1=6),
            "t_arg": dict(foreground="#c0c8d8", font=TYPOGRAPHY["mono"]),
            "t_res": dict(foreground="#6b7a90", font=TYPOGRAPHY["mono"], lmargin1=28, lmargin2=28),
            "t_err": dict(foreground="#ff8a8a", font=TYPOGRAPHY["mono"], lmargin1=28, lmargin2=28),
            "meta": dict(foreground=C["tenue"], font=("Segoe UI", 10), lmargin1=14),
            "aviso": dict(foreground=C["aviso"], font=("Segoe UI", 10), lmargin1=14),
            "bold": dict(font=("Segoe UI Semibold", 13)),
            "h": dict(foreground=C["cyan"], font=("Segoe UI Semibold", 15), spacing1=6),
            "code_inline": dict(foreground="#ffd479", background=C["input"], font=TYPOGRAPHY["mono"]),
            "code_block": dict(foreground="#c9f0d6", background=C["panel"], font=TYPOGRAPHY["mono"],
                               lmargin1=22, lmargin2=22),
        }.items():
            tb.tag_configure(tag, **kw)
        self.chat.configure(state="disabled")
        self.refrescar_lista_chats()

    def _barra(self):
        self.barra = ctk.CTkProgressBar(self, mode="indeterminate", height=3,
                                        progress_color=C["cyan"], fg_color=C["bg"])
        self.barra.pack(fill="x")
        self.barra.set(0)

        info = ctk.CTkFrame(self, fg_color="transparent")
        info.pack(fill="x", padx=16, pady=(4, 0))
        self.lbl_cwd = ctk.CTkLabel(info, text=t_fmt("📁 {}", WORKDIR), font=("Segoe UI", 11),
                                    text_color="#8a96ab", anchor="w")
        self.lbl_cwd.pack(side="left")
        self.lbl_archivo = ctk.CTkLabel(info, text=t("   ·   Sin archivo"), font=("Segoe UI", 11),
                                        text_color=C["tenue"], anchor="w")
        self.lbl_archivo.pack(side="left")
        self.lbl_estado = ctk.CTkLabel(info, text="", font=("Segoe UI", 11),
                                       text_color=C["verde"], anchor="e")
        self.lbl_estado.pack(side="right")

        chips = ctk.CTkFrame(self, fg_color="transparent")
        chips.pack(fill="x", padx=12, pady=(2, 6))
        self._botones_atajo = []
        for clave, mensaje, directo in _atajos():
            btn = crear_boton_animado(
                chips, text=t(clave), height=26, width=10, corner_radius=13,
                font=("Segoe UI", 11), fg_color=C["input"], hover_color=C["borde"],
                text_color="#c0c8d8",
                command=lambda m=mensaje, d=directo: self.usar_atajo(t(m), d),
            )
            btn.pack(side="left", padx=4)
            self._botones_atajo.append((btn, clave))
        self.btn_nuevo_chat = crear_boton_animado(chips, text=t("🧹 Nuevo chat"), height=26, corner_radius=13, font=("Segoe UI", 11),
                      fg_color=C["input"], hover_color="#3a2230", text_color="#ff9a9a",
                      command=self.nuevo_chat)
        self.btn_nuevo_chat.pack(side="right", padx=4)
        self.btn_carpeta = crear_boton_animado(chips, text=t("📁 Carpeta"), height=26, corner_radius=13, font=("Segoe UI", 11),
                      fg_color=C["input"], hover_color=C["borde"], text_color="#c0c8d8",
                      command=self.elegir_carpeta)
        self.btn_carpeta.pack(side="right", padx=4)
        self.btn_ajustes = crear_boton_animado(chips, text=t("⚙ Ajustes"), height=26, corner_radius=13, font=("Segoe UI", 11),
                      fg_color=C["input"], hover_color=C["borde"], text_color="#c0c8d8",
                      command=self._abrir_panel_ajustes)
        self.btn_ajustes.pack(side="right", padx=4)


        bottom = ctk.CTkFrame(self, fg_color=C["panel"], height=84, corner_radius=0)
        bottom.pack(fill="x")
        bottom.pack_propagate(False)
        self.entrada = ctk.CTkTextbox(bottom, height=56, font=("Segoe UI", 13), wrap="word",
                                      fg_color=C["input"], border_color=C["borde"],
                                      border_width=1, text_color=C["texto"])
        self.entrada.pack(side="left", fill="x", expand=True, padx=(14, 8), pady=14)
        self.entrada.bind("<Return>", self._on_enter)

        col = ctk.CTkFrame(bottom, fg_color="transparent")
        col.pack(side="left", padx=(0, 14), pady=14)
        self.btn_enviar = crear_boton_animado(col, text=t("Enviar"), width=96, height=26, fg_color="#00b4d8",
                                              hover_color="#0096c7", command=self.enviar,
                                              font=TYPOGRAPHY["button"], corner_radius=RADIUS["md"],
                                              text_color=C["bg"])
        self.btn_enviar.grid(row=0, column=0, columnspan=3, pady=(0, 4))
        self.btn_archivo = crear_boton_animado(col, text=t("Archivo"), width=46, height=24, fg_color=C["borde"],
                            hover_color="#2a3a55", font=("Segoe UI", 11), corner_radius=RADIUS["sm"],
                            command=self.elegir_archivo)
        self.btn_archivo.grid(row=1, column=0, padx=(0, 4))
        self.btn_copiar = crear_boton_animado(col, text=t("Copiar"), width=46, height=24, fg_color=C["borde"],
                            hover_color="#2a3a55", font=("Segoe UI", 11), corner_radius=RADIUS["sm"],
                            command=self.copiar_ultima)
        self.btn_copiar.grid(row=1, column=1, padx=(0, 4))

    # ----- chat helpers -----
    def _escribir(self, fn):
        self.chat.configure(state="normal")
        fn()
        self.chat.configure(state="disabled")
        self.chat.see("end")

    def _render_md(self, texto, base):
        tb = self.chat._textbox
        for parte in re.split(r"(```.*?```)", texto, flags=re.S):
            if len(parte) >= 6 and parte.startswith("```") and parte.endswith("```"):
                cuerpo = parte[3:-3]
                if "\n" in cuerpo:
                    primera, resto = cuerpo.split("\n", 1)
                    if re.fullmatch(r"[\w+#.-]*", primera.strip()):
                        cuerpo = resto
                tb.insert("end", cuerpo.strip("\n") + "\n", ("code_block",))
                continue
            lineas = parte.split("\n")
            for i, linea in enumerate(lineas):
                m = re.match(r"^#{1,3}\s+(.*)", linea)
                if m:
                    tb.insert("end", m.group(1), (base, "h"))
                else:
                    linea = re.sub(r"^\s*[-*]\s+", "  • ", linea, count=1)
                    for tok in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", linea):
                        if not tok:
                            continue
                        if tok.startswith("**") and tok.endswith("**") and len(tok) > 4:
                            tb.insert("end", tok[2:-2], (base, "bold"))
                        elif tok.startswith("`") and tok.endswith("`") and len(tok) > 2:
                            tb.insert("end", tok[1:-1], (base, "code_inline"))
                        else:
                            tb.insert("end", tok, (base,))
                    if i < len(lineas) - 1:
                        tb.insert("end", "\n", (base,))

    def escribir_sistema(self, texto):
        def f():
            self.chat._textbox.insert("end", t("VIERNES") + "\n", ("v_nombre",))
            self.chat._textbox.insert("end", texto + "\n", ("s_texto",))
        self._escribir(f)
        animar_mensaje_entrada(self.chat)

    def escribir_usuario(self, texto):
        def f():
            self.chat._textbox.insert("end", t("Tú") + "\n", ("u_nombre",))
            self.chat._textbox.insert("end", texto + "\n", ("u_texto",))
        self._escribir(f)
        animar_mensaje_entrada(self.chat)

    def escribir_ia(self, texto, meta=""):
        def f():
            tb = self.chat._textbox
            tb.insert("end", "\n" + t("VIERNES") + "\n", ("v_nombre",))
            self._render_md(texto, "v_texto")
            tb.insert("end", "\n", ("v_texto",))
            if meta:
                tb.insert("end", t("└") + f" {meta}\n", ("meta",))
        self.ultima_respuesta = texto
        self._escribir(f)
        animar_mensaje_entrada(self.chat)

    def escribir_debate(self, titulo, texto):
        def f():
            self.chat._textbox.insert("end", t("⚖") + f" {titulo}\n", ("d_nombre",))
            self._render_md(texto, "d_texto")
            self.chat._textbox.insert("end", "\n", ("d_texto",))
        self.after(0, lambda: (self._escribir(f), animar_mensaje_entrada(self.chat)))

    def escribir_aviso(self, texto):
        # Puede llegar desde el hilo del agente: Tk solo se toca en el hilo
        # principal. Programar siempre con after() evita cuelgues aleatorios.
        def f():
            self._escribir(lambda: self.chat._textbox.insert(
                "end", t("⚠") + f" {texto}\n", ("aviso",)))
            animar_mensaje_entrada(self.chat)

        if threading.current_thread() is threading.main_thread():
            f()
        else:
            try:
                self.after(0, f)
            except RuntimeError:
                pass

    def escribir_error(self, texto):
        def f():
            self.chat._textbox.insert("end", t("Error") + "\n", ("e_nombre",))
            self.chat._textbox.insert("end", texto + "\n", ("e_texto",))
        self._escribir(f)
        animar_mensaje_entrada(self.chat)

    def estado(self, texto, color=None):
        def f():
            self.lbl_estado.configure(text=texto)
            if color:
                try:
                    self.lbl_estado.configure(text_color=color)
                except Exception:
                    pass
        self.after(0, f)

    def _resumen_args(self, nombre, args):
        if nombre == "todo_write":
            return t_fmt("{} tareas", len(args.get('tareas', [])))
        clave = CLAVE_RESUMEN.get(nombre)
        valor = str(args.get(clave, "")) if clave else ""
        valor = valor.strip().split("\n")[0]
        return valor[:160] + ("…" if len(valor) > 160 else "")

    def ui_pensando(self, texto):
        self.after(0, lambda: self._escribir(
            lambda: self.chat._textbox.insert("end", t("💭") + f" {texto}\n", ("pensando",))))

    def ui_llamada(self, nombre, args):
        resumen = self._resumen_args(nombre, args)

        def f():
            self.chat._textbox.insert("end", t("⚙") + f" {nombre}", ("t_nombre",))
            self.chat._textbox.insert("end", f"  {resumen}\n", ("t_arg",))
        self.after(0, lambda: self._escribir(f))

    def ui_resultado(self, texto):
        texto = str(texto).strip()
        lineas = texto.split("\n")
        vista = "\n".join(lineas[:8])
        if len(vista) > 700:
            vista = vista[:700] + "…"
        tag = "t_err" if texto.startswith((t("Error"), t("[código"), t("El usuario"))) else "t_res"
        salida = t("↳") + " " + vista.replace("\n", "\n   ")
        if len(lineas) > 8:
            salida += t_fmt("\n   … (+{} líneas)", len(lineas) - 8)
        self.after(0, lambda: self._escribir(
            lambda: self.chat._textbox.insert("end", salida + "\n", (tag,))))

    def actualizar_plan(self, tareas, inmediato=False):
        def f():
            for w in self.plan_items.winfo_children():
                w.destroy()
            if not tareas:
                ctk.CTkLabel(self.plan_items, text=t("Sin plan activo."), font=("Segoe UI", 11),
                             text_color=C["tenue"], anchor="w").pack(fill="x", padx=6, pady=4)
                return
            for tarea in tareas:
                icono, color = {"hecha": (t("☑"), C["verde"]), "en_progreso": (t("▶"), C["cyan"])}.get(
                    tarea.get("estado"), (t("☐"), "#8a96ab"))
                ctk.CTkLabel(self.plan_items, text=f"{icono} {tarea.get('tarea', '')}", wraplength=200,
                             anchor="w", text_color=color, font=("Segoe UI", 12)).pack(
                    fill="x", padx=6, pady=3, anchor="w")
        if inmediato:
            f()
        else:
            self.after(0, f)

    def _sync_auto(self):
        self.motor.auto_aprobar = self.auto_var.get()
        self.escribir_aviso(
            t("Auto-approve ON.") if self.motor.auto_aprobar else t("Auto-approve OFF.")
        )

    def pedir_permiso(self, nombre, args, peligroso):
        evento = threading.Event()
        res = {"d": "no"}
        if nombre == "powershell":
            detalle = t_fmt("Carpeta: {}\n\n{}", WORKDIR, args.get('comando', ''))
        elif nombre == "write_file":
            c = str(args.get("contenido", ""))[:1500]
            detalle = t_fmt("Archivo: {}\n\n{}", _ruta(args.get('ruta', '')), c)
        else:
            detalle = json.dumps(args, ensure_ascii=False, indent=2)[:1500]

        def mostrar():
            win = ctk.CTkToplevel(self)
            win.title(t("VIERNES · permiso"))
            win.geometry("660x400")
            win.configure(fg_color=C["panel"])

            def cerrar(d):
                if evento.is_set():
                    return
                res["d"] = d
                self._perm_cb = None
                try:
                    win.destroy()
                except Exception:
                    pass
                evento.set()

            self._perm_cb = cerrar
            win.protocol("WM_DELETE_WINDOW", lambda: cerrar("no"))
            ctk.CTkLabel(
                win,
                text=t_fmt("{} {}", t("⚠ Peligroso:") if peligroso else "", nombre),
                font=("Segoe UI Semibold", 15),
                text_color=C["error"] if peligroso else C["aviso"],
            ).pack(fill="x", padx=18, pady=(16, 6))
            caja = ctk.CTkTextbox(win, font=("Consolas", 12), fg_color=C["bg"], text_color=C["texto"])
            caja.pack(fill="both", expand=True, padx=18)
            caja.insert("1.0", detalle)
            caja.configure(state="disabled")
            fila = ctk.CTkFrame(win, fg_color="transparent")
            fila.pack(pady=14)
            ctk.CTkButton(fila, text=t("Permitir"), width=120, fg_color="#00b4d8",
                          command=lambda: cerrar("una")).pack(side="left", padx=6)
            if not peligroso:
                ctk.CTkButton(fila, text=t("Siempre"), width=100, fg_color=C["borde"],
                              command=lambda: cerrar("siempre")).pack(side="left", padx=6)
            ctk.CTkButton(fila, text=t("Denegar"), width=100, fg_color="#7a2a2a",
                          command=lambda: cerrar("no")).pack(side="left", padx=6)
            win.after(100, lambda: (win.lift(), win.focus_force()))

        self.after(0, mostrar)
        evento.wait()
        return res["d"]

    def autorizar(self, nombre, args):
        if nombre in SEGURAS:
            return True
        peligroso = bool(nombre == "powershell" and RE_PELIGROSO.search(str(args.get("comando", ""))))
        if not peligroso and (self.motor.auto_aprobar or nombre in self.motor.permitidos):
            return True
        self.estado(t("Esperando permiso..."))
        d = self.pedir_permiso(nombre, args, peligroso)
        if d == "siempre" and not peligroso:
            self.motor.permitidos.add(nombre)
        return d in ("una", "siempre")

    def _on_enter(self, event):
        if event.state & 0x1:
            return None
        if not self.ocupado:
            texto = self.entrada.get("1.0", "end").strip()
            if texto.startswith("/"):
                self.entrada.delete("1.0", "end")
                self._procesar_comando(texto)
            else:
                self.enviar()
        return "break"

    # ------------------------------------------------------- comandos "/"

    def _procesar_comando(self, texto: str):
        """Despacha comandos tipo Claude Code: /mcp, /skills, /estado..."""
        partes = texto[1:].strip().split(maxsplit=1)
        nombre = partes[0].lower() if partes else ""
        args = partes[1] if len(partes) > 1 else ""
        if nombre in ("", "help", "ayuda", "?"):
            self.escribir_sistema(self._ayuda_comandos())
        elif nombre == "mcp":
            self._cmd_mcp(args)
        elif nombre in ("skills", "skill"):
            self._cmd_skills(nombre, args)
        elif nombre in ("nuevo", "clear", "limpiar"):
            self.nuevo_chat()
        elif nombre in ("carpeta", "cd", "pwd"):
            self.escribir_sistema(t_fmt("📁 Carpeta de trabajo: {}", WORKDIR))
        elif nombre in ("estado", "status"):
            self._cmd_estado()
        else:
            self.escribir_sistema(t_fmt(
                "Comando '{}' no reconocido.\n\n{}", nombre, self._ayuda_comandos()))

    def _ayuda_comandos(self) -> str:
        return "\n".join([
            t("Comandos disponibles:"),
            "  /help — " + t("esta ayuda"),
            "  /mcp [list|tools|reload|on|off] [servidor] — " + t("servidores MCP"),
            "  /skills — " + t("lista las skills instaladas"),
            "  /skill install|list|remove <nombre> — " + t("gestiona skills"),
            "  /carpeta — " + t("muestra la carpeta de trabajo"),
            "  /nuevo — " + t("empieza un chat nuevo"),
            "  /estado — " + t("proveedor, modelo y MCP"),
        ])

    def _cmd_skills(self, nombre: str, args: str):
        if nombre == "skills":
            from core.skill_mgr import listar_skills as listar_mgr
            self.escribir_sistema(listar_mgr())
        else:
            self._procesar_comando_skill(args)

    def _cmd_mcp(self, args: str):
        partes = args.strip().split(maxsplit=1)
        sub = partes[0].lower() if partes else "list"
        resto = partes[1].strip() if len(partes) > 1 else ""
        if sub in ("", "list", "ls", "status", "estado"):
            self._mcp_en_hilo(mcp.resumen)
        elif sub in ("tools", "herramientas"):
            self._mcp_en_hilo(
                lambda: mcp.resumen(solo_tools=True, servidor=resto or None))
        elif sub in ("reload", "recargar"):
            self._mcp_en_hilo(mcp.recargar)
        elif sub in ("on", "off", "enable", "disable"):
            self._mcp_activar(resto, sub in ("on", "enable"))
        else:
            self.escribir_sistema(t("Uso: /mcp [list|tools|reload|on|off] [servidor]"))

    def _mcp_en_hilo(self, fn, etiqueta=None):
        self.estado(etiqueta or t("Cargando MCP..."))

        def trabajo():
            try:
                texto = fn()
            except Exception as e:
                texto = t_fmt("MCP: {}", e)

            def mostrar():
                self.escribir_sistema(str(texto))
                self.estado(t("Listo"))

            self.after(0, mostrar)

        threading.Thread(target=trabajo, name="mcp-cmd", daemon=True).start()

    def _mcp_activar(self, nombre: str, activo: bool):
        if not nombre:
            self.escribir_sistema(t("Uso: /mcp on|off <servidor>"))
            return
        datos = cargar_config()
        servidores = datos.get("mcp_servers")
        if not isinstance(servidores, dict) or nombre not in servidores:
            self.escribir_sistema(t_fmt(
                "Servidor MCP '{}' no está en config.json.", nombre))
            return
        servidores[nombre]["activo"] = bool(activo)
        try:
            guardar_config(datos)
        except Exception as e:
            self.escribir_sistema(t_fmt("No se pudo guardar config.json: {}", e))
            return
        CFG.clear()
        CFG.update(datos)
        self._mcp_en_hilo(mcp.recargar)

    def _cmd_estado(self):
        def texto():
            try:
                activos = providers.nombres_activos()
            except Exception:
                activos = []
            lineas = [
                t_fmt("🧠 Proveedores activos: {}", ", ".join(activos) or t("ninguno")),
                t_fmt("📁 Carpeta: {}", WORKDIR),
                t_fmt("💬 Chat: {}", self.chat_actual.get("titulo", "?")),
                t_fmt("🔌 MCP: {} herramienta(s)", len(mcp.esquemas())),
            ]
            return "\n".join(lineas)

        # En hilo: si un servidor MCP aún está conectando, no congela la UI.
        self._mcp_en_hilo(texto, t("Actualizando..."))

    def _procesar_comando_skill(self, args: str):
        """Procesa comando /skill en el hilo principal."""
        from core.skill_mgr import procesar_comando_skill
        resultado = procesar_comando_skill(args)
        self.escribir_sistema(resultado)
        self.refrescar_lista_chats()

    def set_entrada(self, texto):
        self.entrada.delete("1.0", "end")
        self.entrada.insert("1.0", texto)

    def usar_atajo(self, mensaje, directo):
        if self.ocupado:
            return
        self.set_entrada(mensaje)
        if directo:
            self.enviar()

    def copiar_ultima(self):
        if self.ultima_respuesta:
            pyperclip.copy(self.ultima_respuesta)
            self.estado(t("Copiado ✓"))

    # --------------------------------------------------------- chats guardados

    def _limpiar_vista(self):
        self.ultima_respuesta = ""
        self.actualizar_plan([], inmediato=True)
        self.chat.configure(state="normal")
        self.chat.delete("1.0", "end")
        self.chat.configure(state="disabled")

    def _bloqueado(self) -> bool:
        if self.ocupado:
            self.escribir_aviso(t("Espera a que termine la respuesta para cambiar de chat."))
        return self.ocupado

    def refrescar_lista_chats(self):
        for w in self.lista_chats.winfo_children():
            w.destroy()
        filas = chats.listar()
        if not filas:
            ctk.CTkLabel(self.lista_chats, text=t("Aún no hay chats guardados."),
                         font=("Segoe UI", 11), text_color=C["tenue"], wraplength=180,
                         justify="left").pack(anchor="w", padx=10, pady=10)
            return
        actual = self.chat_actual["id"]
        for f in filas:
            fila = ctk.CTkFrame(self.lista_chats, corner_radius=8,
                                fg_color=C["input"] if f["id"] == actual else "transparent")
            fila.pack(fill="x", padx=2, pady=2)
            titulo = f["titulo"] if len(f["titulo"]) <= 22 else f["titulo"][:21] + "…"
            ctk.CTkButton(fila, text=titulo, anchor="w", height=30, fg_color="transparent",
                          hover_color=C["borde"], text_color=C["texto"], font=("Segoe UI", 12),
                          command=lambda cid=f["id"]: self.abrir_chat(cid)
                          ).pack(side="left", fill="x", expand=True)
            ctk.CTkButton(fila, text="✎", width=26, height=26, fg_color="transparent",
                          hover_color=C["borde"], text_color="#8a96ab",
                          command=lambda cid=f["id"]: self.renombrar_chat(cid)
                          ).pack(side="left", padx=1)
            ctk.CTkButton(fila, text="🗑", width=26, height=26, fg_color="transparent",
                          hover_color="#7a2a2a", text_color="#8a96ab",
                          command=lambda cid=f["id"]: self.borrar_chat(cid)
                          ).pack(side="left", padx=(1, 4))

    def nuevo_chat(self):
        if self._bloqueado():
            return
        if self.chat_actual["mensajes"]:          # si ya está vacío, se reutiliza
            self.chat_actual = chats.nuevo()
        self.motor.reset_chat()
        self._limpiar_vista()
        self.escribir_sistema(t("Chat nuevo."))
        self.refrescar_lista_chats()

    def abrir_chat(self, cid):
        if self._bloqueado() or cid == self.chat_actual["id"]:
            return
        c = chats.cargar(cid)
        if not c:
            self.escribir_aviso(t("No se pudo abrir ese chat."))
            self.refrescar_lista_chats()
            return
        self.chat_actual = c
        self.motor.cargar_historial(c["mensajes"])
        self._limpiar_vista()
        for m in c["mensajes"]:
            if m.get("role") == "user":
                self.escribir_usuario(m.get("content", ""))
            else:
                self.escribir_ia(m.get("content", ""))
        self.escribir_sistema(t_fmt("Chat «{}» reabierto. Puedes continuar donde lo dejaste.", c['titulo']))
        self.refrescar_lista_chats()

    def renombrar_chat(self, cid):
        c = self.chat_actual if cid == self.chat_actual["id"] else chats.cargar(cid)
        if not c:
            return
        nombre = ctk.CTkInputDialog(text=t("Nuevo nombre del chat:"), title=t("Renombrar chat")).get_input()
        if nombre and nombre.strip():
            chats.renombrar(c, nombre)
            self.refrescar_lista_chats()

    def borrar_chat(self, cid):
        es_actual = cid == self.chat_actual["id"]
        if es_actual and self._bloqueado():
            return
        c = self.chat_actual if es_actual else chats.cargar(cid)
        titulo = c["titulo"] if c else "este chat"
        if not messagebox.askyesno(t("Borrar chat"), t_fmt("¿Borrar «{}»?\nNo se puede deshacer.", titulo)):
            return
        chats.borrar(cid)
        if es_actual:
            self.chat_actual = chats.nuevo()
            self.motor.reset_chat()
            self._limpiar_vista()
            self.escribir_sistema(t("Chat borrado."))
        self.refrescar_lista_chats()

    def _guardar_intercambio(self, usuario, respuesta):
        primero = not self.chat_actual["mensajes"]
        try:
            chats.agregar_intercambio(self.chat_actual, usuario, respuesta)
        except OSError as e:
            self.escribir_aviso(t_fmt("No se pudo guardar el chat: {}", e))
            return
        self.refrescar_lista_chats()
        if primero:
            chat = self.chat_actual

            def titular():
                if chats.titulo_con_ia(chat, providers.para_chat_simple()):
                    self.after(0, self.refrescar_lista_chats)
            threading.Thread(target=titular, daemon=True).start()

    def elegir_carpeta(self):
        ruta = filedialog.askdirectory(initialdir=WORKDIR)
        if ruta:
            set_workdir(os.path.normpath(ruta))
            self.lbl_cwd.configure(text=t_fmt("📁 {}", WORKDIR))
            self.escribir_sistema(t_fmt("Carpeta → {}", WORKDIR))

    def elegir_archivo(self):
        ruta = filedialog.askopenfilename(initialdir=WORKDIR)
        if ruta:
            self.cargar_archivo(ruta)

    def soltar_archivo(self, event):
        rutas = self.tk.splitlist(event.data)
        if rutas and os.path.isfile(rutas[0]):
            self.cargar_archivo(rutas[0])

    def cargar_archivo(self, ruta):
        self.archivo_actual = ruta
        self.lbl_archivo.configure(text=t_fmt("   ·   {}", os.path.basename(ruta)), text_color=C["cyan"])
        self.escribir_sistema(t_fmt("Adjunto → {}", os.path.basename(ruta)))

    def enviar(self):
        if self.ocupado:
            return
        texto = self.entrada.get("1.0", "end").strip()
        if not texto and not self.archivo_actual:
            return
        self.entrada.delete("1.0", "end")
        msg = texto
        if self.archivo_actual:
            msg = t_fmt("[Adjunto: {}]\n{}", os.path.basename(self.archivo_actual), texto)
        self.escribir_usuario(msg)
        self.actualizar_plan([], inmediato=True)
        self.ocupado = True
        self.motor.clear_stop()
        self.btn_enviar.configure(text=t("⏹ Detener"), fg_color="#c0392b", hover_color="#a93226",
                                  command=self.detener)
        self.barra.start()
        modo, ver = self.proveedor.get(), self.ver_debate.get()
        threading.Thread(target=self._pensar, args=(texto, modo, ver), daemon=True).start()

    def detener(self):
        self.motor.stop()
        self.estado(t("Deteniendo..."))
        if self._perm_cb:
            self._perm_cb("no")

    def liberar(self):
        self.ocupado = False
        self.btn_enviar.configure(text=t("Enviar"), fg_color="#00b4d8", hover_color="#0096c7",
                                  command=self.enviar)
        self.barra.stop()
        self.barra.set(0)
        self.lbl_estado.configure(text="")

    def _pensar(self, texto, modo, ver):
        try:
            contenido, texto_hist, hay = texto, texto, False
            if self.archivo_actual:
                ruta = self.archivo_actual
                if _es_binario(ruta):
                    vista = "(binario)"
                else:
                    try:
                        with open(ruta, "r", encoding="utf-8", errors="ignore") as f:
                            vista = f.read(8000)
                    except Exception:
                        vista = t("(no se pudo leer)")
                contenido = t_fmt("[Archivo: {}]\n{}\n\n{}", ruta, vista, texto)
                texto_hist = t_fmt("[Adjunto: {}]\n{}", ruta, texto)
                hay = True
                self.archivo_actual = None
                self.after(0, lambda: self.lbl_archivo.configure(
                    text=t("   ·   Sin archivo"), text_color=C["tenue"]))

            t0 = time.time()
            respuesta, meta, fallos = self.motor.procesar(
                texto, contenido, texto_hist, hay, modo, ver
            )
            # El nombre visible del proveedor puede estar en distinta posición
            # según el modo ("AUTO · agente · X" o "X · solo chat").
            proveedor_meta = next(
                (n for n in providers.nombres_activos() if n in str(meta)), "")
            telemetry.evento(
                "mensaje", modo="auto" if modo == "AUTO" else "manual", ok=True,
                proveedor=providers.id_publico(proveedor_meta),
                ms=telemetry.ms_bucket((time.time() - t0) * 1000))

            def mostrar():
                for n, e in fallos.items():
                    self.escribir_aviso(t_fmt("{}: {}", n, e))
                self.escribir_ia(respuesta, meta)
                self._guardar_intercambio(texto_hist, respuesta)
            self.after(0, mostrar)
        except Detenido:
            self.after(0, lambda: self.escribir_aviso(t("Detenido.")))
        except Exception as e:
            telemetry.evento("error", tipo=telemetry.tipo_error(e))
            mensaje = providers.mensaje_error(e)
            self.after(0, lambda m=mensaje: self.escribir_error(m))
        finally:
            self.after(0, self.liberar)


def run():
    app = Viernes()
    app.mainloop()