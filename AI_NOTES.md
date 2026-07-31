# AI Notes

I used Claude to help build this assignment. Here's exactly how.

## 1. What was AI-generated vs. written by me

**AI-generated, then reviewed/edited by me:**
- The overall project skeleton (`src/main.py`, `src/models.py`, `src/storage.py`) —
  Claude produced a first draft based on my spec (FastAPI, JSON-file storage,
  the 5 required operations).
- The pytest suite in `tests/test_api.py` — Claude wrote the initial set of
  test cases covering the happy paths and obvious edge cases (404s, validation
  errors).
- README.md structure and wording.

**My own decisions / things I changed by hand:**
- I choose FastAPI over Flask because it gives me request validation
  (Pydantic) and free Swagger docs at `/docs` with very little extra code —
  useful since the brief mentioned OpenAPI docs as a bonus option.
- I moved the `GET /expenses/totals/summary` route definition to *before*
  `GET /expenses/{expense_id}` in the file. Claude's first draft had it after,
  which meant FastAPI tried to match `"totals"` against the `{expense_id}: int`
  path parameter and returned a 422 instead of the totals payload. I caught
  this by actually running the server and hitting the endpoint with curl,
  not just reading the code.
- I added the `@field_validator` that strips/rejects blank `title` and
  `category` strings (e.g. `"   "`). Claude's original model only checked
  `min_length=1`, which doesn't catch whitespace-only strings — I found this
  while writing test cases and asked Claude to fix it.
- I made category filtering case-insensitive (`GET /expenses?category=food`
  should match `"Food"`). This wasn't in Claude's first draft; I asked for it
  because I've been bitten by case-sensitive filters in real APIs before.
- I decided IDs should never be reused after a delete (auto-incrementing
  counter that keeps climbing rather than reusing freed slots), and wrote
  `test_ids_increment_and_are_not_reused_after_delete` myself to lock that
  behavior in.

## 2. What I validated, tested, or changed, and why

- **Ran the actual server** with `uvicorn` and hit every endpoint with `curl`
  before trusting any of it — this is how I caught the totals/route-ordering
  bug described above.
- **Ran `pytest` on a clean checkout** (fresh venv, `pip install -r
  requirements.txt`, then `pytest`) to make sure the commands in the README
  actually work as written, since the assignment says submissions are
  evaluated by an automated process that runs them exactly as documented.
- **Checked amount validation**: confirmed `amount=0` and `amount=-10` are
  both rejected with `422`, not just negative numbers — Claude's first draft
  only used `gt=0` conceptually in a docstring but I made sure it was
  actually enforced with Pydantic's `Field(gt=0)`.
- **Checked persistence**: verified that expenses added via the running
  server are written to `data/expenses.json` and reloaded correctly if the
  process restarts, since the brief allows JSON-file storage as a persistence
  option.

## 3. AI suggestions I didn't use, and why

- **Claude suggested using a database (SQLite) via SQLAlchemy** for the
  storage layer "for better structure." I didn't use this — the assignment
  explicitly says no database is required, and adding SQLAlchemy would mean
  more moving parts (migrations, session management) for zero real benefit
  at this scale. A plain JSON-file store is easier to read and review.
- **Claude suggested adding a full CRUD "update expense" (PUT/PATCH)
  endpoint** beyond what was asked. I left it out — the spec lists Add,
  View, Filter, Total, and Delete only, and I'd rather submit exactly what
  was asked for than pad the surface area (and the bonus list already caps
  at one optional feature).
- **Claude suggested Docker support as the bonus feature.** I considered it,
  but since the brief says to pick *at most one* bonus and it's optional, I
  decided the OpenAPI/Swagger docs (which FastAPI gives for free at `/docs`
  once you have proper Pydantic models) were a better use of the remaining
  time than writing and testing a Dockerfile — it also has no extra
  packaging risk on the reviewer's machine.
- **Claude's first draft of the delete endpoint returned a 200 with a
  confirmation message body.** I changed it to a bare `204 No Content`,
  which is the more conventional REST response for a successful delete with
  nothing to return.
