import flet as ft
import json
import base64
import msgpack
import os
import platform
import sys

# ====================== ОПРЕДЕЛЕНИЕ ПЛАТФОРМЫ ======================
IS_ANDROID = False
try:
    if hasattr(sys, 'getandroidapilevel') or platform.system() == 'Android' or 'android' in str(platform.platform()).lower():
        IS_ANDROID = True
except:
    pass

if not IS_ANDROID:
    try:
        if os.environ.get('ANDROID_STORAGE'):
            IS_ANDROID = True
    except:
        pass

print(f"Запуск на платформе: {'Android' if IS_ANDROID else 'Windows/Desktop'}")

COLORS = {
    'bg': '#121212', 'card_bg': '#1e1e24', 'accent': '#ff4757',
    'text_main': '#ffffff', 'text_sec': '#a4b0be', 'border': '#2f3542',
    'input_bg': '#2f3542', 'perk_gray': '#7f8c8d', 'perk_green': '#2ecc71',
    'perk_blue': '#3498db', 'perk_purple': '#9b59b6', 'perk_yellow': '#f1c40f',
    'perk_red': '#e74c3c'
}

def get_perk_color(level):
    if level >= 100: return COLORS['perk_red']
    if level >= 80: return COLORS['perk_yellow']
    if level >= 60: return COLORS['perk_purple']
    if level >= 40: return COLORS['perk_blue']
    if level >= 20: return COLORS['perk_green']
    return COLORS['perk_gray']

def load_dictionary_from_file(path, dictionary):
    if not path or not os.path.exists(path): return
    try:
        with open(path, 'r', encoding='utf-8') as f:
            for line in f:
                if '=' in line:
                    k, v = line.strip().split('=', 1)
                    k, v = k.strip(), v.strip()
                    if k and v:
                        dictionary[k] = v
    except Exception as e:
        print(f"Ошибка Dictionary: {e}")

async def main(page: ft.Page):
    page.title = "DeadPenguins Clan Viewer"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = COLORS['bg']
    page.padding = 15
    page.scroll = ft.ScrollMode.AUTO

    players_data = {}
    decks_data = {}
    dictionary = {}
    clan_name = "Неизвестный клан"

    status_text = ft.Text(
        "Автосканирование Downloads...",
        size=16, color=COLORS['text_sec'], text_align=ft.TextAlign.CENTER
    )
    players_column = ft.Column(spacing=15, expand=True, scroll=ft.ScrollMode.AUTO)

    def load_data(open_path, closed_path, dict_path):
        nonlocal players_data, decks_data, clan_name
        players_data.clear()
        decks_data.clear()

        if dict_path and os.path.exists(dict_path):
            load_dictionary_from_file(dict_path, dictionary)

        if open_path and os.path.exists(open_path):
            try:
                with open(open_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if 'd' in data and 'u' in data['d']:
                        players_data = data['d']['u']
                        for p in players_data.values():
                            if isinstance(p, dict) and 'cn' in p and p['cn']:
                                clan_name = p['cn']
                                break
            except Exception as e:
                print(f"Ошибка OpenInfo: {e}")

        if closed_path and os.path.exists(closed_path):
            try:
                with open(closed_path, 'r', encoding='utf-8') as f:
                    wrapper = json.loads(f.read().strip())
                    encoded = wrapper['d']['s']
                    binary = base64.b64decode(encoded)
                    decoded = msgpack.unpackb(binary, strict_map_key=False)
                    if isinstance(decoded, list) and len(decoded) > 2:
                        for item in decoded[2]:
                            if isinstance(item, dict):
                                for key, val in item.items():
                                    if isinstance(val, list) and len(val) > 7:
                                        decks_data[str(key).strip()] = val
            except Exception as e:
                print(f"Ошибка ClosedInfo: {e}")

        if players_data:
            status_text.value = f"✅ Клан: {clan_name} | Игроков: {len(players_data)}"
            status_text.color = COLORS['text_main']
        else:
            status_text.value = "❌ Файлы не найдены или повреждены"
            status_text.color = COLORS['accent']
        
        render_players()
        page.update()

    # ====================== АВТОСКАНИРОВАНИЕ ======================
    async def auto_scan(e=None):
        if IS_ANDROID:
            downloads_dir = "/storage/emulated/0/Download"
        else:
            downloads_dir = os.path.join(os.path.expanduser("~"), "Downloads")

        status_text.value = f"Сканируем {downloads_dir}..."
        page.update()

        candidates = {"open": None, "closed": None, "dict": None}
        latest_time = {"open": 0, "closed": 0, "dict": 0}

        try:
            for root, dirs, files in os.walk(downloads_dir):
                for file in files:
                    name_lower = file.lower()
                    full_path = os.path.join(root, file)
                    try:
                        mtime = os.path.getmtime(full_path)
                    except:
                        continue

                    if name_lower.startswith('openinfo') and name_lower.endswith('.txt') and mtime > latest_time["open"]:
                        latest_time["open"] = mtime
                        candidates["open"] = full_path
                    elif name_lower.startswith('closedinfo') and name_lower.endswith('.txt') and mtime > latest_time["closed"]:
                        latest_time["closed"] = mtime
                        candidates["closed"] = full_path
                    elif name_lower.startswith('dictionary') and name_lower.endswith('.txt') and mtime > latest_time["dict"]:
                        latest_time["dict"] = mtime
                        candidates["dict"] = full_path

            if candidates["open"] and candidates["closed"]:
                load_data(candidates["open"], candidates["closed"], candidates["dict"])
            else:
                status_text.value = "❌ Не найдены OpenInfo + ClosedInfo.\nНа Windows используйте автосканирование."
                status_text.color = COLORS['accent']
                page.update()
        except Exception as ex:
            status_text.value = f"Ошибка сканирования: {ex}"
            status_text.color = COLORS['accent']
            page.update()

    # ====================== FILE PICKER (только для Android) ======================
    async def pick_files(e):
        if not IS_ANDROID:
            status_text.value = "❌ Выбор файлов вручную работает только на Android.\nИспользуйте автосканирование на Windows."
            status_text.color = COLORS['accent']
            page.update()
            return

        # Для Android
        picker = ft.FilePicker()
        page.overlay.append(picker)
        page.update()

        files = await picker.pick_files(
            allow_multiple=True,
            allowed_extensions=["txt"],
            dialog_title="Выберите OpenInfo*, ClosedInfo* и Dictionary*"
        )
        
        if not files:
            return

        open_path = closed_path = dict_path = None
        for f in files:
            name = f.name.lower()
            if name.startswith('openinfo') and name.endswith('.txt'):
                open_path = f.path
            elif name.startswith('closedinfo') and name.endswith('.txt'):
                closed_path = f.path
            elif name.startswith('dictionary') and name.endswith('.txt'):
                dict_path = f.path

        if open_path and closed_path:
            status_text.value = "Обработка файлов..."
            page.update()
            load_data(open_path, closed_path, dict_path)
        else:
            status_text.value = "❌ Нужно выбрать OpenInfo + ClosedInfo"
            status_text.color = COLORS['accent']
            page.update()

    # ====================== РЕНДЕР ======================
    def render_players():
        players_column.controls.clear()
        if not players_data:
            return

        def get_bm_value(pid):
            deck_info = decks_data.get(str(pid))
            if deck_info and isinstance(deck_info, list) and len(deck_info) > 7:
                try:
                    return int(deck_info[7][0])
                except:
                    return 0
            return 0

        sorted_players = sorted(players_data.items(), key=lambda x: get_bm_value(x[0]), reverse=True)
        
        for pid, pinfo in sorted_players:
            name = pinfo.get('n', 'Unknown')
            display_name = dictionary.get(str(pid), dictionary.get(name, name))
            bm_val = str(get_bm_value(pid))
            
            cards_row = ft.Row(spacing=10, wrap=True)
            
            deck_info = decks_data.get(str(pid))
            if deck_info and isinstance(deck_info, list) and len(deck_info) > 7:
                deck_wrapper = deck_info[7]
                if isinstance(deck_wrapper, list) and len(deck_wrapper) > 1:
                    cards_obj = deck_wrapper[1]
                    for card_id, c_info in cards_obj.items():
                        if not isinstance(c_info, dict): continue
                        perks_col = ft.Column(spacing=2)
                        perks = c_info.get('Perks', [])
                        for i in range(5):
                            if i < len(perks):
                                p = perks[i]
                                p_name = dictionary.get(str(p.get('PerkDefId', 0)), str(p.get('PerkDefId', 0)))
                                p_lvl = p.get('PerkLevel', 0)
                                perks_col.controls.append(
                                    ft.Row([ft.Text(p_name, size=10, color=COLORS['text_sec'], expand=True),
                                            ft.Text(f"L{p_lvl}", size=10, weight=ft.FontWeight.BOLD, color=get_perk_color(p_lvl))], spacing=5)
                                )
                            else:
                                perks_col.controls.append(ft.Text("—", size=10, color=COLORS['text_sec']))
                        
                        card_frame = ft.Container(
                            content=ft.Column([
                                ft.Row([ft.Text(dictionary.get(str(card_id), str(card_id)), size=11, weight=ft.FontWeight.BOLD, color=COLORS['text_main'], expand=True),
                                        ft.Text(f"Lvl: {c_info.get('Level', '?')}", size=11, color=COLORS['text_main'])], spacing=5),
                                perks_col
                            ], spacing=5),
                            bgcolor='#16161a', border_radius=6, border=ft.Border.all(1, '#2a2a32'), padding=9, width=160
                        )
                        cards_row.controls.append(card_frame)

            player_card = ft.Container(
                content=ft.Column([
                    ft.Row([ft.Text(display_name, size=16, weight=ft.FontWeight.BOLD, color=COLORS['text_main'] if display_name != name else COLORS['accent'], expand=True),
                            ft.Text(f"БМ: {bm_val}", size=14, weight=ft.FontWeight.BOLD, color='#ffa502'),
                            ft.Text(f"ID: {pid}", size=12, color=COLORS['text_sec'])], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Divider(height=1, color=COLORS['border']),
                    cards_row
                ], spacing=10),
                bgcolor=COLORS['card_bg'], border_radius=8, border=ft.Border.all(1, COLORS['border']), padding=14
            )
            players_column.controls.append(player_card)

    def open_dict_editor(e):
        # Простая заглушка — работает на обеих платформах
        status_text.value = "Редактор словаря пока в разработке"
        status_text.color = COLORS['accent']
        page.update()

    # Кнопки
    scan_btn = ft.Button("Автосканировать Downloads", bgcolor=COLORS['perk_blue'], color=COLORS['text_main'], on_click=lambda e: page.run_task(auto_scan))
    
    pick_btn = ft.Button(
        "Выбрать файлы вручную", 
        bgcolor="#2ed573" if IS_ANDROID else COLORS['perk_gray'], 
        color=COLORS['text_main'],
        disabled=not IS_ANDROID,
        on_click=pick_files
    )
    
    dict_btn = ft.Button("Редактор словаря", bgcolor=COLORS['accent'], color=COLORS['text_main'], on_click=open_dict_editor)

    page.add(
        ft.Column([
            ft.Text("DeadPenguins Clan Viewer", size=24, weight=ft.FontWeight.BOLD, color=COLORS['text_main'], text_align=ft.TextAlign.CENTER),
            status_text,
            ft.Row([scan_btn, pick_btn, dict_btn], alignment=ft.MainAxisAlignment.CENTER, spacing=10, wrap=True),
            players_column
        ], expand=True, spacing=15)
    )

    # Автозапуск
    page.run_task(auto_scan)

ft.run(main)