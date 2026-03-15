# privatellm

FastAPI service for generating articles using the OpenAI **Responses API**.

## Environment

Set your API key (or put it in a `.env` file in the repo root):

```bash
export OPENAI_API_KEY=...
```

Optional: override the default article prompt template:

```bash
export ARTICLE_PROMPT_PATH=/absolute/path/to/article_prompt.txt
```

## Run (Docker)

Create a `.env` file in the repo root (docker compose reads it):

```bash
OPENAI_API_KEY=...

# Optional: override DB connection string
# DATABASE_URL=mysql+pymysql://privatellm:privatellm@mysql:3306/privatellm

# Optional: override the default article prompt template
# ARTICLE_PROMPT_PATH=/absolute/path/to/article_prompt.txt
```

```bash
docker compose up --build
```

Then open:

- Health: `GET http://localhost:8000/health`
- Generate article: `POST http://localhost:8000/v1/articles:generate`
- Get stored article: `GET http://localhost:8000/v1/articles/{id}`
- List stored articles: `GET http://localhost:8000/v1/articles?limit=50&offset=0`
- Generate keywords: `POST http://localhost:8000/v1/keywords:generate`
- Export Astro blog zip: `GET http://localhost:8000/v1/astro:export`

Example:

```bash
curl -s \
  -X POST http://localhost:8000/v1/articles:generate \
  -H 'Content-Type: application/json' \
  -d '{"topic":"Private LLM","primary_keyword":"private llm","secondary_keywords":["local ai","open source llm"]}'

# Generate keywords from topic only
curl -s \
  -X POST http://localhost:8000/v1/keywords:generate \
  -H 'Content-Type: application/json' \
  -d '{"topic":"Private LLM"}'

# Generate article with only a topic (keywords auto-generated)
curl -s \
  -X POST http://localhost:8000/v1/articles:generate \
  -H 'Content-Type: application/json' \
  -d '{"topic":"Private LLM"}'
```

## Run (local)

```bash
python3 -m pip install -r requirements.txt
uvicorn privatellm.api.app:app --host 0.0.0.0 --port 8000
```

## Export an Astro blog project

To export your stored articles into an **Astro** blog project:

- `GET /v1/astro:export`

### Set the canonical site URL (recommended for SEO)

The export contains OpenGraph/Twitter metadata and an `astro.config.mjs` `site` value.
By default, the API uses a placeholder `https://example.com/`.

Set this environment variable to your deployed URL to ensure exports contain correct
canonical URLs:

```bash
export ASTRO_SITE_URL='https://localllm-9h1.pages.dev/'
```

This downloads a zip containing an Astro project (source files). After unzipping:

```bash
npm install
npm run dev

# optional, but recommended for correct sitemap URLs when building:
export SITE=https://example.com
npm run build
```

### MySQL (local)

If you run the API locally but want to use the Docker MySQL, set:

```bash
export DATABASE_URL='mysql+pymysql://privatellm:privatellm@127.0.0.1:3306/privatellm'
```

Then start only MySQL:

```bash
docker compose up -d mysql
```