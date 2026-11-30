# PostgreSQL POC

Run every command from this folder.

## 1. Start the database

```sh
cp .env.example .env
docker compose up -d --wait
```

It is ready when you see `Container poc-db-1 Healthy`. To check again later:

```sh
docker compose ps
```

The `STATUS` column should say `Up ... (healthy)`.

## 2. Open a shell inside the database

```sh
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
```

The prompt becomes `area=#`. Type SQL there, and end each statement with `;`.

## 3. Check the tables exist

```sql
\dt
\d users
```

`\dt` should list `users` and `workflows`. `\d users` shows the columns of `users`.

## 4. Add a user and a workflow

```sql
INSERT INTO users (email) VALUES ('bob@example.com');
SELECT * FROM users;
INSERT INTO workflows (name, owner_id) VALUES ('test workflow', 1);
SELECT * FROM workflows;
```

Both `SELECT`s should show a row. If the user's `id` is not 1, use the `id` that the first `SELECT` printed.

The database rejects bad data:

```sql
INSERT INTO users (email) VALUES ('bob@example.com');    -- error: duplicate email
INSERT INTO workflows (name, owner_id) VALUES ('x', 999); -- error: user 999 does not exist
```

## 5. Delete the user

```sql
DELETE FROM users WHERE email = 'bob@example.com';
SELECT * FROM workflows;
```

The workflow is gone too: deleting a user also deletes their workflows (`ON DELETE CASCADE`).

## 6. Leave psql

```sql
\q
```

## Shortcut: run everything at once

`demo.sql` runs the same steps and prints the results:

```sh
docker compose exec -T db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB"' < demo.sql
```

Look for a row with `alice@example.com`, then `remaining_workflows = 0`.

## Data survives a restart

```sh
docker compose down
docker compose up -d --wait
```

Open psql again and run `SELECT * FROM users;`: your rows are still there.

`docker compose down -v` deletes the data. The scripts in `init/` only run when the data is empty, so after editing them run `down -v`, then `up` again.

## Optional: graphical tool

Connect DBeaver, pgAdmin or the VS Code "PostgreSQL" extension with:

- host `localhost`, port `5432`
- user `area`, database `area`
- the password from `.env`

## Docs

- Docker image (env vars, init scripts): https://hub.docker.com/_/postgres
- PostgreSQL tutorial: https://www.postgresql.org/docs/current/tutorial.html
- Foreign keys and `ON DELETE`: https://www.postgresql.org/docs/current/ddl-constraints.html#DDL-CONSTRAINTS-FK
- psql commands: https://www.postgresql.org/docs/current/app-psql.html
