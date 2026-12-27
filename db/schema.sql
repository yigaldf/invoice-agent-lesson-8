-- Postgres schema, v1. Applied by migrations at service start (lesson 9), never by hand.
CREATE TABLE suppliers (
  supplier_key      text PRIMARY KEY,          -- tax id, or normalized name when there is none
  name              text NOT NULL,
  default_category  text,
  invoice_count     integer NOT NULL DEFAULT 0
);

CREATE TABLE invoices (
  id                bigserial PRIMARY KEY,
  supplier_key      text NOT NULL REFERENCES suppliers(supplier_key),
  invoice_number    text NOT NULL,
  doc_type          text NOT NULL,
  invoice_date      date,
  currency          char(3) NOT NULL,
  total_amount      numeric(12,2),             -- NULL when unreadable; never guessed
  vat_amount        numeric(12,2),
  category          text,
  status            text NOT NULL CHECK (status IN ('ok','needs_review','approved','deleted')),
  review_reasons    text[] NOT NULL DEFAULT '{}',
  file_path         text,
  extracted_json    jsonb NOT NULL,            -- what the model returned, kept next to corrections
  source_message_id text,
  created_at        timestamptz NOT NULL DEFAULT now(),
  UNIQUE (supplier_key, invoice_number)        -- the same invoice twice is one row
);

CREATE TABLE runs (
  id              bigserial PRIMARY KEY,
  started_at      timestamptz NOT NULL DEFAULT now(),
  finished_at     timestamptz,
  emails_read     integer NOT NULL DEFAULT 0,
  saved           integer NOT NULL DEFAULT 0,
  needs_review    integer NOT NULL DEFAULT 0,
  skipped         integer NOT NULL DEFAULT 0,
  input_tokens    integer NOT NULL DEFAULT 0,
  output_tokens   integer NOT NULL DEFAULT 0,
  cost_usd        numeric(8,4) NOT NULL DEFAULT 0,
  stopped_reason  text,                        -- e.g. 'daily_budget'
  error           text
);

CREATE TABLE seen_messages (
  gmail_message_id text PRIMARY KEY,
  seen_at          timestamptz NOT NULL DEFAULT now(),
  decision         text NOT NULL               -- saved / needs_review / not_invoice / rejected / duplicate
);
