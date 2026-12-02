# -*- coding: utf-8 -*-
"""
Herramientas nativas de Camara y Galeria para PiqueUY (Android + Desktop).
Evita errores de FileProvider en Android 11-14 usando Camera nativa de Kivy y FileChooser con permisos runtime.
"""

import os
import time
from kivy.metrics import dp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.modalview import ModalView
from kivy.uix.filechooser import FileChooserIconView
from kivy.graphics import Color, RoundedRectangle, Line


def request_android_media_permissions():
    """Pide permisos de Camara y Galeria en Android (en PC no hace nada)."""
    try:
        from android.permissions import request_permissions, Permission
        perms = [Permission.CAMERA]
        for attr in ("READ_MEDIA_IMAGES", "READ_EXTERNAL_STORAGE", "WRITE_EXTERNAL_STORAGE"):
            if hasattr(Permission, attr):
                perms.append(getattr(Permission, attr))
        request_permissions(perms)
    except Exception:
        pass


def get_gallery_shortcuts(photos_dir):
    """Devuelve accesos directos validos segun el sistema operativo (Android vs Windows/Linux)."""
    shortcuts = []
    if photos_dir and os.path.isdir(photos_dir):
        shortcuts.append(("Mis Capturas", photos_dir))

    android_dirs = [
        ("Camara", "/storage/emulated/0/DCIM/Camera"),
        ("Imagenes", "/storage/emulated/0/Pictures"),
        ("Descargas", "/storage/emulated/0/Download"),
        ("DCIM", "/storage/emulated/0/DCIM"),
    ]
    for label, path in android_dirs:
        if os.path.isdir(path):
            shortcuts.append((label, path))

    if len(shortcuts) <= 1:
        home = os.path.expanduser("~")
        for label, sub in [("Imagenes", "Pictures"), ("Descargas", "Downloads"), ("Escritorio", "Desktop")]:
            p = os.path.join(home, sub)
            if os.path.isdir(p):
                shortcuts.append((label, p))

    return shortcuts


def _apply_modal_bg(widget):
    def _redraw(inst, val):
        inst.canvas.before.clear()
        with inst.canvas.before:
            Color(0.075, 0.137, 0.176, 1)
            RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(18)])
            Color(0.961, 0.722, 0.180, 0.65)
            Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(18)), width=1.2)
    widget.bind(pos=_redraw, size=_redraw)


def open_camera_capture_modal(photos_dir, on_photo_ready):
    """
    Abre un modal con la camara en vivo de Kivy y boton 'CAPTURAR FOTO'.
    Guarda la foto en photos_dir y devuelve la ruta en on_photo_ready(path).
    """
    request_android_media_permissions()
    os.makedirs(photos_dir, exist_ok=True)

    modal = ModalView(size_hint=(0.95, 0.84), background_color=(0, 0, 0, 0.88))
    root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
    _apply_modal_bg(root)

    root.add_widget(Label(
        text="[color=f5b82e][b]CAMARA EN VIVO - FOTOGRAFIA TU CAPTURA[/b][/color]",
        markup=True,
        font_size="13sp",
        size_hint_y=None,
        height=dp(26),
    ))

    cam_widget = None
    cam_error = None
    try:
        from kivy.uix.camera import Camera
        cam_widget = Camera(play=True, resolution=(640, 480))
    except Exception as e:
        cam_error = str(e)

    if cam_widget is not None:
        root.add_widget(cam_widget)
    else:
        root.add_widget(Label(
            text=(
                "No se pudo iniciar la camara en vivo en este dispositivo.\n"
                f"Detalle: {cam_error or 'permiso denegado o sin camara'}\n\n"
                "Podes usar el boton 'GALERIA' para elegir cualquier foto de tu telefono."
            ),
            font_size="12sp",
            color=(0.98, 0.55, 0.55, 1),
            halign="center",
        ))

    def _stop_and_close(*args):
        if cam_widget is not None:
            try:
                cam_widget.play = False
            except Exception:
                pass
        modal.dismiss()

    def _capture(*args):
        if cam_widget is None:
            _stop_and_close()
            return
        fname = f"pique_{int(time.time())}.png"
        out_path = os.path.join(photos_dir, fname)
        try:
            cam_widget.export_to_png(out_path)
            cam_widget.play = False
            modal.dismiss()
            if on_photo_ready:
                on_photo_ready(out_path)
        except Exception:
            _stop_and_close()

    btns = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(44), spacing=dp(8))
    btn_cancel = Button(
        text="CANCELAR",
        background_normal="",
        background_color=(0.14, 0.22, 0.27, 1),
        color=(0.95, 0.94, 0.91, 1),
        bold=True,
        font_size="12sp",
    )
    btn_cancel.bind(on_release=_stop_and_close)
    btns.add_widget(btn_cancel)

    if cam_widget is not None:
        btn_snap = Button(
            text="CAPTURAR FOTO",
            background_normal="",
            background_color=(0.961, 0.722, 0.180, 1),
            color=(0.043, 0.082, 0.106, 1),
            bold=True,
            font_size="12sp",
        )
        btn_snap.bind(on_release=_capture)
        btns.add_widget(btn_snap)

    root.add_widget(btns)
    modal.add_widget(root)
    modal.open()


def open_gallery_picker_modal(photos_dir, on_photo_ready):
    """
    Abre un selector de fotos de galeria con accesos rapidos (Camara, Imagenes, Descargas)
    y vista previa en vivo antes de confirmar.
    """
    request_android_media_permissions()
    os.makedirs(photos_dir, exist_ok=True)
    shortcuts = get_gallery_shortcuts(photos_dir)
    initial_path = shortcuts[0][1] if shortcuts else photos_dir

    modal = ModalView(size_hint=(0.95, 0.88), background_color=(0, 0, 0, 0.88))
    root = BoxLayout(orientation="vertical", padding=dp(12), spacing=dp(8))
    _apply_modal_bg(root)

    root.add_widget(Label(
        text="[color=2dd4bf][b]ELEGIR FOTO DE TU GALERIA[/b][/color]",
        markup=True,
        font_size="13sp",
        size_hint_y=None,
        height=dp(24),
    ))

    # Accesos directos de carpetas
    if shortcuts:
        bar = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(32), spacing=dp(5))
        for label_txt, folder_path in shortcuts[:4]:
            b = Button(
                text=label_txt,
                background_normal="",
                background_color=(0.10, 0.18, 0.23, 1),
                color=(0.96, 0.95, 0.92, 1),
                font_size="10.5sp",
                bold=True,
            )
            b.bind(on_release=lambda inst, p=folder_path: setattr(chooser, "path", p))
            bar.add_widget(b)
        root.add_widget(bar)

    chooser = FileChooserIconView(
        path=initial_path,
        filters=["*.jpg", "*.jpeg", "*.png", "*.webp", "*.JPG", "*.JPEG", "*.PNG"],
        size_hint_y=0.58,
    )
    root.add_widget(chooser)

    # Vista previa de la foto tocada
    preview_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(76), spacing=dp(10))
    preview_img = Image(size_hint=(None, None), size=(dp(72), dp(72)), allow_stretch=True, keep_ratio=True)
    preview_lbl = Label(
        text="Toca una foto de la lista para ver la vista previa",
        font_size="11sp",
        color=(0.75, 0.84, 0.88, 1),
        halign="left",
        valign="middle",
    )
    preview_lbl.bind(width=lambda i, v: setattr(i, "text_size", (v, None)))
    preview_row.add_widget(preview_img)
    preview_row.add_widget(preview_lbl)
    root.add_widget(preview_row)

    selected_holder = {"path": ""}

    def _on_selection(inst, selection):
        if selection and os.path.isfile(selection[0]):
            selected_holder["path"] = selection[0]
            preview_img.source = selection[0]
            preview_img.reload()
            preview_lbl.text = f"Seleccionada:\n{os.path.basename(selection[0])}"

    chooser.bind(selection=_on_selection)

    btns = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
    btn_cancel = Button(
        text="CANCELAR",
        background_normal="",
        background_color=(0.14, 0.22, 0.27, 1),
        color=(0.95, 0.94, 0.91, 1),
        bold=True,
        font_size="12sp",
    )
    btn_cancel.bind(on_release=modal.dismiss)

    def _confirm(*args):
        p = selected_holder["path"]
        if not p and chooser.selection and os.path.isfile(chooser.selection[0]):
            p = chooser.selection[0]
        if p:
            modal.dismiss()
            if on_photo_ready:
                on_photo_ready(p)

    btn_ok = Button(
        text="USAR ESTA FOTO",
        background_normal="",
        background_color=(0.176, 0.831, 0.749, 1),
        color=(0.043, 0.082, 0.106, 1),
        bold=True,
        font_size="12sp",
    )
    btn_ok.bind(on_release=_confirm)

    btns.add_widget(btn_cancel)
    btns.add_widget(btn_ok)
    root.add_widget(btns)

    modal.add_widget(root)
    modal.open()
