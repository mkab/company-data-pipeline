{#
    Renames every curated index to the naming convention of the tables Alembic manages
    (`pipeline.database.NAMING_CONVENTION`): `<table>_pkey`, `<table>_<columns>_key` and `<table>_<columns>_index`.

    dbt builds a table as `<model>__dbt_tmp`, so its primary key is named after that.
    It names each `indexes` config index with a hash that changes every build.
    A fixed name cannot be given at build time,
    since the previous build's table holds it until dbt drops that table after the swap.
    By on-run-end that table is gone, so each name is free.
    The tables dbt is still building or dropping (`__dbt_tmp`, `__dbt_backup`) are left alone.

    The build fails on an index no name can be derived for (one on an expression),
    and on a name over PostgreSQL's identifier limit, which would be cut short and could clash
#}
{% macro rename_curated_indexes() %}
    do $$
    declare
        max_identifier_length constant integer := 63;
        curated_index record;
    begin
        for curated_index in
            select
                index_class.relname as current_name,
                case
                    when pg_index.indisprimary then table_class.relname || '_pkey'
                    else table_class.relname || '_' || (
                        select string_agg(pg_attribute.attname, '_' order by index_key.position)
                        from unnest(pg_index.indkey::int2[]) with ordinality as index_key (attnum, position)
                        inner join pg_attribute
                            on pg_attribute.attrelid = table_class.oid
                            and pg_attribute.attnum = index_key.attnum
                        -- An expression's key is 0, which names no column
                        having count(*) = cardinality(pg_index.indkey::int2[])
                    ) || case when pg_index.indisunique then '_key' else '_index' end
                end as stable_name
            from pg_index
            inner join pg_class as index_class on index_class.oid = pg_index.indexrelid
            inner join pg_class as table_class on table_class.oid = pg_index.indrelid
            inner join pg_namespace on pg_namespace.oid = table_class.relnamespace
            where
                pg_namespace.nspname = 'curated'
                and table_class.relname not like '%\_\_dbt\_tmp'
                and table_class.relname not like '%\_\_dbt\_backup'
        loop
            if curated_index.stable_name is null then
                raise exception 'No name can be derived for index %, on an expression', curated_index.current_name;
            end if;
            if length(curated_index.stable_name) > max_identifier_length then
                raise exception 'Index name % is over % characters',
                    curated_index.stable_name, max_identifier_length;
            end if;
            if curated_index.current_name <> curated_index.stable_name then
                execute format(
                    'alter index curated.%I rename to %I',
                    curated_index.current_name,
                    curated_index.stable_name
                );
            end if;
        end loop;
    end
    $$
{% endmacro %}
