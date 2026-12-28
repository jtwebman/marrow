using Microsoft.EntityFrameworkCore.Migrations;

#nullable disable

namespace App.Migrations;

/// <inheritdoc />
public partial class _20261228043756_Second : Migration
{
    /// <inheritdoc />
    protected override void Up(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.AddColumn<string>(
            name: "bio",
            table: "users",
            type: "text",
            nullable: true);

        migrationBuilder.CreateIndex(
            name: "ix_users_name",
            table: "users",
            column: "name");
    }

    /// <inheritdoc />
    protected override void Down(MigrationBuilder migrationBuilder)
    {
        migrationBuilder.DropIndex(
            name: "ix_users_name",
            table: "users");

        migrationBuilder.DropColumn(
            name: "bio",
            table: "users");
    }
}
