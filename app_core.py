# -*- coding: utf-8 -*-
"""
PIQUE UY — Guia de Campo Ilustrada & App Nativa Android (Kivy OpenGL + SQLite Offline)
Incluye:
- Mapa Hibrido Real (OpenStreetMap + Satelite Esri con zoom y cache offline + Carta Vectorial)
- Camara en vivo y Galeria para fotos reales en capturas e Identificador Visual IA (Gemini Vision)
- 14 ilustraciones locales de peces de Uruguay (assets/fish/*.jpg)
- Clima, Mareas, Solunar, Regla Digital DINARA y Comunidad
"""

import os
import threading
from kivy.clock import Clock
from kivy.lang import Builder
from kivy.metrics import dp
from kivy.properties import StringProperty, NumericProperty
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.modalview import ModalView
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.uix.image import Image
from kivy.uix.scrollview import ScrollView
from kivy.uix.widget import Widget
from kivy.uix.textinput import TextInput
from kivy.uix.behaviors import ButtonBehavior
from kivy.graphics import Color, Line, Ellipse, RoundedRectangle

from uruguay_data import OfflineDatabase, FISH_SPECIES
from ai_engine import BaqueanoAIEngine
from map_panel import HybridUruguayMapPanel
from media_tools import open_camera_capture_modal, open_gallery_picker_modal


BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def fish_image_path(species_id):
    candidate = os.path.join(BASE_DIR, "assets", "fish", f"{species_id}.jpg")
    if os.path.exists(candidate):
        return candidate
    return os.path.join(BASE_DIR, "assets", "fish", "corvina_rubia.jpg")


def match_species_image_by_name(species_name):
    low = (species_name or "").lower()
    for sp in FISH_SPECIES:
        if sp["name"].lower() in low or low in sp["name"].lower():
            return fish_image_path(sp["id"])
    keywords = [
        ("negra", "corvina_negra"),
        ("rubia", "corvina_rubia"),
        ("corvina", "corvina_rubia"),
        ("dorado", "dorado"),
        ("tornasol", "tararira_tornasol"),
        ("tararira", "tararira_comun"),
        ("pejerrey", "pejerrey"),
        ("lenguado", "lenguado"),
        ("surub", "surubi"),
        ("sargo", "sargo"),
        ("boga", "boga"),
        ("br", "brotola"),
        ("burriqueta", "burriqueta"),
        ("pat", "pati"),
        ("bagre", "bagre_marino"),
    ]
    for k, sid in keywords:
        if k in low:
            return fish_image_path(sid)
    return fish_image_path("corvina_rubia")


def app_icon_path():
    p = os.path.join(BASE_DIR, "assets", "icon.png")
    if os.path.exists(p):
        return p
    return fish_image_path("dorado")


KV_INTERFACE = """
#:import dp kivy.metrics.dp

<EditorialCard@BoxLayout>:
    orientation: "vertical"
    padding: dp(12)
    spacing: dp(6)
    size_hint_y: None
    height: self.minimum_height
    canvas.before:
        Color:
            rgba: 0.075, 0.137, 0.176, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(16)]
        Color:
            rgba: 0.15, 0.25, 0.31, 1
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(16))
            width: 1.1

<SoftSubCard@BoxLayout>:
    orientation: "vertical"
    padding: dp(8)
    spacing: dp(3)
    canvas.before:
        Color:
            rgba: 0.098, 0.176, 0.227, 1
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]
        Color:
            rgba: 0.18, 0.30, 0.37, 0.8
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(12))
            width: 1

<PillButton@Button>:
    background_normal: ""
    background_color: (0, 0, 0, 0)
    color: (0.04, 0.08, 0.11, 1) if self.state == "down" else (0.957, 0.945, 0.918, 1)
    font_size: "11.5sp"
    bold: True
    size_hint_y: None
    height: dp(35)
    canvas.before:
        Color:
            rgba: (0.961, 0.722, 0.180, 1) if self.state == "down" else (0.10, 0.18, 0.23, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]
        Color:
            rgba: (0.961, 0.722, 0.180, 1) if self.state == "down" else (0.20, 0.33, 0.40, 1)
        Line:
            rounded_rectangle: (self.x, self.y, self.width, self.height, dp(12))
            width: 1

<TealActionButton@Button>:
    background_normal: ""
    background_color: (0, 0, 0, 0)
    color: 0.043, 0.082, 0.106, 1
    font_size: "11.5sp"
    bold: True
    size_hint_y: None
    height: dp(36)
    canvas.before:
        Color:
            rgba: (0.14, 0.70, 0.62, 1) if self.state == "down" else (0.176, 0.831, 0.749, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]

<GoldActionButton@Button>:
    background_normal: ""
    background_color: (0, 0, 0, 0)
    color: 0.043, 0.082, 0.106, 1
    font_size: "11.5sp"
    bold: True
    size_hint_y: None
    height: dp(38)
    canvas.before:
        Color:
            rgba: (0.85, 0.62, 0.12, 1) if self.state == "down" else (0.961, 0.722, 0.180, 1)
        RoundedRectangle:
            pos: self.pos
            size: self.size
            radius: [dp(12)]

<NavItem@Button>:
    background_normal: ""
    background_color: (0, 0, 0, 0)
    font_size: "11sp"
    bold: True
    markup: True

<RootLayout>:
    orientation: "vertical"
    canvas.before:
        Color:
            rgba: 0.043, 0.082, 0.106, 1
        Rectangle:
            pos: self.pos
            size: self.size

    # CABECERA EDITORIAL CON EMBLEMA ILUSTRADO
    BoxLayout:
        size_hint_y: None
        height: dp(62)
        padding: [dp(12), dp(8)]
        spacing: dp(10)
        canvas.before:
            Color:
                rgba: 0.062, 0.114, 0.145, 1
            Rectangle:
                pos: self.pos
                size: self.size
            Color:
                rgba: 0.16, 0.27, 0.34, 1
            Line:
                points: [self.x, self.y, self.right, self.y]
                width: 1.1

        Image:
            source: root.header_icon_path
            size_hint: None, None
            size: dp(42), dp(42)
            pos_hint: {"center_y": 0.5}
            allow_stretch: True
            keep_ratio: True

        BoxLayout:
            orientation: "vertical"
            spacing: dp(1)
            Label:
                text: "Pique[color=f5b82e]UY[/color]  [size=10sp][color=2dd4bf]GUIA URUGUAY[/color][/size]"
                markup: True
                bold: True
                font_size: "16sp"
                color: 0.957, 0.945, 0.918, 1
                halign: "left"
                valign: "middle"
                text_size: self.size
            Label:
                text: root.current_spot_dept + " - " + root.current_spot_name
                font_size: "11sp"
                color: 0.64, 0.75, 0.80, 1
                halign: "left"
                valign: "middle"
                text_size: self.size
                shorten: True

        Button:
            text: "PESQUERO"
            size_hint: None, None
            size: dp(90), dp(34)
            pos_hint: {"center_y": 0.5}
            background_normal: ""
            background_color: 0, 0, 0, 0
            color: 0.043, 0.082, 0.106, 1
            font_size: "11sp"
            bold: True
            on_release: root.open_spot_selector()
            canvas.before:
                Color:
                    rgba: 0.961, 0.722, 0.180, 1
                RoundedRectangle:
                    pos: self.pos
                    size: self.size
                    radius: [dp(11)]

    # GESTOR DE PANTALLAS NATIVAS
    ScreenManager:
        id: sm

        # ---------------------------------------------------------------------
        # PANTALLA 1: MAPA HIBRIDO INTERACTIVO (OSM + SATELITE + CARTA OFFLINE)
        # ---------------------------------------------------------------------
        Screen:
            name: "mapa"
            BoxLayout:
                orientation: "vertical"

                HybridUruguayMapPanel:
                    id: map_widget
                    size_hint_y: 0.48

                ScrollView:
                    size_hint_y: 0.52
                    do_scroll_x: False
                    BoxLayout:
                        orientation: "vertical"
                        padding: [dp(12), dp(12), dp(12), dp(14)]
                        spacing: dp(10)
                        size_hint_y: None
                        height: self.minimum_height
                        canvas.before:
                            Color:
                                rgba: 0.055, 0.102, 0.130, 1
                            RoundedRectangle:
                                pos: self.pos
                                size: self.size
                                radius: [dp(22), dp(22), 0, 0]
                            Color:
                                rgba: 0.176, 0.831, 0.749, 0.35
                            Line:
                                rounded_rectangle: (self.x, self.y, self.width, self.height, dp(22))
                                width: 1.1

                        BoxLayout:
                            size_hint_y: None
                            height: dp(62)
                            spacing: dp(10)

                            BoxLayout:
                                orientation: "vertical"
                                spacing: dp(2)
                                Label:
                                    text: root.current_spot_water.upper() + "  |  " + root.current_spot_dept.upper()
                                    font_size: "10sp"
                                    bold: True
                                    color: 0.176, 0.831, 0.749, 1
                                    halign: "left"
                                    text_size: self.size
                                Label:
                                    text: root.current_spot_name
                                    font_size: "15.5sp"
                                    bold: True
                                    color: 0.957, 0.945, 0.918, 1
                                    halign: "left"
                                    text_size: self.size
                                    shorten: True
                                Label:
                                    text: root.current_spot_coords
                                    font_size: "10.5sp"
                                    color: 0.62, 0.73, 0.78, 1
                                    halign: "left"
                                    text_size: self.size

                            BoxLayout:
                                orientation: "vertical"
                                size_hint: None, None
                                size: dp(74), dp(58)
                                padding: dp(4)
                                canvas.before:
                                    Color:
                                        rgba: 0.961, 0.722, 0.180, 1
                                    RoundedRectangle:
                                        pos: self.pos
                                        size: self.size
                                        radius: [dp(14)]
                                Label:
                                    text: str(root.current_fish_score)
                                    font_size: "22sp"
                                    bold: True
                                    color: 0.043, 0.082, 0.106, 1
                                Label:
                                    text: "PIQUE HOY"
                                    font_size: "8.5sp"
                                    bold: True
                                    color: 0.043, 0.082, 0.106, 1

                        BoxLayout:
                            size_hint_y: None
                            height: dp(50)
                            spacing: dp(6)

                            SoftSubCard:
                                Label:
                                    text: "[color=88a2b0]VIENTO[/color]\\n[b]" + root.current_wind + "[/b]"
                                    markup: True
                                    font_size: "11sp"
                                    color: 0.96, 0.95, 0.92, 1
                                    halign: "center"
                            SoftSubCard:
                                Label:
                                    text: "[color=88a2b0]PRESION[/color]\\n[b]" + root.current_pressure + "[/b]"
                                    markup: True
                                    font_size: "11sp"
                                    color: 0.176, 0.831, 0.749, 1
                                    halign: "center"
                            SoftSubCard:
                                Label:
                                    text: "[color=88a2b0]AGUA[/color]\\n[b]" + root.current_temps + "[/b]"
                                    markup: True
                                    font_size: "11sp"
                                    color: 0.961, 0.722, 0.180, 1
                                    halign: "center"

                        BoxLayout:
                            orientation: "vertical"
                            size_hint_y: None
                            height: dp(146)
                            spacing: dp(4)

                            Label:
                                text: "[color=f5b82e][b]PECES ACTIVOS EN ESTA ZONA[/b][/color]  [size=10sp][color=88a2b0](toca una foto)[/color][/size]"
                                markup: True
                                font_size: "11sp"
                                size_hint_y: None
                                height: dp(20)
                                halign: "left"
                                text_size: self.size

                            ScrollView:
                                do_scroll_y: False
                                do_scroll_x: True
                                bar_width: 0
                                BoxLayout:
                                    id: spot_fish_carousel
                                    orientation: "horizontal"
                                    spacing: dp(8)
                                    size_hint_x: None
                                    width: self.minimum_width

                        EditorialCard:
                            Label:
                                text: "[color=2dd4bf][b]PARTE DE LA BARRA LOCAL[/b][/color]"
                                markup: True
                                font_size: "11sp"
                                size_hint_y: None
                                height: dp(18)
                                halign: "left"
                                text_size: self.size
                            Label:
                                text: root.current_field_report
                                font_size: "12sp"
                                color: 0.89, 0.93, 0.95, 1
                                size_hint_y: None
                                height: self.texture_size[1] + dp(4)
                                text_size: self.width, None
                            Label:
                                text: "[color=f5b82e][b]Carnadas recomendadas:[/b][/color] " + root.current_baits
                                markup: True
                                font_size: "11sp"
                                color: 0.92, 0.94, 0.96, 1
                                size_hint_y: None
                                height: self.texture_size[1] + dp(4)
                                text_size: self.width, None

                        BoxLayout:
                            size_hint_y: None
                            height: dp(38)
                            spacing: dp(8)
                            PillButton:
                                text: root.offline_pack_status
                                on_release: root.download_current_spot_pack()
                            GoldActionButton:
                                text: "+ SUBIR PIQUE CON FOTO"
                                on_release: root.open_new_catch_modal()

        # ---------------------------------------------------------------------
        # PANTALLA 2: CLIMA, GRAFICO DE MAREAS, SOLUNAR Y REGLA DINARA CON FOTO
        # ---------------------------------------------------------------------
        Screen:
            name: "clima"
            ScrollView:
                do_scroll_x: False
                BoxLayout:
                    orientation: "vertical"
                    padding: dp(12)
                    spacing: dp(10)
                    size_hint_y: None
                    height: self.minimum_height

                    EditorialCard:
                        BoxLayout:
                            size_hint_y: None
                            height: dp(58)
                            spacing: dp(10)
                            MoonPhaseIllustration:
                                size_hint: None, None
                                size: dp(52), dp(52)
                            BoxLayout:
                                orientation: "vertical"
                                Label:
                                    text: "[color=f5b82e][b]CLIMA Y TABLA SOLUNAR[/b][/color]"
                                    markup: True
                                    font_size: "11sp"
                                    halign: "left"
                                    text_size: self.size
                                Label:
                                    text: root.current_spot_name
                                    font_size: "15sp"
                                    bold: True
                                    color: 0.957, 0.945, 0.918, 1
                                    halign: "left"
                                    text_size: self.size
                                    shorten: True
                                Label:
                                    text: "Luna: " + root.current_moon_phase + "  |  " + root.current_score_label
                                    font_size: "11sp"
                                    color: 0.176, 0.831, 0.749, 1
                                    halign: "left"
                                    text_size: self.size

                        BoxLayout:
                            size_hint_y: None
                            height: dp(52)
                            spacing: dp(6)
                            SoftSubCard:
                                Label:
                                    text: "[color=2dd4bf][b]SOLUNAR MAYOR (2h)[/b][/color]\\n" + root.current_solunar_major
                                    markup: True
                                    font_size: "10sp"
                                    halign: "center"
                            SoftSubCard:
                                Label:
                                    text: "[color=f5b82e][b]SOLUNAR MENOR (1h)[/b][/color]\\n" + root.current_solunar_minor
                                    markup: True
                                    font_size: "10sp"
                                    halign: "center"

                    EditorialCard:
                        Label:
                            text: "[color=2dd4bf][b]CURVA DE MAREAS Y REPUNTE (24 HS)[/b][/color]"
                            markup: True
                            font_size: "12sp"
                            size_hint_y: None
                            height: dp(20)
                            halign: "left"
                            text_size: self.size
                        Label:
                            text: "Estado: " + root.current_tide_state + "  |  Alta: " + root.current_next_high + "  |  Baja: " + root.current_next_low
                            font_size: "11sp"
                            color: 0.75, 0.84, 0.88, 1
                            size_hint_y: None
                            height: self.texture_size[1] + dp(4)
                            text_size: self.width, None
                        TideBarChartWidget:
                            id: tide_chart
                            size_hint_y: None
                            height: dp(105)

                    EditorialCard:
                        Label:
                            text: "[color=f5b82e][b]REGLA DIGITAL DINARA / CARU[/b][/color]"
                            markup: True
                            font_size: "12sp"
                            size_hint_y: None
                            height: dp(20)
                            halign: "left"
                            text_size: self.size

                        BoxLayout:
                            size_hint_y: None
                            height: dp(32)
                            spacing: dp(4)
                            PillButton:
                                text: "Corvina"
                                height: dp(30)
                                font_size: "10sp"
                                on_release: root.select_ruler_species("corvina_rubia")
                            PillButton:
                                text: "Negra"
                                height: dp(30)
                                font_size: "10sp"
                                on_release: root.select_ruler_species("corvina_negra")
                            PillButton:
                                text: "Lenguado"
                                height: dp(30)
                                font_size: "10sp"
                                on_release: root.select_ruler_species("lenguado")
                            PillButton:
                                text: "Dorado"
                                height: dp(30)
                                font_size: "10sp"
                                on_release: root.select_ruler_species("dorado")

                        BoxLayout:
                            size_hint_y: None
                            height: dp(78)
                            spacing: dp(10)
                            Image:
                                source: root.ruler_fish_image
                                size_hint: None, None
                                size: dp(74), dp(74)
                                allow_stretch: True
                                keep_ratio: True
                            BoxLayout:
                                orientation: "vertical"
                                spacing: dp(2)
                                Label:
                                    text: root.ruler_fish_title
                                    markup: True
                                    font_size: "13sp"
                                    halign: "left"
                                    text_size: self.size
                                Label:
                                    text: root.dinara_ruler_result
                                    markup: True
                                    font_size: "12sp"
                                    halign: "left"
                                    text_size: self.size

                        Slider:
                            id: cm_slider
                            min: 15
                            max: 105
                            value: 44
                            step: 1
                            size_hint_y: None
                            height: dp(34)
                            on_value: root.update_dinara_ruler(self.value)

        # ---------------------------------------------------------------------
        # PANTALLA 3: ESCANER CON CAMARA/GALERIA REAL + EL BAQUEANO IA
        # ---------------------------------------------------------------------
        Screen:
            name: "ia"
            BoxLayout:
                orientation: "vertical"
                padding: dp(12)
                spacing: dp(8)

                EditorialCard:
                    Label:
                        text: "[color=f5b82e][b]ESCANER VISUAL IA & EL BAQUEANO[/b][/color]"
                        markup: True
                        font_size: "12sp"
                        size_hint_y: None
                        height: dp(22)
                        halign: "left"
                        text_size: self.size

                    Label:
                        text: "Saca una foto con la camara o elegi una de tu galeria para identificar el pez y su veda DINARA:"
                        font_size: "11sp"
                        color: 0.72, 0.81, 0.86, 1
                        size_hint_y: None
                        height: self.texture_size[1] + dp(2)
                        text_size: self.width, None

                    # Botones reales de Camara y Galeria
                    BoxLayout:
                        size_hint_y: None
                        height: dp(38)
                        spacing: dp(8)
                        GoldActionButton:
                            text: "SACAR FOTO (CAMARA)"
                            on_release: root.scan_with_camera()
                        TealActionButton:
                            text: "ELEGIR DE GALERIA"
                            on_release: root.scan_with_gallery()

                    # Muestras rapidas offline
                    BoxLayout:
                        size_hint_y: None
                        height: dp(30)
                        spacing: dp(5)
                        PillButton:
                            text: "Corvina"
                            height: dp(28)
                            font_size: "10sp"
                            on_release: root.scan_species_demo("corvina_rubia")
                        PillButton:
                            text: "Tornasol"
                            height: dp(28)
                            font_size: "10sp"
                            on_release: root.scan_species_demo("tararira_tornasol")
                        PillButton:
                            text: "Dorado"
                            height: dp(28)
                            font_size: "10sp"
                            on_release: root.scan_species_demo("dorado")
                        PillButton:
                            text: "Lenguado"
                            height: dp(28)
                            font_size: "10sp"
                            on_release: root.scan_species_demo("lenguado")

                ScrollView:
                    do_scroll_x: False
                    EditorialCard:
                        BoxLayout:
                            size_hint_y: None
                            height: dp(90)
                            spacing: dp(10)
                            Image:
                                id: ai_preview_img
                                source: root.ai_featured_image
                                size_hint: None, None
                                size: dp(86), dp(86)
                                allow_stretch: True
                                keep_ratio: True
                            BoxLayout:
                                orientation: "vertical"
                                Label:
                                    text: root.ai_featured_title
                                    markup: True
                                    font_size: "13.5sp"
                                    halign: "left"
                                    text_size: self.size
                                Label:
                                    text: root.ai_featured_subtitle
                                    markup: True
                                    font_size: "11sp"
                                    color: 0.70, 0.80, 0.85, 1
                                    halign: "left"
                                    text_size: self.size

                        Label:
                            text: root.ai_response_text
                            markup: True
                            font_size: "12.5sp"
                            color: 0.93, 0.95, 0.96, 1
                            size_hint_y: None
                            height: self.texture_size[1] + dp(10)
                            text_size: self.width, None

                BoxLayout:
                    size_hint_y: None
                    height: dp(42)
                    spacing: dp(6)
                    TextInput:
                        id: ai_input
                        hint_text: "Preguntale al Baqueano (carnada, plomo, marea)..."
                        multiline: False
                        background_color: 0.098, 0.176, 0.227, 1
                        foreground_color: 0.96, 0.95, 0.92, 1
                        cursor_color: 0.961, 0.722, 0.180, 1
                        font_size: "12.5sp"
                        padding: [dp(10), dp(10)]
                    GoldActionButton:
                        text: "ENVIAR"
                        size_hint_x: None
                        width: dp(82)
                        height: dp(42)
                        on_release: root.submit_ai_question()

        # ---------------------------------------------------------------------
        # PANTALLA 4: ENCICLOPEDIA ILUSTRADA DE PECES (AGUA DULCE Y SALADA)
        # ---------------------------------------------------------------------
        Screen:
            name: "enciclopedia"
            BoxLayout:
                orientation: "vertical"
                padding: dp(12)
                spacing: dp(8)

                TextInput:
                    id: fish_search_input
                    hint_text: "Buscar pez (Corvina, Dorado, Tornasol, Sargo...)"
                    multiline: False
                    size_hint_y: None
                    height: dp(38)
                    background_color: 0.098, 0.176, 0.227, 1
                    foreground_color: 0.96, 0.95, 0.92, 1
                    cursor_color: 0.961, 0.722, 0.180, 1
                    font_size: "12.5sp"
                    padding: [dp(10), dp(9)]
                    on_text: root.on_search_species(self.text)

                BoxLayout:
                    size_hint_y: None
                    height: dp(35)
                    spacing: dp(6)
                    PillButton:
                        text: "TODOS (14)"
                        on_release: root.filter_species("ALL")
                    PillButton:
                        text: "MAR / PLATA"
                        on_release: root.filter_species("SALADA")
                    PillButton:
                        text: "RIOS / DULCE"
                        on_release: root.filter_species("DULCE")
                    PillButton:
                        text: "ESTA ZONA"
                        on_release: root.filter_species("ZONA")

                ScrollView:
                    do_scroll_x: False
                    BoxLayout:
                        id: encyclopedia_list
                        orientation: "vertical"
                        spacing: dp(10)
                        size_hint_y: None
                        height: self.minimum_height

        # ---------------------------------------------------------------------
        # PANTALLA 5: COMUNIDAD URUGUAYA + PODIO + CAPTURAS CON FOTOS REALES
        # ---------------------------------------------------------------------
        Screen:
            name: "comunidad"
            BoxLayout:
                orientation: "vertical"
                padding: dp(12)
                spacing: dp(8)

                EditorialCard:
                    Label:
                        text: "[color=f5b82e][b]TORNEO DE FIN DE SEMANA - SALA #UY-884[/b][/color]"
                        markup: True
                        font_size: "12sp"
                        size_hint_y: None
                        height: dp(20)
                        halign: "left"
                        text_size: self.size

                    BoxLayout:
                        size_hint_y: None
                        height: dp(62)
                        spacing: dp(6)
                        SoftSubCard:
                            Label:
                                text: "[color=f5b82e][b]1. ORO[/b][/color]\\nSebastian C.\\n[color=2dd4bf]1420 pts[/color]"
                                markup: True
                                font_size: "10.5sp"
                                halign: "center"
                        SoftSubCard:
                            Label:
                                text: "[color=d1d5db][b]2. PLATA[/b][/color]\\nLucia F.\\n[color=2dd4bf]1385 pts[/color]"
                                markup: True
                                font_size: "10.5sp"
                                halign: "center"
                        SoftSubCard:
                            Label:
                                text: "[color=fb7185][b]3. BRONCE[/b][/color]\\nDiego & Facu\\n[color=2dd4bf]1190 pts[/color]"
                                markup: True
                                font_size: "10.5sp"
                                halign: "center"

                BoxLayout:
                    size_hint_y: None
                    height: dp(38)
                    Label:
                        text: "[b]PIQUES DE LA BARRA URUGUAYA[/b]"
                        markup: True
                        font_size: "13sp"
                        color: 0.957, 0.945, 0.918, 1
                        halign: "left"
                        text_size: self.size
                    GoldActionButton:
                        text: "+ SUBIR CON FOTO"
                        size_hint_x: None
                        width: dp(136)
                        on_release: root.open_new_catch_modal()

                ScrollView:
                    do_scroll_x: False
                    BoxLayout:
                        id: community_list
                        orientation: "vertical"
                        spacing: dp(10)
                        size_hint_y: None
                        height: self.minimum_height

    # BARRA DE NAVEGACION INFERIOR EDITORIAL (5 SECCIONES)
    BoxLayout:
        size_hint_y: None
        height: dp(62)
        padding: [dp(6), dp(5)]
        spacing: dp(4)
        canvas.before:
            Color:
                rgba: 0.058, 0.106, 0.137, 1
            Rectangle:
                pos: self.pos
                size: self.size
            Color:
                rgba: 0.16, 0.27, 0.34, 1
            Line:
                points: [self.x, self.top, self.right, self.top]
                width: 1.1

        NavItem:
            text: "[color=f5b82e]MAPA[/color]" if sm.current == "mapa" else "[color=7f99a8]MAPA[/color]"
            on_release: sm.current = "mapa"

        NavItem:
            text: "[color=f5b82e]SOLUNAR[/color]" if sm.current == "clima" else "[color=7f99a8]SOLUNAR[/color]"
            on_release: sm.current = "clima"

        Button:
            text: "CAM / IA"
            background_normal: ""
            background_color: 0, 0, 0, 0
            color: 0.043, 0.082, 0.106, 1
            bold: True
            font_size: "11sp"
            on_release: sm.current = "ia"
            canvas.before:
                Color:
                    rgba: (0.176, 0.831, 0.749, 1) if sm.current == "ia" else (0.961, 0.722, 0.180, 1)
                RoundedRectangle:
                    pos: self.x + dp(3), self.y + dp(4)
                    size: self.width - dp(6), self.height - dp(8)
                    radius: [dp(14)]

        NavItem:
            text: "[color=f5b82e]PECES[/color]" if sm.current == "enciclopedia" else "[color=7f99a8]PECES[/color]"
            on_release: sm.current = "enciclopedia"

        NavItem:
            text: "[color=f5b82e]CLUB[/color]" if sm.current == "comunidad" else "[color=7f99a8]CLUB[/color]"
            on_release: sm.current = "comunidad"
"""


class ClickableFishCard(ButtonBehavior, BoxLayout):
    pass


class MoonPhaseIllustration(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.bind(pos=self._redraw, size=self._redraw)

    def _redraw(self, *args):
        self.canvas.clear()
        if self.width < 10:
            return
        cx, cy = self.center_x, self.center_y
        r = min(self.width, self.height) * 0.42
        with self.canvas:
            Color(0.05, 0.10, 0.14, 1)
            Ellipse(pos=(cx - r * 1.15, cy - r * 1.15), size=(r * 2.3, r * 2.3))
            Color(0.961, 0.722, 0.180, 1)
            Ellipse(pos=(cx - r, cy - r), size=(r * 2, r * 2))
            Color(0.05, 0.10, 0.14, 1)
            Ellipse(pos=(cx - r * 1.25, cy - r * 0.9), size=(r * 1.6, r * 1.85))
            Color(0.176, 0.831, 0.749, 0.9)
            Ellipse(pos=(self.x + dp(6), self.top - dp(12)), size=(dp(3), dp(3)))
            Ellipse(pos=(self.right - dp(10), self.y + dp(8)), size=(dp(2.5), dp(2.5)))


class TideBarChartWidget(Widget):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.heights = [0.7, 1.35, 0.6, 0.5, 1.25, 1.65, 1.0, 0.42, 0.9]
        self.labels = ["00h", "03h", "06h", "09h", "12h", "15h", "18h", "21h", "24h"]
        self.bind(pos=self._redraw, size=self._redraw)

    def set_spot_tides(self, spot_id):
        presets = {
            "mvd-escollera": [0.7, 1.4, 0.6, 0.5, 1.2, 1.65, 1.0, 0.42, 0.9],
            "can-santa-lucia": [0.65, 1.45, 0.55, 0.5, 1.3, 1.72, 1.05, 0.38, 0.85],
            "sjo-kiyu": [0.6, 1.3, 0.5, 0.45, 1.15, 1.50, 1.1, 0.40, 0.8],
            "mal-la-barra": [0.5, 1.25, 0.45, 0.4, 1.15, 1.40, 0.85, 0.30, 0.75],
            "roc-la-paloma": [0.5, 1.2, 0.4, 0.4, 1.25, 1.35, 0.75, 0.28, 0.7],
            "sal-salto-grande": [1.1, 1.0, 1.4, 1.6, 1.55, 1.45, 1.2, 1.05, 1.0],
            "rne-andresito": [1.0, 1.0, 1.05, 1.1, 1.1, 1.08, 1.05, 1.0, 1.0],
        }
        self.heights = presets.get(spot_id, presets["mvd-escollera"])
        self._redraw()

    def _redraw(self, *args):
        self.canvas.clear()
        self.clear_widgets()
        if self.width < 20 or self.height < 20:
            return
        max_h = max(self.heights) or 1.0
        n = len(self.heights)
        pad_x = dp(8)
        bar_area_w = self.width - pad_x * 2
        slot_w = bar_area_w / n
        bar_w = slot_w * 0.56
        base_y = self.y + dp(20)
        max_bar_h = self.height - dp(32)

        with self.canvas:
            Color(0.055, 0.102, 0.133, 1)
            RoundedRectangle(pos=self.pos, size=self.size, radius=[dp(12)])

            for idx, val in enumerate(self.heights):
                bh = max(dp(10), (val / max_h) * max_bar_h)
                bx = self.x + pad_x + idx * slot_w + (slot_w - bar_w) / 2.0
                if val >= max_h * 0.92:
                    Color(0.961, 0.722, 0.180, 1)
                else:
                    Color(0.176, 0.831, 0.749, 0.85)
                RoundedRectangle(pos=(bx, base_y), size=(bar_w, bh), radius=[dp(5), dp(5), dp(2), dp(2)])

        for idx, lbl_txt in enumerate(self.labels):
            lx = self.x + pad_x + idx * slot_w
            self.add_widget(Label(
                text=lbl_txt,
                font_size="9sp",
                color=(0.65, 0.76, 0.82, 1),
                size_hint=(None, None),
                size=(slot_w, dp(16)),
                pos=(lx, self.y + dp(2)),
            ))


class RootLayout(BoxLayout):
    header_icon_path = StringProperty("")
    current_spot_name = StringProperty("Escollera Sarandi y Canal Sur")
    current_spot_dept = StringProperty("Montevideo")
    current_spot_water = StringProperty("Estuario Salobre")
    current_spot_coords = StringProperty("GPS -34.9125, -56.2128")
    current_fish_score = NumericProperty(91)
    current_score_label = StringProperty("PIQUE FIRME")
    current_wind = StringProperty("14 km/h SE")
    current_pressure = StringProperty("1018 hPa")
    current_temps = StringProperty("19.5 C")
    current_field_report = StringProperty("")
    current_baits = StringProperty("")
    current_tide_state = StringProperty("")
    current_next_high = StringProperty("")
    current_next_low = StringProperty("")
    current_solunar_major = StringProperty("")
    current_solunar_minor = StringProperty("")
    current_moon_phase = StringProperty("")
    offline_pack_status = StringProperty("CARTA OFFLINE OK")

    ruler_fish_image = StringProperty("")
    ruler_fish_title = StringProperty("")
    dinara_ruler_result = StringProperty("")

    ai_featured_image = StringProperty("")
    ai_featured_title = StringProperty("")
    ai_featured_subtitle = StringProperty("")
    ai_response_text = StringProperty("")

    def __init__(self, db_dir=None, **kwargs):
        self.user_dir = db_dir or BASE_DIR
        self.photos_dir = os.path.join(self.user_dir, "photos")
        self.map_cache_dir = os.path.join(self.user_dir, "map_cache")
        try:
            os.makedirs(self.photos_dir, exist_ok=True)
            os.makedirs(self.map_cache_dir, exist_ok=True)
        except Exception:
            pass

        self.db = OfflineDatabase(db_dir=db_dir)
        self.ai = BaqueanoAIEngine()
        self.spots = self.db.get_spots()
        self.selected_spot = self.spots[0]
        self.active_fish_filter = "ALL"
        self.active_fish_query = ""
        self.ruler_species = FISH_SPECIES[0]
        self._map_initialized = False
        super().__init__(**kwargs)

    def on_kv_post(self, base_widget):
        self.header_icon_path = app_icon_path()
        self.select_spot(self.selected_spot)
        self.select_ruler_species("corvina_rubia")
        self.filter_species("ALL")
        self.refresh_community_feed()
        self._set_ai_default_for_spot()

    def _set_ai_default_for_spot(self):
        first_id = self.selected_spot["species_ids"].split(",")[0]
        self.ai_featured_image = fish_image_path(first_id)
        self.ai_featured_title = f"[color=f5b82e][b]El Baqueano en {self.selected_spot['department'].split('/')[0].strip()}[/b][/color]"
        self.ai_featured_subtitle = f"Fish Score {self.selected_spot['fish_score']}/100 - {self.selected_spot['pressure_hpa']} hPa"
        self.ai_response_text = self.ai.ask_tactical_coach("parte tactico", self.selected_spot)

    def select_spot(self, spot_dict):
        self.selected_spot = spot_dict
        self.current_spot_name = spot_dict["name"]
        self.current_spot_dept = spot_dict["department"]
        self.current_spot_water = spot_dict["water_type"]
        self.current_spot_coords = f"GPS {spot_dict['lat']:.3f}S, {abs(spot_dict['lng']):.3f}W  |  Prof: {spot_dict['depth_m']}"
        self.current_fish_score = spot_dict["fish_score"]
        self.current_score_label = spot_dict["score_label"]
        self.current_wind = f"{spot_dict['wind_kmh']} km/h {spot_dict['wind_dir'].split(' ')[0]}"
        self.current_pressure = f"{spot_dict['pressure_hpa']} hPa"
        self.current_temps = f"{spot_dict['temp_water']}C"
        self.current_field_report = spot_dict["field_report"]
        self.current_baits = spot_dict["top_baits"]
        self.current_tide_state = spot_dict["tide_state"]
        self.current_next_high = spot_dict["next_high"]
        self.current_next_low = spot_dict["next_low"]
        self.current_solunar_major = spot_dict["solunar_major"]
        self.current_solunar_minor = spot_dict["solunar_minor"]
        self.current_moon_phase = spot_dict["moon_phase"]

        if spot_dict["downloaded"]:
            self.offline_pack_status = f"CACHE OFFLINE ({spot_dict['offline_pack_mb']} MB)"
        else:
            self.offline_pack_status = f"GUARDAR SPOT ({spot_dict['offline_pack_mb']} MB)"

        if "map_widget" in self.ids:
            if not self._map_initialized:
                self._map_initialized = True
                self.ids.map_widget.configure(
                    self.spots, spot_dict, self.select_spot, cache_dir=self.map_cache_dir
                )
            else:
                self.ids.map_widget.update_selected_spot(spot_dict)

        if "tide_chart" in self.ids:
            self.ids.tide_chart.set_spot_tides(spot_dict["id"])
        self._populate_spot_fish_carousel()
        self._set_ai_default_for_spot()

    def _populate_spot_fish_carousel(self):
        if "spot_fish_carousel" not in self.ids:
            return
        box = self.ids.spot_fish_carousel
        box.clear_widgets()
        ids = self.selected_spot["species_ids"].split(",")

        for sp in FISH_SPECIES:
            if sp["id"] not in ids:
                continue

            card = ClickableFishCard(
                orientation="vertical",
                size_hint=(None, None),
                size=(dp(106), dp(120)),
                padding=dp(6),
                spacing=dp(3),
            )

            def _sync_bg(inst, val):
                inst.canvas.before.clear()
                with inst.canvas.before:
                    Color(0.075, 0.137, 0.176, 1)
                    RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(14)])
                    Color(0.18, 0.30, 0.37, 1)
                    Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(14)), width=1)

            card.bind(pos=_sync_bg, size=_sync_bg)

            img = Image(
                source=fish_image_path(sp["id"]),
                size_hint_y=0.66,
                allow_stretch=True,
                keep_ratio=True,
            )
            name_lbl = Label(
                text=sp["name"].split("(")[0].strip(),
                font_size="10.5sp",
                bold=True,
                color=(0.957, 0.945, 0.918, 1),
                size_hint_y=0.19,
                shorten=True,
                halign="center",
                text_size=(dp(94), None),
            )
            size_lbl = Label(
                text=f"Min {sp['min_cm']} cm",
                font_size="9.5sp",
                bold=True,
                color=(0.176, 0.831, 0.749, 1),
                size_hint_y=0.15,
            )

            card.add_widget(img)
            card.add_widget(name_lbl)
            card.add_widget(size_lbl)
            sp_ref = sp
            card.bind(on_release=lambda inst, s=sp_ref: self.open_fish_detail_modal(s))
            box.add_widget(card)

    def download_current_spot_pack(self):
        self.db.mark_spot_downloaded(self.selected_spot["id"])
        self.spots = self.db.get_spots()
        for s in self.spots:
            if s["id"] == self.selected_spot["id"]:
                self.select_spot(s)
                break

    def select_ruler_species(self, species_id):
        for sp in FISH_SPECIES:
            if sp["id"] == species_id:
                self.ruler_species = sp
                break
        self.ruler_fish_image = fish_image_path(self.ruler_species["id"])
        self.ruler_fish_title = f"[color=f4f1ea][b]{self.ruler_species['name']}[/b][/color]  [color=f5b82e](Min: {self.ruler_species['min_cm']} cm)[/color]"
        cm = self.ids.cm_slider.value if "cm_slider" in self.ids else 44
        self.update_dinara_ruler(cm)

    def update_dinara_ruler(self, cm_val):
        cm = int(cm_val)
        min_cm = self.ruler_species["min_cm"]
        if cm >= min_cm:
            self.dinara_ruler_result = (
                f"[color=2dd4bf][b]MEDIDA LEGAL: {cm} cm[/b][/color]\n"
                f"Supera el minimo DINARA ({min_cm} cm). {self.ruler_species['veda']}"
            )
        else:
            diff = min_cm - cm
            self.dinara_ruler_result = (
                f"[color=fb7185][b]JUVENIL BAJO TALLA: {cm} cm (faltan {diff} cm)[/b][/color]\n"
                f"Devolvelo al agua con manos mojadas para cuidar el recurso."
            )

    # --- CAMARA, GALERIA E IDENTIFICADOR VISUAL CON IA ---

    def scan_with_camera(self):
        open_camera_capture_modal(self.photos_dir, self._run_visual_ai_on_photo)

    def scan_with_gallery(self):
        open_gallery_picker_modal(self.photos_dir, self._run_visual_ai_on_photo)

    def _run_visual_ai_on_photo(self, photo_path):
        self.ai_featured_image = photo_path
        if "ai_preview_img" in self.ids:
            try:
                self.ids.ai_preview_img.reload()
            except Exception:
                pass
        self.ai_featured_title = "[color=2dd4bf][b]ANALIZANDO FOTO CON IA...[/b][/color]"
        self.ai_featured_subtitle = os.path.basename(photo_path)
        self.ai_response_text = "Procesando imagen de captura y verificando normativa DINARA / CARU..."

        spot_copy = dict(self.selected_spot)

        def _worker():
            title, sub, txt = self.ai.analyze_fish_photo(photo_path, spot_copy)
            Clock.schedule_once(lambda dt: self._apply_visual_ai_result(title, sub, txt), 0)

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_visual_ai_result(self, title, sub, txt):
        self.ai_featured_title = f"[color=f5b82e][b]{title}[/b][/color]"
        self.ai_featured_subtitle = sub
        self.ai_response_text = txt

    def scan_species_demo(self, species_id):
        for sp in FISH_SPECIES:
            if sp["id"] == species_id:
                self.ai_featured_image = fish_image_path(sp["id"])
                self.ai_featured_title = f"[color=2dd4bf][b]FICHA RAPIDA: {sp['name']}[/b][/color]"
                self.ai_featured_subtitle = f"{sp['scientific']}  |  Minimo: {sp['min_cm']} cm"
                self.ai_response_text = (
                    f"[color=f5b82e][b]Estado de Veda:[/b][/color] {sp['veda']}\n\n"
                    f"[color=2dd4bf][b]Como reconocerlo:[/b][/color] {sp['id_tips']}\n\n"
                    f"[color=f5b82e][b]Aparejo recomendado:[/b][/color] {sp['gear']}\n\n"
                    f"[color=2dd4bf][b]Mejores carnadas:[/b][/color] {sp['baits']}"
                )
                return

    def ask_baqueano(self, prompt_text):
        self.ai_featured_title = "[color=f5b82e][b]CONSULTANDO AL BAQUEANO...[/b][/color]"
        self.ai_featured_subtitle = f"Spot: {self.selected_spot['name']}"
        self.ai_response_text = "Analizando viento, barometro y marea..."
        spot_copy = dict(self.selected_spot)

        def _worker():
            ans = self.ai.ask_tactical_coach(prompt_text, spot_copy)
            Clock.schedule_once(lambda dt: self._apply_coach_answer(ans), 0)

        threading.Thread(target=_worker, daemon=True).start()

    def _apply_coach_answer(self, ans):
        self.ai_featured_title = "[color=f5b82e][b]CONSEJO DEL BAQUEANO IA[/b][/color]"
        self.ai_featured_subtitle = f"Spot: {self.selected_spot['name']}"
        self.ai_response_text = ans

    def submit_ai_question(self):
        txt = self.ids.ai_input.text.strip()
        if not txt:
            return
        self.ids.ai_input.text = ""
        self.ask_baqueano(txt)

    # --- ENCICLOPEDIA ---

    def on_search_species(self, text):
        self.active_fish_query = (text or "").strip().lower()
        self.filter_species(self.active_fish_filter)

    def filter_species(self, mode):
        self.active_fish_filter = mode
        if "encyclopedia_list" not in self.ids:
            return
        container = self.ids.encyclopedia_list
        container.clear_widgets()
        zone_ids = self.selected_spot["species_ids"].split(",")

        for sp in FISH_SPECIES:
            if mode == "SALADA" and "Salada" not in sp["water"] and "Salobre" not in sp["water"]:
                continue
            if mode == "DULCE" and "Dulce" not in sp["water"]:
                continue
            if mode == "ZONA" and sp["id"] not in zone_ids:
                continue
            if self.active_fish_query:
                hay = f"{sp['name']} {sp['scientific']} {sp['baits']} {sp['hotspots']}".lower()
                if self.active_fish_query not in hay:
                    continue

            card = ClickableFishCard(
                orientation="horizontal",
                size_hint_y=None,
                height=dp(110),
                padding=dp(10),
                spacing=dp(10),
            )

            def _draw_fish_card_bg(inst, val):
                inst.canvas.before.clear()
                with inst.canvas.before:
                    Color(0.075, 0.137, 0.176, 1)
                    RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(16)])
                    Color(0.16, 0.27, 0.34, 1)
                    Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(16)), width=1.1)

            card.bind(pos=_draw_fish_card_bg, size=_draw_fish_card_bg)

            img = Image(
                source=fish_image_path(sp["id"]),
                size_hint=(None, None),
                size=(dp(88), dp(88)),
                pos_hint={"center_y": 0.5},
                allow_stretch=True,
                keep_ratio=True,
            )

            info = BoxLayout(orientation="vertical", spacing=dp(2))
            water_color = "2dd4bf" if "Dulce" in sp["water"] else "f5b82e"
            info.add_widget(Label(
                text=f"[color={water_color}][b]{sp['water'].upper()}[/b][/color]  ·  [color=fb7185]Min {sp['min_cm']} cm[/color]",
                markup=True,
                font_size="10sp",
                halign="left",
                valign="middle",
                text_size=(dp(230), None),
                size_hint_y=0.22,
            ))
            info.add_widget(Label(
                text=f"[b]{sp['name']}[/b]",
                markup=True,
                font_size="14.5sp",
                color=(0.957, 0.945, 0.918, 1),
                halign="left",
                valign="middle",
                text_size=(dp(230), None),
                shorten=True,
                size_hint_y=0.28,
            ))
            info.add_widget(Label(
                text=f"[i]{sp['scientific']}[/i]  ({sp['avg_weight'].split('(')[0].strip()})",
                markup=True,
                font_size="10.5sp",
                color=(0.64, 0.75, 0.80, 1),
                halign="left",
                valign="middle",
                text_size=(dp(230), None),
                shorten=True,
                size_hint_y=0.22,
            ))
            info.add_widget(Label(
                text=f"[color=f5b82e]Carnada:[/color] {sp['baits']}",
                markup=True,
                font_size="10.5sp",
                color=(0.86, 0.91, 0.94, 1),
                halign="left",
                valign="middle",
                text_size=(dp(230), None),
                shorten=True,
                size_hint_y=0.28,
            ))

            card.add_widget(img)
            card.add_widget(info)
            sp_ref = sp
            card.bind(on_release=lambda inst, s=sp_ref: self.open_fish_detail_modal(s))
            container.add_widget(card)

    def open_fish_detail_modal(self, sp):
        modal = ModalView(size_hint=(0.94, 0.84), background_color=(0, 0, 0, 0.82))
        outer = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

        def _bg(inst, val):
            inst.canvas.before.clear()
            with inst.canvas.before:
                Color(0.075, 0.137, 0.176, 1)
                RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(20)])
                Color(0.961, 0.722, 0.180, 0.7)
                Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(20)), width=1.4)

        outer.bind(pos=_bg, size=_bg)

        outer.add_widget(Image(
            source=fish_image_path(sp["id"]),
            size_hint_y=None,
            height=dp(165),
            allow_stretch=True,
            keep_ratio=True,
        ))
        outer.add_widget(Label(
            text=f"[color=f4f1ea][b]{sp['name']}[/b][/color]\n[i][color=88a2b0]{sp['scientific']}  |  {sp['water']}[/color][/i]",
            markup=True,
            font_size="15sp",
            halign="center",
            size_hint_y=None,
            height=dp(42),
        ))

        sv = ScrollView(do_scroll_x=False)
        body = Label(
            text=(
                f"[color=f5b82e][b]Talla Minima DINARA / CARU:[/b][/color] {sp['min_cm']} cm\n"
                f"[color=2dd4bf][b]Peso Habitual:[/b][/color] {sp['avg_weight']}\n"
                f"[color=f5b82e][b]Mejor Temporada:[/b][/color] {sp['season']}\n\n"
                f"[color=2dd4bf][b]Habitat en Uruguay:[/b][/color]\n{sp['habitat']}\n\n"
                f"[color=f5b82e][b]Mejores Carnadas y Senuelos:[/b][/color]\n{sp['baits']}\n\n"
                f"[color=2dd4bf][b]Equipo y Aparejo Recomendado:[/b][/color]\n{sp['gear']}\n\n"
                f"[color=f5b82e][b]Pesqueros Clave:[/b][/color]\n{sp['hotspots']}\n\n"
                f"[color=2dd4bf][b]Como Identificarlo:[/b][/color]\n{sp['id_tips']}\n\n"
                f"[color=fb7185][b]Estado de Veda:[/b][/color]\n{sp['veda']}"
            ),
            markup=True,
            font_size="12.5sp",
            color=(0.93, 0.95, 0.96, 1),
            size_hint_y=None,
            padding=(dp(6), dp(6)),
        )
        body.bind(
            width=lambda i, v: setattr(i, "text_size", (v, None)),
            texture_size=lambda i, v: setattr(i, "height", v[1] + dp(16)),
        )
        sv.add_widget(body)
        outer.add_widget(sv)

        btn_close = Button(
            text="CERRAR FICHA",
            size_hint_y=None,
            height=dp(40),
            background_normal="",
            background_color=(0.961, 0.722, 0.180, 1),
            color=(0.043, 0.082, 0.106, 1),
            bold=True,
            font_size="12sp",
        )
        btn_close.bind(on_release=modal.dismiss)
        outer.add_widget(btn_close)

        modal.add_widget(outer)
        modal.open()

    # --- COMUNIDAD CON FOTOS REALES ---

    def refresh_community_feed(self):
        if "community_list" not in self.ids:
            return
        container = self.ids.community_list
        container.clear_widgets()

        for c in self.db.get_catches():
            card = BoxLayout(
                orientation="vertical",
                size_hint_y=None,
                padding=dp(10),
                spacing=dp(6),
            )
            card.bind(minimum_height=card.setter("height"))

            def _bg(inst, val):
                inst.canvas.before.clear()
                with inst.canvas.before:
                    Color(0.075, 0.137, 0.176, 1)
                    RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(16)])
                    Color(0.16, 0.27, 0.34, 1)
                    Line(rounded_rectangle=(inst.x, inst.y, inst.width, inst.height, dp(16)), width=1.1)

            card.bind(pos=_bg, size=_bg)

            user_photo = c.get("photo_path") or ""
            has_real_photo = bool(user_photo and os.path.isfile(user_photo))
            img_source = user_photo if has_real_photo else match_species_image_by_name(c["species"])

            top_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(72), spacing=dp(10))
            fish_img = Image(
                source=img_source,
                size_hint=(None, None),
                size=(dp(68), dp(68)),
                allow_stretch=True,
                keep_ratio=True,
            )
            rel_tag = "[color=2dd4bf]DEVUELTO[/color]" if c["released"] else "[color=f5b82e]TALLA LEGAL[/color]"
            photo_badge = "  [color=f5b82e][FOTO REAL][/color]" if has_real_photo else ""
            meta = Label(
                text=(
                    f"[b]{c['fisher']}[/b]  [size=10sp][color=88a2b0]{c['time_ago']}[/color][/size]{photo_badge}\n"
                    f"[color=f5b82e][b]{c['species']} - {c['weight_kg']} kg ({c['length_cm']} cm)[/b][/color]\n"
                    f"[size=11sp]{c['spot_name']}  |  {rel_tag}[/size]"
                ),
                markup=True,
                font_size="12sp",
                halign="left",
                valign="middle",
            )
            meta.bind(width=lambda i, v: setattr(i, "text_size", (v, None)))
            top_row.add_widget(fish_img)
            top_row.add_widget(meta)
            card.add_widget(top_row)

            # Si el usuario subio una foto real, mostrarla tambien en formato grande tipo post
            if has_real_photo:
                card.add_widget(Image(
                    source=user_photo,
                    size_hint_y=None,
                    height=dp(160),
                    allow_stretch=True,
                    keep_ratio=True,
                ))

            cmt = Label(
                text=f"\"{c['comment']}\"\n[color=2dd4bf]Carnada:[/color] {c['bait']}",
                markup=True,
                font_size="11.5sp",
                color=(0.88, 0.92, 0.95, 1),
                size_hint_y=None,
            )
            cmt.bind(
                width=lambda i, v: setattr(i, "text_size", (v, None)),
                texture_size=lambda i, v: setattr(i, "height", v[1] + dp(4)),
            )
            card.add_widget(cmt)

            foot = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(30))
            like_btn = Button(
                text=f"APLAUDIR CAPTURA ({c['likes']})",
                size_hint_x=None,
                width=dp(165),
                background_normal="",
                background_color=(0.10, 0.18, 0.23, 1),
                color=(0.961, 0.722, 0.180, 1),
                font_size="10.5sp",
                bold=True,
            )
            cid = c["id"]
            like_btn.bind(on_release=lambda inst, catch_id=cid: self._like_catch(catch_id))
            foot.add_widget(like_btn)
            foot.add_widget(Widget())
            card.add_widget(foot)

            container.add_widget(card)

    def _like_catch(self, catch_id):
        try:
            conn = self.db._connect()
            conn.execute("UPDATE catches SET likes = likes + 1 WHERE id = ?", (catch_id,))
            conn.commit()
            if self.db.mem_conn is None:
                conn.close()
        except Exception:
            pass
        self.refresh_community_feed()

    def open_spot_selector(self):
        modal = ModalView(size_hint=(0.92, 0.74), background_color=(0, 0, 0, 0.84))
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

        def _bg(inst, val):
            inst.canvas.before.clear()
            with inst.canvas.before:
                Color(0.075, 0.137, 0.176, 1)
                RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(18)])

        box.bind(pos=_bg, size=_bg)

        box.add_widget(Label(
            text="[color=f5b82e][b]ELEGIR PESQUERO DE URUGUAY[/b][/color]",
            markup=True,
            font_size="13sp",
            size_hint_y=None,
            height=dp(26),
        ))

        for sp in self.spots:
            is_sel = sp["id"] == self.selected_spot["id"]
            btn = Button(
                text=f"[{sp['fish_score']}]  {sp['department'].split('/')[0].strip()} - {sp['name']}",
                background_normal="",
                background_color=(0.961, 0.722, 0.180, 1) if is_sel else (0.10, 0.18, 0.23, 1),
                color=(0.043, 0.082, 0.106, 1) if is_sel else (0.957, 0.945, 0.918, 1),
                font_size="12sp",
                bold=True,
            )
            btn.bind(on_release=lambda inst, s=sp: (self.select_spot(s), modal.dismiss()))
            box.add_widget(btn)

        modal.add_widget(box)
        modal.open()

    def open_new_catch_modal(self):
        modal = ModalView(size_hint=(0.94, 0.80), background_color=(0, 0, 0, 0.86))
        box = BoxLayout(orientation="vertical", padding=dp(14), spacing=dp(8))

        def _bg(inst, val):
            inst.canvas.before.clear()
            with inst.canvas.before:
                Color(0.075, 0.137, 0.176, 1)
                RoundedRectangle(pos=inst.pos, size=inst.size, radius=[dp(18)])

        box.bind(pos=_bg, size=_bg)

        box.add_widget(Label(
            text="[color=f5b82e][b]SUBIR NUEVO PIQUE CON FOTO[/b][/color]",
            markup=True,
            font_size="14sp",
            size_hint_y=None,
            height=dp(26),
        ))

        photo_state = {"path": ""}
        preview_row = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(68), spacing=dp(8))
        preview_img = Image(
            source=fish_image_path("corvina_rubia"),
            size_hint=(None, None),
            size=(dp(64), dp(64)),
            allow_stretch=True,
            keep_ratio=True,
        )
        photo_btns = BoxLayout(orientation="vertical", spacing=dp(4))
        photo_status = Label(
            text="Adjunta una foto real (opcional)",
            font_size="10.5sp",
            color=(0.75, 0.84, 0.88, 1),
            size_hint_y=None,
            height=dp(18),
            halign="left",
        )
        photo_status.bind(width=lambda i, v: setattr(i, "text_size", (v, None)))

        def _on_attached_photo(p):
            photo_state["path"] = p
            preview_img.source = p
            preview_img.reload()
            photo_status.text = f"Foto lista: {os.path.basename(p)}"

        btn_row = BoxLayout(orientation="horizontal", spacing=dp(6))
        b_cam = Button(
            text="SACAR FOTO",
            background_normal="",
            background_color=(0.961, 0.722, 0.180, 1),
            color=(0.043, 0.082, 0.106, 1),
            font_size="10.5sp",
            bold=True,
        )
        b_cam.bind(on_release=lambda *a: open_camera_capture_modal(self.photos_dir, _on_attached_photo))
        b_gal = Button(
            text="GALERIA",
            background_normal="",
            background_color=(0.176, 0.831, 0.749, 1),
            color=(0.043, 0.082, 0.106, 1),
            font_size="10.5sp",
            bold=True,
        )
        b_gal.bind(on_release=lambda *a: open_gallery_picker_modal(self.photos_dir, _on_attached_photo))
        btn_row.add_widget(b_cam)
        btn_row.add_widget(b_gal)

        photo_btns.add_widget(photo_status)
        photo_btns.add_widget(btn_row)
        preview_row.add_widget(preview_img)
        preview_row.add_widget(photo_btns)
        box.add_widget(preview_row)

        in_fisher = TextInput(hint_text="Tu nombre o apodo (Ej: Mati UY)", multiline=False)
        in_species = TextInput(hint_text="Especie (Ej: Corvina Rubia / Dorado)", text="Corvina Rubia", multiline=False)
        in_weight = TextInput(hint_text="Peso en kg (Ej: 3.6)", text="3.5", multiline=False)
        in_bait = TextInput(hint_text="Carnada o senuelo usado", text="Camaron atado", multiline=False)
        in_comment = TextInput(hint_text="Contale a la barra como salio...", multiline=False)

        for w in (in_fisher, in_species, in_weight, in_bait, in_comment):
            w.background_color = (0.10, 0.18, 0.23, 1)
            w.foreground_color = (0.96, 0.95, 0.92, 1)
            box.add_widget(w)

        def _save(*args):
            try:
                w_kg = float(in_weight.text.strip() or "3.0")
            except ValueError:
                w_kg = 3.0
            self.db.add_catch(
                fisher=in_fisher.text.strip() or "Pescador Oriental",
                spot_id=self.selected_spot["id"],
                spot_name=self.selected_spot["name"],
                species=in_species.text.strip() or "Corvina Rubia",
                weight_kg=w_kg,
                length_cm=55,
                bait=in_bait.text.strip() or "Camaron",
                comment=in_comment.text.strip() or "Pique registrado desde GPS.",
                released=1,
                photo_path=photo_state["path"],
            )
            self.refresh_community_feed()
            modal.dismiss()

        foot_btns = BoxLayout(orientation="horizontal", size_hint_y=None, height=dp(42), spacing=dp(8))
        b_cancel = Button(
            text="CANCELAR",
            background_normal="",
            background_color=(0.14, 0.22, 0.27, 1),
            color=(0.95, 0.94, 0.91, 1),
            bold=True,
        )
        b_cancel.bind(on_release=modal.dismiss)
        b_save = Button(
            text="GUARDAR PIQUE",
            background_normal="",
            background_color=(0.961, 0.722, 0.180, 1),
            color=(0.043, 0.082, 0.106, 1),
            bold=True,
        )
        b_save.bind(on_release=_save)
        foot_btns.add_widget(b_cancel)
        foot_btns.add_widget(b_save)
        box.add_widget(foot_btns)

        modal.add_widget(box)
        modal.open()


def build_root(user_data_dir):
    """Construye la interfaz ilustrada completa. Lo llama main.py dentro de un try/except."""
    Builder.load_string(KV_INTERFACE)
    return RootLayout(db_dir=user_data_dir)
