"""Interfaccia da telefono. Si guarda, non si ascolta."""

from __future__ import annotations

from pathlib import Path

import flet as ft

from vybe.storage import Library
from vybe.styles import (
    BRASS,
    CREAM,
    GENRES,
    HOME_INK,
    HOME_LINE,
    HOME_RAISED,
    KIND_LABEL,
    MOODS,
    MUTED,
    ORDER,
    STYLES,
    get_style,
)


def schede(count: int) -> str:
    return "1 scheda" if count == 1 else f"{count} schede"


def tags_of(value: str) -> list[str]:
    return [part.strip() for part in (value or "").replace(";", ",").split(",") if part.strip()]


def secondary_line(work: dict) -> str:
    if work["kind"] == "artista":
        return work["genre"] or "Artista"
    return work["artist"] or "Artista non indicato"


class VybeApp:
    def __init__(self, page: ft.Page, library: Library) -> None:
        self.page = page
        self.lib = library
        self.route = ("home",)
        self.style_filter: str | None = None
        self.kind_filter: str | None = None
        self.query = ""
        self.draft: dict = {}
        self.results: ft.Column | None = None
        self.cover_image: ft.Image | None = None
        self.cover_box_container: ft.Container | None = None
        self.shelf_cover_image: ft.Image | None = None
        self.shelf_cover_container: ft.Container | None = None
        self.shelf_cover_hint: ft.Text | None = None
        self.f_custom_genre: ft.TextField | None = None
        self.active_dialog: ft.AlertDialog | None = None
        self.style_boxes: dict[str, ft.Container] = {}
        self.kind_boxes: dict[str, ft.Container] = {}
        self.shelf_boxes: dict[int, ft.Container] = {}
        self.picker = ft.FilePicker(on_result=self.on_pick)
        self.pick_mode = "cover"
        self.switcher: ft.AnimatedSwitcher | None = None
        page.overlay.append(self.picker)

    def start(self) -> None:
        self.page.title = "vYbe"
        self.page.theme_mode = ft.ThemeMode.DARK
        self.page.theme = ft.Theme(color_scheme_seed=BRASS)
        self.page.bgcolor = HOME_INK
        self.page.padding = 0
        self.page.spacing = 0
        window = self.page.window
        window.width = 420
        window.height = 880
        window.min_width = 360
        window.min_height = 680
        window.bgcolor = HOME_INK
        try:
            window.center()
        except Exception:
            pass
        self.switcher = ft.AnimatedSwitcher(
            content=ft.Container(expand=True),
            transition=ft.AnimatedSwitcherTransition.FADE,
            duration=260,
            reverse_duration=180,
            switch_in_curve=ft.AnimationCurve.EASE_OUT,
            switch_out_curve=ft.AnimationCurve.EASE_IN,
            expand=True,
        )
        self.page.add(ft.SafeArea(content=self.switcher, expand=True))
        self.open_home()

    def mount(self, body: ft.Control, ink: str, nav_index: int | None) -> None:
        self.page.bgcolor = ink
        self.page.navigation_bar = None if nav_index is None else self.navigation(nav_index)
        wrapped = ft.Container(
            key=f"{self.route}-{id(body)}",
            expand=True,
            bgcolor=ink,
            animate=ft.Animation(260, ft.AnimationCurve.EASE_OUT),
            content=body,
        )
        if self.switcher is not None:
            self.switcher.content = wrapped
        self.page.update()

    def navigation(self, index: int) -> ft.NavigationBar:
        return ft.NavigationBar(
            selected_index=index,
            bgcolor="#161310",
            indicator_color=BRASS,
            destinations=[
                ft.NavigationBarDestination(
                    icon=ft.Icons.LIBRARY_BOOKS_OUTLINED,
                    selected_icon=ft.Icons.LIBRARY_BOOKS,
                    label="Scaffali",
                ),
                ft.NavigationBarDestination(
                    icon=ft.Icons.GRID_VIEW,
                    selected_icon=ft.Icons.GRID_VIEW,
                    label="Catalogo",
                ),
                ft.NavigationBarDestination(icon=ft.Icons.ADD, selected_icon=ft.Icons.ADD, label="Nuova"),
            ],
            on_change=self.on_nav,
        )

    def on_nav(self, e: ft.ControlEvent) -> None:
        index = e.control.selected_index
        if index == 0:
            if self.route[0] != "home":
                self.open_home()
        elif index == 1:
            if self.route[0] != "catalog":
                self.open_catalog()
        elif index == 2:
            self.ask_create()

    def toast(self, message: str) -> None:
        snack = ft.SnackBar(content=ft.Text(message), bgcolor="#2c261f")
        if hasattr(self.page, "open"):
            self.page.open(snack)
        else:
            self.page.snack_bar = snack
            snack.open = True
            self.page.update()

    def show_dialog(self, dialog: ft.AlertDialog) -> None:
        self.active_dialog = dialog
        if hasattr(self.page, "open"):
            self.page.open(dialog)
        else:
            self.page.dialog = dialog
            dialog.open = True
            self.page.update()

    def hide_dialog(self) -> None:
        dialog = self.active_dialog or getattr(self.page, "dialog", None)
        self.active_dialog = None
        if dialog is None:
            return
        if hasattr(self.page, "close"):
            self.page.close(dialog)
        else:
            dialog.open = False
            self.page.update()

    def screen(self, controls: list[ft.Control]) -> ft.Column:
        return ft.Column(
            expand=True,
            scroll=ft.ScrollMode.AUTO,
            spacing=16,
            controls=controls,
        )

    def shelf_genre_label(self, shelf: dict) -> str:
        custom = (shelf.get("custom_genre") or "").strip()
        if custom:
            return custom
        return get_style(shelf["style_key"]).name

    def open_home(self) -> None:
        self.route = ("home",)
        shelves = self.lib.list_shelves(self.style_filter)
        controls: list[ft.Control] = [
            ft.Container(height=8),
            ft.Container(padding=ft.padding.symmetric(horizontal=20), content=self.wordmark()),
            ft.Container(
                padding=ft.padding.symmetric(horizontal=20),
                content=ft.Text("Libreria personale. Niente play, solo schede.", size=13, color=MUTED),
            ),
            self.filter_row(),
        ]
        if self.lib.meta_get("tips") != "1":
            controls.append(self.tip_card())
        if not shelves:
            controls.append(
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=20),
                    content=ft.Text(
                        "Nessuno scaffale con questo filtro. Uno scaffale è un modo tuo di tenere insieme le schede.",
                        color=MUTED,
                        size=14,
                    ),
                )
            )
        for shelf in shelves:
            controls.append(
                ft.Container(padding=ft.padding.symmetric(horizontal=16), content=self.shelf_card(shelf))
            )
        controls.append(
            ft.Container(
                padding=ft.padding.only(left=20, right=20, bottom=12),
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.TextButton("Copia di sicurezza", icon=ft.Icons.SAVE_ALT, on_click=lambda e: self.start_export()),
                        ft.TextButton("Nuovo scaffale", icon=ft.Icons.ADD, on_click=lambda e: self.open_edit_shelf(None)),
                    ],
                ),
            )
        )
        self.mount(self.screen(controls), HOME_INK, 0)

    def wordmark(self) -> ft.Row:
        return ft.Row(
            spacing=0,
            controls=[
                ft.Text("v", size=40, italic=True, font_family="Georgia", color=BRASS, weight=ft.FontWeight.W_700),
                ft.Text("Ybe", size=40, font_family="Georgia", color=CREAM, weight=ft.FontWeight.W_600),
            ],
        )

    def filter_row(self) -> ft.Row:
        chips = [
            ft.Container(width=12),
            self.choice("Tutti", self.style_filter is None, BRASS, lambda e: self.set_style_filter(None)),
        ]
        for key in ORDER:
            style = STYLES[key]
            chips.append(
                self.choice(
                    style.name,
                    self.style_filter == key,
                    style.accent,
                    lambda e, name=key: self.set_style_filter(name),
                )
            )
        chips.append(ft.Container(width=12))
        return ft.Row(scroll=ft.ScrollMode.AUTO, spacing=8, controls=chips)

    def set_style_filter(self, key: str | None) -> None:
        self.style_filter = key
        self.open_home()

    def tip_card(self) -> ft.Container:
        return ft.Container(
            margin=ft.margin.symmetric(horizontal=16),
            padding=18,
            border_radius=22,
            bgcolor=HOME_RAISED,
            border=ft.border.all(1, HOME_LINE),
            content=ft.Column(
                spacing=8,
                controls=[
                    ft.Text("Come tenerla", size=16, color=CREAM, font_family="Georgia"),
                    ft.Text("Una scheda è un titolo, un artista e una copertina tua o disegnata.", size=13, color=MUTED),
                    ft.Text("Uno scaffale raggruppa le schede per genere, mood, momento o come vuoi.", size=13, color=MUTED),
                    ft.Text("Lo stile cambia solo i colori. La musica resta fuori da qui.", size=13, color=MUTED),
                    ft.TextButton("Ho capito", on_click=lambda e: self.dismiss_tips()),
                ],
            ),
        )

    def dismiss_tips(self) -> None:
        self.lib.meta_set("tips", "1")
        self.open_home()

    def shelf_visual(self, shelf: dict, size: float = 54, radius: int = 12) -> ft.Control:
        style = get_style(shelf["style_key"])
        cover_path = shelf.get("cover_path") or ""
        if cover_path and Path(cover_path).is_file():
            return ft.Container(
                width=size,
                height=size,
                border_radius=radius,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                bgcolor="#000000",
                content=ft.Image(src=cover_path, width=size, height=size, fit=ft.ImageFit.COVER),
            )
        thumbs = ft.Row(spacing=-12, controls=[])
        for thumb in shelf["thumbs"]:
            thumbs.controls.append(self.artwork(thumb, size, radius))
        if not shelf["thumbs"]:
            thumbs.controls.append(
                ft.Container(
                    width=size,
                    height=size,
                    border_radius=radius,
                    alignment=ft.alignment.center,
                    gradient=self.gradient(style),
                    content=ft.Icon(ft.Icons.ADD, color=CREAM, size=18),
                )
            )
        return thumbs

    def shelf_card(self, shelf: dict) -> ft.Container:
        style = get_style(shelf["style_key"])
        return ft.Container(
            border_radius=26,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            gradient=self.gradient(style),
            on_click=lambda e, shelf_id=shelf["id"]: self.open_shelf(shelf_id),
            ink=True,
            animate_scale=ft.Animation(150, ft.AnimationCurve.EASE_OUT),
            content=ft.Container(
                padding=18,
                content=ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    vertical_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[
                        ft.Column(
                            spacing=4,
                            expand=True,
                            controls=[
                                ft.Text(
                                    self.shelf_genre_label(shelf).upper(),
                                    size=11,
                                    color=style.accent,
                                    weight=ft.FontWeight.W_600,
                                ),
                                ft.Text(shelf["name"], size=26, font_family="Georgia", color=CREAM),
                                ft.Text(
                                    f"{schede(shelf['count'])} · {shelf['subtitle'] or style.line}",
                                    size=12,
                                    color="#efe6da",
                                    max_lines=2,
                                    overflow=ft.TextOverflow.ELLIPSIS,
                                ),
                            ],
                        ),
                        self.shelf_visual(shelf, 54, 12),
                    ],
                ),
            ),
        )

    def open_catalog(self) -> None:
        self.route = ("catalog",)
        self.results = ft.Column(spacing=14, controls=self.catalog_rows())
        search = ft.TextField(
            value=self.query,
            hint_text="Cerca titolo, artista, mood, etichetta",
            on_change=self.on_search,
            bgcolor=HOME_RAISED,
            color=CREAM,
            border_radius=16,
            border_color=HOME_LINE,
            focused_border_color=BRASS,
            cursor_color=BRASS,
            hint_style=ft.TextStyle(color="#6e655c"),
            prefix_icon=ft.Icons.SEARCH,
        )
        kinds = ft.Row(
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
            controls=[
                self.choice("Tutto", self.kind_filter is None, BRASS, lambda e: self.set_kind_filter(None)),
                self.choice("Canzoni", self.kind_filter == "canzone", BRASS, lambda e: self.set_kind_filter("canzone")),
                self.choice("Album", self.kind_filter == "album", BRASS, lambda e: self.set_kind_filter("album")),
                self.choice("Artisti", self.kind_filter == "artista", BRASS, lambda e: self.set_kind_filter("artista")),
            ],
        )
        body = self.screen(
            [
                ft.Container(
                    padding=ft.padding.only(left=20, right=20, top=16),
                    content=ft.Text("Catalogo", size=32, font_family="Georgia", color=CREAM),
                ),
                ft.Container(padding=ft.padding.symmetric(horizontal=20), content=search),
                ft.Container(padding=ft.padding.symmetric(horizontal=12), content=kinds),
                ft.Container(padding=ft.padding.symmetric(horizontal=16), content=self.results),
                ft.Container(height=8),
            ]
        )
        self.mount(body, HOME_INK, 1)

    def set_kind_filter(self, kind: str | None) -> None:
        self.kind_filter = kind
        self.open_catalog()

    def on_search(self, e: ft.ControlEvent) -> None:
        self.query = e.control.value or ""
        if self.results is None:
            return
        self.results.controls = self.catalog_rows()
        self.results.update()

    def catalog_rows(self) -> list[ft.Control]:
        works = self.lib.list_works(self.query, self.kind_filter)
        if not works:
            return [
                ft.Text(
                    "Nessuna scheda. Aggiungine una con titolo, artista e una copertina: la tua foto, o un disegno dell'app.",
                    color=MUTED,
                    size=14,
                )
            ]
        size = self.tile_size()
        rows: list[ft.Control] = []
        for index in range(0, len(works), 2):
            pair = works[index : index + 2]
            tiles = [self.work_tile(work, size, None) for work in pair]
            if len(tiles) == 1:
                tiles.append(ft.Container(expand=True))
            rows.append(ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.START, controls=tiles))
        return rows

    def tile_size(self) -> float:
        width = self.page.width or 420
        if width != width or width < 100:
            width = 420
        return max(130, min(220, (width - 56) / 2))

    def work_tile(self, work: dict, size: float, origin=None) -> ft.Container:
        style = get_style(work["style_key"])
        return ft.Container(
            expand=True,
            ink=True,
            border_radius=22,
            on_click=lambda e, work_id=work["id"], origin=origin: self.open_work(work_id, origin),
            content=ft.Column(
                spacing=8,
                controls=[
                    self.artwork(work, size, 22),
                    ft.Text(
                        work["title"],
                        size=15,
                        color=CREAM,
                        weight=ft.FontWeight.W_600,
                        max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Text(
                        secondary_line(work),
                        size=12,
                        color=MUTED,
                        max_lines=1,
                        overflow=ft.TextOverflow.ELLIPSIS,
                    ),
                    ft.Text(KIND_LABEL.get(work["kind"], work["kind"]), size=11, color=style.accent),
                ],
            ),
        )

    def artwork(self, work: dict, size: float, radius: int) -> ft.Container:
        style = get_style(work.get("style_key"))
        path = work.get("cover_path") or ""
        if path and Path(path).is_file():
            return ft.Container(
                width=size,
                height=size,
                border_radius=radius,
                clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                bgcolor="#000000",
                content=ft.Image(src=path, width=size, height=size, fit=ft.ImageFit.COVER),
            )
        letter = (work.get("title") or "v")[:1].upper()
        return ft.Container(
            width=size,
            height=size,
            border_radius=radius,
            alignment=ft.alignment.center,
            gradient=self.gradient(style),
            content=ft.Text(letter, size=size * 0.36, font_family="Georgia", color=CREAM),
        )

    def gradient(self, style) -> ft.LinearGradient:
        return ft.LinearGradient(
            begin=ft.alignment.top_left,
            end=ft.alignment.bottom_right,
            colors=list(style.colors),
        )

    def open_shelf(self, shelf_id: int) -> None:
        shelf = self.lib.get_shelf(shelf_id)
        if not shelf:
            self.toast("Questo scaffale non c'è più.")
            self.open_home()
            return
        self.route = ("shelf", shelf_id)
        style = get_style(shelf["style_key"])
        works = self.lib.list_works(shelf_id=shelf_id)
        tiles: list[ft.Control]
        if works:
            size = self.tile_size()
            tiles = []
            for index in range(0, len(works), 2):
                pair = [self.work_tile(work, size, ("shelf", shelf_id)) for work in works[index : index + 2]]
                if len(pair) == 1:
                    pair.append(ft.Container(expand=True))
                tiles.append(ft.Row(spacing=12, controls=pair))
        else:
            tiles = [ft.Text("Questo scaffale aspetta la prima scheda.", color=MUTED)]
        header_controls: list[ft.Control] = []
        cover_path = shelf.get("cover_path") or ""
        if cover_path and Path(cover_path).is_file():
            header_controls.append(
                ft.Container(
                    width=96,
                    height=96,
                    border_radius=20,
                    clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
                    bgcolor="#000000",
                    content=ft.Image(src=cover_path, width=96, height=96, fit=ft.ImageFit.COVER),
                )
            )
        header_controls.extend(
            [
                ft.Text(shelf["name"], size=34, font_family="Georgia", color=CREAM),
                ft.Text(shelf["subtitle"] or style.line, size=14, color=MUTED),
                ft.Text(schede(len(works)), size=12, color=style.accent),
            ]
        )
        body = self.screen(
            [
                self.top_bar(
                    self.shelf_genre_label(shelf),
                    self.open_home,
                    [ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_color=CREAM, tooltip="Modifica", on_click=lambda e: self.open_edit_shelf(shelf_id))],
                ),
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=20),
                    content=ft.Column(spacing=6, controls=header_controls),
                ),
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=16),
                    content=ft.Column(spacing=14, controls=tiles),
                ),
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=20),
                    content=ft.Column(
                        spacing=10,
                        controls=[
                            self.solid_button("Nuova scheda qui", style.accent, lambda e: self.open_edit_work(None, shelf_id)),
                            self.ghost_button("Metti una scheda già nel catalogo", lambda e: self.pick_existing(shelf_id)),
                            self.ghost_button("Elimina scaffale", lambda e: self.confirm_delete_shelf(shelf_id), danger=True),
                        ],
                    ),
                ),
                ft.Container(height=12),
            ]
        )
        self.mount(body, style.ink, None)

    def pick_existing(self, shelf_id: int) -> None:
        inside = {work["id"] for work in self.lib.list_works(shelf_id=shelf_id)}
        rows: list[ft.Control] = []
        for work in self.lib.list_works():
            if work["id"] in inside:
                label = "Già dentro"
                handler = None
            else:
                label = "Metti"
                handler = lambda e, work_id=work["id"]: self.link_existing(shelf_id, work_id)
            rows.append(
                ft.Row(
                    alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                    controls=[
                        ft.Column(
                            spacing=2,
                            expand=True,
                            controls=[
                                ft.Text(work["title"], color=CREAM, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS),
                                ft.Text(secondary_line(work), size=12, color=MUTED),
                            ],
                        ),
                        ft.TextButton(label, on_click=handler, disabled=handler is None),
                    ],
                )
            )
        if not rows:
            rows = [ft.Text("Il catalogo è vuoto.", color=MUTED)]
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Metti nello scaffale"),
            content=ft.Container(width=340, height=380, content=ft.Column(scroll=ft.ScrollMode.AUTO, controls=rows)),
            actions=[ft.TextButton("Chiudi", on_click=lambda e: self.hide_dialog())],
        )
        self.show_dialog(dialog)

    def link_existing(self, shelf_id: int, work_id: int) -> None:
        work = self.lib.get_work(work_id)
        if not work:
            return
        shelf_ids = list(dict.fromkeys([*work["shelf_ids"], shelf_id]))
        self.lib.update_work(work_id, shelf_ids=shelf_ids)
        self.hide_dialog()
        self.open_shelf(shelf_id)

    def open_work(self, work_id: int, origin=None) -> None:
        work = self.lib.get_work(work_id)
        if not work:
            self.toast("Questa scheda non c'è più.")
            self.open_catalog()
            return
        self.route = ("work", work_id, origin)
        style = get_style(work["style_key"])
        back = self.back_from(origin)
        pills = [self.static_pill(KIND_LABEL.get(work["kind"], work["kind"]), style.accent)]
        for value in (work["genre"], work["mood"], work["year"]):
            if value:
                pills.append(self.static_pill(value, style.accent))
        for tag in tags_of(work["tags"]):
            pills.append(self.static_pill(tag, CREAM))
        shelf_chips = []
        for shelf in self.lib.shelves_for(work_id):
            shelf_chips.append(
                self.choice(
                    shelf["name"],
                    True,
                    get_style(shelf["style_key"]).accent,
                    lambda e, shelf_id=shelf["id"]: self.open_shelf(shelf_id),
                )
            )
        cover_note = (
            "Copertina disegnata dall'app, non è l'artwork ufficiale."
            if work["cover_origin"] != "photo"
            else "Copertina tua."
        )
        blocks: list[ft.Control] = [
            self.top_bar(
                "Scheda",
                back,
                [ft.IconButton(ft.Icons.EDIT_OUTLINED, icon_color=CREAM, tooltip="Modifica", on_click=lambda e: self.open_edit_work(work_id))],
            ),
            ft.Container(
                padding=ft.padding.symmetric(horizontal=20),
                content=self.artwork(work, min(self.tile_size() * 2 + 12, 360), 28),
            ),
            ft.Container(
                padding=ft.padding.symmetric(horizontal=20),
                content=ft.Column(
                    spacing=6,
                    controls=[
                        ft.Text(work["title"], size=34, font_family="Georgia", color=CREAM),
                        ft.Text(secondary_line(work) if work["kind"] != "artista" else style.name, size=16, color=MUTED),
                    ],
                ),
            ),
            ft.Container(padding=ft.padding.symmetric(horizontal=16), content=ft.Row(wrap=True, spacing=8, run_spacing=8, controls=pills)),
        ]
        if work["note"]:
            blocks.append(
                ft.Container(
                    margin=ft.margin.symmetric(horizontal=16),
                    padding=16,
                    border_radius=18,
                    bgcolor="#ffffff10",
                    content=ft.Text(work["note"], size=14, color=CREAM),
                )
            )
        blocks.append(
            ft.Container(
                padding=ft.padding.symmetric(horizontal=20),
                content=ft.Column(
                    spacing=8,
                    controls=[
                        ft.Text("Scaffali", size=13, color=MUTED),
                        ft.Row(wrap=True, spacing=8, run_spacing=8, controls=shelf_chips)
                        if shelf_chips
                        else ft.Text("Non è ancora in uno scaffale.", size=13, color=MUTED),
                    ],
                ),
            )
        )
        blocks.append(ft.Container(padding=ft.padding.symmetric(horizontal=20), content=ft.Text(cover_note, size=12, color=MUTED)))
        blocks.append(
            ft.Container(
                padding=ft.padding.only(left=20, right=20, bottom=20),
                content=self.ghost_button("Elimina scheda", lambda e: self.confirm_delete_work(work_id), danger=True),
            )
        )
        self.mount(self.screen(blocks), style.ink, None)

    def back_from(self, origin):
        if origin and origin[0] == "shelf":
            shelf_id = origin[1]
            return lambda: self.open_shelf(shelf_id)
        return self.open_catalog

    def open_edit_work(self, work_id: int | None, preset_shelf: int | None = None) -> None:
        if work_id is None:
            self.draft = {
                "id": None,
                "kind": "album",
                "title": "",
                "artist": "",
                "genre": "",
                "mood": "",
                "year": "",
                "note": "",
                "tags": "",
                "style_key": "jazz",
                "cover_origin": "generated",
                "cover_path": "",
                "shelf_ids": set() if preset_shelf is None else {preset_shelf},
            }
            if preset_shelf is not None:
                shelf = self.lib.get_shelf(preset_shelf)
                if shelf:
                    self.draft["style_key"] = shelf["style_key"]
        else:
            work = self.lib.get_work(work_id)
            if not work:
                self.toast("Questa scheda non c'è più.")
                self.open_catalog()
                return
            self.draft = {
                "id": work_id,
                "kind": work["kind"],
                "title": work["title"],
                "artist": work["artist"],
                "genre": work["genre"],
                "mood": work["mood"],
                "year": work["year"],
                "note": work["note"],
                "tags": work["tags"],
                "style_key": work["style_key"],
                "cover_origin": work["cover_origin"],
                "cover_path": work["cover_path"],
                "shelf_ids": set(work["shelf_ids"]),
            }
        self.route = ("edit_work",)
        self.mount(self.work_form(), get_style(self.draft["style_key"]).ink, None)

    def work_form(self) -> ft.Column:
        accent = get_style(self.draft["style_key"]).accent
        self.f_title = self.field("Artista" if self.draft["kind"] == "artista" else "Titolo", self.draft["title"], accent)
        self.f_artist = self.field("Artista", self.draft["artist"], accent)
        self.f_artist.visible = self.draft["kind"] != "artista"
        self.f_genre = self.field("Genere", self.draft["genre"], accent)
        self.f_mood = self.field("Mood", self.draft["mood"], accent)
        self.f_year = self.field("Anno", self.draft["year"], accent)
        self.f_tags = self.field("Altro, separato da virgole", self.draft["tags"], accent, hint="vinile, dal vivo, estate")
        self.f_note = self.field("Nota tua", self.draft["note"], accent, multiline=True)
        self.f_title.on_blur = lambda e: self.refresh_preview()
        cover = self.form_cover(accent)
        shelves = self.lib.list_shelves()
        shelf_row = self.shelf_toggles(accent) if shelves else ft.Text("Puoi creare uno scaffale dopo. La scheda resta nel catalogo.", color=MUTED, size=13)
        return self.screen(
            [
                self.top_bar("Modifica scheda" if self.draft["id"] else "Nuova scheda", self.cancel_form),
                ft.Container(padding=ft.padding.symmetric(horizontal=20), content=cover),
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=20),
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Text("Che cosa è", size=13, color=MUTED),
                            self.kind_row(),
                            self.f_title,
                            self.f_artist,
                            self.f_genre,
                            self.suggestions(GENRES, self.pick_genre),
                            self.f_mood,
                            self.suggestions(MOODS, self.pick_mood),
                            self.f_year,
                            self.f_tags,
                            self.f_note,
                            ft.Text("Stile visivo", size=13, color=MUTED),
                            self.style_row(self.select_work_style),
                            ft.Text("Scaffali", size=13, color=MUTED),
                            shelf_row,
                            self.solid_button("Salva scheda", accent, lambda e: self.save_work()),
                        ],
                    ),
                ),
                ft.Container(height=16),
            ]
        )

    def form_cover(self, accent: str) -> ft.Column:
        path = self.draft["cover_path"] if self.draft["cover_origin"] == "photo" else ""
        if self.draft["cover_origin"] != "photo":
            path = self.lib.preview_cover(self.draft["title"] or "vYbe", self.draft["style_key"])
        self.cover_image = ft.Image(src=path, width=180, height=180, fit=ft.ImageFit.COVER, visible=bool(path))
        self.cover_box_container = ft.Container(
            width=180,
            height=180,
            border_radius=24,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            bgcolor="#000000",
            alignment=ft.alignment.center,
            content=self.cover_image,
            on_click=lambda e: self.start_cover(),
        )
        self.cover_hint = ft.Text(
            "Foto tua" if self.draft["cover_origin"] == "photo" else "Bozza disegnata. Cambia con lo stile e con il titolo.",
            size=12,
            color=MUTED,
        )
        actions = [
            ft.TextButton("Usa una foto", icon=ft.Icons.IMAGE_OUTLINED, on_click=lambda e: self.start_cover()),
        ]
        if self.draft["cover_origin"] == "photo":
            actions.append(ft.TextButton("Torna al disegno", on_click=lambda e: self.use_generated()))
        return ft.Column(
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self.cover_box_container,
                self.cover_hint,
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=actions),
            ],
        )

    def kind_row(self) -> ft.Row:
        self.kind_boxes = {}
        row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
        for key, label in KIND_LABEL.items():
            box = self.choice(label, self.draft["kind"] == key, get_style(self.draft["style_key"]).accent, lambda e, name=key: self.select_kind(name))
            self.kind_boxes[key] = box
            row.controls.append(box)
        return row

    def style_row(self, handler, include_other: bool = False) -> ft.Row:
        self.style_boxes = {}
        row = ft.Row(spacing=8, scroll=ft.ScrollMode.AUTO)
        is_other = bool(self.draft.get("use_custom_genre"))
        for key in ORDER:
            style = STYLES[key]
            selected = (not is_other and key == self.draft["style_key"])
            box = self.choice(style.name, selected, style.accent, lambda e, name=key: handler(name))
            self.style_boxes[key] = box
            row.controls.append(box)
        if include_other:
            other_box = self.choice("Altro", is_other, BRASS, lambda e: handler("__altro__"))
            self.style_boxes["__altro__"] = other_box
            row.controls.append(other_box)
        return row

    def shelf_toggles(self, accent: str) -> ft.Row:
        self.shelf_boxes = {}
        row = ft.Row(spacing=8, wrap=True, run_spacing=8)
        for shelf in self.lib.list_shelves():
            selected = shelf["id"] in self.draft["shelf_ids"]
            box = self.choice(shelf["name"], selected, accent, lambda e, shelf_id=shelf["id"]: self.toggle_shelf(shelf_id))
            self.shelf_boxes[shelf["id"]] = box
            row.controls.append(box)
        return row

    def select_kind(self, kind: str) -> None:
        self.draft["kind"] = kind
        accent = get_style(self.draft["style_key"]).accent
        for key, box in self.kind_boxes.items():
            self.mark(box, key == kind, accent)
        self.f_title.label = "Artista" if kind == "artista" else "Titolo"
        self.f_artist.visible = kind != "artista"
        self.f_title.update()
        self.f_artist.update()

    def select_work_style(self, key: str) -> None:
        self.draft["style_key"] = key
        for name, box in self.style_boxes.items():
            self.mark(box, name == key, STYLES[name].accent)
        accent = STYLES[key].accent
        for field in (self.f_title, self.f_artist, self.f_genre, self.f_mood, self.f_year, self.f_tags, self.f_note):
            field.focused_border_color = accent
            field.cursor_color = accent
            field.update()
        self.page.bgcolor = STYLES[key].ink
        self.page.update()
        self.refresh_preview()

    def toggle_shelf(self, shelf_id: int) -> None:
        chosen = self.draft["shelf_ids"]
        if shelf_id in chosen:
            chosen.remove(shelf_id)
        else:
            chosen.add(shelf_id)
        self.mark(self.shelf_boxes[shelf_id], shelf_id in chosen, get_style(self.draft["style_key"]).accent)

    def pick_genre(self, word: str) -> None:
        self.f_genre.value = word
        self.f_genre.update()

    def pick_mood(self, word: str) -> None:
        self.f_mood.value = word
        self.f_mood.update()

    def refresh_preview(self) -> None:
        if self.draft.get("cover_origin") == "photo" or self.cover_image is None:
            return
        title = (self.f_title.value or "").strip() or "vYbe"
        path = self.lib.preview_cover(title, self.draft["style_key"])
        self.cover_image.src = path
        self.cover_image.visible = True
        self.cover_image.update()

    def use_generated(self) -> None:
        self.draft["cover_origin"] = "generated"
        self.draft["cover_path"] = ""
        self.open_edit_work_keep()

    def open_edit_work_keep(self) -> None:
        self.capture_form()
        self.mount(self.work_form(), get_style(self.draft["style_key"]).ink, None)

    def capture_form(self) -> None:
        if not hasattr(self, "f_title"):
            return
        self.draft["title"] = self.f_title.value or ""
        self.draft["artist"] = self.f_artist.value or ""
        self.draft["genre"] = self.f_genre.value or ""
        self.draft["mood"] = self.f_mood.value or ""
        self.draft["year"] = self.f_year.value or ""
        self.draft["tags"] = self.f_tags.value or ""
        self.draft["note"] = self.f_note.value or ""

    def save_work(self) -> None:
        self.capture_form()
        title = self.draft["title"].strip()
        if not title:
            self.toast("Scrivi almeno il titolo.")
            return
        kind = self.draft["kind"]
        artist = "" if kind == "artista" else self.draft["artist"].strip()
        origin = self.draft["cover_origin"]
        cover_path = self.draft["cover_path"] if origin == "photo" else ""
        payload = dict(
            kind=kind,
            title=title,
            artist=artist,
            genre=self.draft["genre"].strip(),
            mood=self.draft["mood"].strip(),
            year=self.draft["year"].strip(),
            note=self.draft["note"].strip(),
            tags=self.draft["tags"].strip(),
            style_key=self.draft["style_key"],
            cover_origin=origin if origin == "photo" else "generated",
            cover_path=cover_path,
            shelf_ids=list(self.draft["shelf_ids"]),
        )
        previous = ""
        if self.draft["id"] is not None:
            current = self.lib.get_work(int(self.draft["id"]))
            previous = (current or {}).get("cover_path") or ""
            work_id = int(self.draft["id"])
            self.lib.update_work(work_id, **payload)
        else:
            work_id = self.lib.create_work(**payload)
        if payload["cover_origin"] != "photo":
            self.lib.ensure_cover(work_id)
        saved = self.lib.get_work(work_id)
        current_path = (saved or {}).get("cover_path") or ""
        if previous and previous != current_path:
            self.lib.discard_cover(previous)
        self.lib.clear_previews()
        self.open_work(work_id)

    def cancel_form(self) -> None:
        self.lib.clear_previews()
        if self.draft.get("id"):
            self.open_work(int(self.draft["id"]))
        else:
            preset = next(iter(self.draft.get("shelf_ids") or []), None)
            if preset:
                self.open_shelf(preset)
            else:
                self.open_home()

    def open_edit_shelf(self, shelf_id: int | None) -> None:
        if shelf_id is None:
            self.draft = {
                "id": None,
                "name": "",
                "subtitle": "",
                "style_key": self.style_filter or "jazz",
                "cover_path": "",
                "custom_genre": "",
                "use_custom_genre": False,
            }
        else:
            shelf = self.lib.get_shelf(shelf_id)
            if not shelf:
                self.open_home()
                return
            custom = (shelf.get("custom_genre") or "").strip()
            self.draft = {
                "id": shelf_id,
                "name": shelf["name"],
                "subtitle": shelf["subtitle"],
                "style_key": shelf["style_key"],
                "cover_path": shelf.get("cover_path") or "",
                "custom_genre": custom,
                "use_custom_genre": bool(custom),
            }
        self.route = ("edit_shelf",)
        accent = get_style(self.draft["style_key"]).accent
        self.f_name = self.field("Nome dello scaffale", self.draft["name"], accent, hint="Notte di fumo")
        self.f_subtitle = self.field("Una riga, se vuoi", self.draft["subtitle"], accent, hint="quando la casa è già buia")
        self.f_custom_genre = self.field(
            "Scrivi il genere",
            self.draft["custom_genre"],
            accent,
            hint="es. Lo-fi, Indie italiano, Ambient",
        )
        self.f_custom_genre.visible = bool(self.draft["use_custom_genre"])
        has_photo = bool(self.draft["cover_path"] and Path(self.draft["cover_path"]).is_file())
        self.shelf_cover_image = ft.Image(
            src=self.draft["cover_path"] if has_photo else "",
            width=120,
            height=120,
            fit=ft.ImageFit.COVER,
            visible=has_photo,
        )
        self.shelf_cover_container = ft.Container(
            width=120,
            height=120,
            border_radius=20,
            clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            bgcolor="#000000",
            border=ft.border.all(1, accent),
            alignment=ft.alignment.center,
            on_click=lambda e: self.start_shelf_cover(),
            content=ft.Stack(
                alignment=ft.alignment.center,
                controls=[
                    ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, color=accent, size=28),
                    self.shelf_cover_image,
                ],
            ),
        )
        self.shelf_cover_hint = ft.Text(
            "Immagine dello scaffale impostata" if has_photo else "Nessuna immagine scelta (usa i colori dello stile)",
            size=12,
            color=MUTED,
        )
        cover_box = ft.Column(
            spacing=8,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                self.shelf_cover_container,
                self.shelf_cover_hint,
                ft.Row(
                    alignment=ft.MainAxisAlignment.CENTER,
                    controls=[
                        ft.TextButton("Scegli immagine", icon=ft.Icons.IMAGE_OUTLINED, on_click=lambda e: self.start_shelf_cover()),
                        ft.TextButton("Rimuovi", on_click=lambda e: self.clear_shelf_cover()),
                    ],
                ),
            ],
        )
        body = self.screen(
            [
                self.top_bar("Scaffale", self.cancel_shelf),
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=20),
                    content=ft.Column(
                        spacing=12,
                        controls=[
                            ft.Text("I colori seguono lo stile che scegli. Con Altro puoi scrivere il tuo genere.", size=13, color=MUTED),
                            cover_box,
                            self.f_name,
                            self.f_subtitle,
                            self.style_row(self.select_shelf_style, include_other=True),
                            self.f_custom_genre,
                            self.solid_button("Salva scaffale", accent, lambda e: self.save_shelf()),
                        ],
                    ),
                ),
                ft.Container(height=16),
            ]
        )
        self.mount(body, get_style(self.draft["style_key"]).ink, None)

    def clear_shelf_cover(self) -> None:
        self.draft["cover_path"] = ""
        if self.shelf_cover_image is not None:
            self.shelf_cover_image.src = ""
            self.shelf_cover_image.visible = False
        if self.shelf_cover_container is not None:
            self.shelf_cover_container.update()
        if self.shelf_cover_hint is not None:
            self.shelf_cover_hint.value = "Nessuna immagine scelta (usa i colori dello stile)"
            self.shelf_cover_hint.update()

    def select_shelf_style(self, key: str) -> None:
        if key == "__altro__":
            self.draft["use_custom_genre"] = True
            for name, box in self.style_boxes.items():
                accent = BRASS if name == "__altro__" else STYLES[name].accent
                self.mark(box, name == "__altro__", accent)
            if self.f_custom_genre is not None:
                self.f_custom_genre.visible = True
                self.f_custom_genre.update()
            return
        self.draft["use_custom_genre"] = False
        self.draft["style_key"] = key
        for name, box in self.style_boxes.items():
            accent = BRASS if name == "__altro__" else STYLES[name].accent
            self.mark(box, name == key, accent)
        accent = STYLES[key].accent
        for field in (self.f_name, self.f_subtitle):
            field.focused_border_color = accent
            field.cursor_color = accent
            field.update()
        if self.f_custom_genre is not None:
            self.f_custom_genre.visible = False
            self.f_custom_genre.update()
        self.page.bgcolor = STYLES[key].ink
        self.page.update()

    def save_shelf(self) -> None:
        name = (self.f_name.value or "").strip()
        if not name:
            self.toast("Dai un nome allo scaffale.")
            return
        subtitle = (self.f_subtitle.value or "").strip()
        style_key = self.draft["style_key"]
        cover_path = self.draft.get("cover_path") or ""
        custom_genre = ""
        if self.draft.get("use_custom_genre") and self.f_custom_genre is not None:
            custom_genre = (self.f_custom_genre.value or "").strip()
        if self.draft["id"] is None:
            shelf_id = self.lib.create_shelf(
                name,
                subtitle,
                style_key,
                cover_path=cover_path,
                custom_genre=custom_genre,
            )
        else:
            shelf_id = int(self.draft["id"])
            current = self.lib.get_shelf(shelf_id)
            old_cover = (current or {}).get("cover_path") or ""
            self.lib.update_shelf(
                shelf_id,
                name,
                subtitle,
                style_key,
                cover_path=cover_path,
                custom_genre=custom_genre,
            )
            if old_cover and old_cover != cover_path:
                self.lib.discard_cover(old_cover)
        self.open_shelf(shelf_id)

    def cancel_shelf(self) -> None:
        if self.draft.get("id"):
            self.open_shelf(int(self.draft["id"]))
        else:
            self.open_home()

    def confirm_delete_work(self, work_id: int) -> None:
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Togliere questa scheda?"),
            content=ft.Text("Sparisce dagli scaffali. Non c'è audio da perdere: qui c'erano solo titolo, artista e copertina."),
            actions=[
                ft.TextButton("Annulla", on_click=lambda e: self.hide_dialog()),
                ft.TextButton("Elimina", on_click=lambda e: self.delete_work(work_id)),
            ],
        )
        self.show_dialog(dialog)

    def delete_work(self, work_id: int) -> None:
        self.hide_dialog()
        self.lib.delete_work(work_id)
        self.open_catalog()

    def confirm_delete_shelf(self, shelf_id: int) -> None:
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Eliminare lo scaffale?"),
            content=ft.Text("Le schede restano nel catalogo. Si scioglie solo questo raggruppamento."),
            actions=[
                ft.TextButton("Annulla", on_click=lambda e: self.hide_dialog()),
                ft.TextButton("Elimina", on_click=lambda e: self.delete_shelf(shelf_id)),
            ],
        )
        self.show_dialog(dialog)

    def delete_shelf(self, shelf_id: int) -> None:
        self.hide_dialog()
        self.lib.delete_shelf(shelf_id)
        self.open_home()

    def ask_create(self) -> None:
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Text("Cosa aggiungiamo?"),
            content=ft.Text("Una scheda è un album, una canzone o un artista. Uno scaffale è il modo in cui le tieni insieme."),
            actions=[
                ft.TextButton("Scheda", on_click=lambda e: self.after_ask(lambda: self.open_edit_work(None))),
                ft.TextButton("Scaffale", on_click=lambda e: self.after_ask(lambda: self.open_edit_shelf(None))),
                ft.TextButton("Chiudi", on_click=lambda e: self.after_ask(self.remount)),
            ],
        )
        self.show_dialog(dialog)

    def after_ask(self, then) -> None:
        self.hide_dialog()
        then()

    def remount(self) -> None:
        name = self.route[0]
        if name == "catalog":
            self.open_catalog()
        elif name == "shelf":
            self.open_shelf(self.route[1])
        elif name == "work":
            origin = self.route[2] if len(self.route) > 2 else None
            self.open_work(self.route[1], origin)
        else:
            self.open_home()

    def start_export(self) -> None:
        self.pick_mode = "export"
        self.picker.save_file(file_name="vybe-libreria.zip", allowed_extensions=["zip"])

    def start_cover(self) -> None:
        self.pick_mode = "cover"
        self.picker.pick_files(
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["png", "jpg", "jpeg", "webp"],
        )

    def start_shelf_cover(self) -> None:
        self.pick_mode = "shelf_cover"
        self.picker.pick_files(
            allow_multiple=False,
            file_type=ft.FilePickerFileType.CUSTOM,
            allowed_extensions=["png", "jpg", "jpeg", "webp"],
        )

    def on_pick(self, e: ft.FilePickerResultEvent) -> None:
        if self.pick_mode == "export":
            if not e.path:
                return
            dest = Path(e.path)
            try:
                saved = self.lib.export_zip(dest)
            except Exception:
                self.toast("Non sono riuscito a salvare la copia.")
                return
            self.toast(f"Copia salvata: {saved.name}")
            return
        if not e.files:
            return
        file_path = e.files[0].path
        if not file_path:
            self.toast("Percorso foto non disponibile. Prova un'altra immagine.")
            return
        try:
            stored = self.lib.store_photo(Path(file_path))
        except Exception as exc:
            self.toast(f"Non riesco a leggere l'immagine: {exc}")
            return
        if self.pick_mode == "shelf_cover":
            self.draft["cover_path"] = stored
            if self.shelf_cover_image is not None:
                self.shelf_cover_image.src = stored
                self.shelf_cover_image.visible = True
            if self.shelf_cover_container is not None:
                self.shelf_cover_container.update()
            if self.shelf_cover_hint is not None:
                self.shelf_cover_hint.value = "Immagine dello scaffale impostata"
                self.shelf_cover_hint.update()
            return
        self.draft["cover_origin"] = "photo"
        self.draft["cover_path"] = stored
        if self.cover_image is not None:
            self.cover_image.src = stored
            self.cover_image.visible = True
        if self.cover_box_container is not None:
            self.cover_box_container.update()
        if hasattr(self, "cover_hint"):
            self.cover_hint.value = "Foto tua"
            self.cover_hint.update()

    def choice(self, label: str, selected: bool, accent: str, handler) -> ft.Container:
        return ft.Container(
            padding=ft.padding.symmetric(horizontal=14, vertical=8),
            border_radius=20,
            bgcolor=accent if selected else "transparent",
            border=ft.border.all(1, accent),
            on_click=handler,
            animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
            content=ft.Text(label, size=13, color="#1a120c" if selected else accent),
        )

    def mark(self, box: ft.Container, selected: bool, accent: str) -> None:
        box.bgcolor = accent if selected else "transparent"
        box.border = ft.border.all(1, accent)
        box.content.color = "#1a120c" if selected else accent
        box.update()

    def static_pill(self, label: str, accent: str) -> ft.Container:
        return ft.Container(
            padding=ft.padding.symmetric(horizontal=12, vertical=6),
            border_radius=16,
            border=ft.border.all(1, accent),
            content=ft.Text(label, size=12, color=accent),
        )

    def field(self, label: str, value: str, accent: str, multiline: bool = False, hint: str = "") -> ft.TextField:
        return ft.TextField(
            label=label,
            value=value,
            hint_text=hint or None,
            multiline=multiline,
            min_lines=3 if multiline else None,
            max_lines=6 if multiline else 1,
            bgcolor=HOME_RAISED,
            color=CREAM,
            border_radius=14,
            border_color=HOME_LINE,
            focused_border_color=accent,
            cursor_color=accent,
            label_style=ft.TextStyle(color=MUTED),
            hint_style=ft.TextStyle(color="#6e655c"),
        )

    def suggestions(self, words: list[str], handler) -> ft.Row:
        return ft.Row(
            scroll=ft.ScrollMode.AUTO,
            spacing=8,
            controls=[
                ft.Container(
                    padding=ft.padding.symmetric(horizontal=10, vertical=6),
                    border_radius=14,
                    bgcolor="#241f1b",
                    on_click=lambda e, word=word: handler(word),
                    content=ft.Text(word, size=12, color=MUTED),
                )
                for word in words
            ],
        )

    def solid_button(self, label: str, accent: str, handler) -> ft.Container:
        return ft.Container(
            bgcolor=accent,
            border_radius=16,
            padding=ft.padding.symmetric(vertical=14),
            alignment=ft.alignment.center,
            on_click=handler,
            content=ft.Text(label, size=16, weight=ft.FontWeight.W_600, color="#1a120c"),
        )

    def ghost_button(self, label: str, handler, danger: bool = False) -> ft.Container:
        color = "#e07a6a" if danger else CREAM
        return ft.Container(
            border_radius=16,
            padding=ft.padding.symmetric(vertical=12),
            alignment=ft.alignment.center,
            border=ft.border.all(1, color),
            on_click=handler,
            content=ft.Text(label, size=14, color=color),
        )

    def top_bar(self, title: str, on_back, actions: list[ft.Control] | None = None) -> ft.Row:
        return ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            vertical_alignment=ft.CrossAxisAlignment.CENTER,
            controls=[
                ft.Row(
                    spacing=0,
                    controls=[
                        ft.IconButton(ft.Icons.ARROW_BACK, icon_color=CREAM, on_click=lambda e: on_back()),
                        ft.Text(title, size=16, color=CREAM),
                    ],
                ),
                ft.Row(spacing=0, controls=actions or []),
            ],
        )


def main(page: ft.Page) -> None:
    try:
        library = Library.default()
        library.init()
    except Exception as exc:
        page.add(ft.Text(f"Non riesco ad aprire la libreria: {exc}"))
        return
    VybeApp(page, library).start()


def run() -> None:
    ft.app(target=main)