-- Types that a program makes itself, for what drivers ask about types they don't know.
create type ticket_state as enum ('open', 'closed');
create domain positive as int check (value > 0);
create table owned (id int primary key, state ticket_state, states ticket_state[], many positive);
insert into owned values (1, 'closed', '{open,closed}', 7);
