<?php

use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Schema;

require __DIR__.'/vendor/autoload.php';
require __DIR__.'/steps.php';
(require __DIR__.'/bootstrap/app.php')->make(Kernel::class)->bootstrap();

function artisan(string ...$args): void
{
    $command = 'php artisan '.implode(' ', array_map('escapeshellarg', $args)).' --no-ansi --no-interaction 2>&1';
    exec($command, $said, $exit);
    fwrite(STDERR, "$ $command\n".implode("\n", $said)."\n");
    if ($exit !== 0) {
        $text = implode(' ', array_map('trim', $said));
        throw preg_match('/SQLSTATE\[(\w{5})\].*?(ERROR: .*?)(?= \(Connection| at )/', $text, $m)
            ? tap(new PDOException($m[2]), fn ($e) => $e->errorInfo = [$m[1]])
            : new RuntimeException("exit $exit: $text");
    }
}

$does = [
    'schema' => function () {
        step('artisan migrate, the first', fn () => artisan('migrate', '--path=database/migrations/2026_01_01_000000_blog.php'));
        step('artisan migrate, one more', fn () => artisan('migrate'));
        step('artisan migrate, nothing to do', fn () => artisan('migrate'));
        step('artisan migrate:status', fn () => artisan('migrate:status'));
        step('artisan db:show', fn () => artisan('db:show', '--counts', '--views', '--types'));
        step('artisan db:table', fn () => artisan('db:table', 'posts'));
        step('Schema::hasTable', fn () => show(Schema::hasTable('users'), Schema::hasTable('nope')));
        step('Schema::hasColumn', fn () => show(Schema::hasColumn('users', 'email')));
        step('Schema::getTables', fn () => Schema::getTables());
        step('Schema::getTableListing', fn () => show(Schema::getTableListing()));
        step('Schema::getViews', fn () => show(Schema::getViews()));
        step('Schema::getColumns', fn () => show(Schema::getColumns('posts')));
        step('Schema::getIndexes', fn () => show(Schema::getIndexes('posts')));
        step('Schema::getForeignKeys', fn () => show(Schema::getForeignKeys('posts')));
        step('Schema::getTypes', fn () => show(Schema::getTypes()));
        step('Schema::getSchemas', fn () => show(Schema::getSchemas()));
        step('artisan migrate:rollback', fn () => artisan('migrate:rollback'));
        step('artisan migrate:fresh', fn () => artisan('migrate:fresh'));
        step('artisan migrate:refresh', fn () => artisan('migrate:refresh'));
        step('artisan db:wipe', fn () => artisan('db:wipe', '--drop-types', '--drop-views'));
    },
];

$does[$argv[1]]();
