# AREA — Selected Services, Actions and REActions

> This document lists **the Services the AREA product integrates**, and the Actions and REActions each of them offers.
> The services were picked from the team's list of candidate services (25 candidates).
> Source of the requirements: [`docs/specifications/area-project.pdf`](specifications/area-project.pdf) (sections *Functional requirements*, *Services, Actions and REActions*, *Deliverables and expectations*).

---

## 1. Selected services

| # | Service      | Auth               | Actions (events detected)                    | REActions (tasks performed) |
| - | ------------ | ------------------ | -------------------------------------------- | --------------------------- |
| 1 | Gmail        | OAuth2             | New email received (filter sender / subject) | Send email                  |
| 2 | GitHub       | OAuth2             | New pull request on a repository             | Create an issue             |
| 3 | Discord      | OAuth2 + bot token | New message in channel                       | Post message                |
| 4 | Telegram     | Bot token          | New message to bot                           | Send message                |
| 5 | Timer        | none               | Every N minutes; every day / week / month at a time; once at a date; once in N minutes | — (no REAction) |

**5 services, 6 Actions + 4 REActions = 10.** 3 of the 5 services use OAuth2 (Gmail, GitHub, Discord).

The Timer counts for 2 Actions (`timer.every`, `timer.once`), as in the server registry; their variants (minutes, day, week, month, at a date, in N minutes) are parameters, not extra Actions. The built-in condition `logic.if` is not counted.

---

## 2. Actions and REActions in detail

Each Action declares the keys it publishes, so that later nodes can use them (e.g. `{{ trigger.subject }}`).

| Service      | Type     | Id                      | Parameters                                          | Published keys                                  |
| ------------ | -------- | ----------------------- | --------------------------------------------------- | ----------------------------------------------- |
| Gmail        | Action   | `gmail.new_email`       | `from` (optional), `subject_contains` (optional)    | `from`, `subject`, `body`, `date`, `message_id` |
| Gmail        | REAction | `gmail.send_email`      | `to`, `subject`, `body`                             | `message_id`                                    |
| GitHub       | Action   | `github.new_pull_request` | `owner`, `repo`                                   | `number`, `title`, `author`, `url`, `created_at` |
| GitHub       | REAction | `github.create_issue`   | `owner`, `repo`, `title`, `body` (optional)         | `number`, `url`                                 |
| Discord      | Action   | `discord.new_message`   | `channel_id`                                        | `author`, `content`, `channel_id`, `message_id` |
| Discord      | REAction | `discord.post_message`  | `content`, `embeds`, `components`, `poll`, `allowed_mentions` (see 2.1) | none (see 2.1)                |
| Telegram     | Action   | `telegram.new_message`  | `chat_id` (optional)                                | `from`, `text`, `chat_id`, `message_id`         |
| Telegram     | REAction | `telegram.send_message` | `chat_id`, `text`                                   | `message_id`                                    |
| Timer        | Action   | `timer.every`           | `type` (`minutes`, `day`, `week`, `month`) + its fields (see 2.2) | `fired_at`, `date`, `hour`, `minute`, `weekday` |
| Timer        | Action   | `timer.once`            | `type` (`at`, `in`) + its fields (see 2.2)          | `fired_at`, `date`, `hour`, `minute`, `weekday` |
| Logic        | REAction | `logic.if`              | `left`, `operator`, `right` (see 2.3)               | the previous node's output, unchanged           |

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

> **Draft.** The webhook URL is meant to move to a per-user field in the user table, once login and the database are done. The Discord *Action* (`discord.new_message`) is a separate feature and needs a bot.

### 2.2 Timer actions

The Timer has no external service: the internal scheduler fires it. The next run of each Action is computed by `backend/app/modules/connectors/timer/`.

Two Actions: `timer.every` repeats, `timer.once` runs once. The `type` field of the JSON says which variant it is.

| Need                     | Id            | Parameters                                                       | Behaviour                                                                       |
| ------------------------ | ------------- | ---------------------------------------------------------------- | ------------------------------------------------------------------------------- |
| Every N minutes          | `timer.every` | `"type": "minutes"`, `minutes` (≥ 1)                             | Repeats.                                                                        |
| Every day                | `timer.every` | `"type": "day"`, `time` (HH:MM), `timezone`                      | Repeats.                                                                        |
| Every week               | `timer.every` | `"type": "week"`, `weekday` (`monday` to `sunday`), `time`, `timezone` | Repeats.                                                                  |
| Every month              | `timer.every` | `"type": "month"`, `day` (1-31), `time`, `timezone`              | Repeats. In a month that is too short, it runs on the last day.                 |
| At a fixed date and time | `timer.once`  | `"type": "at"`, `at` (ISO 8601 with UTC offset)                  | Runs once. The hook then never runs again.                                      |
| In N minutes             | `timer.once`  | `"type": "in"`, `minutes` (≥ 1)                                  | Runs once, N minutes after the action is saved. The hook then never runs again. |

Example: `{"type": "day", "time": "08:00", "timezone": "Europe/Paris"}`.

- `timezone` is an IANA name, for example `Europe/Paris`. Clock changes are handled: a time that does not exist runs at the shifted time, a time that happens twice runs once.
- `timer.once` is one-off: after their run there is no next run, so the hook must stop being scheduled.
- Published keys: `fired_at` is the run time in UTC (ISO 8601). `date` (`2026-12-14`), `hour` (0-23), `minute` (0-59) and `weekday` (`monday`...) are in the action's `timezone` when it has one (`day`, `week`, `month`), otherwise in UTC.

### 2.3 Condition: `logic.if`

Runs the steps hanging from its `true` branch only if the condition is true; otherwise that path ends there, which is not a failure. There is no "else" (`false` branch) yet. Not a third-party service: it is built in. Code: `backend/app/modules/connectors/logic/`, decision in [ADR-0015](adr/0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md) (first in [ADR-0014](adr/0014-stop-a-workflow-with-a-condition-node.md)).

| Parameter  | Type | Description                                                         |
| ---------- | ---- | ------------------------------------------------------------------- |
| `left`     | text | Usually a placeholder, such as `{{previous.subject}}`.              |
| `operator` | text | `equals`, `not_equals`, `contains`, `not_contains` (texts, case-sensitive), `greater_than`, `less_than` (numbers), `is_odd`, `is_even` (whole numbers, test `left` only). |
| `right`    | text | The value to compare with. Takes placeholders too. Optional: not used by `is_odd` and `is_even`. |

Example: `{"left": "{{previous.subject}}", "operator": "contains", "right": "invoice"}`. Right after a timer, `{"left": "{{previous.minute}}", "operator": "is_odd"}` runs the workflow only on odd minutes.

- True: the node passes the previous output on unchanged, so the next node can still use `{{previous.subject}}`.
- `greater_than` / `less_than` with a side that is not a number, or `is_odd` / `is_even` with a `left` that is not a whole number, fail the run.
- No "else": several conditions in a row mean "and".

### 2.3 Telegram REAction: `telegram.send_message`

Sends a text message to a Telegram chat with the AREA bot, through the [Bot API `sendMessage`](https://core.telegram.org/bots/api#sendmessage). Code: `backend/app/modules/connectors/telegram/` (`reactions.py` holds the call, `schemas.py` the parameters).

| Parameter | Type                    | Required | Description                                                              |
| --------- | ----------------------- | -------- | ------------------------------------------------------------------------ |
| `chat_id` | text                    | yes      | The chat to write to: its number, or `@name` for a public channel.      |
| `text`    | text (1 to 4096 chars)  | yes      | The message. It may contain placeholders such as `{{previous.title}}`.   |

| Topic          | Current state                                                                                                  |
| -------------- | -------------------------------------------------------------------------------------------------------------- |
| Bot token      | One shared token, read from `TELEGRAM_BOT_TOKEN` (`.env`). Create it with `@BotFather`. It is a secret: never commit it, never log it. |
| Published keys | `message_id`.                                                                                                  |
| Failure        | The reaction raises `TelegramError` (Telegram refused the message, or the network failed). Its message never contains the token. |
| Timeout, retry | None yet: the `httpx` default timeout (5 seconds) applies, and a failed call is not retried.                   |

> **Draft.** The bot token is meant to move to a per-user field, like the Discord webhook. The bot can only write to chats where the user has started it (or added it to a group).

---

## 3. Subject requirements

| Requirement (`M` = group members)              | Our value                    | Valid for |
| ---------------------------------------------- | ---------------------------- | --------- |
| `S ≥ 1 + M`, at least half using OAuth2        | S = 5, 3 using OAuth2        | `M ≤ 4`   |
| `A + R ≥ 2 * M + 2`                            | A + R = 6 + 4 = 10           | `M ≤ 4`   |

> With `M = 4`, `A + R` is exactly at the minimum (10): there is no margin yet. Every Action or REAction added later gives some, so update this table when one is added. Other candidates from the list (Google Drive, Google Calendar, Spotify, …) can be added the same way.

---

## 4. Example workflows

These show the concrete use behind each service (*quality over quantity*).

> A node can read the event with `{{ trigger.subject }}`, its parent's output with `{{ previous.subject }}`, and the output of any node above it in the tree with `{{ nodes.<id>.url }}`, where `<id>` is the id of that node in the workflow ([ADR-0011](adr/0011-link-the-output-of-a-node-to-the-input-of-the-next.md), [ADR-0015](adr/0015-store-a-workflow-as-a-tree-of-nodes-linked-by-edges.md)).

1. **Mail alert**: `gmail.new_email` (filtered sender) → `discord.post_message` + `telegram.send_message` with `{{ trigger.subject }}`.
2. **Mail to issue**: `gmail.new_email` → condition: `{{ trigger.subject }}` contains "bug" → `github.create_issue` with `{{ trigger.subject }}` as title and `{{ trigger.body }}` as body, then `telegram.send_message` with `{{ nodes.issue.url }}` (`issue` being the id of the `github.create_issue` node).
3. **New pull request notice**: `github.new_pull_request` → `discord.post_message` with `{{ trigger.title }}` and `{{ trigger.url }}`.
4. **Daily reminder**: `timer.every` (`day`, 08:00) → `discord.post_message` + `telegram.send_message` + `gmail.send_email` + `github.create_issue` (daily checklist). *Four reaction nodes, as required for the final demo.*
5. **Telegram to Discord bridge**: `telegram.new_message` → `discord.post_message` with `{{ trigger.text }}`.
6. **One-off reminder**: `timer.once` (`in`, 10 minutes) → `discord.post_message`.

---

## 5. Hook strategy (summary)

| Service      | Detection                                              | Deduplication key        |
| ------------ | ------------------------------------------------------ | ------------------------ |
| Gmail        | Polling of the Gmail API (`history` / `messages.list`) | `message_id`             |
| GitHub       | Polling of the GitHub REST API (`GET /repos/{owner}/{repo}/pulls`) | PR `number` (highest one seen) |
| Discord      | AREA bot (gateway events) or polling of the channel    | `message_id`             |
| Telegram     | Bot `getUpdates` polling or webhook                    | `update_id`              |
| Timer        | Internal scheduler                                     | workflow id + `fired_at` |

Each processed occurrence is stored so that a hook never treats the same event twice. The one-off Timer action (`timer.once`) has no next run after its run: its hook never runs again.
