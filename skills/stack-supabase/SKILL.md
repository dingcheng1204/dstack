---
name: stack-supabase
description: "House rules for Supabase work: migrations as files, RLS on every table, regenerated TypeScript types, service-role key only on the server, advisors before shipping, never reset or push to a remote project without asking. Use whenever a change touches Supabase tables, policies, auth, storage, edge functions, or supabase/migrations."
---

# stack-supabase

## Schema changes

1. **Always a migration file.** `supabase migration new <snake_case_name>` and write SQL in `supabase/migrations/<timestamp>_<name>.sql`. Never change the schema in the dashboard or with ad-hoc SQL against a remote project.
2. **Idempotent where possible**: `create table if not exists`, `create index if not exists`, `drop policy if exists` before `create policy`.
3. **RLS on every new table** in an exposed schema, in the same migration:
   ```sql
   alter table public.<t> enable row level security;
   create policy "<t>: owner can read" on public.<t>
     for select using (auth.uid() = user_id);
   ```
   Write separate policies per operation (select / insert / update / delete). `using` controls which rows are visible, `with check` controls what may be written.
4. **Unique constraints for external IDs** (payment trade numbers, webhook event IDs, email message IDs) so retries converge.
5. **Apply locally**: `supabase db reset` (local only) or `supabase migration up`, then run the app against it.
6. **Regenerate types** and commit them with the migration:
   ```bash
   supabase gen types typescript --local > src/lib/database.types.ts
   ```
   (Use `--project-id <ref>` only for a read of the remote schema.) Never hand-write row types.

## Checks before shipping

- RLS check, against local or the project via the Supabase MCP `execute_sql` (read-only):
  ```sql
  select tablename from pg_tables
  where schemaname = 'public' and rowsecurity = false;
  ```
  Must return no rows (or only tables listed as intentionally public in `AGENTS.md`).
- Supabase MCP `get_advisors` for `security` and `performance`; fix new warnings or explain them in the PR.
- Test the policy as two different users in verify-app: the second user must not see the first user's rows.

## Keys and clients

- Client code uses only the publishable/anon key and one shared client (e.g. `src/lib/supabase.ts`).
- The service-role key lives only in server env (Vercel functions, edge functions, Lambda). Never in `src/`, never `VITE_*`.
- Server code that uses service role must re-check authorization itself, because RLS is bypassed.

## Ask the human first

`supabase db push`, `supabase db reset --linked`, deleting rows or buckets in a remote project, changing auth settings in production, deploying edge functions to production. Prepare the command and the expected effect; let the human run or approve it.
