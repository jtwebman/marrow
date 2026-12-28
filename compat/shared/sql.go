package main

import (
	"context"
	"database/sql"
	"errors"
	"fmt"
	"reflect"
	"strings"
	"sync"
	"time"
)

// What an ordinary program does with Go's database/sql, whichever driver is under it.

type asker interface {
	QueryContext(ctx context.Context, q string, args ...any) (*sql.Rows, error)
}

// ask shows all rows as the driver gives them.
func ask(db asker, q string, args ...any) error {
	rows, err := db.QueryContext(context.Background(), q, args...)
	if err != nil {
		return err
	}
	defer rows.Close()
	names, err := rows.Columns()
	if err != nil {
		return err
	}
	n := 0
	for ; rows.Next(); n++ {
		row := make([]any, len(names))
		to := make([]any, len(names))
		for i := range row {
			to[i] = &row[i]
		}
		if err := rows.Scan(to...); err != nil {
			return err
		}
		for i, v := range row {
			switch x := v.(type) {
			case []byte:
				row[i] = "bytes:" + string(x)
			case time.Time:
				row[i] = x.UTC().Format(time.RFC3339Nano)
			}
		}
		Show(row)
	}
	if n == 0 {
		Show("no rows")
	}
	return rows.Err()
}

func at(s string) time.Time {
	t, err := time.Parse(time.RFC3339Nano, s)
	if err != nil {
		panic(err)
	}
	return t
}

func inTx(db *sql.DB, work func(tx *sql.Tx) error) error {
	tx, err := db.Begin()
	if err != nil {
		return err
	}
	if err := work(tx); err != nil {
		return errors.Join(err, tx.Rollback())
	}
	return tx.Commit()
}

func ran(r sql.Result, err error) error {
	if err == nil {
		n, _ := r.RowsAffected()
		Show(n)
	}
	return err
}

func throughSQL(where string, db *sql.DB, array func(any) any) {
	step := func(name string, work func() error) { Step(where+name, work) }
	step("connect", func() error { return db.Ping() })
	step("read by id", func() error {
		return First(ask(db, "select id, email, name, score, created_at from users where id = $1", 1001), ask(db, "select id from users where id = $1", 9))
	})
	step("filter", func() error {
		return First(
			ask(db, "select id, title from posts where published and views >= $1 and user_id = any($2) order by id", 50, array([]int64{1001, 1002})),
			ask(db, "select id from posts where (title = $1 or views between 1 and 60) and body is not null order by id", "Draft"),
		)
	})
	step("insert many", func() error {
		return First(
			ask(db, "insert into tags (id, name) values ($1, $2), ($3, $4) returning id, name", 3001, "one", 3002, "two"),
			ran(db.Exec("delete from tags where id > $1", 3000)),
		)
	})
	step("update", func() error { return ran(db.Exec("update posts set views = views + 1 where user_id = $1", 1002)) })
	step("transactions", func() error {
		err := inTx(db, func(tx *sql.Tx) error {
			_, err := tx.Exec("update users set score = 99 where id = 1002")
			return First(err, errors.New("changed my mind"))
		})
		Show(err != nil)
		err = inTx(db, func(tx *sql.Tx) error {
			_, a := tx.Exec("update users set score = 41 where id = 1003")
			_, b := tx.Exec("savepoint one")
			_, bad := tx.Exec("insert into users (id, email, name) values (1001, 'x@example.com', 'X')")
			Refused(bad)
			_, blocked := tx.Exec("select 1")
			Refused(blocked)
			_, c := tx.Exec("rollback to savepoint one")
			return First(a, b, c)
		})
		return First(err, ask(db, "select id, score from users where id in (1002, 1003) order by id"))
	})
	step("read only and repeatable read", func() error {
		tx, err := db.BeginTx(context.Background(), &sql.TxOptions{Isolation: sql.LevelRepeatableRead, ReadOnly: true})
		if err != nil {
			return err
		}
		defer tx.Rollback()
		err = ask(tx, "select current_setting('transaction_isolation'), current_setting('transaction_read_only')")
		_, bad := tx.Exec("delete from tags")
		Refused(bad)
		return err
	})
	step("mistakes", func() error {
		for _, q := range []string{"insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')", "insert into users (id) values (5)", "selec 1", "select * from nope", "select nope from users", "select 1 / 0", "select 'x'::int", "insert into posts (id, user_id, title) values (99999999999, 1, 'x')"} {
			_, err := db.Exec(q)
			Refused(err)
		}
		return nil
	})
	step("dates", func() error {
		when := at("2026-12-27T09:30:00.123456Z")
		return First(
			ask(db, "insert into samples (id, day, at, wall) values (11, $1, $2, $3) returning day, at, wall", when, when, when),
			ask(db, "select id from samples where at > $1 and day = $2", at("2026-12-01T00:00:00Z"), "2026-12-27"),
			ask(db, "select date_trunc('month', at), extract(year from at)::int, (at at time zone 'Europe/Oslo')::text from samples where id = 11"),
			ask(db, "select at from samples where at = $1", when.In(time.FixedZone("", 3600))),
		)
	})
	step("json", func() error {
		return First(
			ask(db, "insert into samples (id, doc) values (12, $1) returning doc", `{"theme": "dark", "deep": {"n": 1}}`),
			ask(db, "select doc->>'theme', doc#>>'{deep,n}' from samples where doc @> $1", `{"theme": "dark"}`),
		)
	})
	step("arrays", func() error {
		return First(
			ask(db, "insert into samples (id, words, numbers) values (13, $1, $2) returning words::text, numbers::text", array([]string{"a", `b "c"`, "d,e"}), array([]int64{1, 2, 3})),
			ask(db, "select id from samples where words @> $1 and $2 = any(numbers)", array([]string{"a"}), 2),
		)
	})
	step("other types", func() error {
		return First(
			ask(db, "insert into samples (id, token, price, ratio, big, flag) values (14, $1, $2, $3, $4, $5) returning token, price, ratio, big, flag", "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", "12.5", 0.1, int64(9007199254740993), true),
			ask(db, "select $1::bytea, $2::text, $3::float4, $4::int2, $5::interval::text", []byte{0, 255, 92}, "caf\u00e9", 1.5, 7, "1 day 02:00"),
			ask(db, "select $1::int is null, $2::text is null", nil, sql.NullString{}),
		)
	})
	step("the types of columns", func() error {
		rows, err := db.Query("select id, email, name, created_at from users where false")
		if err != nil {
			return err
		}
		defer rows.Close()
		types, err := rows.ColumnTypes()
		for _, t := range types {
			n, has := t.Length()
			Show(t.Name(), t.DatabaseTypeName(), n, has, fmt.Sprint(reflect.TypeOf(reflect.New(t.ScanType()).Elem().Interface())))
		}
		return err
	})
	step("prepared", func() error {
		ready, err := db.Prepare("select name from users where id = $1")
		if err != nil {
			return err
		}
		defer ready.Close()
		var names []string
		for i := range 8 {
			var name string
			if err := ready.QueryRow(1001 + i%4).Scan(&name); err != nil {
				return err
			}
			names = append(names, name)
		}
		Show(strings.Join(names, " "))
		return nil
	})
	step("cancel", func() error {
		ctx, done := context.WithTimeout(context.Background(), 300*time.Millisecond)
		defer done()
		from := time.Now()
		_, err := db.ExecContext(ctx, "select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n")
		Show(err != nil, time.Since(from) < 5*time.Second)
		return ask(db, "select 1")
	})
	step("pool", func() error {
		db.SetMaxOpenConns(10)
		errs := make(chan error, 130)
		var wg sync.WaitGroup
		for i := range 130 {
			wg.Go(func() {
				if i < 100 {
					var name string
					errs <- db.QueryRow("select name from users where id = $1", 1001+i%4).Scan(&name)
				} else {
					errs <- inTx(db, func(tx *sql.Tx) error {
						_, err := tx.Exec("update posts set views = views + 1 where id = 1005")
						return err
					})
				}
			})
		}
		wg.Wait()
		close(errs)
		var err error
		for e := range errs {
			err = First(err, e)
		}
		return First(err, ask(db, "select views from posts where id = 1005"))
	})
	step("after the server closed a connection", func() error {
		db.SetMaxOpenConns(1)
		if _, err := db.Exec("set idle_session_timeout to 100"); err != nil {
			return err
		}
		time.Sleep(500 * time.Millisecond)
		if _, err := db.Exec("select 1"); err != nil {
			Show("one query fails")
		}
		return ask(db, "select count(*) from users where id between 1001 and 1004")
	})
}
