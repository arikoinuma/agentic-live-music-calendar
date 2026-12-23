"""The process's configuration, read once at import from the environment and `apps/api/.env`.

HOW TO READ THIS
  * `Settings` declares every variable the API and the worker read. `docs/dev/environments.md` lists the same
    variables per environment, and `app/tests/test_environments_doc.py` fails if the two drift.
  * `app_env` says which of four places the process believes it is in ([C3-D3: four APP_ENV values]). `environment_problem` compares
    that belief with where the process actually is, and the validator on `Settings` refuses to build on a
    mismatch ([C3-D4: refuse versus warn on mismatch]), so a wrong connection string stops the process instead of writing to the wrong database.
  * A second validator refuses a bad `FLAG_*` variable the same way (`app/flags.py`, [C3.1-D12: startup refusal of bad flags]).
  * `settings = Settings()` runs at import, so a bad configuration fails at startup for every entry point:
    the API, the worker, Alembic and the tests.

docs/dev/implementations/alpha/c3-environments-and-deploy.md, C3-D3, C3-D4, [C3-K1: is the fill-in gap right]; c3.1-feature-flags.md, C3.1-D12.
"""

import os
from typing import Literal, Self
from urllib.parse import urlparse

from pydantic import Field, SecretStr, ValidationInfo, field_validator, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

from app.flags import environment_problems
from app.local_hosts import is_local_host

# The four places a process can be ([C3-D3: four APP_ENV values]). `local` is a laptop (or CI); the other three are hosted
# ([Dep-D1: Three environments: hosted dev, staging and production]). A `Literal`, as `log_format` below does, so a typo such as "prodution" fails at startup instead of
# becoming a fifth environment that no check applies to.
AppEnv = Literal["local", "dev", "staging", "prod"]


def environment_problem(
    app_env: AppEnv,
    database_url: str,
    railway_name: str | None,
    *,
    mongodb_uri: str | None = None,
    mongodb_database: str = "calendar",
    r2_bucket: str | None = None,
) -> str | None:
    """What is wrong with this configuration, as a sentence, or `None` when `app_env` agrees with where we are.

    Pure: it reads nothing from the process, which is what lets `test_config.py` drive it as a table. It checks
    five independent things, because the realistic mistake is a copied variable set and not a typo: Railway's
    "copy variables from Production" brings `DATABASE_URL` and `APP_ENV=prod` into staging together, so a rule
    that only compared `APP_ENV` with the database host would pass it ([C3-D4: refuse versus warn on mismatch]).

      a) a `local` process uses a local database, and a hosted one does not;
      b) when Railway says which environment this is, it must be the one `app_env` names;
      c) on a hosted database the login role ends in the environment (`calendar_staging`);
      d) when a HOSTED MongoDB is configured (a local one is skipped, as a local Postgres is in (a)), `prod` uses
         the `calendar` database and every other hosted value uses `calendar_<env>`;
      e) when an R2 bucket is configured ([C9-D9: fifth environment check for buckets]), a hosted environment's bucket ends `-<app_env>`, and a laptop's does not
         end `-dev`, `-staging` or `-prod`. Unset or blank is skipped (a laptop with no bucket runs with snapshots off).
    """
    # Five independent checks rather than one, because the realistic mistake is a copied variable set, not a
    # typo ([C3-D4: refuse versus warn on mismatch], [C3-K1: is the fill-in gap right]). Each fires on its own cause and passes on its own cause, so deleting one turns a
    # distinct row of `test_environment_rule` red. `make_url` parses the connection string, so an IPv6 host or
    # an `@` in a password cannot fool it as a string split would.
    url = make_url(database_url)
    host = url.host or ""
    role = url.username or ""

    # a) local vs hosted database
    local_db = is_local_host(host)
    if (app_env == "local") != local_db:
        return f"APP_ENV={app_env} but the database host is {host!r}"

    # b) Railway's own environment name. Railway sets it per environment and "copy variables" does not copy it,
    # so it catches a staging service holding production's variables. Absent (laptop, Vercel) is not a mismatch.
    expected = {"production": "prod", "staging": "staging", "dev": "dev"}
    if railway_name and expected.get(railway_name.lower()) != app_env:
        return f"APP_ENV={app_env} but Railway says this is {railway_name!r}"

    # c) the login role is the marker on a hosted database (`calendar_staging`), catching a pasted URL.
    if app_env != "local" and not role.endswith(f"_{app_env}"):
        return f"APP_ENV={app_env} but the database role is {role!r}"

    # d) the MongoDB database name. The setting's default, `calendar`, is production's name, so a lower
    # environment that forgets it would stage into production's database. Skipped for a local MongoDB, the same
    # split (a) makes for Postgres, so a laptop that keeps its Docker `MONGODB_URI` is not refused ([C3-CR1-1: check refuses laptop runbook commands]).
    want = "calendar" if app_env == "prod" else f"calendar_{app_env}"
    mongo_host = urlparse(mongodb_uri or "").hostname or ""
    if mongo_host != "" and not is_local_host(mongo_host) and mongodb_database != want:
        return f"APP_ENV={app_env} but the MongoDB database is {mongodb_database!r}"

    # e) the R2 bucket ([C9-D9: fifth environment check for buckets]). Same reason as (d): "copy variables from Production" would bring `R2_BUCKET` and its
    # credentials into staging together, and a staging worker would then write into production's bucket; `APP_ENV` alone
    # would not notice. A hosted environment's bucket carries its environment as a suffix (`…-staging`; the topology
    # table in alpha-deployment-plan.md §4.1 names them `-dev`, `-staging`, `-prod`). A laptop normally has no bucket at
    # all; if it has one for exercising the write on purpose it is `…-local`, never a hosted one, `-dev` included:
    # object keys carry no environment and every database numbers runs from 1, so a laptop's run 412 of venue 3 would
    # overwrite staging's (or the dev worker's) object of the same key ([C9-PR1-4: laptop can point at staging bucket], [C9-CR1-3: dev bucket sharing for laptops]).
    bucket = (r2_bucket or "").strip()
    if bucket:
        if app_env == "local":
            if bucket.endswith(("-dev", "-staging", "-prod")):
                return (
                    f"APP_ENV=local but R2_BUCKET {bucket!r} is a hosted environment's bucket "
                    "(leave R2_* unset on a laptop, or use a bucket ending -local)"
                )
        elif not bucket.endswith(f"-{app_env}"):
            return f"APP_ENV={app_env} but R2_BUCKET {bucket!r} does not end in -{app_env}"
    return None


class Settings(BaseSettings):
    # Real environment variables win over `.env`, which only fills in what isn't set. The relative path is
    # `apps/api/.env`, because every entry point runs with `apps/api/` as its working directory (`uv run`).
    model_config = SettingsConfigDict(env_file=".env")

    # Which place this process believes it is in ([C3-D3: four APP_ENV values]). Defaults to `local` so a hosted service that forgets
    # the variable behaves as a laptop, and the consistency rule below then refuses a hosted database for it.
    app_env: AppEnv = "local"

    # Railway sets this itself, to the name of the environment the service runs in ("production", "staging",
    # "dev"); it is not copied between environments, which is why the rule trusts it ([C3-D4: refuse versus warn on mismatch] b). Absent locally
    # and on Vercel.
    railway_environment_name: str | None = None

    # The Postgres connection string (`DATABASE_URL`; pydantic-settings matches names case-insensitively).
    # Required, with no default: a process that doesn't know its database should not start.
    database_url: str

    # The model the page call uses (and the default for every other call). Locally an Ollama tag; hosted, the
    # provider's model id (C6). The API never calls a model, so a hosted API service carries only a placeholder.
    model_name: str

    # Where the worker's model calls go (C6-D2). ONE endpoint for every call site, with a model name per role
    # below: every hosted call goes to the same provider, so one URL and one key per environment is one value
    # to keep in step, not four. The URL has NO default in code (Ari's comment on PR 80): it comes only from the
    # `MODEL_BASE_URL` environment variable. A laptop sets it in `.env` (`.env.example` has the local Ollama's
    # line), a hosted worker sets it in its service variables. It is optional here because the hosted API builds
    # `Settings` too, never sets it, and must still start ([C6-PR1-1: environment check would refuse hosted API]); the rule that a WORKER must have one, and
    # that a hosted one must not point at localhost, lives in the worker's start-up
    # (`agent_worker.main.model_endpoint_problem`), not in the validator below.
    model_base_url: str | None = None
    # A `SecretStr`, so a `Settings` repr, a log line or a validation traceback cannot print the key ([C6-PR1-7: DeepInfra key location stated three ways]).
    # "ollama" is the placeholder the OpenAI client requires and Ollama ignores.
    model_api_key: SecretStr = SecretStr("ollama")
    # Decides which provider-specific request options are sent (`agent_worker.llm.request_kwargs`, [C6-D5: provider-specific request options]).
    model_provider: Literal["ollama", "openai_compatible"] = "ollama"
    # A role's own model, or None to use `model_name`. The act splitter is the one call a larger model is
    # expected to help ([A2.1-E1: larger model for the act splitter only]); the status question and reconcile's artist matcher can follow separately.
    # An empty string (`SPLITTER_MODEL_NAME=` left blank) means "not configured".
    splitter_model_name: str | None = None
    status_model_name: str | None = None
    matcher_model_name: str | None = None
    # One model request's time limit and the OpenAI SDK's retries (Beta2-D8). The defaults are the SDK's own, so nothing
    # changed by naming them; the connect limit stays 5 seconds (`agent_worker.llm.build_clients`).
    model_timeout_seconds: float = Field(default=600, gt=0)
    model_max_retries: int = Field(default=2, ge=0)

    # The larger model the third retry attempt escalates to (arch-initial.md §7: "larger model
    # second"; agent_worker/policy.py). Optional and unset by default: the development laptop can't
    # run a larger model ([A2.1-E1: larger model for the act splitter only]), so tier 3 then reruns the same model with the full retry hint
    # and the attempt record says no escalation happened. It must be a model the configured endpoint serves.
    escalation_model_name: str | None = None

    # MongoDB, where the worker stages each extraction attempt's raw record before validation judges it
    # (arch-initial.md §6; docs/dev/implementations/alpha/a4-auditability.md, [A4-D3: Mongo runs locally in docker compose] and [A4-D4: extraction record lives in Mongo staging]). Locally this is the
    # docker-compose `mongo` service; Atlas is C3's (the databases) and C8's (the worker). Optional here because the API never uses it; the
    # worker's entry point refuses to start without it, since an audit trail that silently skips its raw
    # record isn't auditable.
    mongodb_uri: str | None = None
    mongodb_database: str = "calendar"

    # How the worker renders log lines (app/log_config.py, [A4-D7: log format depends on terminal]): "auto" picks a readable console format on a
    # terminal and JSON otherwise, so a cron job on Railway gets JSON without configuration.
    log_format: Literal["auto", "console", "json"] = "auto"

    # Cloudflare R2, where the worker stores each fetched page (C9; docs/dev/implementations/alpha/c9-r2-snapshots.md). All four
    # are optional here because the API never uses them. The WORKER's start-up decides what is required
    # (`agent_worker.snapshots.snapshot_config_problem`, [C9-D8: two checks in fixed order]): a hosted worker needs all four, a laptop none (snapshots
    # off) or all four. The secret is a `SecretStr` so a `Settings` repr, a log line or a validation traceback cannot print it.
    r2_endpoint_url: str | None = None
    r2_access_key_id: str | None = None
    r2_secret_access_key: SecretStr | None = None
    r2_bucket: str | None = None

    # The secret the Next.js server sends in `X-Api-Secret` (C10; `app/security.py`). Unset on a laptop means the API
    # serves openly; a hosted API refuses to start without a long enough one, a rule that lives in the API's lifespan and
    # not here, so the worker, the migration pre-deploy and Alembic (which all build `Settings`) are unaffected ([C10-D9: unset secret serves openly locally only]).
    # A `SecretStr`, so a `Settings` repr, a log line or a validation traceback cannot print it ([C10-D8: check lives in security.py]).
    api_shared_secret: SecretStr | None = None

    # A blank or whitespace value (a dashboard variable created and left empty) is "not set", so every later check compares
    # `None` and never `""` or `SecretStr("")`, which is truthy as an object ([C9-PR1-11: blank-means-unset has no mechanism], and for the shared secret [C10-D8: check lives in security.py]:
    # an empty secret would be matched by every empty header). `mode="before"` sees the raw string. The shared secret is
    # also STRIPPED ([C10-CR1-1: secret normalized differently each side]): a value pasted into a dashboard with a trailing newline would otherwise be kept, and no
    # caller can ever send it (an HTTP header value cannot carry surrounding whitespace), so the API would start green and
    # answer 401 to every call.
    @field_validator(
        "r2_endpoint_url",
        "r2_access_key_id",
        "r2_secret_access_key",
        "r2_bucket",
        "api_shared_secret",
        mode="before",
    )
    @classmethod
    def _blank_value_is_unset(cls, value: object, info: ValidationInfo) -> object:
        if isinstance(value, str):
            if not value.strip():
                return None
            if info.field_name == "api_shared_secret":
                return value.strip()
        return value

    # Refuse to start when `app_env` disagrees with where the process is ([C3-D4: refuse versus warn on mismatch]). Runs once, after every field
    # is read; the message reaches whoever reads the traceback, so it names the disagreement.
    @model_validator(mode="after")
    def _environment_agrees_with_reality(self) -> Self:
        problem = environment_problem(
            self.app_env,
            self.database_url,
            self.railway_environment_name,
            mongodb_uri=self.mongodb_uri,
            mongodb_database=self.mongodb_database,
            r2_bucket=self.r2_bucket,
        )
        if problem:
            raise ValueError(problem)
        return self

    # Refuse to start on a bad `FLAG_*` variable ([C3.1-D12: startup refusal of bad flags]): one that names no registered flag, a metro override on
    # an environment-scoped flag, a flag the Python code base does not read, or a value other than `true`/`false`.
    # Feature flags are read from the PROCESS environment only ([C3.1-D11: values from process environment only]), so this checks `os.environ`, not a
    # field: no `Settings` field is added, and `.env` still refuses a `FLAG_*` line as it refuses any unknown key.
    # A second validator rather than a branch of the first, so each message says which rule it is.
    @model_validator(mode="after")
    def _feature_flag_variables_are_valid(self) -> Self:
        problems = environment_problems(os.environ)
        if problems:
            raise ValueError("; ".join(problems))
        return self


# The one shared instance. Every module imports this object rather than building its own, so the environment is
# read and checked once, at import (see the module docstring).

settings = Settings()
