from vkbottle import Keyboard, KeyboardButtonColor, Text
from i18n import t, get_lang


def main_menu(user_id: int, is_admin: bool = False):
    lang = get_lang(user_id)
    kb = Keyboard(one_time=False, inline=False)
    kb.add(Text(t("btn_book", lang)), color=KeyboardButtonColor.PRIMARY)
    kb.add(Text(t("btn_my_bookings", lang)), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text(t("btn_free_tables", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.add(Text(t("btn_lang", lang)), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    if is_admin:
        kb.add(Text(t("btn_admin", lang)), color=KeyboardButtonColor.NEGATIVE)
    return kb.get_json()


def admin_menu(user_id: int):
    lang = get_lang(user_id)
    kb = Keyboard(one_time=False, inline=False)
    kb.add(Text(t("btn_halls", lang)), color=KeyboardButtonColor.PRIMARY)
    kb.add(Text(t("btn_tables", lang)), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text(t("btn_menu", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.add(Text(t("btn_kitchen", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text(t("btn_today", lang)), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def back_menu(user_id: int):
    lang = get_lang(user_id)
    kb = Keyboard(one_time=False, inline=False)
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()


def lang_menu():
    kb = Keyboard(one_time=True, inline=False)
    kb.add(Text("🇺🇿 O'zbekcha"), color=KeyboardButtonColor.PRIMARY)
    kb.add(Text("🇷🇺 Русский"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text("🇬🇧 English"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    return kb.get_json()


def preorder_menu(dishes, user_id: int):
    lang = get_lang(user_id)
    kb = Keyboard(one_time=False, inline=False)
    for d in dishes:
        price = f" {d['price']}" if d["price"] else ""
        kb.add(Text(f"➕ {d['name']}{price}"), color=KeyboardButtonColor.PRIMARY)
        kb.row()
    kb.add(Text(t("confirm", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.add(Text(t("clear", lang)), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text(t("skip", lang)), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    return kb.get_json()