-- Acrescenta normalização e unicidade necessárias à agenda MCP.
-- A transação para sem alterar dados se houver duplicatas preexistentes.
BEGIN;

DO $$
BEGIN
    IF EXISTS (
        SELECT 1
        FROM public.pessoas
        GROUP BY LOWER(TRIM(BOTH FROM nome))
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Migração interrompida: existem nomes normalizados duplicados';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.pessoas
        GROUP BY regexp_replace(telefone, '[^0-9]', '', 'g')
        HAVING COUNT(*) > 1
    ) THEN
        RAISE EXCEPTION
            'Migração interrompida: existem telefones normalizados duplicados';
    END IF;

    IF EXISTS (
        SELECT 1
        FROM public.pessoas
        WHERE regexp_replace(telefone, '[^0-9]', '', 'g') = ''
    ) THEN
        RAISE EXCEPTION
            'Migração interrompida: existe telefone sem dígitos';
    END IF;
END
$$;

ALTER TABLE public.pessoas
    ADD CONSTRAINT pessoas_telefone_digitos_check
        CHECK (regexp_replace(telefone, '[^0-9]', '', 'g') <> '');

CREATE UNIQUE INDEX pessoas_nome_normalizado_uidx
    ON public.pessoas (lower(btrim(nome)));

CREATE UNIQUE INDEX pessoas_telefone_normalizado_uidx
    ON public.pessoas (regexp_replace(telefone, '[^0-9]', '', 'g'));

COMMIT;
