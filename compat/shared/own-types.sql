-- Types that a program makes itself, for what drivers ask about types they don't know.
create type ticket_state as enum ('open', 'closed');
create type place as (street text, number int);
create domain positive as int check (value > 0);
create type stretch as range (subtype = float8);
create table owned (id int primary key, state ticket_state, states ticket_state[], home place, many positive, length stretch);
insert into owned values (1, 'closed', '{open,closed}', ('Main', 5), 7, '[1,2]');
