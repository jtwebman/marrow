-- Our own queries for Postgres's system views, over the system tables that Marrow has. Each stands under the view's name, and
-- gives the view's columns in order. Their names and types come from stock: scripts/system-tables.sh views puts them together
-- and writes stock_views.blood. Those without a query have no rows, because Marrow has nothing that they could show.

-- pg_catalog.pg_available_extension_versions
select 'plpgsql', '1.0', true, true, true, false, 'pg_catalog', null, '$system', 'PL/pgSQL procedural language'

-- pg_catalog.pg_available_extensions
select 'plpgsql', '1.0', '1.0', '$system', 'PL/pgSQL procedural language'

-- pg_catalog.pg_group
select rolname, oid, array(select m.member from pg_auth_members m where m.roleid = g.oid)
from pg_authid g where not rolcanlogin

-- pg_catalog.pg_indexes
select n.nspname, c.relname, i.relname, null, pg_get_indexdef(i.oid)
from pg_index x join pg_class c on c.oid = x.indrelid join pg_class i on i.oid = x.indexrelid join pg_namespace n on n.oid = c.relnamespace

-- pg_catalog.pg_matviews

-- pg_catalog.pg_policies
select n.nspname, c.relname, p.polname, case when p.polpermissive then 'PERMISSIVE' else 'RESTRICTIVE' end
    , case when 0 = any (p.polroles) then array['public'] else array(select r.rolname::text from pg_authid r where r.oid = any (p.polroles) order by r.rolname) end
    , case p.polcmd when 'r' then 'SELECT' when 'a' then 'INSERT' when 'w' then 'UPDATE' when 'd' then 'DELETE' else 'ALL' end
    , pg_get_expr(p.polqual, p.polrelid), pg_get_expr(p.polwithcheck, p.polrelid)
from pg_policy p join pg_class c on c.oid = p.polrelid join pg_namespace n on n.oid = c.relnamespace

-- pg_catalog.pg_prepared_xacts

-- pg_catalog.pg_publication_tables

-- pg_catalog.pg_roles
select rolname, rolsuper, rolinherit, rolcreaterole, rolcreatedb, rolcanlogin, rolreplication, rolconnlimit, '********', rolvaliduntil, rolbypassrls, null, oid
from pg_authid

-- pg_catalog.pg_sequences
select n.nspname, c.relname, r.rolname, s.seqtypid::regtype, s.seqstart, s.seqmin, s.seqmax, s.seqincrement, s.seqcycle, s.seqcache, pg_sequence_last_value(c.oid)
from pg_sequence s join pg_class c on c.oid = s.seqrelid join pg_namespace n on n.oid = c.relnamespace join pg_authid r on r.oid = c.relowner

-- pg_catalog.pg_shadow
select rolname, oid, rolcreatedb, rolsuper, rolreplication, rolbypassrls, rolpassword, rolvaliduntil, null
from pg_authid where rolcanlogin

-- pg_catalog.pg_seclabels

-- pg_catalog.pg_settings
select * from pg_show_all_settings()

-- pg_catalog.pg_stat_all_indexes
select c.oid, i.oid, n.nspname, c.relname, i.relname, 0, null, 0, 0, null
from pg_index x join pg_class c on c.oid = x.indrelid join pg_class i on i.oid = x.indexrelid join pg_namespace n on n.oid = c.relnamespace

-- pg_catalog.pg_stat_all_tables
select c.oid, n.nspname, c.relname, 0, null, 0, case when c.relhasindex then 0 end, null, case when c.relhasindex then 0 end, 0, 0, 0, 0, 0, 0, 0, 0, 0, null, null, null, null, 0, 0, 0, 0, 0, 0, 0, 0, null
from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind in ('r', 't', 'm', 'p')

-- pg_catalog.pg_stat_user_indexes
select * from pg_stat_all_indexes where schemaname not in ('pg_catalog', 'information_schema') and schemaname not like 'pg_toast%'

-- pg_catalog.pg_stat_user_tables
select * from pg_stat_all_tables where schemaname not in ('pg_catalog', 'information_schema') and schemaname not like 'pg_toast%'

-- pg_catalog.pg_statio_all_indexes
select c.oid, i.oid, n.nspname, c.relname, i.relname, 0, 0, null
from pg_index x join pg_class c on c.oid = x.indrelid join pg_class i on i.oid = x.indexrelid join pg_namespace n on n.oid = c.relnamespace

-- pg_catalog.pg_statio_all_tables
select c.oid, n.nspname, c.relname, 0, 0, case when c.relhasindex then 0 end, case when c.relhasindex then 0 end
    , case when c.reltoastrelid <> 0 then 0 end, case when c.reltoastrelid <> 0 then 0 end, case when c.reltoastrelid <> 0 then 0 end, case when c.reltoastrelid <> 0 then 0 end, null
from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind in ('r', 't', 'm')

-- pg_catalog.pg_statio_user_indexes
select * from pg_statio_all_indexes where schemaname not in ('pg_catalog', 'information_schema') and schemaname not like 'pg_toast%'

-- pg_catalog.pg_statio_user_tables
select * from pg_statio_all_tables where schemaname not in ('pg_catalog', 'information_schema') and schemaname not like 'pg_toast%'

-- pg_catalog.pg_tables
select n.nspname, c.relname, r.rolname, null, c.relhasindex, c.relhasrules, c.relhastriggers, c.relrowsecurity
from pg_class c join pg_namespace n on n.oid = c.relnamespace join pg_authid r on r.oid = c.relowner where c.relkind in ('r', 'p')

-- pg_catalog.pg_user
select rolname, oid, rolcreatedb, rolsuper, rolreplication, rolbypassrls, '********', rolvaliduntil, null
from pg_authid where rolcanlogin

-- pg_catalog.pg_user_mappings

-- pg_catalog.pg_views
select n.nspname, c.relname, r.rolname, pg_get_viewdef(c.oid)
from pg_class c join pg_namespace n on n.oid = c.relnamespace join pg_authid r on r.oid = c.relowner where c.relkind = 'v'

-- information_schema.applicable_roles
select a.rolname, b.rolname, case when m.admin_option then 'YES' else 'NO' end
from (select distinct member, roleid, admin_option from pg_auth_members) m
    join pg_authid a on a.oid = m.member join pg_authid b on b.oid = m.roleid
where pg_has_role(a.oid, 'USAGE')

-- information_schema.attributes

-- information_schema.check_constraints
select current_database(), n.nspname, k.conname, case k.contype when 'c' then pg_get_expr(k.conbin, k.conrelid) else coalesce(a.attname::text, 'VALUE') || ' IS NOT NULL' end
from pg_constraint k join pg_namespace n on n.oid = k.connamespace left join pg_class c on c.oid = k.conrelid left join pg_type t on t.oid = k.contypid
    left join pg_attribute a on a.attrelid = k.conrelid and a.attnum = k.conkey[1]
where k.contype in ('c', 'n') and pg_has_role(coalesce(c.relowner, t.typowner), 'USAGE')

-- information_schema.collations
select current_database(), n.nspname, c.collname, 'NO PAD'
from pg_collation c join pg_namespace n on n.oid = c.collnamespace where c.collencoding in (-1, 6)

-- information_schema.column_domain_usage
select current_database(), tn.nspname, t.typname, current_database(), n.nspname, c.relname, a.attname
from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace
    join pg_type t on t.oid = a.atttypid join pg_namespace tn on tn.oid = t.typnamespace
where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'v', 'f', 'p') and t.typtype = 'd' and pg_has_role(t.typowner, 'USAGE')

-- information_schema.column_privileges
select distinct g.rolname, coalesce(t.rolname, 'PUBLIC'), current_database(), c.nspname, c.relname, a.attname, p.name
    , case when substr(x.may, strpos(x.may, p.letter) + 1, 1) = '*' or pg_has_role(t.oid, c.relowner, 'USAGE') then 'YES' else 'NO' end
from (select c.oid, 0 as place, n.nspname, c.relname, c.relowner, i.item
        from pg_class c join pg_namespace n on n.oid = c.relnamespace join pg_authid o on o.oid = c.relowner
            cross join lateral unnest(coalesce(c.relacl::text[], array['"' || replace(o.rolname, '"', '""') || '"=arwdDxt/"' || replace(o.rolname, '"', '""') || '"'])) i (item)
        where c.relkind in ('r', 'v', 'f', 'p')
        union all
        select c.oid, a.attnum, n.nspname, c.relname, c.relowner, i.item
        from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace cross join lateral unnest(a.attacl::text[]) i (item)
        where c.relkind in ('r', 'v', 'f', 'p') and a.attacl is not null) c
    cross join lateral (select regexp_match(c.item, '^("(?:[^"]|"")*"|[^"=]*)=([a-zA-Z*]*)/(.*)$') as m) y
    cross join lateral (select case when m[1] like '"%' then replace(substr(m[1], 2, length(m[1]) - 2), '""', '"') else m[1] end as has
        , case when m[3] like '"%' then replace(substr(m[3], 2, length(m[3]) - 2), '""', '"') else m[3] end as gave, m[2] as may) x
    cross join (values ('INSERT', 'a'), ('SELECT', 'r'), ('UPDATE', 'w'), ('REFERENCES', 'x')) p (name, letter)
    join pg_authid g on g.rolname = x.gave left join pg_authid t on t.rolname = x.has
    join pg_attribute a on a.attrelid = c.oid and a.attnum > 0 and not a.attisdropped and (c.place = 0 or a.attnum = c.place)
where strpos(x.may, p.letter) > 0 and (pg_has_role(g.oid, 'USAGE') or t.oid is null or pg_has_role(t.oid, 'USAGE'))

-- information_schema.column_udt_usage
select current_database(), bn.nspname, b.typname, current_database(), n.nspname, c.relname, a.attname
from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace join pg_type t on t.oid = a.atttypid
    join pg_type b on b.oid = case t.typtype when 'd' then t.typbasetype else t.oid end join pg_namespace bn on bn.oid = b.typnamespace
where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'v', 'f', 'p') and pg_has_role(b.typowner, 'USAGE')

-- information_schema.columns
select current_database(), n.nspname, c.relname, a.attname, a.attnum
    , case when a.attgenerated = '' then pg_get_expr(d.adbin, d.adrelid) end
    , case when a.attnotnull or t.typnotnull then 'NO' else 'YES' end
    , case when b.typelem <> 0 and b.typlen = -1 then 'ARRAY' when b.typnamespace = 11 then format_type(b.oid, null) else 'USER-DEFINED' end
    , case when b.oid in (1042, 1043) and greatest(a.atttypmod, t.typtypmod) <> -1 then greatest(a.atttypmod, t.typtypmod) - 4 when b.oid in (1560, 1562) and greatest(a.atttypmod, t.typtypmod) <> -1 then greatest(a.atttypmod, t.typtypmod) end
    , case when b.oid in (25, 1042, 1043) then case when greatest(a.atttypmod, t.typtypmod) = -1 or b.oid = 25 then 1073741824 else (greatest(a.atttypmod, t.typtypmod) - 4) * 4 end end
    , case b.oid when 21 then 16 when 23 then 32 when 20 then 64 when 700 then 24 when 701 then 53
        when 1700 then case when greatest(a.atttypmod, t.typtypmod) <> -1 then ((greatest(a.atttypmod, t.typtypmod) - 4) >> 16) & 65535 end end
    , case when b.oid in (20, 21, 23, 700, 701) then 2 when b.oid = 1700 then 10 end
    , case when b.oid in (20, 21, 23) then 0 when b.oid = 1700 and greatest(a.atttypmod, t.typtypmod) <> -1 then (greatest(a.atttypmod, t.typtypmod) - 4) & 65535 end
    , case when b.oid = 1082 then 0 when b.oid in (1083, 1114, 1184, 1266) then case when greatest(a.atttypmod, t.typtypmod) < 0 then 6 else greatest(a.atttypmod, t.typtypmod) end
        when b.oid = 1186 then case when greatest(a.atttypmod, t.typtypmod) < 0 or greatest(a.atttypmod, t.typtypmod) & 65535 = 65535 then 6 else greatest(a.atttypmod, t.typtypmod) & 65535 end end
    , case when b.oid = 1186 and format_type(b.oid, greatest(a.atttypmod, t.typtypmod)) like 'interval %' then upper(substr(format_type(b.oid, greatest(a.atttypmod, t.typtypmod)), 10)) end
    , null, null, null, null
    , case when k.nspname is not null then current_database() end, k.nspname, k.collname
    , case t.typtype when 'd' then current_database() end, case t.typtype when 'd' then tn.nspname end, case t.typtype when 'd' then t.typname end
    , current_database(), bn.nspname, b.typname
    , null, null, null, null
    , a.attnum, 'NO'
    , case when a.attidentity in ('a', 'd') then 'YES' else 'NO' end
    , case a.attidentity when 'a' then 'ALWAYS' when 'd' then 'BY DEFAULT' end
    , s.seqstart, s.seqincrement, s.seqmax, s.seqmin, case when s.seqcycle then 'YES' else 'NO' end
    , case when a.attgenerated <> '' then 'ALWAYS' else 'NEVER' end
    , case when a.attgenerated <> '' then pg_get_expr(d.adbin, d.adrelid) end
    , case when c.relkind in ('r', 'p') or c.relkind in ('v', 'f') and pg_column_is_updatable(c.oid, a.attnum, false) then 'YES' else 'NO' end
from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace
    join pg_type t on t.oid = a.atttypid join pg_namespace tn on tn.oid = t.typnamespace
    join pg_type b on b.oid = case t.typtype when 'd' then t.typbasetype else t.oid end join pg_namespace bn on bn.oid = b.typnamespace
    left join pg_attrdef d on d.adrelid = a.attrelid and d.adnum = a.attnum
    left join (select o.oid, o.collname, m.nspname from pg_collation o join pg_namespace m on m.oid = o.collnamespace where m.nspname <> 'pg_catalog' or o.collname <> 'default') k
        on k.oid = a.attcollation
    left join (select q.*, p.refobjid, p.refobjsubid from pg_depend p join pg_sequence q on q.seqrelid = p.objid
            where p.classid = 1259 and p.refclassid = 1259 and p.deptype = 'i') s
        on s.refobjid = a.attrelid and s.refobjsubid = a.attnum
where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'v', 'f', 'p')
    and (pg_has_role(c.relowner, 'USAGE') or has_column_privilege(c.oid, a.attnum, 'SELECT, INSERT, UPDATE, REFERENCES'))

-- information_schema.constraint_column_usage
select current_database(), n.nspname, c.relname, a.attname, current_database(), m.nspname, k.conname
from pg_constraint k join pg_namespace m on m.oid = k.connamespace
    join pg_class c on c.oid = case k.contype when 'f' then k.confrelid else k.conrelid end join pg_namespace n on n.oid = c.relnamespace
    join pg_attribute a on a.attrelid = c.oid and a.attnum = any (case k.contype when 'f' then k.confkey else k.conkey end)
where k.contype in ('c', 'n', 'p', 'u', 'f') and c.relkind in ('r', 'p') and not a.attisdropped
    and pg_has_role(c.relowner, 'USAGE')

-- information_schema.constraint_table_usage
select current_database(), n.nspname, c.relname, current_database(), m.nspname, k.conname
from pg_constraint k join pg_namespace m on m.oid = k.connamespace
    join pg_class c on c.oid = case k.contype when 'f' then k.confrelid else k.conrelid end join pg_namespace n on n.oid = c.relnamespace
where k.contype in ('p', 'u', 'f') and c.relkind in ('r', 'p')
    and pg_has_role(c.relowner, 'USAGE')

-- information_schema.domain_constraints
select current_database(), m.nspname, k.conname, current_database(), n.nspname, t.typname
    , case when k.condeferrable then 'YES' else 'NO' end, case when k.condeferred then 'YES' else 'NO' end
from pg_constraint k join pg_namespace m on m.oid = k.connamespace join pg_type t on t.oid = k.contypid join pg_namespace n on n.oid = t.typnamespace
where (pg_has_role(t.typowner, 'USAGE') or has_type_privilege(t.oid, 'USAGE'))

-- information_schema.domain_udt_usage
select current_database(), bn.nspname, b.typname, current_database(), n.nspname, t.typname
from pg_type t join pg_namespace n on n.oid = t.typnamespace join pg_type b on b.oid = t.typbasetype join pg_namespace bn on bn.oid = b.typnamespace
where t.typtype = 'd' and pg_has_role(b.typowner, 'USAGE')

-- information_schema.domains
select current_database(), n.nspname, t.typname
    , case when t.typelem <> 0 and t.typlen = -1 then 'ARRAY' when b.typnamespace = 11 then format_type(b.oid, null) else 'USER-DEFINED' end
    , case when b.oid in (1042, 1043) and t.typtypmod <> -1 then t.typtypmod - 4 when b.oid in (1560, 1562) and t.typtypmod <> -1 then t.typtypmod end
    , case when b.oid in (25, 1042, 1043) then case when t.typtypmod = -1 or b.oid = 25 then 1073741824 else (t.typtypmod - 4) * 4 end end
    , null, null, null
    , case when k.nspname is not null then current_database() end, k.nspname, k.collname
    , case b.oid when 21 then 16 when 23 then 32 when 20 then 64 when 700 then 24 when 701 then 53
        when 1700 then case when t.typtypmod <> -1 then ((t.typtypmod - 4) >> 16) & 65535 end end
    , case when b.oid in (20, 21, 23, 700, 701) then 2 when b.oid = 1700 then 10 end
    , case when b.oid in (20, 21, 23) then 0 when b.oid = 1700 and t.typtypmod <> -1 then (t.typtypmod - 4) & 65535 end
    , case when b.oid = 1082 then 0 when b.oid in (1083, 1114, 1184, 1266) then case when t.typtypmod < 0 then 6 else t.typtypmod end
        when b.oid = 1186 then case when t.typtypmod < 0 or t.typtypmod & 65535 = 65535 then 6 else t.typtypmod & 65535 end end
    , case when b.oid = 1186 and format_type(b.oid, t.typtypmod) like 'interval %' then upper(substr(format_type(b.oid, t.typtypmod), 10)) end
    , null, t.typdefault, current_database(), bn.nspname, b.typname
    , null, null, null, null, 1
from pg_type t join pg_namespace n on n.oid = t.typnamespace join pg_type b on b.oid = t.typbasetype join pg_namespace bn on bn.oid = b.typnamespace
    left join (select o.oid, o.collname, m.nspname from pg_collation o join pg_namespace m on m.oid = o.collnamespace where m.nspname <> 'pg_catalog' or o.collname <> 'default') k
        on k.oid = t.typcollation
where t.typtype = 'd' and (pg_has_role(t.typowner, 'USAGE') or has_type_privilege(t.oid, 'USAGE'))

-- information_schema.element_types
select current_database(), n.nspname, c.relname, 'TABLE', a.attnum
    , case when e.typnamespace = 11 then format_type(e.oid, null) else 'USER-DEFINED' end
    , null, null, null, null, null
    , case when k.nspname is not null then current_database() end, k.nspname, k.collname
    , null, null, null, null, null, null
    , current_database(), en.nspname, e.typname, null, null, null, null, 'a' || a.attnum
from pg_attribute a join pg_class c on c.oid = a.attrelid join pg_namespace n on n.oid = c.relnamespace
    join pg_type t on t.oid = a.atttypid join pg_type e on e.oid = t.typelem join pg_namespace en on en.oid = e.typnamespace
    left join (select o.oid, o.collname, m.nspname from pg_collation o join pg_namespace m on m.oid = o.collnamespace where m.nspname <> 'pg_catalog' or o.collname <> 'default') k
        on k.oid = a.attcollation
where a.attnum > 0 and not a.attisdropped and c.relkind in ('r', 'v', 'f', 'p') and t.typlen = -1
union all
select current_database(), n.nspname, d.typname, 'DOMAIN', 1
    , case when e.typnamespace = 11 then format_type(e.oid, null) else 'USER-DEFINED' end
    , null, null, null, null, null
    , case when k.nspname is not null then current_database() end, k.nspname, k.collname
    , null, null, null, null, null, null
    , current_database(), en.nspname, e.typname, null, null, null, null, 'a1'
from pg_type d join pg_namespace n on n.oid = d.typnamespace
    join pg_type t on t.oid = d.typbasetype join pg_type e on e.oid = t.typelem join pg_namespace en on en.oid = e.typnamespace
    left join (select o.oid, o.collname, m.nspname from pg_collation o join pg_namespace m on m.oid = o.collnamespace where m.nspname <> 'pg_catalog' or o.collname <> 'default') k
        on k.oid = d.typcollation
where d.typtype = 'd' and t.typlen = -1

-- information_schema.enabled_roles
select rolname from pg_authid where pg_has_role(oid, 'USAGE')

-- information_schema.foreign_data_wrappers

-- information_schema.foreign_servers

-- information_schema.foreign_tables

-- information_schema.information_schema_catalog_name
select current_database()

-- information_schema.key_column_usage
select current_database(), m.nspname, k.conname, current_database(), n.nspname, c.relname, a.attname, array_position(k.conkey, a.attnum)
    , case when k.contype = 'f' then array_position(u.conkey, k.confkey[array_position(k.conkey, a.attnum)]) end
from pg_constraint k join pg_namespace m on m.oid = k.connamespace join pg_class c on c.oid = k.conrelid join pg_namespace n on n.oid = c.relnamespace
    join pg_attribute a on a.attrelid = c.oid and a.attnum = any (k.conkey)
    left join pg_constraint u on k.contype = 'f' and u.conindid = k.conindid and u.contype in ('p', 'u')
where k.contype in ('p', 'u', 'f') and c.relkind in ('r', 'p') and not a.attisdropped
    and (pg_has_role(c.relowner, 'USAGE') or has_column_privilege(c.oid, a.attnum, 'SELECT, INSERT, UPDATE, REFERENCES'))

-- information_schema.parameters

-- information_schema.referential_constraints
select current_database(), n.nspname, k.conname, case when m.nspname is not null then current_database() end, m.nspname, u.conname
    , case k.confmatchtype when 'f' then 'FULL' when 'p' then 'PARTIAL' when 's' then 'NONE' end
    , case k.confupdtype when 'c' then 'CASCADE' when 'n' then 'SET NULL' when 'd' then 'SET DEFAULT' when 'r' then 'RESTRICT' when 'a' then 'NO ACTION' end
    , case k.confdeltype when 'c' then 'CASCADE' when 'n' then 'SET NULL' when 'd' then 'SET DEFAULT' when 'r' then 'RESTRICT' when 'a' then 'NO ACTION' end
from pg_constraint k join pg_namespace n on n.oid = k.connamespace join pg_class c on c.oid = k.conrelid
    left join pg_constraint u on u.conindid = k.conindid and u.conrelid = k.confrelid and u.contype in ('p', 'u') left join pg_namespace m on m.oid = u.connamespace
where k.contype = 'f'
    and (pg_has_role(c.relowner, 'USAGE') or has_table_privilege(c.oid, 'INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or has_any_column_privilege(c.oid, 'INSERT, UPDATE, REFERENCES'))

-- information_schema.role_column_grants
select * from information_schema.column_privileges where pg_has_role(grantor, 'USAGE') or grantee <> 'PUBLIC' and pg_has_role(grantee, 'USAGE')

-- information_schema.role_routine_grants

-- information_schema.role_table_grants
select * from information_schema.table_privileges where pg_has_role(grantor, 'USAGE') or grantee <> 'PUBLIC' and pg_has_role(grantee, 'USAGE')

-- information_schema.routine_privileges

-- information_schema.routines

-- information_schema.schemata
select current_database(), n.nspname, r.rolname, null, null, null, null
from pg_namespace n join pg_authid r on r.oid = n.nspowner
where pg_has_role(n.nspowner, 'USAGE') or has_schema_privilege(n.oid, 'CREATE, USAGE')

-- information_schema.sequences
select current_database(), n.nspname, c.relname, format_type(s.seqtypid, null), case s.seqtypid when 21 then 16 when 23 then 32 when 20 then 64 end, 2, 0
    , s.seqstart, s.seqmin, s.seqmax, s.seqincrement, case when s.seqcycle then 'YES' else 'NO' end
from pg_sequence s join pg_class c on c.oid = s.seqrelid join pg_namespace n on n.oid = c.relnamespace
where not exists (select from pg_depend d where d.classid = 1259 and d.objid = s.seqrelid and d.deptype = 'i')
    and c.relkind = 'S' and (pg_has_role(c.relowner, 'USAGE') or has_sequence_privilege(c.oid, 'SELECT, UPDATE, USAGE'))

-- information_schema.table_constraints
select current_database(), m.nspname, k.conname, current_database(), n.nspname, c.relname
    , case k.contype when 'c' then 'CHECK' when 'n' then 'CHECK' when 'f' then 'FOREIGN KEY' when 'p' then 'PRIMARY KEY' when 'u' then 'UNIQUE' end
    , case when k.condeferrable then 'YES' else 'NO' end, case when k.condeferred then 'YES' else 'NO' end, case when k.conenforced then 'YES' else 'NO' end
    , case when k.contype = 'u' then case when x.indnullsnotdistinct then 'NO' else 'YES' end end
from pg_constraint k join pg_namespace m on m.oid = k.connamespace join pg_class c on c.oid = k.conrelid join pg_namespace n on n.oid = c.relnamespace
    left join pg_index x on x.indexrelid = k.conindid
where k.contype in ('c', 'n', 'f', 'p', 'u') and c.relkind in ('r', 'p')
    and (pg_has_role(c.relowner, 'USAGE') or has_table_privilege(c.oid, 'INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or has_any_column_privilege(c.oid, 'INSERT, UPDATE, REFERENCES'))

-- information_schema.table_privileges
select g.rolname, coalesce(t.rolname, 'PUBLIC'), current_database(), n.nspname, c.relname, p.name
    , case when substr(x.may, strpos(x.may, p.letter) + 1, 1) = '*' or pg_has_role(t.oid, c.relowner, 'USAGE') then 'YES' else 'NO' end, case p.name when 'SELECT' then 'YES' else 'NO' end
from pg_class c join pg_namespace n on n.oid = c.relnamespace join pg_authid o on o.oid = c.relowner
    cross join lateral unnest(coalesce(c.relacl::text[], array['"' || replace(o.rolname, '"', '""') || '"=arwdDxt/"' || replace(o.rolname, '"', '""') || '"'])) i (item)
    cross join lateral (select regexp_match(item, '^("(?:[^"]|"")*"|[^"=]*)=([a-zA-Z*]*)/(.*)$') as m) y
    cross join lateral (select case when m[1] like '"%' then replace(substr(m[1], 2, length(m[1]) - 2), '""', '"') else m[1] end as has
        , case when m[3] like '"%' then replace(substr(m[3], 2, length(m[3]) - 2), '""', '"') else m[3] end as gave, m[2] as may) x
    cross join (values ('INSERT', 'a'), ('SELECT', 'r'), ('UPDATE', 'w'), ('DELETE', 'd'), ('TRUNCATE', 'D'), ('REFERENCES', 'x'), ('TRIGGER', 't')) p (name, letter)
    join pg_authid g on g.rolname = x.gave left join pg_authid t on t.rolname = x.has
where c.relkind in ('r', 'v', 'f', 'p') and strpos(x.may, p.letter) > 0 and (pg_has_role(g.oid, 'USAGE') or t.oid is null or pg_has_role(t.oid, 'USAGE'))

-- information_schema.tables
select current_database(), n.nspname, c.relname, case c.relkind when 'v' then 'VIEW' when 'f' then 'FOREIGN' else 'BASE TABLE' end, null, null, null, null, null
    , case when c.relkind in ('r', 'p') or c.relkind in ('v', 'f') and pg_relation_is_updatable(c.oid, false) & 8 = 8 then 'YES' else 'NO' end, 'NO', null
from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind in ('r', 'v', 'f', 'p')
    and (pg_has_role(c.relowner, 'USAGE') or has_table_privilege(c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or has_any_column_privilege(c.oid, 'SELECT, INSERT, UPDATE, REFERENCES'))

-- information_schema.triggered_update_columns

-- information_schema.triggers

-- information_schema.user_defined_types

-- information_schema.view_column_usage
select distinct current_database(), vn.nspname, v.relname, current_database(), n.nspname, c.relname, a.attname
from pg_rewrite r join pg_class v on v.oid = r.ev_class join pg_namespace vn on vn.oid = v.relnamespace
    join pg_depend d on d.classid = 2618 and d.objid = r.oid and d.refclassid = 1259 and d.refobjid <> v.oid
    join pg_class c on c.oid = d.refobjid join pg_namespace n on n.oid = c.relnamespace
    join pg_attribute a on a.attrelid = c.oid and a.attnum = d.refobjsubid
where v.relkind = 'v' and c.relkind in ('r', 'v', 'f', 'p') and pg_has_role(c.relowner, 'USAGE')

-- information_schema.view_table_usage
select distinct current_database(), vn.nspname, v.relname, current_database(), n.nspname, c.relname
from pg_rewrite r join pg_class v on v.oid = r.ev_class join pg_namespace vn on vn.oid = v.relnamespace
    join pg_depend d on d.classid = 2618 and d.objid = r.oid and d.refclassid = 1259 and d.refobjid <> v.oid
    join pg_class c on c.oid = d.refobjid join pg_namespace n on n.oid = c.relnamespace
where v.relkind = 'v' and c.relkind in ('r', 'v', 'f', 'p') and pg_has_role(c.relowner, 'USAGE')

-- information_schema.views
select current_database(), n.nspname, c.relname, case when pg_has_role(c.relowner, 'USAGE') then pg_get_viewdef(c.oid) end
    , case when 'check_option=cascaded' = any (c.reloptions) then 'CASCADED' when 'check_option=local' = any (c.reloptions) then 'LOCAL' else 'NONE' end
    , case when pg_relation_is_updatable(c.oid, false) & 20 = 20 then 'YES' else 'NO' end, case when pg_relation_is_updatable(c.oid, false) & 8 = 8 then 'YES' else 'NO' end
    , 'NO', 'NO', 'NO'
from pg_class c join pg_namespace n on n.oid = c.relnamespace where c.relkind = 'v'
    and (pg_has_role(c.relowner, 'USAGE') or has_table_privilege(c.oid, 'SELECT, INSERT, UPDATE, DELETE, TRUNCATE, REFERENCES, TRIGGER') or has_any_column_privilege(c.oid, 'SELECT, INSERT, UPDATE, REFERENCES'))
