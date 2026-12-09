# AREA — Selected Services, Actions and REActions

> This document lists **the Services the AREA product integrates**, and the Actions and REActions each of them offers.
> The services were picked from the team's list of candidate services (25 candidates).
> Source of the requirements: [`docs/specifications/area-project.pdf`](specifications/area-project.pdf) (sections *Functional requirements*, *Services, Actions and REActions*, *Deliverables and expectations*).

---

## 1. Selected services

| # | Service      | Auth               | Actions (events detected)                    | REActions (tasks performed) |
| - | ------------ | ------------------ | -------------------------------------------- | --------------------------- |
| 1 | Gmail        | OAuth2             | New email received (filter sender / subject) | Send email                  |
| 2 | Google Drive | OAuth2             | New file in folder                           | Upload file                 |
| 3 | Discord      | OAuth2 + bot token | New message in channel                       | Post message                |
| 4 | Telegram     | Bot token          | New message to bot                           | Send message                |
| 5 | Timer        | none               | Every N minutes; every day / week / month at a time; once at a date; once in N minutes | — (no REAction) |

**5 services, 10 Actions + 4 REActions = 14.** 3 of the 5 services use OAuth2 (Gmail, Google Drive, Discord).

---

## 2. Actions and REActions in detail

Each Action declares the keys it publishes, so that later nodes can use them (e.g. `{{ trigger.subject }}`).

| Service      | Type     | Id                      | Parameters                                          | Published keys                                  |
| ------------ | -------- | ----------------------- | --------------------------------------------------- | ----------------------------------------------- |
| Gmail        | Action   | `gmail.new_email`       | `from` (optional), `subject_contains` (optional)    | `from`, `subject`, `body`, `date`, `message_id` |
| Gmail        | REAction | `gmail.send_email`      | `to`, `subject`, `body`                             | `message_id`                                    |
| Google Drive | Action   | `drive.new_file`        | `folder_id`                                         | `file_id`, `name`, `mime_type`, `link`          |
| Google Drive | REAction | `drive.upload_file`     | `folder_id`, `name`, `content`                      | `file_id`, `link`                               |
| Discord      | Action   | `discord.new_message`   | `channel_id`                                        | `author`, `content`, `channel_id`, `message_id` |
| Discord      | REAction | `discord.post_message`  | `content`, `embeds`, `components`, `poll`, `allowed_mentions` (see 2.1) | none (see 2.1)                |
| Telegram     | Action   | `telegram.new_message`  | `chat_id` (optional)                                | `from`, `text`, `chat_id`, `message_id`         |
| Telegram     | REAction | `telegram.send_message` | `chat_id`, `text`                                   | `message_id`                                    |
| Timer        | Action   | `timer.every_n_minutes` | `minutes`                                           | `fired_at`                                      |
| Timer        | Action   | `timer.every_day_at`    | `time` (HH:MM), `timezone`                          | `fired_at`, `date`                              |
| Timer        | Action   | `timer.every_week_at`   | `weekday`, `time` (HH:MM), `timezone`               | `fired_at`, `date`                              |
| Timer        | Action   | `timer.every_month_at`  | `day` (1-31), `time` (HH:MM), `timezone`            | `fired_at`, `date`                              |
| Timer        | Action   | `timer.once_at`         | `at` (date and time with UTC offset)                | `fired_at`, `date`                              |
| Timer        | Action   | `timer.once_in`         | `minutes`                                           | `fired_at`                                      |

### 2.1 Discord REAction: `discord.post_message`

Posts a message in a Discord channel through a [Discord webhook](https://docs.discord.com/developers/resources/webhook) (the "Execute Webhook" request). A webhook needs no bot and no OAuth2: the secret URL is enough. Code: `backend/app/modules/connectors/discord/` (`reactions.py` holds the call, `schemas.py` the parameters).

| Parameter          | Type                    | Required                 | Description                                                                 |
| ------------------ | ----------------------- | ------------------------ | --------------------------------------------------------------------------- |
| `content`          | text (max 2000 chars)   | one of the first four    | The message text.                                                           |
| `embeds`           | list of objects         | one of the first four    | Rich content, as [Discord embed objects](https://docs.discord.com/developers/resources/message#embed-object). Discord accepts up to 10 per message and 6000 characters in total; AREA does not check it. |
| `components`       | list of objects         | one of the first four    | Message components. **Ignored by Discord for now**: a regular webhook needs the `with_components=true` query parameter, which AREA does not send. |
| `poll`             | object                  | one of the first four    | A poll.                                                                     |
| `allowed_mentions` | object                  | no                       | Who may be pinged. By default a webhook only pings users. `{"parse": []}` pings nobody. |

At least one of `content`, `embeds`, `components` and `poll` must be given. AREA does not check it: Discord refuses the request otherwise, and the reaction fails.

| Topic                | Current state                                                                                       |
| -------------------- | --------------------------------------------------------------------------------------------------- |
| Webhook URL          | One shared URL, read from the `DISCORD_WEBHOOK_URL` variable (`.env`). It is a secret: never commit it, never log it. |
| Published keys       | None. The call does not ask Discord for the created message (`wait`), so there is no `message_id`.  |
| Failure              | The reaction raises `DiscordError` (Discord refused the request, or the network failed). Its message never contains the webhook URL. |
| Timeout and retry    | None yet: the `httpx` default timeout (5 seconds) applies, and a failed call is not retried.                |
| Test route           | `POST /discord/webhook` calls the reaction by hand (503 if no URL is set, 502 if the call fails). It has no authentication and is only for development. |

> **Draft.** The webhook URL is meant to move to a per-user field in the user table, once login and the database are done. The Discord *Action* (`discord.new_message`) is a separate feature and needs a bot.

### 2.2 Timer actions

The Timer has no external service: the internal scheduler fires it. The next run of each Action is computed by `backend/app/modules/connectors/timer/`.

| Need                          | Id                      | Parameters                                    | Behaviour                                                                 |
| ----------------------------- | ----------------------- | --------------------------------------------- | ------------------------------------------------------------------------- |
| Every N minutes               | `timer.every_n_minutes` | `minutes` (≥ 1)                               | Repeats.                                                                  |
| Every day                     | `timer.every_day_at`    | `time` (HH:MM), `timezone`                    | Repeats.                                                                  |
| Every week                    | `timer.every_week_at`   | `weekday` (`monday` to `sunday`), `time`, `timezone` | Repeats.                                                           |
| Every month                   | `timer.every_month_at`  | `day` (1-31), `time`, `timezone`              | Repeats. In a month that is too short, it runs on the last day.           |
| At a fixed date and time      | `timer.once_at`         | `at` (ISO 8601 with UTC offset)               | Runs once. The hook is then disabled.                                     |
| In N minutes                  | `timer.once_in`         | `minutes` (≥ 1)                               | Runs once, N minutes after the workflow is created. The hook is then disabled. |

- `timezone` is an IANA name, for example `Europe/Paris`. Clock changes are handled: a time that does not exist runs at the shifted time, a time that happens twice runs once.
- `once_at` and `once_in` are one-off: after their run there is no next run, so the hook must stop being scheduled.

---

## 3. Subject requirements

| Requirement (`M` = group members)              | Our value                    | Valid for |
| ---------------------------------------------- | ---------------------------- | --------- |
| `S ≥ 1 + M`, at least half using OAuth2        | S = 5, 3 using OAuth2        | `M ≤ 4`   |
| `A + R ≥ 2 * M + 2`                            | A + R = 10 + 4 = 14          | `M ≤ 6`   |

> If services or Actions / REActions are added later, update this table. Other candidates from the list (Google Calendar, GitHub, Spotify, …) can be added the same way.

---

## 4. Example workflows

These show the concrete use behind each service (*quality over quantity*).

1. **Mail alert**: `gmail.new_email` (filtered sender) → `discord.post_message` + `telegram.send_message` with `{{ trigger.subject }}`.
2. **Mail archive**: `gmail.new_email` → condition: `{{ trigger.subject }}` contains "invoice" → `drive.upload_file` with `{{ trigger.body }}`, then `telegram.send_message` with `{{ node_1.link }}`.
3. **New file notice**: `drive.new_file` → `discord.post_message` with `{{ trigger.name }}` and `{{ trigger.link }}`.
4. **Daily reminder**: `timer.every_day_at` (08:00) → `discord.post_message` + `telegram.send_message` + `gmail.send_email` + `drive.upload_file` (daily log). *Four reaction nodes, as required for the final demo.*
5. **Telegram to Discord bridge**: `telegram.new_message` → `discord.post_message` with `{{ trigger.text }}`.
6. **One-off reminder**: `timer.once_in` (10 minutes) → `discord.post_message`.

---

## 5. Hook strategy (summary)

| Service      | Detection                                              | Deduplication key        |
| ------------ | ------------------------------------------------------ | ------------------------ |
| Gmail        | Polling of the Gmail API (`history` / `messages.list`) | `message_id`             |
| Google Drive | Polling of the Drive API (`changes.list`)              | `file_id`                |
| Discord      | AREA bot (gateway events) or polling of the channel    | `message_id`             |
| Telegram     | Bot `getUpdates` polling or webhook                    | `update_id`              |
| Timer        | Internal scheduler                                     | workflow id + `fired_at` |

Each processed occurrence is stored so that a hook never treats the same event twice. One-off Timer actions (`timer.once_at`, `timer.once_in`) disable their hook after the run.
