-- Preparação necessária antes das migrações das tabelas.
-- A senha deve ser definida separadamente.
BEGIN;

CREATE ROLE app_laboratorio
    LOGIN
    NOSUPERUSER
    NOCREATEDB
    NOCREATEROLE
    NOREPLICATION
    NOBYPASSRLS;

GRANT CONNECT
ON DATABASE laboratorio
TO app_laboratorio;

GRANT USAGE
ON SCHEMA public
TO app_laboratorio;

COMMIT;