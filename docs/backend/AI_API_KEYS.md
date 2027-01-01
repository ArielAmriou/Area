# Get an API key for the AI node

The AI node (`ai.generate_text`, [ADR-0016](../adr/0016-add-an-ai-node-behind-a-provider-interface.md)) sends a prompt to an AI provider with an API key. This page explains how to get a key from **Groq**, **Google Gemini** and **Mistral**, and what each one costs.

| Provider | Free option | Card needed | In the AI node today |
| -------- | ----------- | ----------- | -------------------- |
| Groq | Yes, free plan with rate limits | Not stated in the docs | Not yet |
| Google Gemini | Yes, free tier on some models | No, for the free tier | Not yet |
| Mistral | **No**: the API is pay-as-you-go | Yes (prepaid credits) | **Yes** (`MISTRAL_API_KEY`) |

Only Mistral is wired in the code for now (`backend/app/modules/connectors/ai/providers/mistral.py`). Groq and Gemini are described here so a key can be ready when their provider class is added. The names `GROQ_API_KEY` and `GEMINI_API_KEY` below are the ones the providers' own docs use; they do not exist in `core/config.py` or `.env.example` yet.

Limits, prices and model names change often. This page was written from the official docs on 2027-01-01: check the provider's console for the current numbers.

## Keep the key secret

- A key is a password that spends money or quota. Never commit it, paste it in an issue, a screenshot or a chat.
- Put it in the `.env` file at the root of the repository (ignored by git). The template is `.env.example`.
- If a key leaks, delete it in the provider's console and create another one.
- Each teammate should use their own key, not a shared one.

## Groq (free plan)

Groq runs open models (Llama, GPT-OSS, Qwen...) very fast, with an OpenAI-compatible API.

1. Create an account and open the console: <https://console.groq.com>.
2. Open **API Keys**: <https://console.groq.com/keys>.
3. Create a key, give it a name, and copy it right away.
4. Put it in `.env`: `GROQ_API_KEY=<your key>`.

Check that it works:

```bash
curl https://api.groq.com/openai/v1/models -H "Authorization: Bearer $GROQ_API_KEY"
```

- **Endpoints:** base URL `https://api.groq.com/openai/v1`. Chat: `POST /chat/completions`. Models: `GET /models`. Header: `Authorization: Bearer <key>`.
- **Free or paid:** there is a free plan and a paid **Developer** plan. The Developer plan gives higher limits plus Batch and Flex processing. The pages I could read do not list what the free plan contains, nor whether a credit card is asked at sign-up: read the plan page in the console.
- **Limits:** they apply to the organization, per model: requests and tokens per minute and per day. Going over returns HTTP `429` with a `retry-after` header.

## Google Gemini (free tier)

Gemini keys come from Google AI Studio.

1. Sign in with a Google account at <https://aistudio.google.com/apikey>.
2. Accept the Terms of Service. A new user gets a default Google Cloud project and a key created automatically.
3. Otherwise click **Create API key**. If you already use Google Cloud, AI Studio does not create a project for you: import yours first (Dashboard > Projects > **Import projects**).
4. Copy the key and put it in `.env`: `GEMINI_API_KEY=<your key>`.
5. A new key can take up to one minute to work. An HTTP `401` right after creation means: wait and retry.

Check that it works:

```bash
curl "https://generativelanguage.googleapis.com/v1beta/models?key=$GEMINI_API_KEY"
```

- **Endpoints:** list models `GET https://generativelanguage.googleapis.com/v1beta/models`. An OpenAI-compatible endpoint also exists (beta): base URL `https://generativelanguage.googleapis.com/v1beta/openai/`, header `Authorization: Bearer <key>`. The native text endpoint is documented as legacy: prefer the OpenAI-compatible one for the AI node.
- **Free or paid:** the free tier gives "free input & output tokens" on certain models, and needs no billing. In exchange, Google may use the content to improve its products; paid usage does not. Some models (for example the most powerful ones) are not on the free tier. Moving to a paid tier needs billing set up in AI Studio, with a minimum prepaid purchase (usually $5).
- **Limits:** measured in requests per minute, tokens per minute and requests per day, **per project** (not per key). Daily quotas reset at midnight Pacific time. Going over returns `429 RESOURCE_EXHAUSTED`. The exact numbers for each model are shown at <https://aistudio.google.com/rate-limit>.
- **Model names** change quickly: list them with the endpoint above rather than copying a name from a blog.

## Mistral (paid)

Mistral is the provider wired in the AI node today. Its API is **pay-as-you-go**: there is no free API tier.

1. Create an account at <https://console.mistral.ai>. The free plan gives access to Le Chat / Vibe and to the Studio console, but **not to the API**.
2. Enable billing: in the Admin Panel, go to **Billing** (<https://admin.mistral.ai/organization/billing>). You need the Admin or Billing role. Add a payment method, then buy prepaid credits with **Add credits**. Auto-recharge is optional. Credits are required to enable pay-as-you-go.
3. Create the key: <https://console.mistral.ai/api-keys>, **New key**. Give it a name, an expiration date and a connector access scope, then copy it: **the full key is shown only once**.
4. Put it in `.env`: `MISTRAL_API_KEY=<your key>`, then restart the backend (`docker compose restart backend`).

Check that it works:

```bash
curl https://api.mistral.ai/v1/models -H "Authorization: Bearer $MISTRAL_API_KEY"
```

- **A key can be created on the free plan, but model calls fail** with HTTP `402` until credits are added or a paid plan is chosen. A wrong key gives `401 Invalid API Key`.
- **Price:** per million tokens. Small models cost about $0.10 to $0.60 (for example Mistral Small 4 at $0.15 input / $0.60 output). A test prompt costs a fraction of a cent. The Pro, Max and Team plans are chat subscriptions: the API is billed separately.
- **Limits:** in tokens per minute per model, by group of total spend over 30 days (a new organization starts in the lowest group). Going over does not block requests: they are served at lower priority and can get `429` or `503`. Retry with a growing delay. The limits of your organization are in Admin Panel > API > Rate limits.

## Use the key in AREA

1. Set the variable in `.env` and restart the backend.
2. Check it in the app: `GET /ai/providers/mistral/models` should list models (`503` means no key, `502` means the provider refused it).
3. Add an `ai.generate_text` node with `provider` and `model`.

## Not covered

- The **Claude** API: it is billed separately from the Claude subscriptions and uses a key from the Claude Console: <https://platform.claude.com>.
- How AREA will store keys per user (encrypted, in the database): not decided yet. Until then the key is one global environment variable per provider.

## Sources

- Groq: <https://console.groq.com/docs/quickstart>, <https://console.groq.com/docs/rate-limits>, <https://console.groq.com/docs/openai>
- Gemini: <https://aistudio.google.com/docs/api-key>, <https://aistudio.google.com/docs/rate-limits>, <https://aistudio.google.com/docs/openai.md>
- Mistral: <https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key>, <https://docs.mistral.ai/admin/billing-usage/billing>, <https://docs.mistral.ai/inference/pricing>, <https://docs.mistral.ai/inference/rate-limits>
