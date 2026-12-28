package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"math"
	"net/netip"
	"os"
	"sync"
	"time"

	"github.com/jackc/pgx/v5"
	"github.com/jackc/pgx/v5/pgconn"
	"github.com/jackc/pgx/v5/pgtype"
	"github.com/jackc/pgx/v5/pgxpool"
	_ "github.com/jackc/pgx/v5/stdlib"
)

type person struct {
	ID        int32
	Email     string
	Name      string
	Score     int32
	CreatedAt time.Time
}

type pgxAsker interface {
	Query(ctx context.Context, q string, args ...any) (pgx.Rows, error)
}

// all shows the rows as pgx gives them when it's told nothing about their types.
func all(c pgxAsker, q string, args ...any) error {
	rows, err := c.Query(context.Background(), q, args...)
	if err != nil {
		return err
	}
	found, err := pgx.CollectRows(rows, func(r pgx.CollectableRow) ([]any, error) { return r.Values() })
	for _, row := range found {
		Show(fmt.Sprintf("%v", row))
	}
	if len(found) == 0 && err == nil {
		Show("no rows")
	}
	return err
}

func app(ctx context.Context) {
	where := os.Getenv("DATABASE_URL")
	var c *pgx.Conn
	Step("connect", func() (err error) {
		c, err = pgx.Connect(ctx, where)
		return err
	})
	if c == nil {
		return
	}
	run := func(q string, args ...any) error {
		tag, err := c.Exec(ctx, q, args...)
		Show(tag.String())
		return err
	}
	Step("read by id", func() error {
		rows, err := c.Query(ctx, "select id, email, name, score, created_at from users where id = $1", 1001)
		if err != nil {
			return err
		}
		one, err := pgx.CollectExactlyOneRow(rows, pgx.RowToStructByPos[person])
		one.CreatedAt = one.CreatedAt.UTC()
		Show(one)
		Show(errors.Is(c.QueryRow(ctx, "select id from users where id = $1", 9).Scan(new(int)), pgx.ErrNoRows))
		return err
	})
	Step("every type as a parameter and back", func() error {
		when := at("2026-12-27T09:30:00.123456Z")
		return First(
			all(c, "select $1::bool, $2::int2, $3::int4, $4::int8, $5::float4, $6::float8, $7::numeric", true, -5, 7, int64(math.MinInt64), float32(1.5), 0.1, "-12345678901234567890.125"),
			all(c, "select $1::text, $2::varchar(5), $3::char(4), $4::name, $5::bytea", "caf\u00e9 \U0001f600", "abcde", "ab", "me", []byte{0, 255, 92}),
			all(c, `select $1::"char", $2::oid, $3::xid`, "r", 4294967295, 7),
			all(c, "select $1::timestamptz at time zone 'UTC', $2::timestamp, $3::date, $4::time, $5::interval", when, when, when, pgtype.Time{Microseconds: 34200500000, Valid: true}, 26*time.Hour),
			all(c, "select 'infinity'::timestamptz, '-infinity'::date, 'NaN'::numeric, 'Infinity'::float8"),
			all(c, "select $1::uuid, $2::json, $3::jsonb", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", map[string]any{"a": 1}, []any{1, "x", nil}),
			all(c, "select $1::int[], $2::text[], $3::bool[], $4::numeric[], $5::uuid[], $6::date[], $7::jsonb[]", []int{1, 2}, []string{"a", `"q"`, "x,y"}, []bool{true}, []string{"1.50"}, []string{"a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11"}, []time.Time{when}, []string{`{"a": 1}`}),
			all(c, "select $1::int, $2::text, $3::timestamptz, $4::int[], $5::jsonb", nil, nil, nil, nil, nil),
			all(c, "select $1::int[]", []*int{nil}),
		)
	})
	Step("an address", func() error { return all(c, "select $1::inet", netip.MustParseAddr("10.0.0.1")) })
	for _, mode := range []pgx.QueryExecMode{pgx.QueryExecModeCacheStatement, pgx.QueryExecModeCacheDescribe, pgx.QueryExecModeDescribeExec, pgx.QueryExecModeExec, pgx.QueryExecModeSimpleProtocol} {
		Step("mode "+mode.String(), func() error {
			for i := range 3 {
				if err := all(c, "select id, name, created_at < $2 from users where id = $1", mode, 1001+i, at("2026-12-27T09:30:00Z")); err != nil {
					return err
				}
			}
			return all(c, "select words, numbers, doc, price from samples where words @> $1", mode, []string{"zzz"})
		})
	}
	Step("prepared by name", func() error {
		made, err := c.Prepare(ctx, "by id", "select name from users where id = $1")
		if err != nil {
			return err
		}
		Show(made.ParamOIDs, made.Fields[0].Name, made.Fields[0].DataTypeOID)
		return First(all(c, "by id", 1001), all(c, "by id", 1002), c.Deallocate(ctx, "by id"), run("discard all"))
	})
	Step("a table that changes under a prepared query", func() error {
		err := First(run("create table changing (a int primary key)"), all(c, "select * from changing"), run("drop table changing"), run("create table changing (a int primary key, b text default 'x')"), run("insert into changing values (1)"))
		Refused(all(c, "select * from changing"))
		return First(err, all(c, "select * from changing"), run("drop table changing"))
	})
	Step("batch", func() error {
		var b pgx.Batch
		for i := range 5 {
			b.Queue("insert into tags (id, name) values ($1, $2) returning id, name", 3000+i, fmt.Sprint("t", i))
		}
		b.Queue("select count(*) from tags where id >= $1", 3000)
		b.Queue("delete from tags where id >= $1", 3000)
		r := c.SendBatch(ctx, &b)
		for range 5 {
			var id int
			var name string
			if err := r.QueryRow().Scan(&id, &name); err != nil {
				return First(err, r.Close())
			}
			Show(id, name)
		}
		var n int
		err := r.QueryRow().Scan(&n)
		tag, gone := r.Exec()
		Show(n, tag.String())
		return First(err, gone, r.Close())
	})
	Step("a mistake in a batch", func() error {
		var b pgx.Batch
		b.Queue("insert into tags (id, name) values (3100, 'x')")
		b.Queue("insert into tags (id, name) values (3100, 'y')")
		b.Queue("insert into tags (id, name) values (3101, 'z')")
		Refused(c.SendBatch(ctx, &b).Close())
		return all(c, "select count(*) from tags where id >= 3100")
	})
	Step("pipeline", func() error {
		p := c.PgConn().StartPipeline(ctx)
		p.SendPrepare("p1", "select $1::int + 1", nil)
		p.SendQueryPrepared("p1", [][]byte{[]byte("41")}, nil, nil)
		if err := p.Sync(); err != nil {
			return err
		}
		p.SendQueryParams("select 1 / $1::int", [][]byte{[]byte("0")}, nil, nil, nil)
		p.SendQueryParams("select 'skipped'", nil, nil, nil, nil)
		if err := p.Sync(); err != nil {
			return err
		}
		p.SendQueryParams("select 'after'", nil, nil, nil, nil)
		p.SendDeallocate("p1")
		if err := p.Sync(); err != nil {
			return err
		}
		for {
			got, err := p.GetResults()
			switch x := got.(type) {
			case *pgconn.ResultReader:
				r := x.Read()
				if r.Err != nil {
					Show("refused", Code(r.Err))
				} else {
					Show(string(r.Rows[0][0]))
				}
			case *pgconn.StatementDescription:
				Show("prepared", len(x.Fields))
			case *pgconn.PipelineSync:
				Show("sync")
			case *pgconn.CloseComplete:
				Show("closed")
			case nil:
				if err == nil {
					return p.Close()
				}
				Show("refused", Code(err))
				if Code(err) != "22012" {
					return errors.Join(err, p.Close())
				}
			}
		}
	})
	Step("copy in and out", func() error {
		rows := make([][]any, 1000)
		for i := range rows {
			rows[i] = []any{4000 + i, []string{"a\tb", "NULL"}, pgtype.Numeric{}, at("2026-12-27T09:30:00Z"), map[string]any{"n": i}, 0.5}
		}
		n, err := c.CopyFrom(ctx, pgx.Identifier{"samples"}, []string{"id", "words", "price", "at", "doc", "ratio"}, pgx.CopyFromRows(rows))
		Show(n)
		if err != nil {
			return err
		}
		var out lines
		tag, err := c.PgConn().CopyTo(ctx, &out, "copy (select id, words, doc from samples where id between 4000 and 4001 order by id) to stdout (format csv, header)")
		Show(tag.String(), string(out))
		_, again := c.CopyFrom(ctx, pgx.Identifier{"samples"}, []string{"id"}, pgx.CopyFromRows([][]any{{4999}, {4999}}))
		Refused(again)
		return First(err, run("delete from samples where id >= 4000"))
	})
	Step("large results in pieces", func() error {
		rows, err := c.Query(ctx, "select a.id * 100 + b.id, repeat('x', 1000) from users a cross join posts b cross join comments c cross join tags d cross join comments e")
		if err != nil {
			return err
		}
		n, size := 0, 0
		for ; rows.Next(); n++ {
			size += len(rows.RawValues()[1])
		}
		Show(n, size)
		return rows.Err()
	})
	Step("transactions", func() error {
		err := pgx.BeginTxFunc(ctx, c, pgx.TxOptions{IsoLevel: pgx.RepeatableRead, AccessMode: pgx.ReadOnly}, func(tx pgx.Tx) error {
			_, bad := tx.Exec(ctx, "delete from tags")
			Refused(bad)
			return nil
		})
		// A commit after a mistake is a rollback, and pgx says so.
		Show(errors.Is(err, pgx.ErrTxCommitRollback))
		return pgx.BeginFunc(ctx, c, func(tx pgx.Tx) error {
			_, first := tx.Exec(ctx, "update users set score = 41 where id = 1003")
			Refused(pgx.BeginFunc(ctx, tx, func(inner pgx.Tx) error {
				_, err := inner.Exec(ctx, "insert into users (id, email, name) values (1001, 'x@example.com', 'X')")
				return err
			}))
			return First(first, all(tx, "select score from users where id = 1003"))
		})
	})
	Step("the parts of an error", func() error {
		for _, q := range []string{"insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')", "insert into users (id, email) values (1, 'x')", "select * from nope"} {
			_, err := c.Exec(ctx, q)
			var e *pgconn.PgError
			if errors.As(err, &e) {
				Show(e.Code, e.Severity, e.SeverityUnlocalized, e.SchemaName, e.TableName, e.ColumnName, e.ConstraintName, e.Position)
			}
		}
		return nil
	})
	Step("cancel by a context", func() error {
		short, done := context.WithTimeout(ctx, 300*time.Millisecond)
		defer done()
		other, err := pgx.Connect(ctx, where)
		if err != nil {
			return err
		}
		_, err = other.Exec(short, "select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n")
		Show(errors.Is(err, context.DeadlineExceeded), other.IsClosed())
		return all(c, "select 1")
	})
	Step("cancel by a request", func() error {
		other, err := pgx.Connect(ctx, where)
		if err != nil {
			return err
		}
		defer other.Close(ctx)
		time.AfterFunc(300*time.Millisecond, func() { _ = other.PgConn().CancelRequest(ctx) })
		_, err = other.Exec(ctx, "select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n")
		Refused(err)
		return all(other, "select 'still here'")
	})
	Step("pg_sleep", func() error {
		return run("select pg_sleep(0.01)")
	})
	Step("listen", func() error {
		if err := First(run("listen news"), run("notify news, 'hello'")); err != nil {
			return err
		}
		soon, done := context.WithTimeout(ctx, 3*time.Second)
		defer done()
		n, err := c.WaitForNotification(soon)
		if err == nil {
			Show(n.Channel, n.Payload)
		}
		return err
	})
	Step("pool", func() error {
		pool, err := pgxpool.New(ctx, where+"?pool_max_conns=10")
		if err != nil {
			return err
		}
		defer pool.Close()
		errs := make(chan error, 130)
		var wg sync.WaitGroup
		for i := range 130 {
			wg.Go(func() {
				if i < 100 {
					var name string
					errs <- pool.QueryRow(ctx, "select name from users where id = $1", 1001+i%4).Scan(&name)
				} else {
					errs <- pgx.BeginFunc(ctx, pool, func(tx pgx.Tx) error {
						_, err := tx.Exec(ctx, "update posts set views = views + 1 where id = 1005")
						return err
					})
				}
			})
		}
		wg.Wait()
		close(errs)
		for e := range errs {
			err = First(err, e)
		}
		return First(err, all(pool, "select views from posts where id = 1005"))
	})
	Step("after the server closed a connection", func() error {
		pool, err := pgxpool.New(ctx, where+"?pool_max_conns=1")
		if err != nil {
			return err
		}
		defer pool.Close()
		if _, err := pool.Exec(ctx, "set idle_session_timeout to 100"); err != nil {
			return err
		}
		time.Sleep(1500 * time.Millisecond)
		return all(pool, "select count(*) from users where id between 1001 and 1004")
	})
	db, err := sql.Open("pgx", where)
	if err != nil {
		panic(err)
	}
	throughSQL("database/sql, ", db, func(x any) any { return x })
}

type lines []byte

func (l *lines) Write(more []byte) (int, error) {
	*l = append(*l, more...)
	return len(more), nil
}
