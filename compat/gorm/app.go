package main

import (
	"context"
	"errors"
	"sync"
	"time"

	"github.com/lib/pq"
	"github.com/shopspring/decimal"
	"gorm.io/gorm"
	"gorm.io/gorm/clause"
)

var errChangedMyMind = errors.New("changed my mind")

func at(s string) *time.Time {
	t, err := time.Parse(time.RFC3339Nano, s)
	if err != nil {
		panic(err)
	}
	return &t
}

func titles(posts []Post) (all []string) {
	for _, p := range posts {
		all = append(all, p.Title)
	}
	return all
}

func app(db *gorm.DB) {
	Step("insert", func() error {
		user := User{Email: "eve@example.com", Name: "Eve"}
		if err := db.Create(&user).Error; err != nil {
			return err
		}
		post := Post{UserID: user.ID, Title: "From Eve", Body: "Hi"}
		err := db.Create(&post).Error
		Show(user.ID, user.Email, user.Score, post.ID, post.Published)
		return err
	})
	Step("insert many", func() error {
		users := []User{{Email: "many1@example.com", Name: "Many 1", Score: 1}, {Email: "many2@example.com", Name: "Many 2", Score: 2}, {Email: "many3@example.com", Name: "Many 3", Score: 3}}
		done := db.Create(&users)
		Show(done.RowsAffected, users[2].ID-users[0].ID)
		return First(done.Error, db.Where("email like ?", "many%").Delete(&User{}).Error)
	})
	Step("read by id", func() error {
		var user User
		err := db.First(&user, 1001).Error
		Show(user)
		Show(errors.Is(db.First(&User{}, 9).Error, gorm.ErrRecordNotFound))
		return err
	})
	Step("filter", func() error {
		var a, b, c []Post
		err := First(
			db.Where("published and views >= ?", 50).Where("user_id in ?", []int{1001, 1002}).Order("id").Find(&a).Error,
			db.Where(db.Where("title = ?", "Draft").Or("views between ? and ?", 1, 60)).Where("body is not null").Order("id").Find(&b).Error,
			db.Where(map[string]any{"user_id": []int{1001, 1003}, "published": true}).Not("views = ?", 5).Order("id").Find(&c).Error,
		)
		Show(titles(a), titles(b), titles(c))
		return err
	})
	Step("search", func() error {
		var a, b, c []Post
		err := First(
			db.Where("title like ?", "%world%").Order("id").Find(&a).Error,
			db.Where("title ilike ?", "hello%").Order("id").Find(&b).Error,
			db.Where("body like ?", `%\%%`).Order("id").Find(&c).Error,
		)
		Show(titles(a), titles(b), titles(c))
		return err
	})
	Step("order and page", func() error {
		var posts []Post
		var names []string
		err := First(
			db.Order("views desc, id").Limit(2).Offset(1).Find(&posts).Error,
			db.Model(&User{}).Where("id > ?", 1000).Order(clause.OrderByColumn{Column: clause.Column{Name: "name"}}).Pluck("name", &names).Error,
		)
		Show(titles(posts), names)
		return err
	})
	Step("one to many", func() error {
		var users []User
		err := db.Preload("Posts", func(q *gorm.DB) *gorm.DB { return q.Order("posts.id") }).Where("id > ?", 1000).Order("id").Find(&users).Error
		for _, u := range users {
			Show(u.Name, titles(u.Posts))
		}
		var posts []Post
		err = First(err, db.Joins("User").Where("posts.id > ?", 1000).Order("posts.id").Find(&posts).Error)
		for _, p := range posts {
			Show(p.Title, p.User.Name)
		}
		return err
	})
	Step("many to many", func() error {
		var posts []Post
		err := db.Preload("Tags", func(q *gorm.DB) *gorm.DB { return q.Order("tags.id") }).Where("id > ?", 1000).Order("id").Find(&posts).Error
		for _, p := range posts {
			Show(p.Title, p.Tags)
		}
		return err
	})
	Step("many to many: add and take away", func() error {
		post := Post{ID: 1005}
		err := First(
			db.Model(&post).Association("Tags").Append(&Tag{ID: 1001, Name: "news"}),
			db.Model(&post).Association("Tags").Delete(&Tag{ID: 1003}),
		)
		Show(db.Model(&post).Association("Tags").Count())
		return First(err, db.Model(&post).Association("Tags").Replace(&Tag{ID: 1003, Name: "food"}))
	})
	Step("with a subquery", func() error {
		var posts []Post
		err := db.Where("id in (?)", db.Table("post_tags").Select("post_id").Where("tag_id = ?", 1001)).Order("id").Find(&posts).Error
		Show(titles(posts))
		return err
	})
	Step("count", func() error {
		var n int64
		var all struct {
			Views  int
			Mean   float64
			Latest time.Time
		}
		err := First(
			db.Model(&Post{}).Where("id > ?", 1000).Count(&n).Error,
			db.Model(&Post{}).Where("id > ?", 1000).Select("sum(views) as views, avg(views)::float as mean, max(created_at) as latest").Scan(&all).Error,
		)
		Show(n, all)
		return err
	})
	Step("totals by group", func() error {
		var rows []struct {
			Name         string
			Posts, Views int
		}
		err := db.Model(&User{}).Select("users.name, count(p.id) as posts, coalesce(sum(p.views), 0) as views").Joins("left join posts p on p.user_id = users.id").
			Where("users.id > ?", 1000).Group("users.id, users.name").Having("count(p.id) < ?", 5).Order("posts desc, users.name").Scan(&rows).Error
		Show(rows)
		return err
	})
	Step("distinct", func() error {
		var ids []int
		err := db.Model(&Post{}).Where("id > ?", 1000).Distinct("user_id").Order("user_id").Pluck("user_id", &ids).Error
		Show(ids)
		return err
	})
	Step("update", func() error {
		one := db.Model(&User{ID: 1001}).Updates(map[string]any{"name": "Ada L.", "score": 31})
		many := db.Model(&Post{}).Where("user_id = ?", 1002).Update("views", gorm.Expr("views + ?", 1))
		var user User
		back := db.Model(&user).Clauses(clause.Returning{Columns: []clause.Column{{Name: "id"}, {Name: "score"}}}).Where("id = ?", 1001).Update("score", 32)
		Show(one.RowsAffected, many.RowsAffected, user.ID, user.Score)
		return First(one.Error, many.Error, back.Error)
	})
	Step("save a whole row", func() error {
		var user User
		err := db.First(&user, 1004).Error
		user.Score = 4
		err = First(err, db.Save(&user).Error)
		Show(user.Score, user.UpdatedAt != nil)
		return err
	})
	Step("upsert", func() error {
		for _, score := range []int{11, 12} {
			user := User{ID: 2001, Email: "up@example.com", Name: "Up", Score: score}
			if err := db.Clauses(clause.OnConflict{Columns: []clause.Column{{Name: "email"}}, DoUpdates: clause.AssignmentColumns([]string{"score"})}).Create(&user).Error; err != nil {
				return err
			}
			Show(user.ID, user.Score)
		}
		done := db.Clauses(clause.OnConflict{DoNothing: true}).Create(&Tag{ID: 1001, Name: "news"})
		Show(done.RowsAffected)
		return done.Error
	})
	Step("first or create", func() error {
		var there, made User
		err := First(
			db.Where(User{Email: "ada@example.com"}).FirstOrCreate(&there).Error,
			db.Where(User{Email: "new@example.com"}).Attrs(User{ID: 2005, Name: "New"}).FirstOrCreate(&made).Error,
		)
		Show(there.ID, made.ID, made.Name)
		return err
	})
	Step("delete", func() error {
		one := db.Delete(&Comment{}, 1003)
		var gone []Comment
		many := db.Clauses(clause.Returning{}).Where("id = ?", 1002).Delete(&gone)
		Show(one.RowsAffected, many.RowsAffected)
		return First(one.Error, many.Error)
	})
	Step("delete with children", func() error {
		err := First(
			db.Create(&User{ID: 2002, Email: "gone@example.com", Name: "Gone"}).Error,
			db.Create(&Post{ID: 2002, UserID: 2002, Title: "Gone too"}).Error,
			db.Delete(&User{}, 2002).Error,
		)
		var left int64
		err = First(err, db.Model(&Post{}).Where("id = ?", 2002).Count(&left).Error)
		Show(left)
		Refused(db.Create(&Post{ID: 2003, UserID: 9999, Title: "Nobody"}).Error)
		return err
	})
	Step("commit", func() error {
		err := db.Transaction(func(tx *gorm.DB) error {
			return First(tx.Create(&User{ID: 2101, Email: "tx@example.com", Name: "Tx"}).Error, tx.Model(&User{}).Where("id = ?", 2101).Update("score", 5).Error)
		})
		var user User
		err = First(err, db.First(&user, 2101).Error)
		Show(user.Score)
		return err
	})
	Step("roll back", func() error {
		err := db.Transaction(func(tx *gorm.DB) error {
			return First(tx.Model(&User{}).Where("id = ?", 1002).Update("score", 99).Error, errChangedMyMind)
		})
		var user User
		found := db.First(&user, 1002).Error
		Show(errors.Is(err, errChangedMyMind), user.Score)
		return found
	})
	Step("savepoint", func() error {
		err := db.Transaction(func(tx *gorm.DB) error {
			err := tx.Model(&User{}).Where("id = ?", 1003).Update("score", 41).Error
			Refused(tx.Transaction(func(inner *gorm.DB) error {
				return First(inner.Model(&User{}).Where("id = ?", 1003).Update("score", 42).Error, inner.Create(&User{ID: 1001, Email: "x@example.com", Name: "X"}).Error)
			}))
			return err
		})
		var user User
		err = First(err, db.First(&user, 1003).Error)
		Show(user.Score)
		return err
	})
	Step("unique violation", func() error {
		Refused(db.Create(&User{ID: 2201, Email: "ada@example.com", Name: "Again"}).Error)
		return nil
	})
	Step("row lock", func() error {
		return db.Transaction(func(tx *gorm.DB) error {
			var user User
			err := tx.Clauses(clause.Locking{Strength: "UPDATE"}).First(&user, 1001).Error
			Show(user.Name)
			return err
		})
	})
	Step("dates", func() error {
		when := at("2026-12-27T09:30:00.123456Z")
		err := db.Create(&Sample{ID: 1, Day: when, At: when, Wall: when}).Error
		var s Sample
		err = First(err, db.First(&s, 1).Error)
		if err != nil {
			return err
		}
		Show(s.Day, s.At.UTC(), s.Wall)
		var ids []int
		err = db.Model(&Sample{}).Where("at > ? and day = ?", at("2026-12-01T00:00:00Z"), "2026-12-27").Pluck("id", &ids).Error
		var parts struct {
			Month time.Time
			Year  int
			Oslo  string
		}
		err = First(err, db.Raw("select date_trunc('month', at) as month, extract(year from at)::int as year, (at at time zone 'Europe/Oslo')::text as oslo from samples where id = 1").Scan(&parts).Error)
		Show(ids, parts.Month.UTC(), parts.Year, parts.Oslo)
		return err
	})
	Step("json", func() error {
		err := db.Create(&Sample{ID: 2, Doc: map[string]any{"theme": "dark", "langs": []string{"nb", "en"}, "deep": map[string]any{"n": 1}}}).Error
		var s Sample
		var theme string
		err = First(err,
			db.Where("doc @> ?", `{"theme": "dark"}`).First(&s).Error,
			db.Raw("select doc->>'theme' from samples where doc->'deep'->>'n' = ?", "1").Scan(&theme).Error,
		)
		Show(s.Doc, theme)
		return err
	})
	Step("arrays", func() error {
		err := db.Create(&Sample{ID: 3, Words: pq.StringArray{"a", `b "c"`, "d,e"}, Numbers: pq.Int32Array{1, 2, 3}}).Error
		var s Sample
		err = First(err, db.Where("words @> ? and ? = any(numbers)", pq.StringArray{"a"}, 2).First(&s).Error)
		Show(s.Words, s.Numbers)
		return err
	})
	Step("other types", func() error {
		token, price, ratio, big, flag := "a0eebc99-9c0b-4ef8-bb6d-6bb9bd380a11", decimal.RequireFromString("12.5"), 0.1, int64(9007199254740993), true
		err := db.Create(&Sample{ID: 4, Token: &token, Price: &price, Ratio: &ratio, Big: &big, Flag: &flag}).Error
		var s Sample
		err = First(err, db.First(&s, 4).Error)
		Show(s.Token, s.Price, s.Ratio, s.Big, s.Flag)
		return err
	})
	Step("enum", func() error {
		err := db.Create(&Ticket{ID: 1, Title: "Broken", State: "closed"}).Error
		var t Ticket
		err = First(err, db.Where("state = ?", "closed").First(&t).Error)
		Show(t)
		Refused(db.Create(&Ticket{ID: 2, Title: "Bad", State: "nope"}).Error)
		return err
	})
	Step("cancel", func() error {
		ctx, done := context.WithTimeout(context.Background(), 300*time.Millisecond)
		defer done()
		err := db.WithContext(ctx).Exec("select count(*) from posts a, posts b, posts c, posts d, posts e, posts f, posts g, posts h, posts i, posts j, posts k, posts l, posts m, posts n").Error
		Show(errors.Is(err, context.DeadlineExceeded) || Code(err) == "57014")
		var name string
		err = db.Raw("select name from users where id = 1002").Scan(&name).Error
		Show(name)
		return err
	})
	Step("pool", func() error {
		pool, err := db.DB()
		if err != nil {
			return err
		}
		pool.SetMaxOpenConns(10)
		errs := make(chan error, 130)
		var wg sync.WaitGroup
		for i := range 130 {
			wg.Go(func() {
				var user User
				if i < 100 {
					errs <- db.First(&user, 1001+i%4).Error
				} else {
					errs <- db.Transaction(func(tx *gorm.DB) error {
						return tx.Model(&Post{}).Where("id = ?", 1005).Update("views", gorm.Expr("views + 1")).Error
					})
				}
			})
		}
		wg.Wait()
		close(errs)
		for e := range errs {
			err = First(err, e)
		}
		var post Post
		err = First(err, db.First(&post, 1005).Error)
		Show(post.Views)
		return err
	})
}
