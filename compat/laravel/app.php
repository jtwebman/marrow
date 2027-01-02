<?php

use App\Models\Comment;
use App\Models\Post;
use App\Models\Sample;
use App\Models\Tag;
use App\Models\Ticket;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Database\UniqueConstraintViolationException;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Schema;

require __DIR__.'/vendor/autoload.php';
require __DIR__.'/steps.php';
(require __DIR__.'/bootstrap/app.php')->make(Kernel::class)->bootstrap();

function artisan(string ...$args): array
{
    $command = 'php artisan '.implode(' ', array_map('escapeshellarg', $args)).' --no-ansi --no-interaction 2>&1';
    exec($command, $said, $exit);
    fwrite(STDERR, "$ $command\n".implode("\n", $said)."\n");
    if ($exit !== 0) {
        throw new RuntimeException('artisan '.implode(' ', $args));
    }

    return $said;
}

/** What a command says about the tables, without the server's version, its connections and how big things are. */
function shown(string ...$args): void
{
    foreach (artisan(...$args) as $line) {
        if (trim($line) !== '' && ! preg_match('/^\s*(PostgreSQL|Open Connections|Port|Total Size)\b/', $line)) {
            show(preg_replace('/\s*\.{2,}\s*/', ' .. ', preg_replace('/[\d,.]+ (B|KB|MB)\b/', 'SIZE', $line)));
        }
    }
}

$does = [
    'migrate' => function () {
        step('migrate', fn () => artisan('migrate', '--force', '--path=database/migrations/2026_01_01_000000_blog.php'));
        step('change a table', fn () => artisan('migrate', '--force'));
    },

    'app' => function () {
        $few = ['id', 'title'];
        step('insert', function () {
            $user = User::create(['email' => 'eve@example.com', 'name' => 'Eve']);
            show($user->id, $user->email, $user->refresh()->score);
            $post = $user->posts()->create(['title' => 'From Eve', 'body' => 'Hi']);
            show($post->id, $post->title, $post->fresh()->published);
            $user->delete();
        });
        step('insert many', function () {
            show(User::insert(array_map(fn ($i) => ['email' => "many$i@example.com", 'name' => "Many $i", 'score' => $i], [1, 2, 3])));
            show(User::where('email', 'like', 'many%')->delete());
        });
        step('read by id', function () {
            show(User::find(1001)->only(['id', 'email', 'name', 'score', 'created_at']));
            show(User::find(9));
            show(User::findMany([1003, 1002])->pluck('name')->sort()->values());
        });
        step('filter', function () use ($few) {
            show(Post::where('published', true)->where('views', '>=', 50)->whereIn('user_id', [1001, 1002])->orderBy('id')->get($few));
            show(Post::where(fn ($q) => $q->where('title', 'Draft')->orWhereBetween('views', [1, 60]))->whereNotNull('body')->orderBy('id')->get($few));
            show(Post::whereDate('created_at', '2026-02-02')->whereYear('created_at', 2026)->get($few));
        });
        step('search', function () use ($few) {
            show(Post::where('title', 'like', '%world%')->get($few));
            show(Post::whereLike('title', 'HELLO%')->orderBy('id')->get($few));
        });
        step('order and page', function () {
            show(Post::orderByDesc('views')->orderBy('id')->skip(1)->take(2)->pluck('title'));
            show(User::where('id', '>', 1000)->orderBy('name')->simplePaginate(2)->pluck('name'));
            show(User::where('id', '>', 1000)->orderBy('id')->cursorPaginate(2)->pluck('name'));
            $page = Post::where('id', '>', 1000)->orderBy('id')->paginate(2, ['id'], 'page', 2);
            show($page->total(), $page->lastPage(), $page->pluck('id'));
        });
        step('one to many', function () {
            show(User::with('posts:id,user_id,title')->where('id', '>', 1000)->orderBy('id')->get()->map(fn ($u) => [$u->name, $u->posts->pluck('title')->sort()->values()]));
            show(Post::with('user')->where('id', '>', 1000)->orderBy('id')->get()->map(fn ($p) => [$p->id, $p->user->name]));
            show(DB::table('users')->join('posts', 'posts.user_id', '=', 'users.id')->orderBy('posts.id')->get(['users.name', 'posts.title']));
        });
        step('many to many', function () {
            show(Post::with('tags')->where('id', '>', 1000)->orderBy('id')->get()->map(fn ($p) => [$p->title, $p->tags->pluck('name')->sort()->values()]));
            $post = Post::find(1003);
            $post->tags()->attach(1002);
            show($post->tags()->sync([1002, 1003]));
            show($post->tags()->detach());
            $post->tags()->attach(1001);
        });
        step('exists', function () {
            show(Post::whereHas('tags', fn ($q) => $q->where('name', 'news'))->orderBy('id')->pluck('title'));
            show(User::doesntHave('posts')->where('id', '>', 1000)->pluck('name'));
            show(User::where('email', 'ada@example.com')->exists());
        });
        step('count', function () {
            $posts = Post::where('id', '>', 1000);
            show($posts->count(), $posts->sum('views'), $posts->avg('views'), $posts->max('views'));
        });
        step('count related rows', function () {
            show(User::withCount('posts')->withSum('posts', 'views')->where('id', '>', 1000)->orderBy('id')->get()->map(fn ($u) => [$u->name, $u->posts_count, $u->posts_sum_views]));
        });
        step('totals by group', function () {
            show(DB::table('users')->leftJoin('posts', 'posts.user_id', '=', 'users.id')->where('users.id', '>', 1000)
                ->groupBy('users.id', 'users.name')->selectRaw('users.name, count(posts.id) as posts, coalesce(sum(posts.views), 0) as views')
                ->havingRaw('count(posts.id) < ?', [5])->orderByDesc('posts')->orderBy('users.name')->get());
        });
        step('distinct', fn () => show(Post::where('id', '>', 1000)->distinct()->orderBy('user_id')->pluck('user_id')));
        step('update', function () {
            $user = User::find(1001);
            $user->update(['name' => 'Ada L.', 'score' => 31]);
            show($user->fresh()->only(['name', 'score']));
            show(Post::where('user_id', 1002)->increment('views'));
            show($user->update(['name' => 'Ada L.']));
        });
        step('upsert', function () {
            foreach ([11, 12] as $score) {
                show(User::upsert([['id' => 2001, 'email' => 'up@example.com', 'name' => 'Up', 'score' => $score]], ['email'], ['score']));
            }
            show(User::where('id', 2001)->value('score'));
            show(Tag::insertOrIgnore(['id' => 1001, 'name' => 'news']));
        });
        step('update or create', function () {
            foreach ([21, 22] as $score) {
                $user = User::updateOrCreate(['id' => 2002], ['email' => 'or@example.com', 'name' => 'Or', 'score' => $score]);
                show($user->wasRecentlyCreated, $user->fresh()->score);
            }
        });
        step('delete', function () {
            show(Comment::destroy(1003));
            show(Comment::find(1002)->delete());
        });
        step('delete with children', function () {
            User::insert(['id' => 2003, 'email' => 'gone@example.com', 'name' => 'Gone']);
            Post::insert(['id' => 2003, 'user_id' => 2003, 'title' => 'Gone too']);
            User::destroy(2003);
            show(Post::find(2003)?->title);
            refused(fn () => Post::insert(['id' => 2004, 'user_id' => 9999, 'title' => 'Nobody']));
        });
        step('commit', function () {
            DB::transaction(function () {
                User::insert(['id' => 2101, 'email' => 'tx@example.com', 'name' => 'Tx']);
                User::where('id', 2101)->update(['score' => 5]);
            }, attempts: 3);
            show(User::find(2101)->score);
        });
        step('roll back', function () {
            refused(fn () => DB::transaction(function () {
                User::where('id', 1002)->update(['score' => 99]);
                throw new DomainException('changed my mind');
            }));
            show(User::find(1002)->score);
        });
        step('savepoint', function () {
            DB::transaction(function () {
                User::where('id', 1003)->update(['score' => 41]);
                refused(fn () => DB::transaction(function () {
                    User::where('id', 1003)->update(['score' => 42]);
                    User::insert(['id' => 1001, 'email' => 'x@example.com', 'name' => 'X']);
                }));
            });
            show(User::find(1003)->score);
        });
        step('lock a row', function () {
            DB::transaction(function () {
                $user = User::lockForUpdate()->find(1002);
                $user->update(['score' => $user->score + 1]);
            });
            show(User::find(1002)->score);
        });
        step('unique violation', function () {
            try {
                User::insert(['id' => 2201, 'email' => 'ada@example.com', 'name' => 'Again']);
            } catch (UniqueConstraintViolationException $e) {
                show('refused', code($e), 'as a unique violation');
            }
        });
        step('dates', function () {
            $at = Illuminate\Support\Carbon::parse('2026-12-27T09:30:00.123Z');
            Sample::create(['id' => 1, 'day' => '2026-12-27', 'at' => $at, 'wall' => $at]);
            show(Sample::find(1)->only(['day', 'at', 'wall']));
            show(Sample::where('at', '>', now()->parse('2026-12-01'))->whereDate('day', '2026-12-27')->pluck('id'));
        });
        step('json', function () {
            Sample::create(['id' => 2, 'doc' => ['theme' => 'dark', 'langs' => ['nb', 'en'], 'deep' => ['n' => 1]]]);
            show(Sample::find(2)->doc);
            show(Sample::where('doc->theme', 'dark')->whereJsonContains('doc->langs', 'nb')->whereJsonLength('doc->langs', 2)->pluck('id'));
            Sample::where('id', 2)->update(['doc->theme' => 'light']);
            show(Sample::find(2)->doc);
        });
        step('arrays', function () {
            DB::table('samples')->insert(['id' => 3, 'words' => '{a,"b \"c\"","d,e"}', 'numbers' => '{1,2,3}']);
            show(DB::table('samples')->where('id', 3)->first(['words', 'numbers']));
        });
        step('other types', function () {
            Sample::create(['id' => 4, 'token' => 'a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11', 'price' => '12.5', 'ratio' => 0.1, 'big' => 9007199254740993, 'flag' => true]);
            show(Sample::find(4)->only(['token', 'price', 'ratio', 'big', 'flag']));
        });
        step('enum', function () {
            Ticket::create(['id' => 1, 'title' => 'Broken', 'state' => 'closed']);
            show(Ticket::where('state', 'closed')->pluck('title'));
            refused(fn () => Ticket::create(['id' => 2, 'title' => 'Bad', 'state' => 'nope']));
        });
        step('read in pieces', function () {
            Post::whereBetween('id', [1001, 1005])->chunkById(2, fn ($posts) => show($posts->pluck('id')));
            show(Post::whereBetween('id', [1001, 1005])->orderBy('id')->lazy(2)->pluck('id')->values());
        });
    },

    'tools' => function () {
        step('artisan migrate:status', fn () => shown('migrate:status'));
        step('artisan db:show', fn () => shown('db:show', '--counts'));
        step('artisan db:show open connections', function () {
            // PostgreSQL also counts background processes. Compare the change seen by Artisan.
            $count = function (): int {
                $data = json_decode(implode("\n", artisan('db:show', '--json')), true, flags: JSON_THROW_ON_ERROR);

                return $data['platform']['open_connections'];
            };
            $before = $count();
            $probe = DB::build(config('database.connections.'.config('database.default')));
            try {
                $probe->selectOne('select 1');
                show($count() - $before);
            } finally {
                $probe->disconnect();
            }
        });
        step('Schema::getColumns', fn () => show(Schema::getColumns('posts')));
        step('Schema::getIndexes', fn () => show(Schema::getIndexes('posts')));
        step('Schema::getForeignKeys', fn () => show(Schema::getForeignKeys('posts')));
        step('artisan migrate:rollback', fn () => artisan('migrate:rollback', '--force'));
        step('artisan migrate:fresh', fn () => artisan('migrate:fresh', '--force'));
    },

    'schema' => function () {
        step('artisan migrate, the first', fn () => artisan('migrate', '--path=database/migrations/2026_01_01_000000_blog.php'));
        step('artisan migrate, one more', fn () => artisan('migrate'));
        step('artisan migrate, nothing to do', fn () => artisan('migrate'));
        step('artisan migrate:status', fn () => shown('migrate:status'));
        step('artisan db:show', fn () => shown('db:show', '--counts', '--views', '--types'));
        step('artisan db:table', fn () => shown('db:table', 'posts'));
        step('Schema::hasTable', fn () => show(Schema::hasTable('users'), Schema::hasTable('nope')));
        step('Schema::hasColumn', fn () => show(Schema::hasColumn('users', 'email')));
        step('Schema::getTables', fn () => show(array_map(fn ($t) => array_diff_key($t, ['size' => 0]), Schema::getTables())));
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

($does[$argv[1]] ?? fn () => null)();
