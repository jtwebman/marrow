<?php

require __DIR__.'/steps.php';

function open(array $options = []): PDO
{
    $where = 'pgsql:host='.getenv('PGHOST').';port='.getenv('PGPORT').';dbname='.getenv('PGDATABASE').';application_name=pdo';

    return new PDO($where, getenv('PGUSER'), getenv('PGPASSWORD'), $options + [PDO::ATTR_DEFAULT_FETCH_MODE => PDO::FETCH_ASSOC]);
}

$db = open();

function ask(string $sql, array $with = []): PDOStatement
{
    global $db;
    $s = $db->prepare($sql);
    $s->execute($with);

    return $s;
}

function rows(string $sql, array $with = []): void
{
    foreach (ask($sql, $with) as $row) {
        show($row);
    }
}

$does = [
    'migrate' => function () use ($db) {
        step('migrate', fn () => $db->exec(file_get_contents('migration.sql')));
        step('change a table', fn () => $db->exec(file_get_contents('change.sql')));
    },

    'app' => function () use ($db) {
        step('insert', function () use ($db) {
            $id = ask('insert into users (email, name) values (?, ?) returning id', ['eve@example.com', 'Eve'])->fetchColumn();
            show($id, $db->lastInsertId());
            ask('insert into posts (user_id, title, body) values (:user, :title, :body)', ['user' => $id, 'title' => 'From Eve', 'body' => 'Hi']);
            show($db->lastInsertId('posts_id_seq'));
            ask('delete from users where id = ?', [$id]);
        });
        step('insert many', function () use ($db) {
            $s = $db->prepare('insert into users (email, name, score) values (?, ?, ?)');
            foreach ([1, 2, 3] as $i) {
                $s->execute(["many$i@example.com", "Many $i", $i]);
            }
            show($db->exec("delete from users where email like 'many%'"));
        });
        step('read by id', function () {
            rows('select id, email, name, score, created_at from users where id = ?', [1001]);
            show(ask('select id from users where id = ?', [9])->fetch());
        });
        step('filter', function () use ($db) {
            $s = $db->prepare('select id, title from posts where published = :p and views >= :v and user_id in (:a, :b) order by id');
            $s->bindValue('p', true, PDO::PARAM_BOOL);
            $s->bindValue('v', 50, PDO::PARAM_INT);
            $s->bindValue('a', 1001, PDO::PARAM_INT);
            $s->bindValue('b', 1002, PDO::PARAM_INT);
            $s->execute();
            show($s->fetchAll());
            rows('select id from users where id = any(?::int[]) order by id', ['{1001,1003}']);
        });
        step('search', function () {
            rows('select title from posts where title ilike ? order by id', ['hello%']);
        });
        step('order and page', function () {
            rows('select title from posts order by views desc, id limit ? offset ?', [2, 1]);
        });
        step('one to many', function () {
            rows('select u.name, p.title from users u left join posts p on p.user_id = u.id where u.id > 1000 order by u.id, p.id');
        });
        step('many to many', function () {
            rows('select p.title, t.name from posts p join post_tags pt on pt.post_id = p.id join tags t on t.id = pt.tag_id order by p.id, t.id');
        });
        step('count', function () {
            rows('select count(*) as n, sum(views) as views, avg(views) as mean, max(created_at) as latest from posts where id > 1000');
        });
        step('totals by group', function () {
            rows('select user_id, count(*) as posts from posts where id > 1000 group by user_id order by user_id');
        });
        step('update', function () {
            show(ask('update posts set views = views + 1 where user_id = ?', [1002])->rowCount());
            rows('update users set name = ?, score = ? where id = ? returning id, name, score', ['Ada L.', 31, 1001]);
        });
        step('upsert', function () {
            foreach ([11, 12] as $score) {
                rows("insert into users (id, email, name, score) values (2001, 'up@example.com', 'Up', ?) on conflict (email) do update set score = excluded.score returning id, score", [$score]);
            }
        });
        step('delete', fn () => show(ask('delete from comments where id = ?', [1003])->rowCount()));
        step('commit', function () use ($db) {
            $db->beginTransaction();
            ask("insert into users (id, email, name) values (2101, 'tx@example.com', 'Tx')");
            show($db->inTransaction());
            $db->commit();
            rows('select id from users where id = 2101');
        });
        step('roll back', function () use ($db) {
            $db->beginTransaction();
            ask('update users set score = 99 where id = 1002');
            $db->rollBack();
            rows('select score from users where id = 1002');
        });
        step('savepoint', function () use ($db) {
            $db->beginTransaction();
            ask('update users set score = 41 where id = 1003');
            $db->exec('savepoint s');
            refused(fn () => ask("insert into users (id, email, name) values (1001, 'x@example.com', 'X')"));
            $db->exec('rollback to s');
            $db->commit();
            rows('select score from users where id = 1003');
        });
        step('unique violation', fn () => refused(fn () => ask("insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')")));
        step('dates', fn () => rows('insert into samples (id, day, at, wall) values (1, ?, ?, ?) returning day, at, wall', ['2026-12-27', '2026-12-27T09:30:00.123Z', '2026-12-27 09:30']));
        step('json', function () {
            rows('insert into samples (id, doc) values (2, ?) returning doc', ['{"theme": "dark", "langs": ["nb", "en"]}']);
            rows("select doc->>'theme' as theme, doc ?? 'langs' as has from samples where doc @> ?", ['{"theme": "dark"}']);
        });
        step('arrays', fn () => rows('insert into samples (id, words, numbers) values (3, ?, ?) returning words, numbers', ['{a,"b \"c\"","d,e"}', '{1,2,3}']));
        step('other types', function () use ($db) {
            rows('insert into samples (id, token, price, ratio, big, flag) values (4, ?, ?, ?, ?, ?) returning token, price, ratio, big, flag', ['a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', '12.5', 0.1, 9007199254740993, 'true']);
            $db->exec('create table files (id int primary key, body bytea)');
            $s = $db->prepare('insert into files values (1, ?)');
            $s->bindValue(1, "\0\xff\\'", PDO::PARAM_LOB);
            $s->execute();
            show(bin2hex(stream_get_contents(ask('select body from files')->fetchColumn())));
            $db->exec('drop table files');
        });
        step('enum', function () {
            rows("insert into tickets (id, title, state) values (1, 'Broken', 'closed') returning state");
            refused(fn () => ask("insert into tickets (id, title, state) values (2, 'Bad', ?)", ['nope']));
        });
        step('without prepared statements', function () {
            $db = open([PDO::ATTR_EMULATE_PREPARES => true]);
            $s = $db->prepare('select name, score from users where id = ? and name <> ?');
            $s->execute([1002, "it's \\ 'odd'"]);
            show($s->fetchAll());
        });
        step('column types', function () {
            $s = ask('select id, email, score, created_at from users limit 1');
            foreach (range(0, 3) as $i) {
                $m = $s->getColumnMeta($i);
                show($m['name'], $m['native_type'], $m['pgsql:oid'], $m['len'], $m['precision'], $m['table'] ?? null);
            }
        });
        step('cursor', function () use ($db) {
            $db->beginTransaction();
            try {
                $s = $db->prepare('select id from posts where id between 1001 and 1005 order by id', [PDO::ATTR_CURSOR => PDO::CURSOR_SCROLL]);
                $s->execute();
                show($s->fetch(), $s->fetch(PDO::FETCH_ASSOC, PDO::FETCH_ORI_LAST));
            } finally {
                $db->rollBack();
            }
        });
        step('copy', function () use ($db) {
            show($db->pgsqlCopyFromArray('tags', ["4001\tcopied", "4002\ttoo"]));
            show($db->pgsqlCopyToArray('tags', "\t"));
        });
        step('pool', function () {
            $kept = array_map(fn () => open([PDO::ATTR_PERSISTENT => true]), range(1, 5));
            foreach ($kept as $i => $c) {
                show($c->query('select '.$i.'::int as n')->fetch());
            }
        });
        step('about the server', function () use ($db) {
            show($db->getAttribute(PDO::ATTR_DRIVER_NAME), strtok($db->getAttribute(PDO::ATTR_SERVER_VERSION), '.'), $db->quote("it's"));
        });
    },
];

($does[$argv[1]] ?? fn () => null)();
