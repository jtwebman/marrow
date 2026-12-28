-- The same rows for every library and server. Their numbers start at 1001, far from those that the library hands out.
insert into users (id, email, name, score, created_at) values
  (1001, 'ada@example.com', 'Ada', 30, '2026-01-01T10:00:00Z'),
  (1002, 'ben@example.com', 'Ben', 10, '2026-01-02T10:00:00Z'),
  (1003, 'cleo@example.com', 'Cleo', 20, '2026-01-03T10:00:00Z'),
  (1004, 'dan@example.com', 'Dan', 0, '2026-01-04T10:00:00Z');
insert into posts (id, user_id, title, body, views, published, created_at) values
  (1001, 1001, 'Hello world', 'The first post', 100, true, '2026-02-01T10:00:00Z'),
  (1002, 1001, 'Postgres tips', '100% useful', 50, true, '2026-02-02T10:00:00Z'),
  (1003, 1002, 'hello again', 'Another one', 70, true, '2026-02-03T10:00:00Z'),
  (1004, 1002, 'Draft', 'Not done', 0, false, '2026-02-04T10:00:00Z'),
  (1005, 1003, 'Cooking', 'Soup', 5, true, '2026-02-05T10:00:00Z');
insert into tags (id, name) values (1001, 'news'), (1002, 'databases'), (1003, 'food');
insert into post_tags (post_id, tag_id) values (1001, 1001), (1002, 1001), (1002, 1002), (1003, 1001), (1005, 1003);
insert into comments (id, post_id, user_id, body, created_at) values
  (1001, 1001, 1002, 'Nice', '2026-03-01T10:00:00Z'),
  (1002, 1001, 1003, 'Welcome', '2026-03-02T10:00:00Z'),
  (1003, 1003, 1001, 'Again?', '2026-03-03T10:00:00Z');
