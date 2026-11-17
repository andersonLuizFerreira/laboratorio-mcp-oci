-- Cria a tabela usada pela autenticação.
BEGIN;

CREATE TABLE public.sessoes (
    token_hash text PRIMARY KEY,
    csrf_token text NOT NULL,
    expira_em timestamptz NOT NULL
);

-- Permite que a API consulte, crie e encerre sessões.
GRANT SELECT, INSERT, DELETE
ON TABLE public.sessoes
TO app_laboratorio;

COMMIT;