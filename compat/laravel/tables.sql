-- As compat/shared/tables.sql, with the types that Laravel's own migration gives.
create table if not exists users (id bigserial primary key, email varchar(200) not null unique, name text not null, score int not null default 0, created_at timestamptz(0), updated_at timestamptz(0));
create table if not exists posts (id bigserial primary key, user_id bigint not null, title text not null, body text not null default '', views int not null default 0, published boolean not null default false, created_at timestamptz(0), updated_at timestamptz(0));
create table if not exists tags (id bigserial primary key, name text not null unique);
create table if not exists post_tags (post_id bigint not null, tag_id bigint not null, primary key (post_id, tag_id));
create table if not exists comments (id bigserial primary key, post_id bigint not null, user_id bigint not null, body text not null, created_at timestamptz(0), updated_at timestamptz(0));
create table if not exists samples (id int primary key, token uuid, day date, at timestamptz(6), wall timestamp(6), price numeric(10,2), ratio double precision, big bigint, flag boolean, doc jsonb, words text[], numbers int[]);
create table if not exists tickets (id int primary key, title text not null, state varchar(255) check (state in ('open', 'closed')) not null default 'open');
