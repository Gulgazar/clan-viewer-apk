import flet as ft
import json
import base64
import msgpack
import os
import platform

# Проверка платформы для импорта специфичных библиотек Android
is_android = platform.system() == 'Android'
if is_android:
    try:
        from android.permissions import request_permissions, Permission
        from android.activity import bind
    except ImportError:
        is_android = False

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

def find_latest_files():
    # Пути для поиска
    search_paths = [
        '/storage/emulated/0/Download',
        os.path.join(os.path.expanduser('~'), 'Downloads') # Для ПК
    ]
    
    open_files = []
    closed_files = []
    dict_files = []

    for path in search_paths:
        if not os.path.exists(path): 
            continue
        try:
            for root, dirs, files in os.walk(path):
                for file in files:
                    fl = file.lower()
                    full_path = os.path.join(root, file)
                    try:
                        mtime = os.path.getmtime(full_path)
                    except OSError:
                        continue
                    
                    if fl.startswith('openinfo') and fl.endswith('.txt'):
                        open_files.append((mtime, full_path))
                    elif fl.startswith('closedinfo') and fl.endswith('.txt'):
                        closed_files.append((mtime, full_path))
                    elif fl.startswith('dictionary') and fl.endswith('.txt'):
                        dict_files.append((mtime, full_path))
        except PermissionError:
            # Если нет прав, os.walk может выдать ошибку
            return None, None, None

    open_files.sort(key=lambda x: x[0], reverse=True)
    closed_files.sort(key=lambda x: x[0], reverse=True)
    dict_files.sort(key=lambda x: x[0], reverse=True)

    return (
        open_files[0][1] if open_files else None,
        closed_files[0][1] if closed_files else None,
        dict_files[0][1] if dict_files else None
    )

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

def main(page: ft.Page):
    page.title = "DeadPenguins Clan Viewer"
    page.theme_mode = ft.ThemeMode.DARK
    page.bgcolor = COLORS['bg']
    page.padding = 15
    page.scroll = ft.ScrollMode.AUTO

    players_data = {}
    decks_data = {}
    dictionary = {}
    clan_name = "Неизвестный клан"

    status_text = ft.Text("Требуется доступ к файлам", size=16, color=COLORS['accent'], text_align=ft.TextAlign.CENTER)
    players_column = ft.Column(spacing=15, expand=True, scroll=ft.ScrollMode.AUTO)

    def check_and_request_permissions():
        """Проверяет и запрашивает права на Android"""
        if is_android:
            # Проверяем, есть ли уже права (упрощенно, через попытку чтения)
            test_path = '/storage/emulated/0/Download'
            if not os.access(test_path, os.R_OK):
                status_text.value = "Нажмите кнопку ниже, чтобы дать доступ к файлам"
                status_text.color = COLORS['accent']
                perm_btn.visible = True
                load_btn.visible = False
                page.update()
                return False
        return True

    def open_android_settings(e):
        if is_android:
            import android
            intent = android.Intent(
                action="android.settings.MANAGE_APP_ALL_FILES_ACCESS_PERMISSION",
                data=f"package:{android.app.getApplicationInfo().packageName}"
            )
            android.startActivity(intent)
            status_text.value = "Включите переключатель 'Разрешить управление всеми файлами' и вернитесь в приложение"
            page.update()

    def get_bm_value(pid):
        deck_info = decks_data.get(str(pid))
        if deck_info and isinstance(deck_info, list) and len(deck_info) > 7:
            try:
                return int(deck_info[7][0])
            except:
                return 0
        return 0

    def load_data(open_path, closed_path, dict_path):
        nonlocal players_data, decks_data, clan_name
        players_data.clear()
        decks_data.clear()
        
        if dict_path:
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
            status_text.value = f"Клан: {clan_name} | Игроков: {len(players_data)} | Файлы найдены!"
            status_text.color = COLORS['text_main']
        else:
            status_text.value = "Файлы не найдены или повреждены"
            status_text.color = COLORS['accent']
        
        render_players()
        page.update()

    def auto_load_latest(e):
        if not check_and_request_permissions():
            return
            
        open_p, closed_p, dict_p = find_latest_files()
        if open_p and closed_p:
            d_name = os.path.basename(dict_p) if dict_p else "без обновления"
            status_text.value = f"Поиск... Open/Closed + Словарь ({d_name})"
            page.update()
            load_data(open_p, closed_p, dict_p)
        else:
            status_text.value = "Файлы OpenInfo/ClosedInfo не найдены в Загрузках (проверьте права доступа!)"
            status_text.color = COLORS['accent']
            page.update()

    def render_players():
        players_column.controls.clear()
        if not players_data:
            return
        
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
                                    ft.Row([
                                        ft.Text(p_name, size=10, color=COLORS['text_sec'], expand=True),
                                        ft.Text(f"L{p_lvl}", size=10, weight=ft.FontWeight.BOLD, color=get_perk_color(p_lvl))
                                    ], spacing=5)
                                )
                            else:
                                perks_col.controls.append(ft.Text("—", size=10, color=COLORS['text_sec']))
                        
                        card_frame = ft.Container(
                            content=ft.Column([
                                ft.Row([
                                    ft.Text(dictionary.get(str(card_id), str(card_id)), size=11, weight=ft.FontWeight.BOLD, color=COLORS['text_main'], expand=True),
                                    ft.Text(f"Lvl: {c_info.get('Level', '?')}", size=11, color=COLORS['text_main'])
                                ], spacing=5),
                                perks_col
                            ], spacing=5),
                            bgcolor='#16161a',
                            border_radius=6,
                            border=ft.Border(top=ft.BorderSide(1, '#2a2a32'), bottom=ft.BorderSide(1, '#2a2a32'), left=ft.BorderSide(1, '#2a2a32'), right=ft.BorderSide(1, '#2a2a32')),
                            padding=9,
                            width=160
                        )
                        cards_row.controls.append(card_frame)

            player_card = ft.Container(
                content=ft.Column([
                    ft.Row([
                        ft.Text(display_name, size=16, weight=ft.FontWeight.BOLD, color=COLORS['text_main'] if display_name != name else COLORS['accent'], expand=True),
                        ft.Text(f"БМ: {bm_val}", size=14, weight=ft.FontWeight.BOLD, color='#ffa502'),
                        ft.Text(f"ID: {pid}", size=12, color=COLORS['text_sec'])
                    ], spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    ft.Divider(height=1, color=COLORS['border']),
                    cards_row
                ], spacing=10),
                bgcolor=COLORS['card_bg'],
                border_radius=8,
                border=ft.Border(top=ft.BorderSide(1, COLORS['border']), bottom=ft.BorderSide(1, COLORS['border']), left=ft.BorderSide(1, COLORS['border']), right=ft.BorderSide(1, COLORS['border'])),
                padding=14
            )
            players_column.controls.append(player_card)

    def open_dict_editor(e):
        dict_text = ft.TextField(
            multiline=True,
            expand=True,
            bgcolor=COLORS['input_bg'],
            color=COLORS['text_main'],
            value="\n".join([f"{k}={v}" for k, v in sorted(dictionary.items(), key=lambda x: int(x[0]) if str(x[0]).lstrip('-').isdigit() else 999999)])
        )
        
        def close_dlg():
            dlg.open = False
            page.update()

        def save_dict(e):
            dictionary.clear()
            for line in dict_text.value.split('\n'):
                if '=' in line:
                    k, v = line.split('=', 1)
                    k, v = k.strip(), v.strip()
                    if k and v:
                        dictionary[k] = v
            close_dlg()
            render_players()
            page.update()

        dlg = ft.AlertDialog(
            title=ft.Text("Редактор словаря"),
            content=ft.Container(content=dict_text, width=600, height=500),
            actions=[
                ft.TextButton(
                    "Сохранить",
                    on_click=save_dict,
                    style=ft.ButtonStyle(bgcolor=COLORS['accent'], color=COLORS['text_main'])
                ),
                ft.TextButton("Закрыть", on_click=lambda _: close_dlg())
            ]
        )
        page.overlay.append(dlg)
        dlg.open = True
        page.update()

    # Кнопки управления
    perm_btn = ft.ElevatedButton("Дать доступ к файлам", bgcolor="#2196F3", color=COLORS['text_main'], on_click=open_android_settings, visible=False)
    load_btn = ft.Button("Загрузить последние", bgcolor="#2ed573", color=COLORS['text_main'], on_click=auto_load_latest)
    dict_btn = ft.Button("Редактор словаря", bgcolor=COLORS['accent'], color=COLORS['text_main'], on_click=open_dict_editor)

    page.add(
        ft.Column([
            ft.Text("DeadPenguins Clan Viewer", size=24, weight=ft.FontWeight.BOLD, color=COLORS['text_main'], text_align=ft.TextAlign.CENTER),
            status_text,
            ft.Row([
                perm_btn,
                load_btn,
                dict_btn
            ], alignment=ft.MainAxisAlignment.CENTER, spacing=15),
            players_column
        ], expand=True, spacing=15)
    )
    
    # При старте проверяем права
    check_and_request_permissions()

ft.run(main)