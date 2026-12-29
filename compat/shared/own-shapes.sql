-- The same for types that are made of others.
create type place as (street text, number int);
create type stretch as range (subtype = float8);
create table shaped (id int primary key, home place, length stretch);
insert into shaped values (1, ('Main', 5), '[1,2]');
