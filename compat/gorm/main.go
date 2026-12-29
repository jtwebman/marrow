package main

import (
	"os"
	"slices"
	"strings"

	"gorm.io/driver/postgres"
	"gorm.io/gorm"
	"gorm.io/gorm/logger"
)

func main() {
	var db *gorm.DB
	connect := func() (err error) {
		db, err = gorm.Open(postgres.Open(os.Getenv("DATABASE_URL")), &gorm.Config{Logger: logger.Discard})
		return err
	}
	switch os.Args[1] {
	case "migrate":
		if err := connect(); err != nil {
			Step("migrate", func() error { return err })
			return
		}
		migrate(db)
	case "app":
		if err := connect(); err != nil {
			Step("connect", func() error { return err })
			return
		}
		app(db)
	case "schema":
		Step("connect", connect)
		schema(db)
	}
}

func migrate(db *gorm.DB) {
	Step("migrate", func() error {
		return First(
			db.AutoMigrate(&FirstUser{}, &Post{}, &Tag{}, &Comment{}, &Sample{}),
			db.Exec("create type ticket_state as enum ('open', 'closed')").Error,
			db.AutoMigrate(&Ticket{}),
		)
	})
	Step("change a table", func() error { return db.AutoMigrate(&User{}) })
}

// What GORM asks about the tables that are there.
func schema(db *gorm.DB) {
	migrate(db)
	Step("migrate again", func() error { return db.AutoMigrate(&User{}, &Post{}, &Tag{}, &Comment{}, &Sample{}, &Ticket{}) })
	m := db.Migrator()
	Step("migrator, is it there", func() error {
		Show(m.CurrentDatabase(), m.HasTable(&Post{}), m.HasTable("nope"), m.HasColumn(&Post{}, "Title"), m.HasIndex(&Post{}, "UserID"), m.HasConstraint(&Post{}, "views_are_counted"))
		return nil
	})
	Step("migrator, tables", func() error {
		tables, err := m.GetTables()
		slices.Sort(tables)
		Show(tables)
		return err
	})
	Step("migrator, columns", func() error {
		columns, err := m.ColumnTypes(&Post{})
		// GORM asks without ORDER BY, and stock doesn't always give them in the table's order either.
		slices.SortFunc(columns, func(a, b gorm.ColumnType) int { return strings.Compare(a.Name(), b.Name()) })
		for _, c := range columns {
			null, _ := c.Nullable()
			key, _ := c.PrimaryKey()
			value, _ := c.DefaultValue()
			Show(c.Name(), c.DatabaseTypeName(), null, key, value)
		}
		return err
	})
	Step("migrator, indexes", func() error {
		indexes, err := m.GetIndexes(&Post{})
		for _, i := range indexes {
			unique, _ := i.Unique()
			Show(i.Name(), i.Columns(), unique)
		}
		return err
	})
	Step("migrator, changes", func() error {
		return First(
			m.RenameColumn(&Post{}, "body", "words"),
			m.RenameColumn(&Post{}, "words", "body"),
			m.AlterColumn(&Post{}, "Title"),
			m.DropIndex(&Post{}, "UserID"),
			m.CreateIndex(&Post{}, "UserID"),
			m.DropConstraint(&Post{}, "views_are_counted"),
			m.CreateConstraint(&Post{}, "views_are_counted"),
			m.DropColumn(&User{}, "Bio"),
			m.DropTable(&Ticket{}),
		)
	})
}
