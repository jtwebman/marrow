package main

import (
	"database/sql"
	"errors"
	"os"
	"time"

	"github.com/lib/pq"
)

func main() {
	where := os.Getenv("DATABASE_URL") + "?sslmode=disable"
	db, err := sql.Open("postgres", where)
	if err != nil {
		panic(err)
	}
	switch os.Args[1] {
	case "schema":
		Step("connect", db.Ping)
	case "app":
		throughSQL("", db, func(x any) any { return pq.Array(x) })
		own(where, db)
	}
}

func own(where string, db *sql.DB) {
	Step("binary parameters", func() error {
		binary, err := sql.Open("postgres", where+"&binary_parameters=yes")
		if err != nil {
			return err
		}
		defer binary.Close()
		return First(
			ask(binary, "select id, name from users where id = $1", 1001),
			ask(binary, "select $1::bytea, $2::text, $3::timestamptz, $4::bool", []byte{1, 0, 255}, "x", at("2026-12-27T09:30:00Z"), true),
		)
	})
	Step("arrays read back", func() error {
		var words pq.StringArray
		var numbers pq.Int64Array
		err := db.QueryRow("select words, numbers from samples where id = 13").Scan(&words, &numbers)
		Show(words, numbers)
		return err
	})
	Step("copy", func() error {
		return inTx(db, func(tx *sql.Tx) error {
			in, err := tx.Prepare(pq.CopyIn("samples", "id", "words", "price", "at", "doc"))
			if err != nil {
				return err
			}
			for i := range 1000 {
				if _, err := in.Exec(5000+i, pq.Array([]string{"tab\t", `quote "`}), "1.25", at("2026-12-27T09:30:00Z"), `{"n": 1}`); err != nil {
					return err
				}
			}
			_, err = in.Exec()
			return First(err, in.Close(), ask(tx, "select count(*), sum(price), min(words::text) from samples where id >= 5000"))
		})
	})
	Step("copy with a mistake", func() error {
		err := inTx(db, func(tx *sql.Tx) error {
			in, err := tx.Prepare(pq.CopyIn("samples", "id"))
			if err != nil {
				return err
			}
			_, a := in.Exec(6000)
			_, b := in.Exec(6000)
			_, c := in.Exec()
			return First(a, b, c)
		})
		Refused(err)
		return ask(db, "select count(*) from samples where id = 6000")
	})
	Step("the parts of an error", func() error {
		_, err := db.Exec("insert into users (id, email, name) values (2201, 'ada@example.com', 'Again')")
		var e *pq.Error
		if errors.As(err, &e) {
			Show(string(e.Code), e.Code.Name(), e.Severity, e.Schema, e.Table, e.Constraint, e.Detail)
		}
		return nil
	})
	Step("listen", func() error {
		heard := pq.NewListener(where, time.Second, time.Second, nil)
		defer heard.Close()
		if err := heard.Listen("news"); err != nil {
			return err
		}
		if _, err := db.Exec("select pg_notify('news', 'hello')"); err != nil {
			return err
		}
		select {
		case n := <-heard.Notify:
			Show(n.Channel, n.Extra)
		case <-time.After(3 * time.Second):
			return errors.New("nothing heard")
		}
		return nil
	})
}
