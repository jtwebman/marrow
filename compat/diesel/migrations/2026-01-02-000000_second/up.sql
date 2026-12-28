alter table users add column bio text;
create index users_name on users (name);
