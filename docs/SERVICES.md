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
| 5 | Timer        | none               | Every day at HH:MM; every N minutes          | — (no REAction)             |

**5 services, 6 Actions + 4 REActions = 10.** 3 of the 5 services use OAuth2 (Gmail, Google Drive, Discord).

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
| Discord      | REAction | `discord.post_message`  | `channel_id`, `content`                             | `message_id`                                    |
| Telegram     | Action   | `telegram.new_message`  | `chat_id` (optional)                                | `from`, `text`, `chat_id`, `message_id`         |
| Telegram     | REAction | `telegram.send_message` | `chat_id`, `text`                                   | `message_id`                                    |
| Timer        | Action   | `timer.every_day_at`    | `time` (HH:MM), `timezone`                          | `fired_at`, `date`                              |
| Timer        | Action   | `timer.every_n_minutes` | `minutes`                                           | `fired_at`                                      |

---

## 3. Subject requirements

| Requirement (`M` = group members)              | Our value                    | Valid for |
| ---------------------------------------------- | ---------------------------- | --------- |
| `S ≥ 1 + M`, at least half using OAuth2        | S = 5, 3 using OAuth2        | `M ≤ 4`   |
| `A + R ≥ 2 * M + 2`                            | A + R = 6 + 4 = 10           | `M ≤ 4`   |

> If services or Actions / REActions are added later, update this table. Other candidates from the list (Google Calendar, GitHub, Spotify, …) can be added the same way.

---

## 4. Example workflows

These show the concrete use behind each service (*quality over quantity*).

1. **Mail alert**: `gmail.new_email` (filtered sender) → `discord.post_message` + `telegram.send_message` with `{{ trigger.subject }}`.
2. **Mail archive**: `gmail.new_email` → condition: `{{ trigger.subject }}` contains "invoice" → `drive.upload_file` with `{{ trigger.body }}`, then `telegram.send_message` with `{{ node_1.link }}`.
3. **New file notice**: `drive.new_file` → `discord.post_message` with `{{ trigger.name }}` and `{{ trigger.link }}`.
4. **Daily reminder**: `timer.every_day_at` (08:00) → `discord.post_message` + `telegram.send_message` + `gmail.send_email` + `drive.upload_file` (daily log). *Four reaction nodes, as required for the final demo.*
5. **Telegram to Discord bridge**: `telegram.new_message` → `discord.post_message` with `{{ trigger.text }}`.

---

## 5. Hook strategy (summary)

| Service      | Detection                                              | Deduplication key        |
| ------------ | ------------------------------------------------------ | ------------------------ |
| Gmail        | Polling of the Gmail API (`history` / `messages.list`) | `message_id`             |
| Google Drive | Polling of the Drive API (`changes.list`)              | `file_id`                |
| Discord      | AREA bot (gateway events) or polling of the channel    | `message_id`             |
| Telegram     | Bot `getUpdates` polling or webhook                    | `update_id`              |
| Timer        | Internal scheduler                                     | workflow id + `fired_at` |

Each processed occurrence is stored so that a hook never treats the same event twice.
