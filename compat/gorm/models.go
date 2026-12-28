package main

import (
	"time"

	"github.com/lib/pq"
	"github.com/shopspring/decimal"
)

type User struct {
	ID        int    `gorm:"primaryKey"`
	Email     string `gorm:"size:200;not null;uniqueIndex"`
	Name      string `gorm:"not null;index"`
	Score     int    `gorm:"not null;default:0"`
	Bio       *string
	CreatedAt time.Time `gorm:"not null;default:now()"`
	UpdatedAt *time.Time
	Posts     []Post `gorm:"constraint:OnDelete:CASCADE"`
}

// FirstUser is how users looked before the second migration.
type FirstUser struct {
	ID        int       `gorm:"primaryKey"`
	Email     string    `gorm:"size:200;not null;uniqueIndex:idx_users_email"`
	Name      string    `gorm:"not null"`
	Score     int       `gorm:"not null;default:0"`
	CreatedAt time.Time `gorm:"not null;default:now()"`
	UpdatedAt *time.Time
}

func (FirstUser) TableName() string { return "users" }

type Post struct {
	ID        int       `gorm:"primaryKey"`
	UserID    int       `gorm:"not null;index"`
	User      *User     `json:",omitempty"`
	Title     string    `gorm:"not null"`
	Body      string    `gorm:"not null;default:''"`
	Views     int       `gorm:"not null;default:0;check:views_are_counted,views >= 0"`
	Published bool      `gorm:"not null;default:false"`
	CreatedAt time.Time `gorm:"not null;default:now()"`
	UpdatedAt *time.Time
	Tags      []Tag     `gorm:"many2many:post_tags;constraint:OnDelete:CASCADE" json:",omitempty"`
	Comments  []Comment `gorm:"constraint:OnDelete:CASCADE" json:",omitempty"`
}

type Tag struct {
	ID   int    `gorm:"primaryKey"`
	Name string `gorm:"not null;unique"`
}

type Comment struct {
	ID        int `gorm:"primaryKey"`
	PostID    int `gorm:"not null"`
	UserID    int `gorm:"not null"`
	User      *User
	Body      string    `gorm:"not null"`
	CreatedAt time.Time `gorm:"not null;default:now()"`
	UpdatedAt *time.Time
}

type Sample struct {
	ID      int              `gorm:"primaryKey;autoIncrement:false"`
	Token   *string          `gorm:"type:uuid"`
	Day     *time.Time       `gorm:"type:date"`
	At      *time.Time       `gorm:"type:timestamptz"`
	Wall    *time.Time       `gorm:"type:timestamp"`
	Price   *decimal.Decimal `gorm:"type:numeric(10,2)"`
	Ratio   *float64
	Big     *int64
	Flag    *bool
	Doc     map[string]any `gorm:"type:jsonb;serializer:json"`
	Words   pq.StringArray `gorm:"type:text[]"`
	Numbers pq.Int32Array  `gorm:"type:int[]"`
}

type Ticket struct {
	ID    int    `gorm:"primaryKey;autoIncrement:false"`
	Title string `gorm:"not null"`
	State string `gorm:"type:ticket_state;not null;default:open"`
}
