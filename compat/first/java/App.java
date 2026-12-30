import java.nio.file.*;
import java.sql.*;
import java.util.*;
import java.util.concurrent.Callable;

public class App {
    static final String URL = "jdbc:postgresql://" + System.getenv("PGHOST") + ":" + System.getenv("PGPORT") + "/" + System.getenv("PGDATABASE");
    static final String USER = System.getenv("PGUSER"), WORD = System.getenv("PGPASSWORD");

    /** Liquibase tells what it does on `System.out`. */
    static final java.io.PrintStream OUT = System.out;

    static void told(String library, String step, Callable<Object> run) {
        try {
            OUT.println(library + " | " + step + " | " + run.call());
        } catch (Throwable e) {
            Throwable t = e;
            while (t.getCause() != null) t = t.getCause();
            String m = (e + " / " + t.getMessage()).replaceAll("\\s+", " ");
            OUT.println(library + " | " + step + " | fails: " + m.substring(0, Math.min(400, m.length())));
        }
    }

    static List<List<Object>> all(ResultSet r, int... columns) throws SQLException {
        List<List<Object>> out = new ArrayList<>();
        while (r.next()) {
            List<Object> row = new ArrayList<>();
            for (int c : columns) row.add(r.getObject(c));
            out.add(row);
        }
        return out;
    }

    static void jdbc() {
        Connection[] held = new Connection[1];
        told("pgjdbc", "connect", () -> {
            held[0] = DriverManager.getConnection(URL, USER, WORD);
            return held[0].isValid(5);
        });
        if (held[0] == null) return;
        Connection c = held[0];
        told("pgjdbc", "make a table", () -> c.createStatement().executeUpdate("create table notes_jdbc (id serial primary key, body varchar(80) unique, made timestamptz default now(), span interval)"));
        told("pgjdbc", "insert", () -> {
            var s = c.prepareStatement("insert into notes_jdbc (body, span) values (?, ?)", Statement.RETURN_GENERATED_KEYS);
            s.setString(1, "one");
            s.setObject(2, new org.postgresql.util.PGInterval("1 day 02:03:04"));
            s.executeUpdate();
            return all(s.getGeneratedKeys(), 1);
        });
        told("pgjdbc", "read", () -> {
            var s = c.prepareStatement("select id, body, span from notes_jdbc where body = ?");
            List<Object> seen = new ArrayList<>();
            for (int i = 0; i < 7; i++) {
                s.setString(1, "one");
                seen.add(all(s.executeQuery(), 1, 2, 3));
            }
            return new HashSet<>(seen);
        });
        told("pgjdbc", "list the tables", () -> {
            DatabaseMetaData m = c.getMetaData();
            return List.of(all(m.getTables(null, null, "notes_jdbc", new String[] {"TABLE"}), 2, 3, 4), all(m.getColumns(null, null, "notes_jdbc", null), 4, 5, 6, 7, 11, 13), all(m.getPrimaryKeys(null, "public", "notes_jdbc"), 4, 6),
                all(m.getIndexInfo(null, "public", "notes_jdbc", false, true), 4, 6, 9), all(m.getSchemas(), 1).contains(List.of("public")), m.getDatabaseMajorVersion());
        });
        told("pgjdbc", "a transaction", () -> {
            c.setAutoCommit(false);
            c.setReadOnly(true);
            c.setTransactionIsolation(Connection.TRANSACTION_REPEATABLE_READ);
            var r = all(c.createStatement().executeQuery("select count(*) from notes_jdbc"), 1);
            c.rollback();
            c.close();
            return r;
        });
        told("HikariCP", "connect", () -> {
            try (var pool = new com.zaxxer.hikari.HikariDataSource()) {
                pool.setJdbcUrl(URL);
                pool.setUsername(USER);
                pool.setPassword(WORD);
                try (var x = pool.getConnection()) { return x.isValid(5); }
            }
        });
    }

    /** What DBeaver asks as its tree is opened, which it does through this driver. From its PostgreSchema.java and others (Apache-2.0). */
    static void dbeaver() throws SQLException {
        Map<String, String> questions = new LinkedHashMap<>();
        questions.put("the database", "SELECT db.oid,db.* FROM pg_catalog.pg_database db WHERE datname='app'");
        questions.put("the search path", "SHOW search_path");
        questions.put("who and where", "SELECT current_schema(),session_user");
        questions.put("a setting", "select * from pg_catalog.pg_settings where name='standard_conforming_strings'");
        questions.put("the users", "SELECT a.oid,a.*,pd.description FROM pg_catalog.pg_roles a LEFT JOIN pg_catalog.pg_shdescription pd ON a.oid = pd.objoid WHERE rolname = 'postgres' ORDER BY a.rolname");
        questions.put("the schemas", "SELECT n.oid,n.*,d.description FROM pg_catalog.pg_namespace n LEFT OUTER JOIN pg_catalog.pg_description d ON d.objoid=n.oid AND d.objsubid=0 AND d.classoid='pg_namespace'::regclass WHERE nspname = 'public' ORDER BY nspname");
        questions.put("the types", "SELECT t.oid,t.*,c.relkind,format_type(nullif(t.typbasetype, 0), t.typtypmod) as base_type_name, d.description FROM pg_catalog.pg_type t LEFT OUTER JOIN pg_catalog.pg_type et ON et.oid=t.typelem LEFT OUTER JOIN pg_catalog.pg_class c ON c.oid=t.typrelid LEFT OUTER JOIN pg_catalog.pg_description d ON t.oid=d.objoid WHERE t.typname IS NOT NULL AND (c.relkind IS NULL OR c.relkind = 'c') AND (et.typcategory IS NULL OR et.typcategory <> 'C') AND t.typnamespace='public'::regnamespace::oid::bigint");
        questions.put("the tables", "SELECT c.oid,c.*,d.description,pg_catalog.pg_get_expr(c.relpartbound, c.oid) as partition_expr,  pg_catalog.pg_get_partkeydef(c.oid) as partition_key FROM pg_catalog.pg_class c LEFT OUTER JOIN pg_catalog.pg_description d ON d.objoid=c.oid AND d.objsubid=0 AND d.classoid='pg_class'::regclass WHERE c.relnamespace='public'::regnamespace::oid::bigint AND c.relkind not in ('i','I','c') AND relname='notes_jdbc'");
        questions.put("the columns", "SELECT c.relname,a.*,pg_catalog.pg_get_expr(ad.adbin, ad.adrelid, true) as def_value,dsc.description,dep.objid FROM pg_catalog.pg_attribute a INNER JOIN pg_catalog.pg_class c ON (a.attrelid=c.oid) LEFT OUTER JOIN pg_catalog.pg_attrdef ad ON (a.attrelid=ad.adrelid AND a.attnum = ad.adnum) LEFT OUTER JOIN pg_catalog.pg_description dsc ON (c.oid=dsc.objoid AND a.attnum = dsc.objsubid) LEFT OUTER JOIN pg_depend dep on dep.refobjid = a.attrelid AND dep.deptype = 'i' and dep.refobjsubid = a.attnum and dep.classid = dep.refclassid WHERE NOT a.attisdropped AND c.relkind not in ('i','I','c') AND c.oid='notes_jdbc'::regclass::oid::bigint ORDER BY a.attnum");
        questions.put("the constraints", "SELECT c.oid,c.*,t.relname as tabrelname,rt.relnamespace as refnamespace,d.description, case when c.contype='c' then \"substring\"(pg_get_constraintdef(c.oid), 7) else null end consrc_copy FROM pg_catalog.pg_constraint c INNER JOIN pg_catalog.pg_class t ON t.oid=c.conrelid LEFT OUTER JOIN pg_catalog.pg_class rt ON rt.oid=c.confrelid LEFT OUTER JOIN pg_catalog.pg_description d ON d.objoid=c.oid AND d.objsubid=0 AND d.classoid='pg_constraint'::regclass WHERE c.conrelid='notes_jdbc'::regclass::oid::bigint ORDER BY c.oid");
        questions.put("the indexes", "SELECT i.*,i.indkey as keys,c.relname,c.relnamespace,c.relam,c.reltablespace,tc.relname as tabrelname,dsc.description,pg_catalog.pg_get_expr(i.indpred, i.indrelid) as pred_expr,pg_catalog.pg_get_expr(i.indexprs, i.indrelid, true) as expr,pg_catalog.pg_relation_size(i.indexrelid) as index_rel_size,pg_catalog.pg_stat_get_numscans(i.indexrelid) as index_num_scans FROM pg_catalog.pg_index i INNER JOIN pg_catalog.pg_class c ON c.oid=i.indexrelid INNER JOIN pg_catalog.pg_class tc ON tc.oid=i.indrelid LEFT OUTER JOIN pg_catalog.pg_description dsc ON i.indexrelid=dsc.objoid WHERE i.indrelid='notes_jdbc'::regclass::oid::bigint ORDER BY tabrelname, c.relname");
        questions.put("the sizes", "select c.oid,pg_catalog.pg_total_relation_size(c.oid) > 0 as total_rel_size,pg_catalog.pg_relation_size(c.oid) > 0 as rel_size FROM pg_class c WHERE c.relnamespace='public'::regnamespace::oid::bigint AND relname='notes_jdbc'");
        questions.put("the functions", "SELECT p.oid as poid,p.*,pg_catalog.pg_get_expr(p.proargdefaults, 0) as arg_defaults,d.description FROM pg_catalog.pg_proc p LEFT OUTER JOIN pg_catalog.pg_description d ON d.objoid=p.oid WHERE p.pronamespace='public'::regnamespace::oid::bigint ORDER BY p.proname");
        questions.put("the languages", "SELECT l.oid,l.* FROM pg_catalog.pg_language l WHERE lanname = 'sql' ORDER BY l.oid");
        questions.put("the extensions", "SELECT e.oid,e.*, n.nspname FROM pg_catalog.pg_extension e JOIN pg_catalog.pg_namespace n ON n.oid = e.extnamespace ORDER BY e.oid");
        try (Connection c = DriverManager.getConnection(URL, USER, WORD)) {
            for (var q : questions.entrySet()) told("DBeaver", q.getKey(), () -> {
                ResultSet r = c.prepareStatement(q.getValue()).executeQuery();
                int rows = 0, given = r.getMetaData().getColumnCount();
                StringBuilder names = new StringBuilder();
                for (int i = 1; i <= given; i++) names.append(' ').append(r.getMetaData().getColumnName(i));
                while (r.next()) rows++;
                return rows + " rows of" + names;
            });
        }
    }

    static org.hibernate.SessionFactory factory(String tables) {
        return new org.hibernate.cfg.Configuration().addAnnotatedClass(Note.class).setProperty("hibernate.connection.url", URL).setProperty("hibernate.connection.username", USER)
            .setProperty("hibernate.connection.password", WORD).setProperty("hibernate.hbm2ddl.auto", tables).setProperty("hibernate.hbm2ddl.halt_on_error", "true").buildSessionFactory();
    }

    static void hibernate() {
        String lib = "Hibernate";
        org.hibernate.SessionFactory[] held = new org.hibernate.SessionFactory[1];
        told(lib, "connect and make a table", () -> {
            held[0] = factory("update");
            return "ok";
        });
        if (held[0] == null) return;
        told(lib, "insert", () -> held[0].fromTransaction(s -> {
            Note n = new Note();
            n.body = "one";
            s.persist(n);
            s.flush();
            return n.id;
        }));
        told(lib, "read", () -> held[0].fromTransaction(s -> s.createSelectionQuery("from Note where body like 'o%'", Note.class).getResultList().stream().map(n -> n.id + " " + n.body + " " + n.made.isAfter(Instant2000.AT)).toList()));
        told(lib, "list the tables", () -> {
            held[0].close();
            factory("validate").close();
            return "ok";
        });
    }

    static class Instant2000 { static final java.time.Instant AT = java.time.Instant.parse("2000-01-01T00:00:00Z"); }

    static void migrations() throws Exception {
        Path folder = Files.createTempDirectory("sql");
        Files.writeString(folder.resolve("V1__one.sql"), "create table notes_flyway (id int primary key)");
        Files.writeString(folder.resolve("V2__two.sql"), "alter table notes_flyway add column body text");
        told("Flyway", "migrate", () -> {
            var f = org.flywaydb.core.Flyway.configure().dataSource(URL, USER, WORD).locations("filesystem:" + folder).baselineOnMigrate(true).baselineVersion("0").load();
            f.migrate();
            f.validate();
            return Arrays.stream(f.info().applied()).map(x -> x.getVersion() + " " + x.getState()).toList();
        });
        Files.writeString(folder.resolve("changes.sql"), "--liquibase formatted sql\n--changeset me:1\ncreate table notes_liquibase (id int primary key);\n--changeset me:2\nalter table notes_liquibase add column body text;\n");
        told("Liquibase", "migrate", () -> {
            try (Connection c = DriverManager.getConnection(URL, USER, WORD)) {
                var db = liquibase.database.DatabaseFactory.getInstance().findCorrectDatabaseImplementation(new liquibase.database.jvm.JdbcConnection(c));
                var l = new liquibase.Liquibase("changes.sql", new liquibase.resource.DirectoryResourceAccessor(folder), db);
                l.update(new liquibase.Contexts());
                return l.listUnrunChangeSets(new liquibase.Contexts(), new liquibase.LabelExpression()).size();
            }
        });
    }

    public static void main(String[] args) throws Exception {
        System.setOut(System.err);
        java.util.logging.LogManager.getLogManager().reset();
        jdbc();
        dbeaver();
        hibernate();
        migrations();
        System.exit(0);
    }
}
