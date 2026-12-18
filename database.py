import sqlite3

DB = "bron.db"


def init_db():
    conn = sqlite3.connect(DB)
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS halls (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS tables (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            hall_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            seats INTEGER DEFAULT 4,
            FOREIGN KEY (hall_id) REFERENCES halls(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            user_name TEXT,
            phone TEXT,
            date TEXT NOT NULL,
            time_start TEXT NOT NULL,
            duration INTEGER DEFAULT 2,
            preorder TEXT,
            status TEXT DEFAULT 'active',
            kitchen_status TEXT DEFAULT 'new',
            created_at TEXT DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (table_id) REFERENCES tables(id)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS dishes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            category TEXT NOT NULL DEFAULT 'Asosiy taomlar',
            name TEXT NOT NULL,
            price TEXT
        )
    """)

    conn.commit()
    conn.close()


def get_conn():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    return conn


# ---------- ZALLAR ----------
def add_hall(name: str) -> int:
    conn = get_conn()
    cur = conn.execute("INSERT INTO halls(name) VALUES (?)", (name,))
    conn.commit()
    hid = cur.lastrowid
    conn.close()
    return hid


def get_halls():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM halls ORDER BY id").fetchall()
    conn.close()
    return rows


def delete_hall(hall_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM tables WHERE hall_id=?", (hall_id,))
    conn.execute("DELETE FROM halls WHERE id=?", (hall_id,))
    conn.commit()
    conn.close()


# ---------- STOLLAR ----------
def add_table(hall_id: int, name: str, seats: int = 4) -> int:
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO tables(hall_id, name, seats) VALUES (?,?,?)",
        (hall_id, name, seats),
    )
    conn.commit()
    tid = cur.lastrowid
    conn.close()
    return tid


def get_tables(hall_id=None):
    conn = get_conn()
    if hall_id:
        rows = conn.execute(
            "SELECT * FROM tables WHERE hall_id=? ORDER BY id", (hall_id,)
        ).fetchall()
    else:
        rows = conn.execute("SELECT * FROM tables ORDER BY hall_id, id").fetchall()
    conn.close()
    return rows


def delete_table(table_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM bookings WHERE table_id=?", (table_id,))
    conn.execute("DELETE FROM tables WHERE id=?", (table_id,))
    conn.commit()
    conn.close()


# ---------- MENYU (OVQATLAR) ----------
def add_dish(name: str, price: str = "", category: str = "Asosiy taomlar") -> int:
    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO dishes(category, name, price) VALUES (?,?,?)",
        (category, name, price),
    )
    conn.commit()
    did = cur.lastrowid
    conn.close()
    return did


def get_dishes():
    conn = get_conn()
    rows = conn.execute("SELECT * FROM dishes ORDER BY category, id").fetchall()
    conn.close()
    return rows


def get_categories():
    conn = get_conn()
    rows = conn.execute(
        "SELECT DISTINCT category FROM dishes ORDER BY category"
    ).fetchall()
    conn.close()
    return [r["category"] for r in rows]


def delete_dish(dish_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM dishes WHERE id=?", (dish_id,))
    conn.commit()
    conn.close()


# ---------- VAQT TEKSHIRUVI ----------
def time_to_minutes(t: str) -> int:
    try:
        h, m = map(int, t.strip().split(":"))
        return h * 60 + m
    except Exception:
        return 0


def is_table_free(table_id: int, date: str, time_start: str, duration: int) -> bool:
    try:
        conn = get_conn()
        rows = conn.execute(
            "SELECT time_start, duration FROM bookings WHERE table_id=? AND date=? AND status='active'",
            (table_id, date),
        ).fetchall()
        conn.close()

        new_start = time_to_minutes(time_start)
        new_end = new_start + int(duration) * 60

        for r in rows:
            old_start = time_to_minutes(r["time_start"])
            old_dur = r["duration"] if r["duration"] else 2
            old_end = old_start + int(old_dur) * 60

            if new_start < old_end and old_start < new_end:
                return False
        return True
    except Exception as e:
        print("is_table_free xatosi:", e)
        return True


# ---------- BRON YARATISH ----------
def create_booking(
    table_id: int,
    user_id: int,
    user_name: str,
    phone: str,
    date: str,
    time_start: str,
    duration: int,
    preorder: str,
) -> int:
    conn = get_conn()
    cur = conn.execute(
        """INSERT INTO bookings(table_id, user_id, user_name, phone, date, time_start, duration, preorder)
           VALUES (?,?,?,?,?,?,?,?)""",
        (table_id, user_id, user_name, phone, date, time_start, duration, preorder),
    )
    conn.commit()
    bid = cur.lastrowid
    conn.close()
    return bid


def get_bookings_by_date(date: str):
    conn = get_conn()
    rows = conn.execute(
        """SELECT b.*, t.name AS table_name, h.name AS hall_name
           FROM bookings b
           JOIN tables t ON b.table_id = t.id
           JOIN halls h ON t.hall_id = h.id
           WHERE b.date=? AND b.status='active'
           ORDER BY b.time_start""",
        (date,),
    ).fetchall()
    conn.close()
    return rows


def get_all_active_bookings():
    conn = get_conn()
    rows = conn.execute(
        """SELECT b.*, t.name AS table_name, h.name AS hall_name
           FROM bookings b
           JOIN tables t ON b.table_id = t.id
           JOIN halls h ON t.hall_id = h.id
           WHERE b.status='active'
           ORDER BY b.date, b.time_start"""
    ).fetchall()
    conn.close()
    return rows


def get_user_bookings(user_id: int):
    conn = get_conn()
    rows = conn.execute(
        """SELECT b.*, t.name AS table_name, h.name AS hall_name
           FROM bookings b
           JOIN tables t ON b.table_id = t.id
           JOIN halls h ON t.hall_id = h.id
           WHERE b.user_id=? AND b.status='active'
           ORDER BY b.date, b.time_start""",
        (user_id,),
    ).fetchall()
    conn.close()
    return rows


def cancel_booking(booking_id: int):
    conn = get_conn()
    conn.execute("UPDATE bookings SET status='cancelled' WHERE id=?", (booking_id,))
    conn.commit()
    conn.close()


def update_kitchen_status(booking_id: int, status: str):
    conn = get_conn()
    conn.execute(
        "UPDATE bookings SET kitchen_status=? WHERE id=?", (status, booking_id)
    )
    conn.commit()
    conn.close()


def get_booking(booking_id: int):
    conn = get_conn()
    row = conn.execute(
        """SELECT b.*, t.name AS table_name, h.name AS hall_name
           FROM bookings b
           JOIN tables t ON b.table_id = t.id
           JOIN halls h ON t.hall_id = h.id
           WHERE b.id=?""",
        (booking_id,),
    ).fetchone()
    conn.close()
    return row