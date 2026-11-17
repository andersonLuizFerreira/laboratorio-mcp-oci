-- Registra a estrutura de pessoas, já existente no ambiente atual.
BEGIN;

CREATE TABLE public.pessoas (
    id bigint GENERATED ALWAYS AS IDENTITY,
    nome varchar(150) NOT NULL,
    telefone varchar(30) NOT NULL,

    CONSTRAINT pessoas_pkey PRIMARY KEY (id),

    CONSTRAINT pessoas_nome_check
        CHECK (length(TRIM(BOTH FROM nome)) > 0),

    CONSTRAINT pessoas_telefone_check
        CHECK (length(TRIM(BOTH FROM telefone)) > 0)
);

-- Permite as quatro operações do CRUD.
GRANT SELECT, INSERT, UPDATE, DELETE
ON TABLE public.pessoas
TO app_laboratorio;

-- Registra a permissão existente na sequência do ID.
GRANT USAGE
ON SEQUENCE public.pessoas_id_seq
TO app_laboratorio;
COMMIT;