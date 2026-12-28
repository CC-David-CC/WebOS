# Shared assistant for the two WebOS chat clients

AI Chat can additionally [share selected NoteCraft pages](../ai-chat/NOTECRAFT-OPENVIKING.md) in this candidate.

[Use OpenViking on ksu.codes](https://github.com/CC-David-CC/open-webui/blob/webos/craft-live/webos/USING-OPENVIKING.md) for a step-by-step demo with two sample documents. This page describes the integration for maintainers.

The [editor controls and replay guide](../../docs/craft-editor-control.md) covers the separate Desktop permission for an open WordCraft, GridCraft or PdfCraft window. OpenViking ranks passages from permitted sources. Desktop and the native editor check each requested change. Both chat apps retain the existing account billing paths.

The OpenViking worker ranks eligible document passages. The WebOS application database owns the profile, explicit facts, user-defined commands, context choices and cleanup queue. Both clients retain their own conversations. WebOS Chat is unchanged.

## Controls

Choose **Office** and **Open WebUI** or **AI Chat** after signing in. **Sources and tools** sits on the right in a wide window. In a narrower or shorter window the button above the conversation opens a drawer. **Files**, **Settings** and **Tools** take the user directly to each group. **Hide** or **Close** preserves the draft. Only a request to open an app can start it, subject to its permissions and confirmations.

Open **Office > Assistant** to manage shared settings and compare the two apps’ defaults. You can also open **Assistant** inside AI Chat or Open WebUI. The desktop window does not open a conversation or issue a model request. Use **Reload saved settings** after edits in another window. Save each change before editing another section.

For the signed-in launcher, include `--assistant signed-in --ai-chat enabled --open-webui enabled` in the viewer build and enable the shared assistant backend described below. The launcher is optional. It adds no database table, changes no saved defaults and leaves conversation overrides in place. The desktop owns the settings window in `platform/desktop/assistant.mjs`. OpenViking remains private.

Save a name and instructions, confirm selected text or a typed memory, edit or forget a fact, or define a short command like `/brief`. Type the command at the start of your message. Changes affect fresh turns. The information and tool switches on a new chat set defaults for that app. Saved threads can override them. Turning off preferences excludes the profile, skills and saved facts. Turning off search sends the authorized text directly when it fits. In AI Chat, choose **Pause** or **Remove** to suspend or end a grant. In Open WebUI detach a draft upload or start a fresh chat to leave earlier attachments out. An uploaded file can remain in storage. Old replies can still contain quotes.

In Files, choose one synchronized TXT, MD or DOCX and **Ask AI Chat**. The file is attached to a new draft in Read mode after a digest check. Ask a question, then click a source to see the verified excerpt. Enable Edit explicitly for revisions. Open WebUI uses its own uploaded files. Its native file tools also check membership when called.

Use `/open Calculator`, `/calculate 6*7`, `/files` or `/weather London` in either composer. Confirm the action in the parent desktop. Results appear in the toolbar and stay out of model context. Place search sends the city to WebOS Weather, then asks before loading the forecast. Check the time and stale flag. Files lists up to 50 names in the visible folder. Opening a window grants no document access. Open WebUI retains its separate per-turn discovery of registered desktop commands. AI Chat retains the confirmed WordCraft save path. A skill cannot add permissions.

## How the pieces fit

| Component | Role |
| --- | --- |
| `platform/desktop/active-system/desktop-apps.js` and `style.css` | Mount the panel next to the existing chat frame. Scope settings to a verified conversation, close pending prompts on navigation and keep keyboard focus inside the open drawer. |
| `platform/desktop/assistant.mjs` | Manage the shared account profile, memories and prompts, plus defaults for each app. |
| `apps/open-webui/webos/app.mjs` and `src/lib/utils/webosDocuments.js` in that app | Exchange attachment names, states and picker availability with the signed-in composer. Open WebUI owns the local file picker, upload and its saved chat history. |
| `apps/ai-chat/webos/app.mjs` | Display account file grants, pending confirmations, source excerpts, the cost meter and per-conversation access controls. |
| `scripts/webos_compute/assistant.py` | Store profile, optional shared information and browser tool choices. Compare the displayed information pair or tool revision before accepting a change. |
| `scripts/webos_compute/retrieval.py` and `scripts/open_webui_sso.py` | Rank passages within the current account, app and conversation. Recheck file identity when opening a source. |

The menu asks for settings only after a valid conversation reply. A new-chat reply selects the app default. A missing or invalid reply leaves the controls unavailable. Each saved conversation can override the information pair and the tool pair independently. The current editors send the previously displayed information choices in `expected`. The service compares them inside a transaction, including defaults inherited by a conversation. Earlier clients can still send the legacy pair. Reload older desktop tabs to use the new check.

## How citations survive a reload

Ranked text has two references. The model copies a short marker that is valid only for its current answer. The chat keeps the original opaque passage ID for the source button. Both clients translate exact markers using the ordered passages from that answer. They keep unknown markers unverified. A model copying one wrong letter cannot select another passage.

AI Chat creates the mapping in `scripts/webos_compute/ai_chat.py`. Open WebUI requests it through the private context exchange with a fresh nine-digit key. The backend checks the mapping against the key, order and complete set of passage IDs before it saves the source buttons. During a rolling update, a peer without this extension uses the original labels. Whole-file reads and saved memories never issue passage IDs.

The short marker grants no access. Opening a source still checks the signed-in account, chat, file grant and version. Deleting a file can make the source unavailable while the answer remains in history.

## Test a matching set of pins

Use the WebOS parent checkout with its pinned components. In the two chat apps run the Node checks from the parent directory. The desktop scripts need Python, Playwright and Chromium.

```sh
node --test apps/open-webui/webos/*.test.mjs
node --test apps/ai-chat/webos/tests/*.test.mjs
node --test tests/open-webui-package.test.mjs
python3 platform/desktop/tests/assistant-sidebar.py
python3 platform/desktop/tests/assistant-window.py
```

In `apps/open-webui`, use a Python environment with the app's slim requirements
to run `python3 -B webos/upload_deletion.py` and `python3 -B webos/reply_text.py`.
The first check exercises real TXT, Markdown and DOCX uploads and deletion
without contacting a model. Deploy the slim WebOS loaders in
`backend/open_webui/retrieval/loaders/{local,main}.py` together. Word body
text is read locally with the existing XML library.

With the isolated PostgreSQL schema and local ranking services described below, set `TEST_CHAT_FILES_SERVICE` to the disposable service name. Use a local test account database only. Run the integration checks with the gateway dependencies installed.

```sh
PYTHONPATH=scripts:platform/accounts/src:platform/storage/src:platform/ledger/src:platform/runtime/src \
  TEST_OPENVIKING=1 python3 -m pytest -q tests/test_assistant_integration.py tests/test_document_access.py tests/test_ai_chat_citations.py
```

Rebuild the Open WebUI frontend from the pinned source, then package the matching WebOS launchers, desktop scripts and stylesheet. Deploy the compatible settings handler and frontend together. Retain earlier content-addressed assets for already open clients. Verify both a wide window and a phone-sized window, including file removal, settings changes, switching conversations during pending changes and permission revocation. Keep a known working viewer and matching service files available for rollback.

## Local setup

Use a private network namespace or single-user machine, a new database cluster and a private directory outside the checkout. Never reuse production secrets, volumes, worker sockets or service entries. Source pins are in the parent git tree. Initialize the four changed client components and platform/openviking at those pins. Build the fork on Linux with Python 3.12, Rust, OpenSSL development libraries, a C toolchain and uv. From the assembly root run

```sh
umask 077
export LAB=/absolute/private/test-directory
mkdir -m 700 -p "$LAB"
uv venv --python 3.12 "$LAB/ov"
OV_SKIP_CPP_BUILD=1 OV_SKIP_OV_BUILD=1 OV_SKIP_STUDIO_BUILD=1 CARGO_BUILD_JOBS=4 \
  uv pip install --python "$LAB/ov/bin/python" './platform/openviking[pgvector]' fastembed==0.10.0
```

Use PostgreSQL with pgvector 0.8 or newer. On the same isolated server as the WebOS application database create a dedicated login without elevated privileges and a dedicated database. Supply the role credential via local authentication or a private service file. As cluster administrator, once on a fresh test server run

```sql
CREATE ROLE ov_worker LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE;
CREATE DATABASE openviking;
REVOKE ALL ON DATABASE openviking FROM PUBLIC;
GRANT CONNECT, TEMP ON DATABASE openviking TO ov_worker;
\connect openviking
CREATE EXTENSION vector WITH SCHEMA public;
REVOKE CREATE ON SCHEMA public FROM PUBLIC;
GRANT USAGE, CREATE ON SCHEMA public TO ov_worker;
```

Restrict the worker login to that database in pg_hba.conf. Give it no WebOS application grants. Point WEBOS_CHAT_FILES_PGSERVICE at the WebOS database containing document grants and use that service's scoped role for chat_role. Apply these transactional migrations in order as the database owner.

```sh
for migration in deploy/ai-chat/document-access.sql deploy/openviking/00*.sql; do
  psql -X -v ON_ERROR_STOP=1 -v chat_role="$CHAT_ROLE" -d "$APP_DATABASE" -f "$migration" || exit 1
done
```

Use the redacted .env.example as a list of settings. Generate independent secrets with `openssl rand -hex 32`. Keep the tenant and signing secret stable across restarts. Prefetch BAAI/bge-small-en-v1.5 into a protected local FastEmbed cache, then restrict outbound access. The model is English-oriented, runs on CPU with two threads and produces 384 dimensions. The endpoint allows two concurrent batches of up to 64 inputs, 4096 characters per input and fewer than 512 tokenizer tokens. It returns separate prompt token counts. No paid completion is used to plan retrieval. The required VLM config points to a disabled model on the local embedding-only server.

Start each long-running process separately with the appropriate private environment. Run configure.py once. It checks the live width and writes mode 0600. Keep the AGFS workspace and cache protected as private document data. Disable HTTP body logging and access logs. Neither internal context routes nor worker ports belong behind a public proxy.

```sh
. "$LAB/ov/bin/activate"
uvicorn --app-dir deploy/openviking embed:app --host 127.0.0.1 --port 19134 --no-access-log
python deploy/openviking/configure.py "$LAB/workspace"
export OPENVIKING_CONFIG_FILE="$LAB/workspace/ov.conf"
openviking-server --config "$OPENVIKING_CONFIG_FILE"
python deploy/openviking/health.py
```

The health probe needs the local embedding credential and database DSN. Run it in an administrative test shell. Verify pgvector rows before and after a test with the collection tables listed by `psql -d openviking -c '\dt'`. WebOS only calls authenticated loopback endpoints under the deployment tenant, opaque user and ordinary user role. The customer-facing clients receive no retrieval key, DSN or namespace.

## Integration and recovery

The signed WebOS gateway serves assistant operations and the private session-bound Open WebUI context exchange. Enable WEBOS_ASSISTANT in the WebUI backend only after the WebOS service is configured. Preserve the native session exchange, upload extraction, BYPASS_EMBEDDING_AND_RETRIEVAL and billing configuration. The AI Chat gateway requires the existing WordCraft executable, chat grants, route catalog, private state directory and chat-dispatch credential. Its metered path uses the signed Unix channel to the inference service. Open WebUI uses its account-bound OpenAI endpoint and webui-receipts. Search never enters these charging paths. CPU continuation and compaction paths keep their native history protocol and skip AI Chat's WordCraft context hook.

A query considers up to 12 currently shared documents, 100,000 characters total, at most 256 blocks per document and 400 question characters. Each nonblank extracted line is split into blocks up to 360 characters. The service writes batches of 32 with vectors_only and requires completed vectors. The flat pgvector lookup returns at most three exact level-2 block matches. WebOS reopens the sources and supplies the text itself. An empty selection cannot search. Unavailable search can use a complete direct read with a notice. Oversized direct reads require a narrower selection. Source labels are signed against the original grant and content version.

A background task in the AI Chat gateway sweeps every 30 seconds. Finished versions expire after one day of inactivity. Revoked AI Chat grants schedule cleanup immediately. Open WebUI membership and session checks block access independently of cleanup. Derived data for removed uploads or expired sessions may remain until scope refresh or expiry. A failed write has a five-minute lease and an interrupted delete a two-minute lease. Network calls happen outside the version table transaction. When a restored worker has lost its vectors, an empty search retires the affected scope. After cleanup the next authorized question rebuilds it. For a deliberate lab rebuild, stop traffic, retire the disposable index rows by setting state to 'retired' and expires to now(), restart the gateway and let cleanup drain before asking again. Keep the old credentials until cleanup completes.

Rollback by restoring the previous viewer, chat builds, backend and matching metered service overlays as a set. Remove WEBOS_ASSISTANT and the retrieval environment from chat services. Stop the private workers after draining pending cleanup. Retain all additive tables, original files, both conversation stores, credentials and wallet data. Existing source links need the integration to resolve. No destructive downgrade is required.

See tests/openviking_lab/README.md for browser fixtures and measurements in the assembly.
