import flet as ft
import os
import glob

def main(page: ft.Page):
    page.title = "Clan Viewer"
    page.vertical_alignment = ft.MainAxisAlignment.CENTER
    page.horizontal_alignment = ft.CrossAxisAlignment.CENTER

    # Пути, куда Telegram обычно сохраняет файлы на Android
    POSSIBLE_PATHS = [
        "/storage/emulated/0/Telegram",
        "/storage/emulated/0/Download/Telegram",
        "/storage/emulated/0/Android/data/org.telegram.messenger/files/Telegram"
    ]

    status_text = ft.Text("Нажмите кнопку для проверки доступа к файлам.", size=16, text_align=ft.TextAlign.CENTER)
    files_list = ft.Column(scroll=ft.ScrollMode.AUTO, expand=True)

    def check_and_read_files(e):
        files_list.controls.clear()
        found_path = None
        
        # Ищем папку, к которой есть доступ и в которой есть файлы
        for path in POSSIBLE_PATHS:
            if os.path.exists(path):
                try:
                    items = os.listdir(path)
                    if items:
                        found_path = path
                        break
                except PermissionError:
                    continue
                except Exception:
                    continue

        if not found_path:
            status_text.value = "Доступ к файлам запрещен системой. Нажмите красную кнопку ниже, чтобы выдать разрешение в настройках Android, затем вернитесь и нажмите синюю кнопку снова."
            status_text.color = ft.colors.RED
            page.update()
            return

        # Читаем txt файлы из найденной папки
        txt_files = glob.glob(os.path.join(found_path, "*.txt"))
        
        if not txt_files:
            status_text.value = f"Папка найдена: {found_path}, но .txt файлов в ней нет."
            status_text.color = ft.colors.ORANGE
            page.update()
            return

        status_text.value = f"Успех! Найдено файлов: {len(txt_files)}"
        status_text.color = ft.colors.GREEN
        
        for file_path in txt_files:
            try:
                with open(file_path, "r", encoding="utf-8") as f:
                    content = f.read()
                files_list.controls.append(
                    ft.Container(
                        content=ft.Column([
                            ft.Text(os.path.basename(file_path), weight=ft.FontWeight.BOLD, size=18),
                            ft.Text(content[:500] + ("..." if len(content) > 500 else ""), size=14),
                        ]),
                        padding=10,
                        border=ft.border.all(1, ft.colors.GREY),
                        border_radius=5,
                        bgcolor=ft.colors.SURFACE_VARIANT
                    )
                )
            except Exception as err:
                files_list.controls.append(ft.Text(f"Ошибка чтения {file_path}: {err}", color=ft.colors.RED))
        
        page.update()

    def open_settings(e):
        # Эта команда открывает страницу настроек конкретного приложения в Android
        page.launch_url("app-settings:")

    page.add(
        ft.Column(
            [
                status_text,
                ft.ElevatedButton(
                    "1. Проверить и прочитать файлы", 
                    on_click=check_and_read_files, 
                    bgcolor=ft.colors.BLUE, 
                    color=ft.colors.WHITE,
                    width=300,
                    height=50
                ),
                ft.ElevatedButton(
                    "2. Открыть настройки разрешений", 
                    on_click=open_settings, 
                    bgcolor=ft.colors.RED, 
                    color=ft.colors.WHITE,
                    width=300,
                    height=50
                ),
                files_list
            ],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            expand=True,
            spacing=20
        )
    )

ft.app(target=main)