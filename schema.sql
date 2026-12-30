create table if not exists users (
  id integer primary key autoincrement,
  name text not null, email text not null unique, phone text not null unique,
  created_at integer not null, phone_verified_at integer, email_verified_at integer, consent_at integer,
  source_page text, referrer text, utm_source text, utm_medium text, utm_campaign text,
  status text not null default 'New', owner text default '', notes text default '', last_seen_at integer
);
create table if not exists otps (
  id text primary key, mode text not null, phone text not null, email text, name text, code_hash text not null,
  created_at integer not null, expires_at integer not null, attempts integer not null default 0, used integer not null default 0,
  ip text, meta text
);
create index if not exists otps_phone on otps (phone, created_at);
create index if not exists otps_ip on otps (ip, created_at);
create table if not exists sessions (token_hash text primary key, user_id integer not null, created_at integer not null, expires_at integer not null);
create index if not exists sessions_user on sessions (user_id);
create table if not exists email_tokens (token_hash text primary key, user_id integer not null, expires_at integer not null);
create table if not exists events (id integer primary key autoincrement, user_id integer not null, ts integer not null, type text not null, ref text, label text, page text);
create index if not exists events_user on events (user_id, ts);
create index if not exists events_ts on events (ts);
create table if not exists watch (user_id integer not null, kind text not null, ref text not null, label text, created_at integer not null, primary key (user_id, kind, ref));
create table if not exists admin_sessions (token_hash text primary key, created_at integer not null, expires_at integer not null);
create table if not exists admin_attempts (ip text not null, ts integer not null);
