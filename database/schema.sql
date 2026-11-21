PRAGMA foreign_keys = OFF;

DROP TABLE IF EXISTS print_jobs;
DROP TABLE IF EXISTS kyc_records;
DROP TABLE IF EXISTS cheque_deposits;
DROP TABLE IF EXISTS transactions;
DROP TABLE IF EXISTS demo_issuers;
DROP TABLE IF EXISTS admin;
DROP TABLE IF EXISTS accounts;

PRAGMA foreign_keys = ON;

CREATE TABLE accounts (
    id                   INTEGER PRIMARY KEY AUTOINCREMENT,
    account_number       TEXT NOT NULL UNIQUE,
    holder_name          TEXT NOT NULL,
    type                 TEXT NOT NULL,
    ifsc_code            TEXT NOT NULL,
    branch_name          TEXT NOT NULL,
    opened_on            TEXT NOT NULL,
    mobile_number        TEXT NOT NULL,
    nominee_name         TEXT NOT NULL,
    kyc_status           TEXT NOT NULL DEFAULT 'NOT_DONE' CHECK (kyc_status IN ('DONE', 'NOT_DONE')),
    kyc_updated_on       TEXT,
    pin_hash             TEXT NOT NULL,
    balance_paise        INTEGER NOT NULL DEFAULT 0,
    passbook_last_txn_id INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE transactions (
    id                  INTEGER PRIMARY KEY AUTOINCREMENT,
    reference_no        TEXT NOT NULL UNIQUE,
    account_id          INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    txn_date            TEXT NOT NULL,
    txn_type            TEXT NOT NULL CHECK (txn_type IN ('CREDIT', 'DEBIT')),
    channel             TEXT NOT NULL,
    description         TEXT NOT NULL,
    amount_paise        INTEGER NOT NULL CHECK (amount_paise > 0),
    balance_after_paise INTEGER NOT NULL
);

CREATE TABLE demo_issuers (
    id                INTEGER PRIMARY KEY AUTOINCREMENT,
    issuer_account_no TEXT NOT NULL UNIQUE,
    issuer_name       TEXT NOT NULL
);

CREATE TABLE admin (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);

CREATE TABLE cheque_deposits (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id  INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    cheque_no   TEXT NOT NULL UNIQUE,
    amount      REAL NOT NULL CHECK (amount > 0),
    cheque_date TEXT NOT NULL,
    status      TEXT NOT NULL DEFAULT 'pending',
    created_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE kyc_records (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    doc_type   TEXT NOT NULL CHECK (doc_type IN ('aadhaar', 'pan')),
    name       TEXT NOT NULL,
    id_masked  TEXT NOT NULL,
    dob        TEXT NOT NULL,
    status     TEXT NOT NULL DEFAULT 'submitted',
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE print_jobs (
    id         INTEGER PRIMARY KEY AUTOINCREMENT,
    account_id INTEGER NOT NULL REFERENCES accounts(id) ON DELETE CASCADE,
    job_type   TEXT NOT NULL CHECK (job_type IN ('passbook', 'statement')),
    status     TEXT NOT NULL,
    created_at TEXT NOT NULL DEFAULT (datetime('now'))
);