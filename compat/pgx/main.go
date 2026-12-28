package main

import (
	"context"
	_ "embed"
	"fmt"
	"os"

	"github.com/jackc/pgx/v5"
)

//go:embed own-types.sql
var ownTypes string

func main() {
	switch os.Args[1] {
	case "app":
		app(context.Background())
	case "schema":
		schema(context.Background())
	}
}

// What pgx asks about types that it doesn't know. It asks only when it's told to.
func schema(ctx context.Context) {
	var c *pgx.Conn
	Step("connect", func() (err error) {
		if c, err = pgx.Connect(ctx, os.Getenv("DATABASE_URL")); err == nil {
			_, err = c.Exec(ctx, ownTypes)
		}
		return err
	})
	ask := func() error {
		var state, home any
		err := c.QueryRow(ctx, "select state, home from owned where state = $1", "closed").Scan(&state, &home)
		Show(fmt.Sprintf("%T %v %T %v", state, state, home, home))
		return err
	}
	Step("types that aren't registered", ask)
	Step("load one type", func() error {
		for _, name := range []string{"ticket_state", "_ticket_state", "place", "positive", "stretch"} {
			t, err := c.LoadType(ctx, name)
			if err != nil {
				return err
			}
			c.TypeMap().RegisterType(t)
			Show(fmt.Sprintf("%s %T", name, t.Codec))
		}
		return ask()
	})
	Step("load several types", func() error {
		types, err := c.LoadTypes(ctx, []string{"ticket_state", "_ticket_state", "place", "positive", "stretch"})
		for _, t := range types {
			Show(fmt.Sprintf("%s %T", t.Name, t.Codec))
		}
		return err
	})
}
