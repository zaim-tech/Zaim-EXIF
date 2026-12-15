
from __future__ import annotations

import os
import json
import warnings
from pathlib import Path
from urllib.parse import quote

import flet as ft


def main(page: ft.Page):
    page.title = "Zaim-EXIF"
    settings_path = Path(__file__).resolve().parent.parent / "setting.json"
    try:
        saved_settings = json.loads(settings_path.read_text(encoding="utf-8"))
        saved_theme = saved_settings.get("theme_mode", "light")
    except (OSError, json.JSONDecodeError, AttributeError):
        saved_theme = "light"

    page.theme_mode = ft.ThemeMode.DARK if saved_theme == "dark" else ft.ThemeMode.LIGHT
    colors = {
        "BG": "#F5F7FB",
        "INK": "#182230",
        "MUTED": "#718096",
        "BLUE": "#356DF3",
        "CARD": "#FFFFFF",
        "BORDER": "#E7ECF3",
        "LINE": "#EEF1F5",
        "SURFACE": "#F5F7FA",
    }
    light_colors = colors.copy()
    dark_colors = {
        "BG": "#111827",
        "INK": "#F3F4F6",
        "MUTED": "#A0AEC0",
        "BLUE": "#7C9BFF",
        "CARD": "#1F2937",
        "BORDER": "#374151",
        "LINE": "#374151",
        "SURFACE": "#273449",
    }
    if page.theme_mode == ft.ThemeMode.DARK:
        colors.update(dark_colors)
    page.bgcolor = colors["BG"]
    page.padding = 0
    page.theme = ft.Theme(color_scheme=ft.ColorScheme(primary=colors["BLUE"]))

    state = {
        "image": None,
        "image_name": "",
        "image_bytes": None,
        "active": 0,
        "metadata_names": [],
        "editing_tag": None,
    }

    try:
        from exif import Image as ExifImage
    except ImportError:
        ExifImage = None

    status = ft.Text("Choose a photo to get started", color=colors["MUTED"], size=13)
    image_name = ft.Text("No image selected", color=colors["INK"], size=16, weight=ft.FontWeight.W_600)
    image_info = ft.Text("JPG and TIFF images with EXIF metadata are supported.", color=colors["MUTED"], size=12)
    tag_field = ft.TextField(label="Tag name", hint_text="camera_model", expand=True,
                             border=ft.OutlineInputBorder(border_radius=12))
    value_field = ft.TextField(label="Value", hint_text="Enter a value", expand=True,
                               border=ft.OutlineInputBorder(border_radius=12))

    def decimal_coordinate(parts, reference):
        degrees, minutes, seconds = (float(part) for part in parts)
        result = degrees + minutes / 60 + seconds / 3600
        if str(reference).upper() in ("S", "W"):
            result = -result
        return result

    def gps_coordinates():
        image = state["image"]
        if not image:
            return None
        try:
            latitude = decimal_coordinate(image.gps_latitude, image.gps_latitude_ref)
            longitude = decimal_coordinate(image.gps_longitude, image.gps_longitude_ref)
            if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
                return None
            return latitude, longitude
        except Exception:
            return None

    async def open_map(_):
        coordinates = gps_coordinates()
        if coordinates:
            lat, lon = coordinates
            await url_launcher.launch_url(f"https://www.google.com/maps/search/?api=1&query={quote(f'{lat},{lon}')}")

    def card(content, *, padding=20, expand=False):
        return ft.Container(
            content=content,
            bgcolor=colors["CARD"],
            border=ft.Border.all(1, colors["BORDER"]),
            border_radius=18,
            padding=padding,
            expand=expand,
        )

    def section_heading(title, subtitle=""):
        return ft.Column(
            [ft.Text(title, size=24, weight=ft.FontWeight.BOLD, color=colors["INK"]),
             ft.Text(subtitle, size=13, color=colors["MUTED"]) if subtitle else ft.Container(height=0)],
            spacing=5,
        )

    def coerce_tag_value(raw, template):
        raw = raw.strip()
        if isinstance(template, bool):
            return raw.lower() in ("true", "1", "yes", "on")
        if isinstance(template, int):
            return int(raw)
        if isinstance(template, float):
            return float(raw)
        if isinstance(template, tuple):
            cleaned = raw.strip("()[] ")
            pieces = [piece.strip() for piece in cleaned.split(",")]
            if len(pieces) != len(template):
                raise ValueError(f"Enter {len(template)} comma-separated values.")
            converted = []
            for piece, previous in zip(pieces, template):
                if isinstance(previous, bool):
                    converted.append(piece.lower() in ("true", "1", "yes", "on"))
                elif isinstance(previous, int):
                    converted.append(int(piece))
                elif isinstance(previous, float):
                    converted.append(float(piece))
                else:
                    converted.append(piece)
            return tuple(converted)
        return raw

    def refresh_metadata():
        image = state["image"]
        if not image:
            state["metadata_names"] = []
        else:
            try:
                state["metadata_names"] = sorted(image.list_all())
            except Exception:
                state["metadata_names"] = []
        if state["active"] == 1:
            page_content.content = make_page(1)
        page.update()

    def set_image(path=None, payload=None, filename="image.jpg"):
        try:
            if payload is None:
                if not path or not os.path.isfile(path):
                    status.value = "This platform did not provide access to the selected image."
                    page.update()
                    return
                with open(path, "rb") as source:
                    payload = source.read()
            filename = os.path.basename(path) if path else filename
            parsed = ExifImage(payload) if ExifImage else None
            state.update(image=parsed, image_name=filename, image_bytes=payload)
            image_name.value = filename
            image_info.value = f"{len(payload) / 1024:.0f} KB  ·  {'EXIF found' if parsed and parsed.has_exif else 'No EXIF data'}"
            status.value = "Image loaded successfully"
            refresh_metadata()
            page_content.content = make_page(state["active"])
            page.update()
        except Exception as error:
            status.value = f"Could not open image: {error}"
            page.update()

    def picked_file(e):
        if e.files:
            picked = e.files[0]
            set_image(picked.path, getattr(picked, "bytes", None), picked.name)

    picker = ft.FilePicker(on_result=picked_file)
    page.services.append(picker)
    url_launcher = ft.UrlLauncher()
    page.services.append(url_launcher)

    async def save_image(_):
        image = state["image"]
        if not image:
            status.value = "Load an image before exporting."
            page.update()
            return
        try:
            output = image.get_file()
            filename = "edited_" + (state["image_name"] or "image.jpg")
            saved_path = await picker.save_file(file_name=filename, src_bytes=output)
            status.value = f"Exported to {saved_path}" if saved_path else "Export ready"
        except Exception as error:
            status.value = f"Export failed: {error}"
        page.update()

    async def open_profile_link(e):
        await url_launcher.launch_url(e.control.data)

    def add_tag(_):
        image = state["image"]
        key = (tag_field.value or "").strip().lower()
        value = value_field.value or ""
        if not image:
            status.value = "Load an image before editing tags."
        elif not key or not key.replace("_", "").isalnum():
            status.value = "Use a valid EXIF tag name, such as software or make."
        else:
            try:
                setattr(image, key, value)
                status.value = f"Updated {key.replace('_', ' ').title()} — export to save the image."
                tag_field.value = ""
                value_field.value = ""
                refresh_metadata()
                return
            except Exception as error:
                status.value = f"Could not set tag: {error}"
        page.update()

    def delete_tag(name):
        if not state["image"]:
            status.value = "Load an image before removing tags."
            page.update()
            return
        try:
            delattr(state["image"], name)
            status.value = f"Removed {name.replace('_', ' ').title()} — export to save the image."
            refresh_metadata()
        except Exception as error:
            status.value = f"Could not remove tag: {error}"
            page.update()

    def make_page(index):
        if index == 0:
            loaded_bytes = state["image_bytes"]
            image_view = ft.Image(
                src=loaded_bytes or b"",
                fit=ft.BoxFit.CONTAIN,
                width=min(520, max(240, (page.width or 600) - 88)),
                height=300,
                visible=loaded_bytes is not None,
            )
            preview = card(ft.Column([
                ft.Row([ft.Text("IMAGE PREVIEW", size=11, color=colors["MUTED"], weight=ft.FontWeight.BOLD),
                        ft.Container(expand=True),
                        ft.Icon(ft.Icons.CROP_FREE, size=17, color=colors["MUTED"])], alignment=ft.MainAxisAlignment.START),
                ft.Container(
                    content=ft.Column([
                        ft.Icon(ft.Icons.ADD_PHOTO_ALTERNATE_OUTLINED, size=42, color="#9BAAC0"),
                        ft.Text("Your image preview", color=colors["INK"], size=15, weight=ft.FontWeight.W_600),
                        ft.Text("Choose an image to view it here", color=colors["MUTED"], size=12),
                    ], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=9),
                    bgcolor=colors["SURFACE"], border_radius=14, height=260,
                    alignment=ft.Alignment.CENTER,
                ),
                image_view,
                ft.Divider(height=1, color=colors["LINE"]),
                image_name,
                image_info,
            ], spacing=14), expand=True)
            preview.content.controls[1].visible = loaded_bytes is None
            preview.content.controls[2].visible = loaded_bytes is not None
            return ft.Column([
                section_heading("Image library", "Load an image, preview it, and see its EXIF status."),
                ft.Row([ft.FilledButton("Choose image", icon=ft.Icons.UPLOAD_FILE,
                                           action=ft.PickFiles(picker, allow_multiple=False,
                                                               file_type=ft.FilePickerFileType.IMAGE,
                                                               with_data=True),
                                           style=ft.ButtonStyle(bgcolor=colors["BLUE"], color="white", shape=ft.RoundedRectangleBorder(radius=12))),
                        status], wrap=True, spacing=14),
                preview,
            ], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)
        if index == 1:
            metadata_rows = []
            image = state["image"]
            for name in state["metadata_names"]:
                try:
                    with warnings.catch_warnings():
                        warnings.simplefilter("ignore", RuntimeWarning)
                        current_value = getattr(image, name)
                    display_value = str(current_value)
                except Exception:
                    current_value = ""
                    display_value = "Unavailable (damaged EXIF data)"

                if state["editing_tag"] == name:
                    editor = ft.TextField(
                        value=display_value,
                        label=f"Edit {name.replace('_', ' ')}",
                        border=ft.OutlineInputBorder(border_radius=12),
                    )

                    def save_edit(_event, tag=name, original=current_value, field=editor):
                        try:
                            setattr(state["image"], tag, coerce_tag_value(field.value or "", original))
                            state["editing_tag"] = None
                            status.value = f"Updated {tag.replace('_', ' ').title()}"
                            refresh_metadata()
                        except Exception as error:
                            status.value = f"Could not update {tag}: {error}"
                            page.update()

                    def cancel_edit(_event):
                        state["editing_tag"] = None
                        page_content.content = make_page(1)
                        page.update()

                    row_content = ft.ResponsiveRow([
                        ft.Container(content=editor, col={"xs": 12, "md": 8}),
                        ft.Container(content=ft.Row([
                            ft.FilledButton("Save", icon=ft.Icons.CHECK, on_click=save_edit),
                            ft.TextButton("Cancel", on_click=cancel_edit),
                        ], spacing=8, wrap=True), col={"xs": 12, "md": 4}),
                    ], spacing=8, run_spacing=6)
                else:
                    def start_edit(_event, tag=name):
                        state["editing_tag"] = tag
                        page_content.content = make_page(1)
                        page.update()

                    row_content = ft.ResponsiveRow([
                        ft.Container(content=ft.Text(name.replace("_", " ").title(), size=12, color=colors["MUTED"]),
                                     col={"xs": 12, "md": 3}),
                        ft.Container(content=ft.Text(display_value, size=12, color=colors["INK"], selectable=True),
                                     col={"xs": 12, "md": 5}),
                        ft.Container(content=ft.Row([
                            ft.TextButton("Edit", icon=ft.Icons.EDIT_OUTLINED, on_click=start_edit),
                            ft.TextButton("Delete", icon=ft.Icons.DELETE_OUTLINE,
                                          on_click=lambda _event, tag=name: delete_tag(tag)),
                        ], spacing=4, wrap=True), col={"xs": 12, "md": 4}),
                    ], spacing=8, run_spacing=4)

                metadata_rows.append(ft.Container(
                    content=row_content,
                    padding=ft.Padding.symmetric(vertical=10, horizontal=12),
                    border=ft.Border.only(bottom=ft.BorderSide(1, colors["LINE"])),
                ))

            coordinates = gps_coordinates()
            if coordinates:
                lat, lon = coordinates
                location_content = ft.Row([
                    ft.Container(content=ft.Icon(ft.Icons.LOCATION_ON_OUTLINED, color=colors["BLUE"]),
                                 width=42, height=42, bgcolor=colors["SURFACE"], border_radius=13,
                                 alignment=ft.Alignment.CENTER),
                    ft.Column([
                        ft.Text("Photo location", size=14, color=colors["INK"], weight=ft.FontWeight.W_600),
                        ft.Text(f"{lat:.6f}, {lon:.6f}", size=12, color=colors["MUTED"], selectable=True),
                    ], spacing=3),
                    ft.OutlinedButton("Open in Google Maps", icon=ft.Icons.OPEN_IN_NEW,
                                      on_click=open_map),
                ], wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, spacing=12)
            else:
                location_content = ft.Row([
                    ft.Icon(ft.Icons.LOCATION_OFF_OUTLINED, color=colors["MUTED"]),
                    ft.Text("No GPS location found in this image.", size=13, color=colors["MUTED"]),
                ], spacing=10)
            return ft.Column([
                ft.ResponsiveRow([
                    ft.Container(content=section_heading("Metadata", "Browse and manage your image tags."),
                                 col={"xs": 12, "md": 9}),
                    ft.Container(content=ft.FilledButton(
                        "Export image",
                        icon=ft.Icons.DOWNLOAD,
                        on_click=save_image,
                        disabled=state["image"] is None,
                        style=ft.ButtonStyle(
                            bgcolor=colors["BLUE"],
                            color="white",
                            shape=ft.RoundedRectangleBorder(radius=12),
                        ),
                    ), alignment=ft.Alignment.CENTER_RIGHT, col={"xs": 12, "md": 3}),
                ], spacing=10, run_spacing=8),
                card(location_content, padding=16),
                card(ft.Column([
                    ft.Row([ft.Text("EXIF TAGS", size=11, color=colors["MUTED"], weight=ft.FontWeight.BOLD),
                             ft.Text("Updates when an image is loaded", size=11, color=colors["MUTED"])],
                            wrap=True, spacing=8),
                    *(metadata_rows if metadata_rows else [ft.Text(
                        "Load an image to see its tags." if not image else "This image has no readable EXIF tags.",
                        color=colors["MUTED"], size=13,
                    )]),
                ], spacing=12)),
                card(ft.Column([
                    ft.Row([
                        ft.Icon(ft.Icons.ADD_CIRCLE_OUTLINE, color=colors["BLUE"]),
                        ft.Text("Add a metadata tag", size=16, weight=ft.FontWeight.W_600,
                                color=colors["INK"]),
                    ], spacing=10),
                    ft.ResponsiveRow([
                        ft.Container(content=tag_field, col={"xs": 12, "md": 5}),
                        ft.Container(content=value_field, col={"xs": 12, "md": 5}),
                        ft.Container(content=ft.FilledButton(
                            "Add tag", icon=ft.Icons.CHECK, on_click=add_tag,
                            style=ft.ButtonStyle(bgcolor=colors["BLUE"], color="white",
                                shape=ft.RoundedRectangleBorder(radius=12)),
                        ), col={"xs": 12, "md": 2}),
                    ], spacing=10, run_spacing=8),
                ], spacing=14)),
                status,
            ], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)
        return ft.Column([
            section_heading("About", "A little about the creator of Zaim Tech."),
            card(ft.Column([
                ft.Text("Zaim Sheali", size=21, weight=ft.FontWeight.BOLD, color=colors["INK"]),
                ft.Text("Developer of Zaim Tech", size=13, color=colors["MUTED"]),
                ft.ResponsiveRow([
                    ft.Container(content=ft.OutlinedButton(
                        "GitHub · zaim-tech", icon=ft.Icons.OPEN_IN_NEW,
                        data="https://github.com/zaim-tech", on_click=open_profile_link,
                    ), col={"xs": 12, "md": 4}),
                    ft.Container(content=ft.OutlinedButton(
                        "Instagram · king_zaim001", icon=ft.Icons.OPEN_IN_NEW,
                        data="https://instagram.com/king_zaim001", on_click=open_profile_link,
                    ), col={"xs": 12, "md": 4}),
                    ft.Container(content=ft.OutlinedButton(
                        "Website", icon=ft.Icons.OPEN_IN_NEW,
                        data="https://zaim-tech-msa.pages.dev", on_click=open_profile_link,
                    ), col={"xs": 12, "md": 4}),
                ], spacing=10, run_spacing=8),
            ], spacing=12)),
            card(ft.Row([
                ft.Column([
                    ft.Text("Appearance", size=16, weight=ft.FontWeight.W_600, color=colors["INK"]),
                    ft.Text("Choose light or dark mode for the workspace.", size=12, color=colors["MUTED"]),
                ], spacing=5),
                ft.Switch(label="Dark mode", value=page.theme_mode == ft.ThemeMode.DARK,
                          on_change=change_theme),
            ], wrap=True, spacing=16, alignment=ft.MainAxisAlignment.SPACE_BETWEEN), padding=18),
            status,
        ], spacing=18, expand=True, scroll=ft.ScrollMode.AUTO)

    page_content = ft.Container(expand=True, padding=ft.Padding.only(left=24, right=24, top=22, bottom=20))
    nav_labels = ["Library", "Metadata", "Info"]
    nav_icons = [ft.Icons.PHOTO_LIBRARY_OUTLINED, ft.Icons.FACT_CHECK_OUTLINED, ft.Icons.INFO_OUTLINE]

    def navigate(index):
        state["active"] = index
        page_content.content = make_page(index)
        if nav.selected_index != index:
            nav.selected_index = index
        if rail.selected_index != index:
            rail.selected_index = index
        page.update()

    nav = ft.NavigationBar(
        selected_index=0,
        destinations=[ft.NavigationBarDestination(icon=icon, label=label) for icon, label in zip(nav_icons, nav_labels)],
        on_change=lambda e: navigate(e.control.selected_index),
        bgcolor=colors["CARD"],
        elevation=0,
    )

    rail = ft.NavigationRail(
        selected_index=0,
        label_type=ft.NavigationRailLabelType.ALL,
        min_width=78,
        min_extended_width=180,
        destinations=[ft.NavigationRailDestination(icon=icon, label=label) for icon, label in zip(nav_icons, nav_labels)],
        on_change=lambda e: navigate(e.control.selected_index),
        bgcolor=colors["CARD"],
    )

    def resize(_=None):
        compact = page.width is not None and page.width < 700
        page.navigation_bar = nav if compact else None
        shell.controls[1] = page_content if compact else ft.Row([rail, ft.VerticalDivider(width=1, color=colors["BORDER"]), page_content],
                                                                    spacing=0, expand=True)
        if state["active"] == 0 and state["image_bytes"] is not None:
            page_content.content = make_page(0)
        page.update()

    header = ft.Container(
        content=ft.Row([
            ft.Container(content=ft.Icon(ft.Icons.AUTO_AWESOME_MOTION, color="white", size=20),
                         width=38, height=38, bgcolor=colors["BLUE"], border_radius=12, alignment=ft.Alignment.CENTER),
            ft.Column([ft.Text("Zaim EXIF", size=16, weight=ft.FontWeight.BOLD, color=colors["INK"]),
                       ft.Text("EXIF IMAGE WORKSPACE", size=9, color=colors["MUTED"], weight=ft.FontWeight.BOLD)], spacing=1),
            ft.Container(expand=True),
            ft.Container(content=ft.Text("powered by · Zaim Tech", size=10, color="#27836D", weight=ft.FontWeight.BOLD),
                         bgcolor="#E8F7F2", padding=ft.Padding.symmetric(horizontal=11, vertical=7), border_radius=18),
        ]),
        padding=ft.Padding.symmetric(horizontal=20, vertical=12),
        bgcolor=colors["CARD"],
        border=ft.Border.only(bottom=ft.BorderSide(1, colors["BORDER"])),
    )
    shell = ft.Column([header, page_content], spacing=0, expand=True)

    def change_theme(e):
        dark = bool(e.control.value)
        colors.clear()
        colors.update(dark_colors if dark else light_colors)
        page.theme_mode = ft.ThemeMode.DARK if dark else ft.ThemeMode.LIGHT
        try:
            saved_settings = {}
            if settings_path.exists():
                saved_settings = json.loads(settings_path.read_text(encoding="utf-8"))
                if not isinstance(saved_settings, dict):
                    saved_settings = {}
            saved_settings["theme_mode"] = "dark" if dark else "light"
            settings_path.write_text(json.dumps(saved_settings, indent=2) + "\n", encoding="utf-8")
        except (OSError, json.JSONDecodeError) as error:
            status.value = f"Theme changed, but setting.json could not be saved: {error}"
        page.bgcolor = colors["BG"]
        page.theme = ft.Theme(color_scheme=ft.ColorScheme(primary=colors["BLUE"]))
        nav.bgcolor = colors["CARD"]
        rail.bgcolor = colors["CARD"]
        header.bgcolor = colors["CARD"]
        header.border = ft.Border.only(bottom=ft.BorderSide(1, colors["BORDER"]))
        brand_texts = header.content.controls[1].controls
        brand_texts[0].color = colors["INK"]
        brand_texts[1].color = colors["MUTED"]
        status.color = colors["MUTED"]
        image_name.color = colors["INK"]
        image_info.color = colors["MUTED"]
        resize()
        page_content.content = make_page(state["active"])
        page.update()

    page.on_resize = resize
    page.add(shell)
    # Apply the responsive layout once at startup; on_resize only fires after
    # the user changes the window size.
    resize()
    navigate(0)


if __name__ == "__main__":
    ft.run(main)
