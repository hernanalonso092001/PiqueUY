# -*- coding: utf-8 -*-
"""
Mapa Hibrido Interactivo de PiqueUY para Android:
- Modo MAPA REAL (OpenStreetMap con zoom tactil y cache offline en user_data_dir/map_cache)
- Modo SATELITE REAL (Esri World Imagery de costas, escolleras y rios de Uruguay)
- Modo CARTA OFFLINE (Mapa ilustrativo vectorial OpenGL 100% sin internet)
"""

import os
from kivy.metrics import dp
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.button import Button
from kivy.uix.label import Label
from kivy.graphics import Color, Line, Ellipse, RoundedRectangle, Triangle

try:
    from kivy_garden.mapview import MapView, MapMarker, MapSource
    HAS_MAPVIEW = True
except Exception:
    HAS_MAPVIEW = False


class UruguayIllustratedMapWidget(FloatLayout):
    """Carta ilustrativa vectorial en OpenGL (100% offline, respaldo instantaneo)."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.spots = []
        self.selected_spot_id = "mvd-escollera"
        self.on_spot_selected = None
        self.bind(pos=self.redraw_map, size=self.redraw_map)

    def set_spots(self, spots, selected_id, callback):
        self.spots = spots
        self.selected_spot_id = selected_id
        self.on_spot_selected = callback
        self.redraw_map()

    def redraw_map(self, *args):
        self.canvas.before.clear()
        self.clear_widgets()
        if self.width <= 10 or self.height <= 10:
            return

        with self.canvas.before:
            Color(0.047, 0.105, 0.145, 1)
            RoundedRectangle(pos=self.pos, size=self.size)

            Color(0.12, 0.24, 0.31, 0.45)
            for i in range(1, 6):
                gx = self.x + (self.width / 6.0) * i
                Line(points=[gx, self.y, gx, self.top], width=1)
            for j in range(1, 5):
                gy = self.y + (self.height / 5.0) * j
                Line(points=[self.x, gy, self.right, gy], width=1)

            def pt(nx, ny):
                return (self.x + nx * self.width, self.y + ny * self.height)

            Color(0.11, 0.21, 0.20, 0.92)
            center = pt(0.50, 0.56)
            uy_border = [
                pt(0.20, 0.87), pt(0.45, 0.88), pt(0.74, 0.72), pt(0.89, 0.45),
                pt(0.81, 0.27), pt(0.67, 0.16), pt(0.49, 0.14), pt(0.33, 0.22),
                pt(0.25, 0.28), pt(0.21, 0.42), pt(0.20, 0.60), pt(0.19, 0.75),
            ]
            for idx in range(len(uy_border)):
                p1 = uy_border[idx]
                p2 = uy_border[(idx + 1) % len(uy_border)]
                Triangle(points=[center[0], center[1], p1[0], p1[1], p2[0], p2[1]])

            border_flat = []
            for p in uy_border + [uy_border[0]]:
                border_flat.extend([p[0], p[1]])
            Color(0.23, 0.42, 0.38, 0.9)
            Line(points=border_flat, width=dp(1.4))

            coast_pts = [
                pt(0.19, 0.86), pt(0.19, 0.74), pt(0.20, 0.56), pt(0.21, 0.40),
                pt(0.26, 0.27), pt(0.34, 0.21), pt(0.42, 0.17), pt(0.49, 0.14),
                pt(0.67, 0.16), pt(0.81, 0.27), pt(0.89, 0.44),
            ]
            c_flat = []
            for p in coast_pts:
                c_flat.extend([p[0], p[1]])
            Color(0.176, 0.831, 0.749, 0.9)
            Line(points=c_flat, width=dp(2.6))

            rn_pts = [pt(0.21, 0.40), pt(0.35, 0.46), pt(0.47, 0.51), pt(0.66, 0.60)]
            rn_flat = []
            for p in rn_pts:
                rn_flat.extend([p[0], p[1]])
            Color(0.38, 0.78, 0.98, 0.85)
            Line(points=rn_flat, width=dp(2.2))

        coord_positions = {
            "sal-salto-grande": (0.19, 0.73),
            "rne-andresito": (0.47, 0.52),
            "sjo-kiyu": (0.31, 0.25),
            "can-santa-lucia": (0.41, 0.21),
            "mvd-escollera": (0.50, 0.12),
            "mal-la-barra": (0.68, 0.15),
            "roc-la-paloma": (0.82, 0.28),
        }

        for sp in self.spots:
            nx, ny = coord_positions.get(sp["id"], (0.5, 0.5))
            px = self.x + nx * self.width
            py = self.y + ny * self.height
            is_sel = sp["id"] == self.selected_spot_id

            btn = Button(
                text=f"{sp['fish_score']} · {sp['department'].split('/')[0].strip()[:6]}",
                size_hint=(None, None),
                size=(dp(88), dp(28)),
                pos=(px - dp(44), py - dp(14)),
                background_normal="",
                background_color=(0, 0, 0, 0),
                color=(0.043, 0.082, 0.106, 1) if is_sel else (0.957, 0.945, 0.918, 1),
                font_size="10sp",
                bold=True,
            )
            with btn.canvas.before:
                if is_sel:
                    Color(0.961, 0.722, 0.180, 0.28)
                    Ellipse(pos=(btn.x - dp(6), btn.y - dp(6)), size=(btn.width + dp(12), btn.height + dp(12)))
                    Color(0.961, 0.722, 0.180, 1)
                else:
                    Color(0.075, 0.137, 0.176, 0.96)
                RoundedRectangle(pos=btn.pos, size=btn.size, radius=[dp(11)])
                Color(0.957, 0.945, 0.918, 1) if is_sel else Color(0.176, 0.831, 0.749, 0.85)
                Line(rounded_rectangle=(btn.x, btn.y, btn.width, btn.height, dp(11)), width=1.2)

            spot_ref = sp
            btn.bind(on_release=lambda inst, s=spot_ref: self.on_spot_selected(s) if self.on_spot_selected else None)
            self.add_widget(btn)


class HybridUruguayMapPanel(FloatLayout):
    """
    Contenedor principal del Mapa en PiqueUY:
    Permite alternar entre Mapa Real OSM (con zoom y cache offline), Satelite Esri y Carta Vectorial Offline.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self.spots = []
        self.selected_spot = None
        self.on_spot_selected = None
        self.cache_dir = None
        self.mode = "osm" if HAS_MAPVIEW else "carta"

        self.map_container = FloatLayout(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})
        self.add_widget(self.map_container)

        self.live_map = None
        self.live_markers = []
        self.carta_widget = UruguayIllustratedMapWidget(size_hint=(1, 1), pos_hint={"x": 0, "y": 0})

        # Controles flotantes superiores (Selector de capa: MAPA | SATELITE | CARTA)
        top_bar = BoxLayout(
            orientation="horizontal",
            size_hint=(None, None),
            size=(dp(236), dp(30)),
            pos_hint={"x": 0.025, "top": 0.965},
            spacing=dp(4),
        )
        self.btn_osm = self._make_chip("MAPA REAL", lambda *a: self.set_mode("osm"))
        self.btn_sat = self._make_chip("SATELITE", lambda *a: self.set_mode("sat"))
        self.btn_carta = self._make_chip("OFFLINE", lambda *a: self.set_mode("carta"))
        top_bar.add_widget(self.btn_osm)
        top_bar.add_widget(self.btn_sat)
        top_bar.add_widget(self.btn_carta)
        self.add_widget(top_bar)

        # Controles flotantes de Zoom (+/-) y Centrar Spot a la derecha
        zoom_bar = BoxLayout(
            orientation="vertical",
            size_hint=(None, None),
            size=(dp(38), dp(116)),
            pos_hint={"right": 0.975, "y": 0.08},
            spacing=dp(5),
        )
        zoom_bar.add_widget(self._make_zoom_btn("+", lambda *a: self.change_zoom(1)))
        zoom_bar.add_widget(self._make_zoom_btn("-", lambda *a: self.change_zoom(-1)))
        zoom_bar.add_widget(self._make_zoom_btn("GPS", lambda *a: self.center_on_selected()))
        self.add_widget(zoom_bar)

        self._update_chip_colors()

    def _make_chip(self, text, cb):
        b = Button(
            text=text,
            background_normal="",
            background_color=(0.075, 0.137, 0.176, 0.92),
            color=(0.957, 0.945, 0.918, 1),
            font_size="9.5sp",
            bold=True,
        )
        b.bind(on_release=cb)
        return b

    def _make_zoom_btn(self, text, cb):
        b = Button(
            text=text,
            background_normal="",
            background_color=(0.075, 0.137, 0.176, 0.94),
            color=(0.961, 0.722, 0.180, 1),
            font_size="12sp" if len(text) == 1 else "9.5sp",
            bold=True,
        )
        b.bind(on_release=cb)
        return b

    def _update_chip_colors(self):
        pairs = [("osm", self.btn_osm), ("sat", self.btn_sat), ("carta", self.btn_carta)]
        for key, btn in pairs:
            if self.mode == key:
                btn.background_color = (0.961, 0.722, 0.180, 1)
                btn.color = (0.043, 0.082, 0.106, 1)
            else:
                btn.background_color = (0.075, 0.137, 0.176, 0.92)
                btn.color = (0.957, 0.945, 0.918, 1)

    def configure(self, spots, selected_spot, callback, cache_dir=None):
        self.spots = spots
        self.selected_spot = selected_spot
        self.on_spot_selected = callback
        if cache_dir:
            self.cache_dir = cache_dir
            try:
                os.makedirs(self.cache_dir, exist_ok=True)
            except Exception:
                self.cache_dir = None
        self._render_active_mode()

    def set_mode(self, new_mode):
        if new_mode in ("osm", "sat") and not HAS_MAPVIEW:
            new_mode = "carta"
        self.mode = new_mode
        self._update_chip_colors()
        self._render_active_mode()

    def _build_map_source(self):
        if self.mode == "sat":
            return MapSource(
                url="https://server.arcgisonline.com/ArcGIS/rest/services/World_Imagery/MapServer/tile/{z}/{y}/{x}",
                cache_key="esri_sat_uy",
                tile_size=256,
                image_ext="jpg",
                attribution="Esri World Imagery",
                min_zoom=3,
                max_zoom=17,
            )
        return MapSource(
            url="https://tile.openstreetmap.org/{z}/{x}/{y}.png",
            cache_key="osm_uy",
            tile_size=256,
            image_ext="png",
            attribution="OpenStreetMap",
            min_zoom=3,
            max_zoom=17,
        )

    def _render_active_mode(self):
        self.map_container.clear_widgets()
        if not self.spots or not self.selected_spot:
            return

        if self.mode == "carta" or not HAS_MAPVIEW:
            self.live_map = None
            self.map_container.add_widget(self.carta_widget)
            self.carta_widget.set_spots(self.spots, self.selected_spot["id"], self.on_spot_selected)
            return

        try:
            src = self._build_map_source()
            kwargs = {
                "lat": self.selected_spot["lat"],
                "lon": self.selected_spot["lng"],
                "zoom": 10,
                "map_source": src,
                "size_hint": (1, 1),
                "pos_hint": {"x": 0, "y": 0},
            }
            if self.cache_dir:
                kwargs["cache_dir"] = self.cache_dir

            mv = MapView(**kwargs)
            self.live_map = mv
            self.live_markers = []

            for sp in self.spots:
                is_sel = sp["id"] == self.selected_spot["id"]
                marker = MapMarker(lat=sp["lat"], lon=sp["lng"])
                # Boton etiqueta tactil sobre cada marcador GPS
                pin_btn = Button(
                    text=f"{sp['fish_score']} {sp['department'].split('/')[0].strip()[:5]}",
                    size_hint=(None, None),
                    size=(dp(76), dp(24)),
                    background_normal="",
                    background_color=(0.961, 0.722, 0.180, 1) if is_sel else (0.075, 0.137, 0.176, 0.95),
                    color=(0.043, 0.082, 0.106, 1) if is_sel else (0.957, 0.945, 0.918, 1),
                    font_size="9.5sp",
                    bold=True,
                )
                spot_ref = sp
                pin_btn.bind(on_release=lambda inst, s=spot_ref: self._handle_marker_tap(s))
                marker.add_widget(pin_btn)
                mv.add_marker(marker)
                self.live_markers.append((sp["id"], pin_btn))

            self.map_container.add_widget(mv)
        except Exception:
            # Si falla por algun motivo de red/tiles, cae suave a la Carta Offline
            self.mode = "carta"
            self._update_chip_colors()
            self.map_container.add_widget(self.carta_widget)
            self.carta_widget.set_spots(self.spots, self.selected_spot["id"], self.on_spot_selected)

    def _handle_marker_tap(self, spot):
        if self.on_spot_selected:
            self.on_spot_selected(spot)

    def update_selected_spot(self, spot):
        self.selected_spot = spot
        if self.mode == "carta" or self.live_map is None:
            self.carta_widget.set_spots(self.spots, spot["id"], self.on_spot_selected)
            return

        # Centrar suavemente y actualizar colores de los pines
        try:
            self.live_map.center_on(spot["lat"], spot["lng"])
            for sid, btn in self.live_markers:
                if sid == spot["id"]:
                    btn.background_color = (0.961, 0.722, 0.180, 1)
                    btn.color = (0.043, 0.082, 0.106, 1)
                else:
                    btn.background_color = (0.075, 0.137, 0.176, 0.95)
                    btn.color = (0.957, 0.945, 0.918, 1)
        except Exception:
            pass

    def change_zoom(self, delta):
        if self.live_map is not None:
            try:
                new_z = max(5, min(16, int(self.live_map.zoom) + delta))
                self.live_map.zoom = new_z
            except Exception:
                pass

    def center_on_selected(self):
        if self.live_map is not None and self.selected_spot:
            try:
                self.live_map.center_on(self.selected_spot["lat"], self.selected_spot["lng"])
                self.live_map.zoom = 11
            except Exception:
                pass
