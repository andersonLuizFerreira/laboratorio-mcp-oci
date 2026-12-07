import assert from 'node:assert/strict';
import { readFile } from 'node:fs/promises';
import { PGlite } from '@electric-sql/pglite';
const base = await readFile(new URL('../migrations/002_criar_pessoas.sql', import.meta.url),'utf8');
const migration = await readFile(new URL('../migrations/003_agenda_unicidade.sql', import.meta.url),'utf8');
async function mk() {
  const db = new PGlite();
  await db.exec('CREATE ROLE app_laboratorio');
  await db.exec(base);
  return db;
}
async function insert(db,nome,telefone) {
  return db.query('INSERT INTO public.pessoas(nome,telefone) VALUES($1,$2) RETURNING id,nome,telefone',[nome,telefone]);
}
const db = await mk();
try {
  const seed = (await insert(db,'Pessoa Fictícia A','(00) 00000-0001')).rows[0];
  await db.exec(migration);
  assert.deepEqual((await db.query('SELECT * FROM public.pessoas')).rows[0],seed);
  await assert.rejects(insert(db,' pessoa fictícia a ','00000000002'),{code:'23505',constraint:'pessoas_nome_normalizado_uidx'});
  await assert.rejects(insert(db,'Pessoa Fictícia B','00 000000001'),{code:'23505',constraint:'pessoas_telefone_normalizado_uidx'});
  await assert.rejects(insert(db,'Pessoa Fictícia B','--'),{code:'23514',constraint:'pessoas_telefone_digitos_check'});
  await insert(db,'Pessoa Fictícia B','00000000002');
  assert.equal((await db.query("SELECT id FROM public.pessoas WHERE strpos(lower(btrim(nome)), lower($1)) > 0 ORDER BY id LIMIT 20",['PESSOA FICTÍCIA'])).rows.length,2);
  assert.equal((await db.query("SELECT id FROM public.pessoas WHERE regexp_replace(telefone, '[^0-9]', '', 'g') = $1",['00000000001'])).rows.length,1);
  assert.equal((await db.query("UPDATE public.pessoas SET nome=COALESCE($1,nome), telefone=COALESCE($2,telefone) WHERE id=$3 RETURNING nome,telefone", ['Pessoa Editada',null,seed.id])).rows[0].telefone,seed.telefone);
  const idx=(await db.query("SELECT count(*)::int AS n FROM pg_indexes WHERE schemaname='public' AND indexname IN ('pessoas_nome_normalizado_uidx','pessoas_telefone_normalizado_uidx')")).rows[0].n;
  assert.equal(idx,2);
} finally {await db.close();}
const dup=await mk();
try {
  await insert(dup,'Contato Repetido','00000000003'); await insert(dup,' CONTATO REPETIDO ','00000000004');
  await assert.rejects(dup.exec(migration),/nomes normalizados duplicados/);
  await dup.exec('ROLLBACK');
  assert.equal((await dup.query('SELECT count(*)::int AS n FROM public.pessoas')).rows[0].n,2);
  assert.equal((await dup.query("SELECT count(*)::int AS n FROM pg_indexes WHERE indexname='pessoas_nome_normalizado_uidx'")).rows[0].n,0);
} finally {await dup.close();}
console.log('PASS: migração, reversão transacional, dados preservados, busca e unicidade (PGlite).');
