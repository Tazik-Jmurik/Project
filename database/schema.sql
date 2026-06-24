-- ================== SQLite (активная схема) ==================
-- Для PostgreSQL закомментировать блоки с SQLite и раскомментировать PG-блоки.

-- Users table
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- PG: SERIAL PRIMARY KEY
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('driver', 'manager', 'courier')),
    full_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Parcels table
CREATE TABLE IF NOT EXISTS parcels (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- PG: SERIAL PRIMARY KEY
    track_number TEXT UNIQUE NOT NULL,
    sender_name TEXT NOT NULL,
    sender_address TEXT NOT NULL,
    recipient_name TEXT NOT NULL,
    recipient_address TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'delivered_to_local_office' 
        CHECK(status IN ('delivered_to_local_office', 'prepared_for_delivery', 
                         'in_delivery', 'delivered', 'delivery_failed', 
                         'returned_to_sender', 'error_missing')),
    local_office_delivery_date TEXT,
    prepared_date TEXT,
    delivery_number TEXT UNIQUE,
    delivery_fail_count INTEGER DEFAULT 0,
    scheduled_delivery_date TEXT,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Invoices table
CREATE TABLE IF NOT EXISTS invoices (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- PG: SERIAL PRIMARY KEY
    type TEXT NOT NULL CHECK(type IN ('delivery', 'return', 'return_to_sender', 'error')),
    invoice_number TEXT,
    created_date TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    is_printed INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Invoice items (junction table)
CREATE TABLE IF NOT EXISTS invoice_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- PG: SERIAL PRIMARY KEY
    invoice_id INTEGER NOT NULL,
    parcel_id INTEGER NOT NULL,
    notes TEXT,
    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
    FOREIGN KEY (parcel_id) REFERENCES parcels(id)
);

-- Sequence counter for delivery numbers (resets monthly)
CREATE TABLE IF NOT EXISTS delivery_number_sequences (
    id INTEGER PRIMARY KEY AUTOINCREMENT,   -- PG: SERIAL PRIMARY KEY
    year_month TEXT NOT NULL,               -- format: YYYYMM
    last_number INTEGER DEFAULT 0,
    UNIQUE(year_month)
);

-- Insert default users (password: 12345 for all)
-- SQLite: INSERT OR IGNORE
INSERT OR IGNORE INTO users (username, password_hash, role, full_name) VALUES
('driver1', '12345', 'driver', 'Иванов Иван (Водитель)'),
('manager1', '12345', 'manager', 'Петров Петр (Менеджер)'),
('courier1', '12345', 'courier', 'Сидоров Сидор (Курьер)');

-- ================== PostgreSQL (закомментировано) ==================
-- Для переключения закомментируйте всё выше (SQLite) и раскомментируйте ниже.

/*
-- Users table
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username TEXT UNIQUE NOT NULL,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('driver', 'manager', 'courier')),
    full_name TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Parcels table
CREATE TABLE IF NOT EXISTS parcels (
    id SERIAL PRIMARY KEY,
    track_number TEXT UNIQUE NOT NULL,
    sender_name TEXT NOT NULL,
    sender_address TEXT NOT NULL,
    recipient_name TEXT NOT NULL,
    recipient_address TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'delivered_to_local_office' 
        CHECK(status IN ('delivered_to_local_office', 'prepared_for_delivery', 
                         'in_delivery', 'delivered', 'delivery_failed', 
                         'returned_to_sender', 'error_missing')),
    local_office_delivery_date TEXT,
    prepared_date TEXT,
    delivery_number TEXT UNIQUE,
    delivery_fail_count INTEGER DEFAULT 0,
    scheduled_delivery_date TEXT,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Invoices table
CREATE TABLE IF NOT EXISTS invoices (
    id SERIAL PRIMARY KEY,
    type TEXT NOT NULL CHECK(type IN ('delivery', 'return', 'return_to_sender', 'error')),
    invoice_number TEXT,
    created_date TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    is_printed INTEGER DEFAULT 0,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(id)
);

-- Invoice items (junction table)
CREATE TABLE IF NOT EXISTS invoice_items (
    id SERIAL PRIMARY KEY,
    invoice_id INTEGER NOT NULL,
    parcel_id INTEGER NOT NULL,
    notes TEXT,
    FOREIGN KEY (invoice_id) REFERENCES invoices(id) ON DELETE CASCADE,
    FOREIGN KEY (parcel_id) REFERENCES parcels(id)
);

-- Sequence counter for delivery numbers (resets monthly)
CREATE TABLE IF NOT EXISTS delivery_number_sequences (
    id SERIAL PRIMARY KEY,
    year_month TEXT NOT NULL,
    last_number INTEGER DEFAULT 0,
    UNIQUE(year_month)
);

-- Insert default users (PostgreSQL: ON CONFLICT)
INSERT INTO users (username, password_hash, role, full_name) VALUES
('driver1', '12345', 'driver', 'Иванов Иван (Водитель)'),
('manager1', '12345', 'manager', 'Петров Петр (Менеджер)'),
('courier1', '12345', 'courier', 'Сидоров Сидор (Курьер)')
ON CONFLICT (username) DO NOTHING;
*/