import sqlite3
import os
import hashlib
from datetime import datetime

# ---------- Для PostgreSQL (раскомментировать при переключении) ----------
# import psycopg2
# import psycopg2.extras
# -----------------------------------------------------------------------

DB_PATH = os.path.join(os.path.dirname(__file__), '..', 'data', 'logistics.db')

class DBManager:
    _instance = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._initialized = False
        return cls._instance

    def __init__(self):
        if self._initialized:
            return
    
        self._initialized = True
        
        # ==================== PostgreSQL (закомментирован) ====================
        # self.conn = psycopg2.connect(
        #     host="localhost",
        #     database="your_db",
        #     user="your_user",
        #     password="your_password",
        #     port=5432
        # )
        # self.conn.cursor_factory = psycopg2.extras.RealDictCursor
        # self._init_db()
        # =====================================================================

        # ==================== SQLite (активен) ================================
        os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.execute("PRAGMA foreign_keys = ON")
        def dict_factory(cursor, row):
            d = {}
            for idx, col in enumerate(cursor.description):
                d[col[0]] = row[idx]
            return d
        self.conn.row_factory = dict_factory
        self._init_db()
        # =====================================================================

    def _init_db(self):
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        with open(schema_path, 'r', encoding='utf-8') as f:
            self.conn.executescript(f.read())
        self.conn.commit()

    def get_connection(self):
        return self.conn

    # ---- USER OPERATIONS ----
    def authenticate(self, username, password):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            "SELECT id, username, role, full_name FROM users WHERE username = ? AND password_hash = ?",
            (username, password)
        )
        return cursor.fetchone()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         "SELECT id, username, role, full_name FROM users WHERE username = %s AND password_hash = %s",
        #         (username, password)
        #     )
        #     return cur.fetchone()

    # ---- PARCEL OPERATIONS ----
    def add_parcel(self, track_number, sender_name, sender_address, recipient_name, 
                   recipient_address, created_by):
        today = datetime.now().strftime('%Y-%m-%d')
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            """INSERT INTO parcels (track_number, sender_name, sender_address, 
               recipient_name, recipient_address, status, local_office_delivery_date, created_by)
               VALUES (?, ?, ?, ?, ?, 'delivered_to_local_office', ?, ?)""",
            (track_number, sender_name, sender_address, recipient_name, 
             recipient_address, today, created_by)
        )
        self.conn.commit()
        return cursor.lastrowid
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """INSERT INTO parcels (track_number, sender_name, sender_address, 
        #            recipient_name, recipient_address, status, local_office_delivery_date, created_by)
        #            VALUES (%s, %s, %s, %s, %s, 'delivered_to_local_office', %s, %s) RETURNING id""",
        #         (track_number, sender_name, sender_address, recipient_name, 
        #          recipient_address, today, created_by)
        #     )
        #     self.conn.commit()
        #     return cur.fetchone()['id']

    def add_parcels_batch(self, parcels_data, created_by):
        """Add multiple parcels in a batch"""
        # ---------- SQLite ----------
        cursor = self.conn.cursor()
        today = datetime.now().strftime('%Y-%m-%d')
        added_ids = []
        for p in parcels_data:
            cursor.execute(
                """INSERT INTO parcels (track_number, sender_name, sender_address, 
                   recipient_name, recipient_address, status, local_office_delivery_date, created_by)
                   VALUES (?, ?, ?, ?, ?, 'delivered_to_local_office', ?, ?)""",
                (p['track_number'], p['sender_name'], p['sender_address'],
                 p['recipient_name'], p['recipient_address'], today, created_by)
            )
            added_ids.append(cursor.lastrowid)
        self.conn.commit()
        return added_ids
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     today = datetime.now().strftime('%Y-%m-%d')
        #     added_ids = []
        #     for p in parcels_data:
        #         cur.execute(
        #             """INSERT INTO parcels (track_number, sender_name, sender_address, 
        #                recipient_name, recipient_address, status, local_office_delivery_date, created_by)
        #                VALUES (%s, %s, %s, %s, %s, 'delivered_to_local_office', %s, %s) RETURNING id""",
        #             (p['track_number'], p['sender_name'], p['sender_address'],
        #              p['recipient_name'], p['recipient_address'], today, created_by)
        #         )
        #         added_ids.append(cur.fetchone()['id'])
        #     self.conn.commit()
        #     return added_ids

    def update_parcel_status(self, parcel_id, status, **kwargs):
        # ---------- SQLite ----------
        updates = ["status = ?"]
        params = [status]
        for key, value in kwargs.items():
            if key in ['delivery_number', 'prepared_date', 'delivery_fail_count', 
                      'scheduled_delivery_date', 'local_office_delivery_date']:
                updates.append(f"{key} = ?")
                params.append(value)
        params.append(parcel_id)
        self.conn.execute(
            f"UPDATE parcels SET {', '.join(updates)} WHERE id = ?",
            params
        )
        self.conn.commit()
        # ---------- PostgreSQL ----------
        # updates = ["status = %s"]
        # params = [status]
        # for key, value in kwargs.items():
        #     if key in ['delivery_number', 'prepared_date', 'delivery_fail_count', 
        #               'scheduled_delivery_date', 'local_office_delivery_date']:
        #         updates.append(f"{key} = %s")
        #         params.append(value)
        # params.append(parcel_id)
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         f"UPDATE parcels SET {', '.join(updates)} WHERE id = %s",
        #         params
        #     )
        #     self.conn.commit()

    def update_parcel_fields(self, parcel_id, **kwargs):
        """Update arbitrary fields on a parcel"""
        # ---------- SQLite ----------
        allowed_fields = ['sender_name', 'sender_address', 'recipient_name', 
                         'recipient_address', 'status', 'track_number']
        updates = []
        params = []
        for key, value in kwargs.items():
            if key in allowed_fields:
                updates.append(f"{key} = ?")
                params.append(value)
        if not updates:
            return
        params.append(parcel_id)
        self.conn.execute(
            f"UPDATE parcels SET {', '.join(updates)} WHERE id = ?",
            params
        )
        self.conn.commit()
        # ---------- PostgreSQL ----------
        # allowed_fields = ['sender_name', 'sender_address', 'recipient_name', 
        #                  'recipient_address', 'status', 'track_number']
        # updates = []
        # params = []
        # for key, value in kwargs.items():
        #     if key in allowed_fields:
        #         updates.append(f"{key} = %s")
        #         params.append(value)
        # if not updates:
        #     return
        # params.append(parcel_id)
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         f"UPDATE parcels SET {', '.join(updates)} WHERE id = %s",
        #         params
        #     )
        #     self.conn.commit()

    def get_parcel_by_id(self, parcel_id):
        # ---------- SQLite ----------
        cursor = self.conn.execute("SELECT * FROM parcels WHERE id = ?", (parcel_id,))
        return cursor.fetchone()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute("SELECT * FROM parcels WHERE id = %s", (parcel_id,))
        #     return cur.fetchone()

    def get_parcel_by_track(self, track_number):
        # ---------- SQLite ----------
        cursor = self.conn.execute("SELECT * FROM parcels WHERE track_number = ?", (track_number,))
        return cursor.fetchone()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute("SELECT * FROM parcels WHERE track_number = %s", (track_number,))
        #     return cur.fetchone()

    def get_parcels_by_status(self, status):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            "SELECT * FROM parcels WHERE status = ? ORDER BY created_at", (status,)
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         "SELECT * FROM parcels WHERE status = %s ORDER BY created_at", (status,)
        #     )
        #     return cur.fetchall()

    def get_parcels_by_statuses(self, statuses):
        # ---------- SQLite ----------
        placeholders = ','.join('?' * len(statuses))
        cursor = self.conn.execute(
            f"SELECT * FROM parcels WHERE status IN ({placeholders}) ORDER BY created_at",
            statuses
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # placeholders = ','.join('%s' * len(statuses))
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         f"SELECT * FROM parcels WHERE status IN ({placeholders}) ORDER BY created_at",
        #         statuses
        #     )
        #     return cur.fetchall()

    def get_parcels_for_delivery(self):
        """Get parcels for tomorrow's delivery (FIFO based on prepared_date)"""
        # ---------- SQLite ----------
        failed = self.conn.execute(
            """SELECT * FROM parcels WHERE status = 'delivery_failed' 
               ORDER BY prepared_date ASC LIMIT 5"""
        ).fetchall()
        limit = 30 - len(failed)
        prepared = self.conn.execute(
            """SELECT * FROM parcels WHERE status = 'prepared_for_delivery' 
               ORDER BY prepared_date ASC LIMIT ?""",
            (limit,)
        ).fetchall()
        return list(failed) + list(prepared)
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """SELECT * FROM parcels WHERE status = 'delivery_failed' 
        #            ORDER BY prepared_date ASC LIMIT 5"""
        #     )
        #     failed = cur.fetchall()
        #     limit = 30 - len(failed)
        #     cur.execute(
        #         """SELECT * FROM parcels WHERE status = 'prepared_for_delivery' 
        #            ORDER BY prepared_date ASC LIMIT %s""",
        #         (limit,)
        #     )
        #     prepared = cur.fetchall()
        #     return list(failed) + list(prepared)

    def get_parcels_with_status_count(self, status):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            "SELECT COUNT(*) FROM parcels WHERE status = ?", (status,)
        )
        return cursor.fetchone()[0]
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute("SELECT COUNT(*) FROM parcels WHERE status = %s", (status,))
        #     return cur.fetchone()[0]

    def search_parcels(self, search_text=""):
        # ---------- SQLite ----------
        query = """SELECT * FROM parcels WHERE 
                   track_number LIKE ? OR sender_name LIKE ? OR 
                   recipient_name LIKE ? OR delivery_number LIKE ?
                   ORDER BY created_at DESC"""
        like = f"%{search_text}%"
        cursor = self.conn.execute(query, (like, like, like, like))
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # query = """SELECT * FROM parcels WHERE 
        #            track_number ILIKE %s OR sender_name ILIKE %s OR 
        #            recipient_name ILIKE %s OR delivery_number ILIKE %s
        #            ORDER BY created_at DESC"""
        # like = f"%{search_text}%"
        # with self.conn.cursor() as cur:
        #     cur.execute(query, (like, like, like, like))
        #     return cur.fetchall()

    # ---- INVOICE OPERATIONS ----
    def create_invoice(self, invoice_type, invoice_number, created_date, created_by):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            """INSERT INTO invoices (type, invoice_number, created_date, created_by)
               VALUES (?, ?, ?, ?)""",
            (invoice_type, invoice_number, created_date, created_by)
        )
        self.conn.commit()
        return cursor.lastrowid
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """INSERT INTO invoices (type, invoice_number, created_date, created_by)
        #            VALUES (%s, %s, %s, %s) RETURNING id""",
        #         (invoice_type, invoice_number, created_date, created_by)
        #     )
        #     self.conn.commit()
        #     return cur.fetchone()['id']

    def add_parcel_to_invoice(self, invoice_id, parcel_id, notes=""):
        # ---------- SQLite ----------
        self.conn.execute(
            "INSERT INTO invoice_items (invoice_id, parcel_id, notes) VALUES (?, ?, ?)",
            (invoice_id, parcel_id, notes)
        )
        self.conn.commit()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         "INSERT INTO invoice_items (invoice_id, parcel_id, notes) VALUES (%s, %s, %s)",
        #         (invoice_id, parcel_id, notes)
        #     )
        #     self.conn.commit()

    def get_invoice_by_id(self, invoice_id):
        # ---------- SQLite ----------
        cursor = self.conn.execute("SELECT * FROM invoices WHERE id = ?", (invoice_id,))
        return cursor.fetchone()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute("SELECT * FROM invoices WHERE id = %s", (invoice_id,))
        #     return cur.fetchone()

    def get_invoice_items(self, invoice_id):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            """SELECT p.*, ii.notes as item_notes 
               FROM invoice_items ii 
               JOIN parcels p ON p.id = ii.parcel_id 
               WHERE ii.invoice_id = ?""",
            (invoice_id,)
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """SELECT p.*, ii.notes as item_notes 
        #            FROM invoice_items ii 
        #            JOIN parcels p ON p.id = ii.parcel_id 
        #            WHERE ii.invoice_id = %s""",
        #         (invoice_id,)
        #     )
        #     return cur.fetchall()

    def get_invoices_by_date(self, invoice_type, date):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            """SELECT * FROM invoices WHERE type = ? AND created_date = ? 
               ORDER BY created_at DESC""",
            (invoice_type, date)
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """SELECT * FROM invoices WHERE type = %s AND created_date = %s 
        #            ORDER BY created_at DESC""",
        #         (invoice_type, date)
        #     )
        #     return cur.fetchall()

    def get_latest_invoice(self, invoice_type):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            """SELECT * FROM invoices WHERE type = ? 
               ORDER BY created_at DESC LIMIT 1""",
            (invoice_type,)
        )
        return cursor.fetchone()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """SELECT * FROM invoices WHERE type = %s 
        #            ORDER BY created_at DESC LIMIT 1""",
        #         (invoice_type,)
        #     )
        #     return cur.fetchone()

    def get_invoices_by_type(self, invoice_type):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            "SELECT * FROM invoices WHERE type = ? ORDER BY created_date DESC",
            (invoice_type,)
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         "SELECT * FROM invoices WHERE type = %s ORDER BY created_date DESC",
        #         (invoice_type,)
        #     )
        #     return cur.fetchall()

    def has_undelivered_to_local(self):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            "SELECT COUNT(*) FROM parcels WHERE status = 'delivered_to_local_office'"
        )
        return cursor.fetchone()[0] > 0
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         "SELECT COUNT(*) FROM parcels WHERE status = 'delivered_to_local_office'"
        #     )
        #     return cur.fetchone()[0] > 0

    # ---- DELIVERY NUMBER SEQUENCE ----
    def get_next_delivery_number(self):
        now = datetime.now()
        year_month = now.strftime('%Y%m')
        day = now.strftime('%d')
        month = now.strftime('%m')
        
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            "SELECT last_number FROM delivery_number_sequences WHERE year_month = ?",
            (year_month,)
        )
        row = cursor.fetchone()
        if row:
            next_num = row['last_number'] + 1
            self.conn.execute(
                "UPDATE delivery_number_sequences SET last_number = ? WHERE year_month = ?",
                (next_num, year_month)
            )
        else:
            next_num = 1
            self.conn.execute(
                "INSERT INTO delivery_number_sequences (year_month, last_number) VALUES (?, ?)",
                (year_month, next_num)
            )
        self.conn.commit()
        return f"{day}{month}-{next_num:06d}"
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         "SELECT last_number FROM delivery_number_sequences WHERE year_month = %s",
        #         (year_month,)
        #     )
        #     row = cur.fetchone()
        #     if row:
        #         next_num = row['last_number'] + 1
        #         cur.execute(
        #             "UPDATE delivery_number_sequences SET last_number = %s WHERE year_month = %s",
        #             (next_num, year_month)
        #         )
        #     else:
        #         next_num = 1
        #         cur.execute(
        #             "INSERT INTO delivery_number_sequences (year_month, last_number) VALUES (%s, %s)",
        #             (year_month, next_num)
        #         )
        #     self.conn.commit()
        #     return f"{day}{month}-{next_num:06d}"

    def get_parcels_by_ids(self, ids):
        if not ids:
            return []
        # ---------- SQLite ----------
        placeholders = ','.join('?' * len(ids))
        cursor = self.conn.execute(
            f"SELECT * FROM parcels WHERE id IN ({placeholders})", ids
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # placeholders = ','.join('%s' * len(ids))
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         f"SELECT * FROM parcels WHERE id IN ({placeholders})", ids
        #     )
        #     return cur.fetchall()

    def get_invoices_by_date_range(self, invoice_type, start_date, end_date):
        # ---------- SQLite ----------
        cursor = self.conn.execute(
            """SELECT * FROM invoices WHERE type = ? AND created_date BETWEEN ? AND ?
               ORDER BY created_date DESC""",
            (invoice_type, start_date, end_date)
        )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     cur.execute(
        #         """SELECT * FROM invoices WHERE type = %s AND created_date BETWEEN %s AND %s
        #            ORDER BY created_date DESC""",
        #         (invoice_type, start_date, end_date)
        #     )
        #     return cur.fetchall()

    def get_all_parcels(self, status_filter=None):
        # ---------- SQLite ----------
        if status_filter:
            cursor = self.conn.execute(
                "SELECT * FROM parcels WHERE status = ? ORDER BY created_at DESC",
                (status_filter,)
            )
        else:
            cursor = self.conn.execute(
                "SELECT * FROM parcels ORDER BY created_at DESC"
            )
        return cursor.fetchall()
        # ---------- PostgreSQL ----------
        # with self.conn.cursor() as cur:
        #     if status_filter:
        #         cur.execute(
        #             "SELECT * FROM parcels WHERE status = %s ORDER BY created_at DESC",
        #             (status_filter,)
        #         )
        #     else:
        #         cur.execute(
        #             "SELECT * FROM parcels ORDER BY created_at DESC"
        #         )
        #     return cur.fetchall()

    def close(self):
        self.conn.close()