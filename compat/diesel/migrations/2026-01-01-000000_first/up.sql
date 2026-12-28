create type ticket_state as enum ('open', 'closed');
create table users (
  id serial primary key,
  email varchar(200) not null unique,
  name text not null,
  score int not null default 0,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);
create table posts (
  id serial primary key,
  user_id int not null references users (id) on delete cascade,
  title text not null,
  body text not null default '',
  views int not null default 0,
  published boolean not null default false,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);
create index posts_user_id on posts (user_id);
create table tags (id serial primary key, name text not null unique);
create table post_tags (
  post_id int not null references posts (id) on delete cascade,
  tag_id int not null references tags (id) on delete cascade,
  primary key (post_id, tag_id)
);
create table comments (
  id serial primary key,
  post_id int not null references posts (id) on delete cascade,
  user_id int not null references users (id),
  body text not null,
  created_at timestamptz not null default now(),
  updated_at timestamptz
);
create table samples (
  id int primary key,
  token uuid,
  day date,
  at timestamptz,
  wall timestamp,
  price numeric(10,2),
  ratio double precision,
  big bigint,
  flag boolean,
  doc jsonb,
  words text[],
  numbers int[]
);
create table tickets (id int primary key, title text not null, state ticket_state not null default 'open');
