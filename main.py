import asyncio
from datetime import datetime

from vkbottle.bot import Bot, Message
from vkbottle import Keyboard, KeyboardButtonColor, Text
from aiohttp import web

from config import VK_TOKEN, GROUP_ID, ADMIN_ID, KITCHEN_ID, PORT
from database import (
    init_db, add_hall, get_halls, delete_hall,
    add_table, get_tables, delete_table,
    add_dish, get_dishes, get_categories, delete_dish,
    is_table_free, create_booking, get_bookings_by_date,
    get_all_active_bookings, get_user_bookings, cancel_booking,
    update_kitchen_status, get_booking,
)
from keyboards import main_menu, admin_menu, back_menu, preorder_menu, lang_menu
from i18n import t, get_lang, set_lang

bot = Bot(token=VK_TOKEN)
init_db()
state: dict = {}


def is_admin(user_id: int) -> bool:
    return user_id == ADMIN_ID


# ==================== AIOHTTP WEB SERVER ====================
async def handle_ping(request):
    return web.Response(text="OK", status=200)


async def start_web():
    app = web.Application()
    app.router.add_get("/", handle_ping)
    app.router.add_get("/health", handle_ping)
    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", PORT)
    await site.start()
    print(f"🌐 Web server {PORT}-portda ishga tushdi")


# ==================== /start ====================
@bot.on.message(text=["/start", "Начать", "Boshlash", "Start"])
async def start_handler(message: Message):
    uid = message.from_id
    state.pop(uid, None)
    await message.answer(
        t("welcome", get_lang(uid)),
        keyboard=main_menu(uid, is_admin(uid)),
    )


# ==================== TIL ====================
@bot.on.message(text=["🌐 Til", "🌐 Язык", "🌐 Language"])
async def lang_prompt(message: Message):
    await message.answer(t("choose_lang", get_lang(message.from_id)), keyboard=lang_menu())


@bot.on.message(text="🇺🇿 O'zbekcha")
async def lang_uz(message: Message):
    set_lang(message.from_id, "uz")
    await message.answer(t("lang_set", "uz"), keyboard=main_menu(message.from_id, is_admin(message.from_id)))


@bot.on.message(text="🇷🇺 Русский")
async def lang_ru(message: Message):
    set_lang(message.from_id, "ru")
    await message.answer(t("lang_set", "ru"), keyboard=main_menu(message.from_id, is_admin(message.from_id)))


@bot.on.message(text="🇬🇧 English")
async def lang_en(message: Message):
    set_lang(message.from_id, "en")
    await message.answer(t("lang_set", "en"), keyboard=main_menu(message.from_id, is_admin(message.from_id)))


# ==================== BRON QILISH ====================
@bot.on.message(text=["📅 Bron qilish", "📅 Забронировать", "📅 Book"])
async def book_start(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    halls = get_halls()
    if not halls:
        await message.answer(t("no_halls", lang))
        return
    kb = Keyboard(one_time=True)
    for h in halls:
        kb.add(Text(f"🏢 {h['name']}"), color=KeyboardButtonColor.PRIMARY)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    state.pop(uid, None)
    await message.answer(t("choose_hall", lang), keyboard=kb.get_json())


@bot.on.message(text="🪑 <tname> (<seats>)")
async def book_table(message: Message, tname: str, seats: str):
    uid = message.from_id
    lang = get_lang(uid)
    if tname in ("Stollar", "Столики", "Tables"):
        return
    tables = get_tables()
    table = next((x for x in tables if x["name"] == tname), None)
    if not table:
        return
    state[uid] = {"step": "choose_date", "table_id": table["id"]}
    await message.answer(t("enter_date", lang))


# ==================== MENING BRONLARIM ====================
@bot.on.message(text=["📋 Mening bronlarim", "📋 Мои брони", "📋 My bookings"])
async def my_bookings(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    rows = get_user_bookings(uid)
    if not rows:
        await message.answer(t("no_bookings", lang))
        return
    text = t("my_bookings", lang) + "\n\n"
    for b in rows:
        text += (
            f"№{b['id']} | {b['hall_name']} / {b['table_name']}\n"
            f"📅 {b['date']} 🕒 {b['time_start']} ({b['duration']})\n"
            f"🍽 {b['preorder'] or '—'}\n\n"
        )
    kb = Keyboard(one_time=True)
    for b in rows:
        kb.add(Text(f"❌ №{b['id']}"), color=KeyboardButtonColor.NEGATIVE)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    await message.answer(text, keyboard=kb.get_json())


@bot.on.message(text="❌ №<bid>")
async def cancel_my_booking(message: Message, bid: int):
    uid = message.from_id
    lang = get_lang(uid)
    b = get_booking(bid)
    if not b or b["user_id"] != uid:
        await message.answer(t("not_your_booking", lang))
        return
    cancel_booking(bid)
    await message.answer(t("booking_cancelled", lang, bid=bid), keyboard=main_menu(uid, is_admin(uid)))


# ==================== BO'SH STOLLAR ====================
@bot.on.message(text=["🗺 Bo'sh stollar", "🗺 Свободные столики", "🗺 Free tables"])
async def free_tables(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    today = datetime.now().strftime("%Y-%m-%d")
    all_tables = get_tables()
    if not all_tables:
        await message.answer(t("no_tables_in_hall", lang))
        return
    booked = {b["table_id"] for b in get_bookings_by_date(today)}
    text = t("free_tables_today", lang, date=today)
    for tb in all_tables:
        status = t("status_busy", lang) if tb["id"] in booked else t("status_free", lang)
        text += f"{status} | 🪑 {tb['name']} ({tb['seats']})\n"
    await message.answer(text)


# ==================== ADMIN ====================
@bot.on.message(text=["👨‍💼 Admin panel", "👨‍💼 Админ-панель"])
async def admin_panel(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        await message.answer(t("no_admin", lang))
        return
    await message.answer(t("admin_panel", lang), keyboard=admin_menu(uid))


@bot.on.message(text=["🏢 Zallar", "🏢 Залы", "🏢 Halls"])
async def halls_menu(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    halls = get_halls()
    text = t("halls_list", lang)
    if halls:
        for h in halls:
            text += f"№{h['id']} — {h['name']}\n"
    else:
        text += t("empty", lang)
    kb = Keyboard(one_time=True)
    kb.add(Text(t("add_hall", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    for h in halls:
        kb.add(Text(f"🗑 Zal {h['id']} - {h['name']}"), color=KeyboardButtonColor.NEGATIVE)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    await message.answer(text, keyboard=kb.get_json())


@bot.on.message(text=["➕ Zal qo'shish", "➕ Добавить зал", "➕ Add hall"])
async def add_hall_handler(message: Message):
    uid = message.from_id
    if not is_admin(uid):
        return
    state[uid] = {"step": "add_hall"}
    await message.answer(t("enter_hall_name", get_lang(uid)))


@bot.on.message(text="🗑 Zal <hid> - <hname>")
async def delete_hall_handler(message: Message, hid: int, hname: str):
    uid = message.from_id
    if not is_admin(uid):
        return
    delete_hall(hid)
    await message.answer(t("hall_deleted", get_lang(uid), name=hname), keyboard=admin_menu(uid))


@bot.on.message(text=["🪑 Stollar", "🪑 Столики", "🪑 Tables"])
async def tables_menu(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    halls = get_halls()
    if not halls:
        await message.answer(t("no_halls", lang), keyboard=admin_menu(uid))
        return
    kb = Keyboard(one_time=True)
    for h in halls:
        kb.add(Text(f"🏛 {h['name']}"), color=KeyboardButtonColor.PRIMARY)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    await message.answer(t("which_hall_tables", lang), keyboard=kb.get_json())


@bot.on.message(text="🏛 <hname>")
async def hall_tables(message: Message, hname: str):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    halls = get_halls()
    hall = next((h for h in halls if h["name"] == hname), None)
    if not hall:
        return
    tables = get_tables(hall["id"])
    text = t("tables_of_hall", lang, hall=hall["name"])
    if tables:
        for tb in tables:
            text += f"№{tb['id']} — {tb['name']} ({tb['seats']})\n"
    else:
        text += t("empty", lang)
    kb = Keyboard(one_time=True)
    kb.add(Text(t("add_table", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    for tb in tables:
        kb.add(Text(f"🗑 Stol {tb['id']} - {tb['name']}"), color=KeyboardButtonColor.NEGATIVE)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    state[uid] = {"step": "hall_tables_ctx", "hall_id": hall["id"]}
    await message.answer(text, keyboard=kb.get_json())


@bot.on.message(text=["➕ Stol qo'shish", "➕ Добавить столик", "➕ Add table"])
async def add_table_prompt(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    st = state.get(uid, {})
    hall_id = st.get("hall_id")
    if not hall_id:
        await message.answer(t("choose_hall", lang), keyboard=admin_menu(uid))
        return
    st["step"] = "add_table"
    state[uid] = st
    await message.answer(t("enter_table_format", lang))


@bot.on.message(text="🗑 Stol <tid> - <tname>")
async def delete_table_handler(message: Message, tid: int, tname: str):
    uid = message.from_id
    if not is_admin(uid):
        return
    delete_table(tid)
    await message.answer(t("table_deleted", get_lang(uid), name=tname), keyboard=admin_menu(uid))


# ==================== MENYU ====================
@bot.on.message(text=["🍲 Menyu", "🍲 Меню", "🍲 Menu"])
async def menu_panel(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    dishes = get_dishes()
    if not dishes:
        text = t("menu_empty", lang)
    else:
        text = t("menu_title", lang)
        current_cat = None
        for d in dishes:
            if d["category"] != current_cat:
                current_cat = d["category"]
                text += f"\n📌 {current_cat}:\n"
            price_str = f" — {d['price']}" if d["price"] else ""
            text += f"  • {d['name']}{price_str}\n"
    kb = Keyboard(one_time=True)
    kb.add(Text(t("add_dish", lang)), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    for d in dishes:
        kb.add(Text(f"🗑 {d['id']} - {d['name']}"), color=KeyboardButtonColor.NEGATIVE)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    await message.answer(text, keyboard=kb.get_json())


@bot.on.message(text=["➕ Taom qo'shish", "➕ Добавить блюдо", "➕ Add dish"])
async def add_dish_prompt(message: Message):
    uid = message.from_id
    if not is_admin(uid):
        return
    state[uid] = {"step": "add_dish"}
    await message.answer(t("enter_dish", get_lang(uid)))


@bot.on.message(text="🗑 <did> - <dname>")
async def delete_dish_handler(message: Message, did: int, dname: str):
    uid = message.from_id
    if not is_admin(uid):
        return
    delete_dish(did)
    await message.answer(t("dish_deleted", get_lang(uid), name=dname), keyboard=admin_menu(uid))


# ==================== BUGUNGI BRONLAR ====================
@bot.on.message(text=["📊 Bugungi bronlar", "📊 Брони на сегодня", "📊 Today's bookings"])
async def today_bookings(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    today = datetime.now().strftime("%Y-%m-%d")
    rows = get_bookings_by_date(today)
    if not rows:
        await message.answer(t("no_today_bookings", lang, date=today))
        return
    text = t("today_bookings_title", lang, date=today)
    for b in rows:
        text += (
            f"№{b['id']} | {b['hall_name']} / {b['table_name']}\n"
            f"👤 {b['user_name']} | 📞 {b['phone']}\n"
            f"🕒 {b['time_start']} ({b['duration']})\n"
            f"🍽 {b['preorder'] or '—'}\n"
            f"Holat: {b['kitchen_status']}\n\n"
        )
    await message.answer(text)


# ==================== OSHXONA ====================
@bot.on.message(text=["🍽 Oshxona", "🍽 Кухня", "🍽 Kitchen"])
async def kitchen_panel(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    rows = get_all_active_bookings()
    if not rows:
        await message.answer(t("no_kitchen_orders", lang), keyboard=admin_menu(uid))
        return
    text = t("kitchen_title", lang)
    for b in rows:
        text += (
            f"№{b['id']} | {b['date']} {b['time_start']}\n"
            f"🪑 {b['hall_name']} / {b['table_name']}\n"
            f"🍽 {b['preorder'] or '—'}\n"
            f"Holat: {b['kitchen_status']}\n\n"
        )
    kb = Keyboard(one_time=True)
    for b in rows[:10]:
        kb.add(Text(f"🔄 №{b['id']}"), color=KeyboardButtonColor.PRIMARY)
        kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    await message.answer(text, keyboard=kb.get_json())


@bot.on.message(text="🔄 №<bid>")
async def change_status_prompt(message: Message, bid: int):
    uid = message.from_id
    lang = get_lang(uid)
    if not is_admin(uid):
        return
    b = get_booking(bid)
    if not b:
        await message.answer(t("format_error", lang))
        return
    kb = Keyboard(one_time=True)
    kb.add(Text(f"👨‍🍳 №{bid} cooking"), color=KeyboardButtonColor.PRIMARY)
    kb.row()
    kb.add(Text(f"✅ №{bid} ready"), color=KeyboardButtonColor.POSITIVE)
    kb.row()
    kb.add(Text(f"🍽 №{bid} served"), color=KeyboardButtonColor.SECONDARY)
    kb.row()
    kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
    await message.answer(t("choose_new_status", lang, bid=bid), keyboard=kb.get_json())


@bot.on.message(text="👨‍🍳 №<bid> cooking")
async def status_cooking(message: Message, bid: int):
    uid = message.from_id
    if not is_admin(uid):
        return
    update_kitchen_status(bid, "cooking")
    await message.answer(t("status_cooking", get_lang(uid), bid=bid), keyboard=admin_menu(uid))


@bot.on.message(text="✅ №<bid> ready")
async def status_ready(message: Message, bid: int):
    uid = message.from_id
    if not is_admin(uid):
        return
    update_kitchen_status(bid, "ready")
    await message.answer(t("status_ready", get_lang(uid), bid=bid), keyboard=admin_menu(uid))


@bot.on.message(text="🍽 №<bid> served")
async def status_served(message: Message, bid: int):
    uid = message.from_id
    if not is_admin(uid):
        return
    update_kitchen_status(bid, "served")
    await message.answer(t("status_served", get_lang(uid), bid=bid), keyboard=admin_menu(uid))


# ==================== ORQAGA ====================
@bot.on.message(text=["⬅️ Orqaga", "⬅️ Назад", "⬅️ Back"])
async def back_handler(message: Message):
    uid = message.from_id
    state.pop(uid, None)
    await message.answer(t("main_menu", get_lang(uid)), keyboard=main_menu(uid, is_admin(uid)))


# ==================== TASDIQLASH / TOZALASH / SKIP ====================
@bot.on.message(text=["✅ Tasdiqlash", "✅ Подтвердить", "✅ Confirm"])
async def confirm_preorder(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    st = state.get(uid)
    if not st or st.get("step") != "choose_preorder_buttons":
        return
    preorder = ", ".join(f"{n} x{c}" if c > 1 else n for n, c in st.get("cart", {}).items()) or ""
    bid = create_booking(
        table_id=st["table_id"], user_id=uid,
        user_name=st["user_name"], phone=st["phone"],
        date=st["date"], time_start=st["time_start"],
        duration=st["duration"], preorder=preorder,
    )
    state.pop(uid, None)
    await message.answer(
        t("booking_accepted", lang, bid=bid, name=st["user_name"], phone=st["phone"],
          date=st["date"], time=st["time_start"], dur=st["duration"], preorder=preorder or "—"),
        keyboard=main_menu(uid, is_admin(uid)),
    )
    try:
        await bot.api.messages.send(
            peer_id=ADMIN_ID, random_id=0,
            message=t("new_booking_admin", lang, bid=bid, name=st["user_name"], phone=st["phone"],
                      date=st["date"], time=st["time_start"], dur=st["duration"], preorder=preorder or "—"),
        )
    except Exception as e:
        print("Admin xabar xatosi:", e)
    if preorder and KITCHEN_ID != ADMIN_ID:
        try:
            await bot.api.messages.send(
                peer_id=KITCHEN_ID, random_id=0,
                message=t("new_order_kitchen", lang, bid=bid, date=st["date"],
                          time=st["time_start"], preorder=preorder),
            )
        except Exception as e:
            print("Oshxona xabar xatosi:", e)


@bot.on.message(text=["🧹 Tozalash", "🧹 Очистить", "🧹 Clear"])
async def clear_cart(message: Message):
    uid = message.from_id
    st = state.get(uid)
    if not st or st.get("step") != "choose_preorder_buttons":
        return
    st["cart"] = {}
    state[uid] = st
    await message.answer(t("cart_cleared", get_lang(uid)), keyboard=preorder_menu(get_dishes(), uid))


@bot.on.message(text=["➡️ O'tkazib yuborish", "➡️ Пропустить", "➡️ Skip"])
async def skip_preorder(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    st = state.get(uid)
    if not st or st.get("step") != "choose_preorder_buttons":
        return
    bid = create_booking(
        table_id=st["table_id"], user_id=uid,
        user_name=st["user_name"], phone=st["phone"],
        date=st["date"], time_start=st["time_start"],
        duration=st["duration"], preorder="",
    )
    state.pop(uid, None)
    await message.answer(
        t("booking_accepted_no_preorder", lang, bid=bid, name=st["user_name"], phone=st["phone"],
          date=st["date"], time=st["time_start"], dur=st["duration"]),
        keyboard=main_menu(uid, is_admin(uid)),
    )
    try:
        await bot.api.messages.send(
            peer_id=ADMIN_ID, random_id=0,
            message=t("new_booking_admin", lang, bid=bid, name=st["user_name"], phone=st["phone"],
                      date=st["date"], time=st["time_start"], dur=st["duration"], preorder="—"),
        )
    except Exception as e:
        print("Admin xabar xatosi:", e)


# ==================== FALLBACK ====================
@bot.on.message()
async def fallback(message: Message):
    uid = message.from_id
    lang = get_lang(uid)
    st = state.get(uid)

    if message.text and message.text.startswith("➕ ") and st and st.get("step") == "choose_preorder_buttons":
        item = message.text[2:].strip()
        parts = item.split()
        name = " ".join(parts[:-1]).strip() if parts and parts[-1].isdigit() else item
        if not name:
            name = item
        cart = st.get("cart", {})
        cart[name] = cart.get(name, 0) + 1
        st["cart"] = cart
        state[uid] = st
        summary = ", ".join(f"{n} x{c}" if c > 1 else n for n, c in cart.items())
        await message.answer(t("added_to_cart", lang, name=name, summary=summary),
                             keyboard=preorder_menu(get_dishes(), uid))
        return

    if message.text and message.text.startswith("🏢 ") and not st:
        hall_name = message.text[2:].strip()
        if hall_name in ("Zallar", "Залы", "Halls"):
            return
        halls = get_halls()
        hall = next((h for h in halls if h["name"] == hall_name), None)
        if hall:
            tables = get_tables(hall["id"])
            if not tables:
                await message.answer(t("no_tables_in_hall", lang))
                return
            kb = Keyboard(one_time=True)
            for tb in tables:
                kb.add(Text(f"🪑 {tb['name']} ({tb['seats']})"), color=KeyboardButtonColor.PRIMARY)
                kb.row()
            kb.add(Text(t("btn_back", lang)), color=KeyboardButtonColor.SECONDARY)
            state[uid] = {"step": "choose_table", "hall_id": hall["id"]}
            await message.answer(t("choose_table", lang), keyboard=kb.get_json())
            return

    if not st:
        await message.answer(t("not_understood", lang), keyboard=main_menu(uid, is_admin(uid)))
        return

    step = st["step"]
    try:
        if step == "choose_date":
            datetime.strptime(message.text.strip(), "%Y-%m-%d")
            st["date"] = message.text.strip()
            st["step"] = "choose_time"
            await message.answer(t("enter_time", lang))
            return
        if step == "choose_time":
            datetime.strptime(message.text.strip(), "%H:%M")
            st["time_start"] = message.text.strip()
            st["step"] = "choose_duration"
            await message.answer(t("enter_duration", lang))
            return
        if step == "choose_duration":
            dur = int(message.text.strip())
            if dur < 1 or dur > 8:
                raise ValueError("1-8")
            st["duration"] = dur
            if not is_table_free(st["table_id"], st["date"], st["time_start"], dur):
                await message.answer(t("table_busy", lang), keyboard=back_menu(uid))
                state.pop(uid, None)
                return
            st["step"] = "choose_name"
            await message.answer(t("enter_name", lang))
            return
        if step == "choose_name":
            st["user_name"] = message.text.strip()
            st["step"] = "choose_phone"
            await message.answer(t("enter_phone", lang))
            return
        if step == "choose_phone":
            st["phone"] = message.text.strip()
            st["step"] = "choose_preorder_buttons"
            st["cart"] = {}
            state[uid] = st
            dishes = get_dishes()
            if dishes:
                menu_text = t("preorder_title", lang)
                for d in dishes:
                    price_str = f" — {d['price']}" if d["price"] else ""
                    menu_text += f"• {d['name']}{price_str}\n"
                menu_text += t("preorder_hint", lang)
                await message.answer(menu_text, keyboard=preorder_menu(dishes, uid))
            else:
                st["step"] = "choose_preorder"
                await message.answer(t("preorder_ask", lang))
            return
        if step == "choose_preorder":
            preorder = message.text.strip()
            if preorder.lower() in ("yo'q", "yoq", "нет", "no", "-", "—"):
                preorder = ""
            bid = create_booking(
                table_id=st["table_id"], user_id=uid,
                user_name=st["user_name"], phone=st["phone"],
                date=st["date"], time_start=st["time_start"],
                duration=st["duration"], preorder=preorder,
            )
            state.pop(uid, None)
            await message.answer(
                t("booking_accepted", lang, bid=bid, name=st["user_name"], phone=st["phone"],
                  date=st["date"], time=st["time_start"], dur=st["duration"], preorder=preorder or "—"),
                keyboard=main_menu(uid, is_admin(uid)),
            )
            return
        if step == "add_hall":
            name = message.text.strip()
            add_hall(name)
            state.pop(uid, None)
            await message.answer(t("hall_added", lang, name=name), keyboard=admin_menu(uid))
            return
        if step == "add_table":
            raw = message.text.strip()
            if raw in ("⬅️ Orqaga", "⬅️ Назад", "⬅️ Back", "Orqaga", "Назад", "Back"):
                state.pop(uid, None)
                await message.answer(t("cancelled", lang), keyboard=admin_menu(uid))
                return
            parts = raw.replace(",", " ").split()
            if len(parts) < 2:
                await message.answer(t("table_format_error", lang))
                return
            if parts[0].isdigit():
                name = f"Stol {parts[0]}"
                try:
                    seats = int(parts[1])
                except ValueError:
                    await message.answer(t("seats_error", lang))
                    return
            else:
                try:
                    seats = int(parts[-1])
                    name = " ".join(parts[:-1]).strip()
                except ValueError:
                    await message.answer(t("table_format_error", lang))
                    return
            add_table(st["hall_id"], name, seats)
            hall_name = next((h["name"] for h in get_halls() if h["id"] == st["hall_id"]), "")
            state.pop(uid, None)
            await message.answer(t("table_added", lang, name=name, seats=seats, hall=hall_name),
                                 keyboard=admin_menu(uid))
            return
        if step == "add_dish":
            raw = message.text.strip()
            if "|" in raw:
                parts = [p.strip() for p in raw.split("|")]
                if len(parts) >= 2:
                    category = parts[0]
                    rest = " ".join(parts[1:]).strip()
                    toks = rest.split()
                    if toks and toks[-1].isdigit():
                        price = toks[-1]
                        name = " ".join(toks[:-1]).strip() or rest
                    else:
                        price = ""
                        name = rest
                    add_dish(name, price, category)
                    state.pop(uid, None)
                    await message.answer(t("dish_added", lang, name=name, cat=category),
                                         keyboard=admin_menu(uid))
                    return
            toks = raw.split()
            if not toks:
                await message.answer(t("empty_input", lang))
                return
            if toks[-1].isdigit():
                price = toks[-1]
                name = " ".join(toks[:-1]).strip() or raw
            else:
                price = ""
                name = raw
            add_dish(name, price, "Asosiy taomlar")
            state.pop(uid, None)
            await message.answer(t("dish_added", lang, name=name, cat="Asosiy