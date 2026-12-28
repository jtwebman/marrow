-- The blog app's tables with only what Marrow has today, for a library whose own migration fails. No numbers that count
-- up, foreign keys, indexes or enums, so the steps that need those still fail.
create table if not exists users (id int primary key, email varchar(200) not null unique, name text not null, score int not null default 0, bio text, created_at timestamptz not null default now(), updated_at timestamptz);
create table if not exists posts (id int primary key, user_id int not null, title text not null, body text not null default '', views int not null default 0, published boolean not null default false, created_at timestamptz not null default now(), updated_at timestamptz);
create table if not exists tags (id int primary key, name text not null unique);
create table if not exists post_tags (post_id int not null, tag_id int not null, primary key (post_id, tag_id));
create table if not exists comments (id int primary key, post_id int not null, user_id int not null, body text not null, created_at timestamptz not null default now(), updated_at timestamptz);
create table if not exists samples (id int primary key, token uuid, day date, at timestamptz, wall timestamp, price numeric(10,2), ratio double precision, big bigint, flag boolean, doc jsonb, words text[], numbers int[]);
