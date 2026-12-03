# Throughline

A small RAG app for IS 373. A therapist asks a question about a client in their own words, and the app answers only from that client's session transcripts, linking every claim to the passage it came from. When the transcripts don't cover something, it says so.

Agreed decisions, evidence and links to every issue are in [SPEC.md](SPEC.md).

All six transcripts are fictional: one invented client (Jenny Alvarez) and therapist (Dr. Aris Thorne) over six weekly sessions. This is a class prototype, so it is not a clinical tool and must not hold real patient data. The planning record, including the decision trail and evaluation questions, lives in [is373-individual-planning](https://github.com/mcbridgeee/is373-individual-planning/blob/main/2-rag-technical.md).

## Using it

After logging in, a therapist lands in a chat about their client. Each visit starts a fresh chat, and past chats are listed in the menu. One message box does everything: a question gets an answer with a small chip after each claim, and clicking a chip opens that passage with the exchanges around it (beside the chat on a computer, as a sheet on a phone). "Sources" under an answer lists every passage it used. A follow-up like "did it help right away?" is read together with the previous question, and the model sees the last two turns only to understand what the question refers to; its citations are still checked against the passages retrieved for this question. Dropping a `.md` transcript in with + imports it, and "who has she talked about?" lists the people the app has learned. Sessions, the people list and settings sit behind the menu, and the app can be added to a phone's home screen. "Keep me signed in on this device" makes the session last two weeks instead of 15 minutes. The design history is in [docs/progress](docs/progress).

## How it works

```
corpus/S0x.md
  → parse: frontmatter becomes metadata (id, session_date); only the transcript body is indexed
  → chunk: one chunk per speaker exchange (Dr. Thorne's turn plus Jenny's answer), IDs like S02-C004
           and, for the chunking experiment, fixed 500-character chunks (S02-F003)
  → store: SQLite FTS5 for the keyword baseline, Chroma with all-MiniLM-L6-v2 for vector search
  → upload (therapists with access): a new or changed session replaces its old passages; an identical one changes nothing
  → people: when a session is added, the model lists who it mentions and their role ("Ashley: sister")
  → ask (therapists with access): retrieve the top 8 passages, by default blending meaning and exact words (hybrid); either one alone is still selectable for comparison;
           a question that uses a role ("her sister") also searches the name
  → answer: Groq (openai/gpt-oss-20b) answers from those passages only, citing [S02-C004]
  → check: citations to passages that weren't retrieved, or no citations at all, show a warning
```

The frontmatter's `planted_content` list holds the answers to my evaluation questions, so the parser drops it before anything is indexed. Otherwise retrieval would get the answers for free, and the keyword baseline would wrongly match S02 for "sleep."

Importing is idempotent because each session is stored with a hash of its body: re-importing an unchanged file does nothing, while a changed file replaces its old chunks in both indexes.

## Who can see what

- **Therapists** read transcripts, ask questions and upload new sessions, but only for clients they have been given access to.
- **Admins** give and remove that access, and every change is logged with who made it and when. Admins can't open transcripts or ask questions, and an admin account can never be given access.
- **Clients** have no accounts.

The demo has one fictional client linked to one demo therapist. Sharing a client with another provider, such as a psychiatrist or primary care doctor, would need the client's recorded consent (a release of information), so it is documented as future work rather than built.

The account system (signup, login, sessions, CSRF, roles) comes from my [App Studio](https://github.com/mcbridgeee/is373-app-studio) work, where the "member" role becomes a therapist. Signup is closed on the hosted demo, so reviewers use the demo account.

## Run it locally

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements-dev.txt
.venv/bin/python -m app.manage create-user demo      # asks for a 15+ character password
.venv/bin/python -m app.manage grant demo            # give the demo therapist access to the client
.venv/bin/uvicorn app.main:create_app --factory --reload
```

Open http://127.0.0.1:8000, log in, then go to Ask. Without a `GROQ_API_KEY` the app still retrieves and shows passages, but it doesn't write an answer. The first run downloads the embedding model (about 80 MB); set `RAG_EMBEDDER=hash` to skip it, which swaps in a word-matching stand-in that is only good for tests.

```sh
RAG_EMBEDDER=hash .venv/bin/python -m pytest -q
```

## Deploy on the droplet

The droplet already runs Traefik from the class hosting stack, so this app joins Traefik's `hosting-web` network the same way the quiz does and publishes no public port.

1. Point an A record for `rag.bmctiernan.com` at the droplet's IP.
2. On the droplet:

   ```sh
   git clone https://github.com/mcbridgeee/is373-rag-app.git ~/is373-rag-app
   cd ~/is373-rag-app
   cp .env.example .env    # then fill in APP_SECRET and GROQ_API_KEY
   docker compose up -d --build
   docker compose exec app python -m app.manage create-user demo
   docker compose exec app python -m app.manage grant demo
   docker compose exec app python -m app.manage create-user bridge-admin --admin   # optional
   curl -s -H 'Host: rag.bmctiernan.com' http://127.0.0.1:8095/health
   ```

3. To update later: `git pull && docker compose up -d --build`. The indexes live in the `rag-data` volume, so they survive restarts, and unchanged transcripts are skipped on startup.

### Check a restart

`/health` reports the number of sessions and stored chunks, and what the last startup import did to each transcript. Read it, restart, and read it again:

```sh
curl -s https://rag.bmctiernan.com/health
sudo docker compose restart app
curl -s https://rag.bmctiernan.com/health
```

After a restart the counts should match and `startup_import` should say every session was `unchanged`, which also shows that repeating an import adds no duplicates.

## Versions

| Part | Version |
| --- | --- |
| Python | 3.12 (`python:3.12-slim` image) |
| Web framework | FastAPI 0.162.0, Uvicorn 0.54.0 |
| Vector database | Chroma 1.5.9, stored in the `rag-data` Docker volume |
| Keyword search | SQLite FTS5 (built into Python's SQLite) |
| Embedding model | all-MiniLM-L6-v2 (Chroma's default ONNX model, baked into the image) |
| Generation model | `openai/gpt-oss-20b` on Groq's free tier, temperature 0, 500 output tokens at most |

The full list of pinned libraries is in `requirements.txt`. `/health` also shows the generation model the server is using.

## Evaluation

`scripts/evaluate.py` runs the six planned questions (Q1 to Q6) through the keyword baseline, vector search with exchange chunks, and vector search with fixed chunks, then records which sessions each one retrieved against the sessions I planted the answers in. Run it in the container so it uses the real embedding model:

```sh
docker compose exec app python scripts/evaluate.py --answers
```

## Limits

Fictional transcripts are shorter and cleaner than real recordings, so results here don't show how the app would handle messy audio. Retrieval also returns only the top five passages, which means "how many" and "has she ever" questions can be wrong even when every retrieved passage is right; Q6 tests this directly. A real deployment would need HIPAA compliance, client consent, a business associate agreement with the AI provider, encryption and access logging, none of which this prototype has.
