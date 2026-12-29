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

//go:embed own-shapes.sql
var ownShapes string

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
		var state, states, many any
		err := c.QueryRow(ctx, "select state, states, many from owned where state = $1", "closed").Scan(&state, &states, &many)
		Show(fmt.Sprintf("%T %v %T %v %T %v", state, state, states, states, many, many))
		return err
	}
	Step("types that aren't registered", ask)
	load := func(names ...string) error {
		for _, name := range names {
			t, err := c.LoadType(ctx, name)
			if err != nil {
				return err
			}
			c.TypeMap().RegisterType(t)
			Show(fmt.Sprintf("%s %T", name, t.Codec))
		}
		return nil
	}
	Step("load one type", func() error { return First(load("ticket_state", "_ticket_state", "positive"), ask()) })
	Step("load several types", func() error {
		types, err := c.LoadTypes(ctx, []string{"ticket_state", "_ticket_state", "positive"})
		for _, t := range types {
			Show(fmt.Sprintf("%s %T", t.Name, t.Codec))
		}
		return err
	})
	Step("composite types and ranges", func() error {
		if _, err := c.Exec(ctx, ownShapes); err != nil {
			return err
		}
		if err := load("place", "stretch"); err != nil {
			return err
		}
		var home, length any
		err := c.QueryRow(ctx, "select home, length from shaped").Scan(&home, &length)
		Show(fmt.Sprintf("%T %v %T %v", home, home, length, length))
		return err
	})
}
