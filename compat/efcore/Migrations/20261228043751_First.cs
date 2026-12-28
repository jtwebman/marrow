using System;
using System.Collections.Generic;
using System.Text.Json;
using Microsoft.EntityFrameworkCore.Migrations;
using Npgsql.EntityFrameworkCore.PostgreSQL.Metadata;

#nullable disable

namespace App.Migrations;

/// <inheritdoc />
public partial class _20261228043751_First : Migration
{
    /// <inheritdoc />
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AlterDatabase()
            .Annotation("Npgsql:Enum:ticket_state", "closed,open");

        migrationBuilder.CreateTable(
            name: "samples",
            columns: table => new
            {
                id = table.Column<int>(type: "integer", nullable: false),
                token = table.Column<Guid>(type: "uuid", nullable: true),
                day = table.Column<DateOnly>(type: "date", nullable: true),
                at = table.Column<DateTime>(type: "timestamp with time zone", nullable: true),
                wall = table.Column<DateTime>(type: "timestamp without time zone", nullable: true),
                price = table.Column<decimal>(type: "numeric(10,2)", precision: 10, scale: 2, nullable: true),
                ratio = table.Column<double>(type: "double precision", nullable: true),
                big = table.Column<long>(type: "bigint", nullable: true),
                flag = table.Column<bool>(type: "boolean", nullable: true),
                doc = table.Column<JsonDocument>(type: "jsonb", nullable: true),
                words = table.Column<List<string>>(type: "text[]", nullable: true),
                numbers = table.Column<int[]>(type: "integer[]", nullable: true)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_samples", x => x.id);
            });

        migrationBuilder.CreateTable(
            name: "tags",
            columns: table => new
            {
                id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                name = table.Column<string>(type: "text", nullable: false)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_tags", x => x.id);
            });

        migrationBuilder.CreateTable(
            name: "tickets",
            columns: table => new
            {
                id = table.Column<int>(type: "integer", nullable: false),
                title = table.Column<string>(type: "text", nullable: false),
                state = table.Column<TicketState>(type: "ticket_state", nullable: false)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_tickets", x => x.id);
            });

        migrationBuilder.CreateTable(
            name: "users",
            columns: table => new
            {
                id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                email = table.Column<string>(type: "character varying(200)", maxLength: 200, nullable: false),
                name = table.Column<string>(type: "text", nullable: false),
                score = table.Column<int>(type: "integer", nullable: false, defaultValue: 0),
                created_at = table.Column<DateTime>(type: "timestamp with time zone", nullable: false, defaultValueSql: "now()"),
                updated_at = table.Column<DateTime>(type: "timestamp with time zone", nullable: true)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_users", x => x.id);
            });

        migrationBuilder.CreateTable(
            name: "posts",
            columns: table => new
            {
                id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                user_id = table.Column<int>(type: "integer", nullable: false),
                title = table.Column<string>(type: "text", nullable: false),
                body = table.Column<string>(type: "text", nullable: false),
                views = table.Column<int>(type: "integer", nullable: false),
                published = table.Column<bool>(type: "boolean", nullable: false),
                created_at = table.Column<DateTime>(type: "timestamp with time zone", nullable: false, defaultValueSql: "now()"),
                updated_at = table.Column<DateTime>(type: "timestamp with time zone", nullable: true)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_posts", x => x.id);
                table.CheckConstraint("views_are_counted", "views >= 0");
                table.ForeignKey(
                    name: "fk_posts_users_user_id",
                    column: x => x.user_id,
                    principalTable: "users",
                    principalColumn: "id",
                    onDelete: ReferentialAction.Cascade);
            });

        migrationBuilder.CreateTable(
            name: "comments",
            columns: table => new
            {
                id = table.Column<int>(type: "integer", nullable: false)
                    .Annotation("Npgsql:ValueGenerationStrategy", NpgsqlValueGenerationStrategy.IdentityByDefaultColumn),
                post_id = table.Column<int>(type: "integer", nullable: false),
                user_id = table.Column<int>(type: "integer", nullable: false),
                body = table.Column<string>(type: "text", nullable: false),
                created_at = table.Column<DateTime>(type: "timestamp with time zone", nullable: false, defaultValueSql: "now()"),
                updated_at = table.Column<DateTime>(type: "timestamp with time zone", nullable: true)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_comments", x => x.id);
                table.ForeignKey(
                    name: "fk_comments_posts_post_id",
                    column: x => x.post_id,
                    principalTable: "posts",
                    principalColumn: "id",
                    onDelete: ReferentialAction.Cascade);
                table.ForeignKey(
                    name: "fk_comments_users_user_id",
                    column: x => x.user_id,
                    principalTable: "users",
                    principalColumn: "id",
                    onDelete: ReferentialAction.Cascade);
            });

        migrationBuilder.CreateTable(
            name: "post_tags",
            columns: table => new
            {
                post_id = table.Column<int>(type: "integer", nullable: false),
                tag_id = table.Column<int>(type: "integer", nullable: false)
            },
            constraints: table =>
            {
                table.PrimaryKey("pk_post_tags", x => new { x.post_id, x.tag_id });
                table.ForeignKey(
                    name: "fk_post_tags_posts_post_id",
                    column: x => x.post_id,
                    principalTable: "posts",
                    principalColumn: "id",
                    onDelete: ReferentialAction.Cascade);
                table.ForeignKey(
                    name: "fk_post_tags_tags_tag_id",
                    column: x => x.tag_id,
                    principalTable: "tags",
                    principalColumn: "id",
                    onDelete: ReferentialAction.Cascade);
            });

        migrationBuilder.CreateIndex(
            name: "ix_comments_post_id",
            table: "comments",
            column: "post_id");

        migrationBuilder.CreateIndex(
            name: "ix_comments_user_id",
            table: "comments",
            column: "user_id");

        migrationBuilder.CreateIndex(
            name: "ix_post_tags_tag_id",
            table: "post_tags",
            column: "tag_id");

        migrationBuilder.CreateIndex(
            name: "ix_posts_user_id",
            table: "posts",
            column: "user_id");

        migrationBuilder.CreateIndex(
            name: "ix_tags_name",
            table: "tags",
            column: "name",
            unique: true);

        migrationBuilder.CreateIndex(
            name: "ix_users_email",
            table: "users",
            column: "email",
            unique: true);
    }

    /// <inheritdoc />
    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropTable(
            name: "comments");

        migrationBuilder.DropTable(
            name: "post_tags");

        migrationBuilder.DropTable(
            name: "samples");

        migrationBuilder.DropTable(
            name: "tickets");

        migrationBuilder.DropTable(
            name: "posts");

        migrationBuilder.DropTable(
            name: "tags");

        migrationBuilder.DropTable(
            name: "users");

        migrationBuilder.AlterDatabase()
            .OldAnnotation("Npgsql:Enum:ticket_state", "closed,open");
    }
}
