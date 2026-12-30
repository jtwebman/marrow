mod app;
mod schema;
#[path = "../../shared/steps.rs"]
mod steps;

use steps::{Any, tool};

pub fn code(e: &Any) -> Option<String> {
    // Diesel gives kinds of errors, not their SQLSTATE.
    use diesel::result::{DatabaseErrorKind as Kind, Error};
    match e.downcast_ref::<Error>()? {
        Error::DatabaseError(kind, _) => Some(match kind {
            Kind::UniqueViolation => "23505".into(),
            Kind::ForeignKeyViolation => "23503".into(),
            Kind::NotNullViolation => "23502".into(),
            Kind::CheckViolation => "23514".into(),
            Kind::SerializationFailure => "40001".into(),
            Kind::ReadOnlyTransaction => "25006".into(),
            other => format!("{other:?}"),
        }),
        other => Some(format!("{other:?}")),
    }
}

pub fn step(name: &str, work: impl FnOnce() -> Result<Vec<String>, Any>) {
    steps::begin(name);
    steps::end(name, work(), code);
}

fn migrate() {
    step("migrate", || tool("diesel", &["migration", "run", "--migration-dir", "first"]).map(|_| vec![]));
    step("change a table", || tool("diesel", &["migration", "run"]).map(|_| vec![]));
}

/// In a database that had migrations before. Diesel's own first one isn't run there.
fn setup() {
    step("setup of a new project", || {
        std::fs::create_dir_all("/tmp/new/migrations")?;
        tool("diesel", &["setup", "--migration-dir", "/tmp/new/migrations"]).map(|_| vec![])
    });
}

/// As the guide does it, in an empty database: without a folder, `diesel setup` makes one, with a migration that makes two
/// functions in PL/pgSQL. It isn't run if the database has migrations already.
fn setup_as_in_the_guide() {
    step("setup as in the guide", || {
        std::fs::create_dir_all("/tmp/guide/src")?;
        std::fs::write("/tmp/guide/Cargo.toml", "[package]\nname = \"guide\"\nversion = \"0.1.0\"\n")?;
        tool("sh", &["-c", "cd /tmp/guide && DATABASE_URL=$SECOND_URL diesel setup"]).map(|_| vec![])
    });
}

/// What the `diesel` tool asks about the tables.
fn schema() {
    migrate();
    step("migration run again", || tool("diesel", &["migration", "run"]).map(|_| vec![]));
    step("migration list", || Ok(tool("diesel", &["migration", "list"])?.lines().map(String::from).collect()));
    step("migration redo", || tool("diesel", &["migration", "redo", "--all"]).map(|_| vec![]));
    step("print-schema", || Ok(tool("diesel", &["print-schema"])?.lines().map(String::from).collect()));
    step("print-schema with everything", || {
        Ok(tool("diesel", &["print-schema", "--with-docs", "--column-sorting", "name", "--include-views"])?.lines().map(String::from).collect())
    });
    step("migration generate from the schema", || {
        tool("diesel", &["migration", "generate", "--diff-schema", "another"])?;
        let made = std::fs::read_dir("migrations")?.filter_map(|d| d.ok()).map(|d| d.path()).find(|p| p.to_string_lossy().ends_with("_another")).ok_or("no migration")?;
        let mut found = vec![];
        for name in ["up.sql", "down.sql"] {
            found.extend(std::fs::read_to_string(made.join(name))?.lines().map(String::from));
        }
        Ok(found)
    });
    setup();
    setup_as_in_the_guide();
}

fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("migrate") => {
            migrate();
            setup();
        }
        Some("app") => app::run(),
        Some("schema") => schema(),
        _ => {}
    }
}
