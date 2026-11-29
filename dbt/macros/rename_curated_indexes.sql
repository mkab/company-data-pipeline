{#
    Renames every curated index to the naming convention of the tables Alembic manages
    (`pipeline.database.NAMING_CONVENTION`): `<table>_pkey`, and `<table>_<columns>_index`.

    dbt builds a table as `<model>__dbt_tmp`, so its primary key is named after that,
    and names each `indexes` config index with a hash that changes every build.
    A fixed name cannot be given at build time: the previous build's table still holds it until dbt drops it,
    after the swap. By on-run-end it is gone, so each name is free.

    A name over PostgreSQL's 63 characters would be cut short, and could clash: the build fails instead
#}
{% macro rename_curated_indexes() %}
    do $$
    declare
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
                    ) || '_index'
                end as stable_name
            from pg_index
            inner join pg_class as index_class on index_class.oid = pg_index.indexrelid
            inner join pg_class as table_class on table_class.oid = pg_index.indrelid
            inner join pg_namespace on pg_namespace.oid = table_class.relnamespace
            where pg_namespace.nspname = 'curated'
        loop
            if length(curated_index.stable_name) > 63 then
                raise exception 'Index name % is over 63 characters', curated_index.stable_name;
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
