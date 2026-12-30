require 'active_record'
require 'json'
require 'sequel'
require 'stringio'

HOST, PORT, USER, WORD, NAME = %w[PGHOST PGPORT PGUSER PGPASSWORD PGDATABASE].map { |k| ENV.fetch(k) }
$stdout.sync = true

def told(library, step)
  puts "#{library} | #{step} | #{yield.to_json}"
rescue StandardError => e
  puts "#{library} | #{step} | fails: #{e.message.split.join(' ')[0, 200]}"
end

class Note < ActiveRecord::Base
  self.table_name = 'notes_rails'
end

class MakeNotes < ActiveRecord::Migration[8.0]
  def change
    create_table(:notes_rails) do |t|
      t.string :body, index: { unique: true }
      t.interval :span
      t.jsonb :extra, default: {}
      t.timestamps
    end
  end
end

lib = 'ActiveRecord'
told(lib, 'connect') do
  ActiveRecord::Base.establish_connection(adapter: 'postgresql', host: HOST, port: PORT, username: USER, password: WORD, database: NAME)
  ActiveRecord::Base.connection.select_value('select 1')
end
ActiveRecord::Migration.verbose = false
told(lib, 'make a table') { MakeNotes.migrate(:up) }
told(lib, 'insert') { Note.create!(body: 'one', span: 90.minutes, extra: { a: 1 }).id }
told(lib, 'read') { Note.where(body: 'one').map { |x| [x.id, x.body, x.span.to_i, x.extra, x.created_at.year > 2000] } }
told(lib, 'list the tables') { ActiveRecord::Base.connection.tables.grep(/rails/) + ActiveRecord::Base.connection.columns('notes_rails').map { |c| [c.name, c.sql_type, c.null, c.default] } }
told(lib, 'write the schema') do
  out = StringIO.new
  ActiveRecord::SchemaDumper.dump(ActiveRecord::Base.connection_pool, out)
  out.string.lines.grep(/enable_extension|rails|t\./).map(&:strip)
end
told(lib, 'read the schema') { ActiveRecord::Schema.define { enable_extension 'pg_catalog.plpgsql'; create_table(:notes_schema, force: :cascade) { |t| t.string :body } }; Note.count }

lib = 'Sequel'
db = nil
told(lib, 'connect') do
  db = Sequel.connect(adapter: 'postgres', host: HOST, port: PORT, user: USER, password: WORD, database: NAME)
  db.get(1)
end
told(lib, 'make a table') { db.create_table(:notes_sequel) { primary_key :id; String :body, unique: true; DateTime :made, default: Sequel::CURRENT_TIMESTAMP } }
told(lib, 'insert') { db[:notes_sequel].insert(body: 'one') }
told(lib, 'read') { db[:notes_sequel].map { |x| [x[:id], x[:body], x[:made].year > 2000] } }
told(lib, 'list the tables') { [db.tables.grep(/sequel/), db.schema(:notes_sequel).map { |n, c| [n, c[:db_type], c[:allow_null], c[:default], c[:primary_key]] }, db.indexes(:notes_sequel)] }
