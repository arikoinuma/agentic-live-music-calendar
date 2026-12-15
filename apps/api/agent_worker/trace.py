"""The wrapper that makes a graph node leave an audit row (and, for extract, a staging document).

HOW TO READ THIS
  A graph node (nodes.py) is a plain synchronous `state -> state` function. `audited(step, node)` returns a
  new node, `async` from LangGraph's point of view, that does three things in order:

    0. for a reconcile step, first reads the stored calendar through the context's `CalendarReader` and puts it on
       the state (A5): the node is a plain function and can't await the database, so the wrapper does it, as it
       does the audit write. A read that fails raises and stops the run: an unreadable calendar must not look
       like an empty one, or reconcile would insert a duplicate of every show;
    1. runs the sync node in a worker thread (`asyncio.to_thread`), so the blocking model call and HTTP fetch
       don't stall the event loop that the database and MongoDB clients live on (plan [A4-D1: async graph, sync node bodies]);
    2. for an extract step, stages the attempt's raw record in MongoDB (**[A4-K3: stage every extract attempt]**, below); for a fetch step that read a
       page, stores the page in R2 through the context's `SnapshotStore` (C9, below);
    3. for a commit step, awaits the writes the node prepared (A6): `calendar_writer.write_plan`, each show its own
       transaction with its own audit row inside it, so those rows exist before step 4's summary row;
    4. appends this step's audit row through the context's writer, and for reconcile one more row per model
       decision about an artist ([A5-D11: reconcile's audit trail]).

  Keeping this apart from the node bodies is the point of A4-D1: "do the step" stays a pure state transform that
  existing tests call directly, and "record the step" lives here, one wrapper for all six nodes. The row's
  contents are decided by `audit.entry_for` (pure), not here.

  It lives in its own module, not `audit.py`, to keep the imports one-way: audit <- context <- trace <- graph
  (`WorkerContext` holds an `AuditWriter`, so `audit` cannot import `context`).

THE TRAP
  LangGraph injects `runtime` into a node by looking at the node function's own signature. Do not build
  the wrapper with `functools.wraps`: it makes the wrapper report the inner node's signature (which has no
  `runtime` parameter), so LangGraph doesn't inject one and the call fails with
  `TypeError: inner() missing 1 required positional argument: 'runtime'` (verified against langgraph 1.2.11).
  It fails loudly, but the message names the inner node and not the cause.

THE PAGE SNAPSHOT (C9)
  A fetch that read a page is followed by one `put` of that page to the context's `SnapshotStore`, BEFORE the fetch row is
  appended, because the row records the key and the object must exist first ([C9-D6: write lives in trace.audited]). It runs only when the fetch
  succeeded (`fetch_error is None`; `fetch_node` assigns `page_html` BEFORE it raises on an empty page, so `page_html`
  alone is not the test, [C9-PR1-3: write condition incomplete]) and there is a page (an image file has none). When the store raises `SnapshotError`
  the fetch row is STILL written, with a NULL key and the failure in `detail.snapshot_error`, and then the error is
  re-raised so the venue's run stops ([C9-D1: unstorable page fails its venue]): a page that cannot be audited is not carried forward, and the trail says why
  instead of only a log line that Railway's dashboard may show blank.

docs/dev/implementations/alpha/a4-auditability.md, A4-D1; A4-K3; c9-r2-snapshots.md, C9-D1, C9-D6.
"""

import asyncio
from collections.abc import Awaitable, Callable

from langgraph.runtime import Runtime

from agent_worker import staging
from agent_worker.audit import attempt_number, entry_for, model_decision_entries
from agent_worker.calendar_reader import CalendarReader
from agent_worker.calendar_writer import write_plan
from agent_worker.context import WorkerContext
from agent_worker.nodes import metro_today
from agent_worker.reconcile import load_request, prepare_inputs
from agent_worker.snapshots import SnapshotError, SnapshotRef
from agent_worker.state import VenueGraphState
from app.enums import StepType

Node = Callable[[VenueGraphState], VenueGraphState]


async def read_calendar(state: VenueGraphState, reader: CalendarReader) -> VenueGraphState:
    """Put the stored shows and artists reconcile needs on the state (A5).

    Which shows to read comes from the validated page (`reconcile.load_request`): the range is wider than the
    removal window on the left, so a listing dated before today still finds its stored twin. Nothing is read when
    the page gave no dates (a confirmed-empty page): there is nothing to compare, and nothing will be removed ([A5-D2: an empty page removes nothing]).
    """
    inputs = prepare_inputs(
        state.extraction,
        state.validated_extraction,
        state.validation,
        state.fetched_on or metro_today(state.metro_timezone),
    )
    wanted = load_request(inputs)
    if wanted is None:
        state.stored_shows, state.known_artists = [], []
    else:
        state.stored_shows = await reader.stored_shows(state.venue_id, *wanted)
        state.known_artists = await reader.artists()
    return state


def audited(step: StepType, node: Node) -> Callable[..., Awaitable[VenueGraphState]]:
    """Wrap `node` so that its run is followed by its audit row (see the module docstring).

    The return type is `Callable[..., ...]`, not the precise `(state, runtime) -> state` signature, because
    LangGraph's own node protocol (`_NodeWithRuntime`) wants `runtime` keyword-only and mypy rejects the
    positional form at `add_node`. LangGraph calls it by parameter name either way; the test
    `test_the_context_reaches_the_audited_nodes` is what proves the injection works.
    """

    async def run(state: VenueGraphState, runtime: Runtime[WorkerContext]) -> VenueGraphState:
        # (0) Reconcile reads the calendar first (see the module docstring). Not inside the node: it can't await.
        if step is StepType.RECONCILE:
            state = await read_calendar(state, runtime.context.reader)

        # (1) The step itself, off the event loop. `state` here is rebound to what the node returned: the
        # node mutates and returns the same object, and everything below describes what it produced.
        state = await asyncio.to_thread(node, state)

        # (2) Raw staging, extract only.
        staging_id = None
        if step is StepType.EXTRACT:
            #   Raw staging is the record of what the model was asked and what it
            #   said, BEFORE anyone judged it (arch-initial.md §6, bronze before silver), so it is written
            #   on EVERY attempt, unconditionally, failed ones included. A failed call's document (its
            #   error, route and request configuration) is exactly what a person debugging an escalation
            #   needs, and its id goes into this step's audit row, which is what joins the two stores
            #   (plan [A4-D4: extraction record lives in Mongo staging]). `state` is the one the node just returned (line above), because the document
            #   describes what that attempt produced.
            staging_id = await runtime.context.stager.stage(staging.document_for(state))

        # (2b) The fetched page goes to the snapshot store, before the row that records its key ([C9-D6: write lives in trace.audited]; see the module
        # docstring). `snapshot_failure` is held until the row is written and raised after it ([C9-D1: unstorable page fails its venue]).
        snapshot: SnapshotRef | None = None
        snapshot_failure: SnapshotError | None = None
        if step is StepType.FETCH and state.fetch_error is None and state.page_html is not None:
            try:
                snapshot = await runtime.context.snapshots.put(
                    venue_id=state.venue_id,
                    fetched_on=state.fetched_on or metro_today(state.metro_timezone),
                    run_id=state.run_id,
                    page=state.page_html,
                )
            except SnapshotError as err:
                snapshot_failure = err

        # (3) Commit's writes (A6). The node only prepared the operations (it can't await); they are done here, on the
        # event loop that owns the database, each show in its own transaction with its audit row inside it. A failure
        # about one show is recorded and skipped; a lost connection or a bug raises out of here, so NO summary row is
        # written and the run is closed by `run_venue`'s finally (the `unfinished_runs` query finds it).
        if step is StepType.COMMIT:
            state.commit_result = await write_plan(
                state.commit_ops,
                runtime.context.writer,
                runtime.context.audit,
                run_id=state.run_id,
                attempt_number=attempt_number(step, state),
            )

        # (4) The audit row. If the stager above raised, we never get here: a run whose raw record can't be
        # kept stops, it doesn't continue unaudited. For commit this is the run's summary row, written LAST, after
        # every per-show row: it is the sign that commit reached its end.
        await runtime.context.audit.record(
            entry_for(
                step,
                state,
                staging_id,
                snapshot=snapshot,
                snapshot_error=snapshot_failure.as_detail() if snapshot_failure else None,
            )
        )
        if snapshot_failure is not None:
            # The fetch row now says what R2 refused; stop the venue's run ([C9-D1: unstorable page fails its venue]). `main.RUN_ERRORS` files it as that
            # venue's failure and the next venue runs.
            raise snapshot_failure
        if step is StepType.RECONCILE:
            # One row per model decision about an artist, after the summary row ([A5-D11: reconcile's audit trail]): the one place a model
            # makes a database decision is the one that most needs its own audit row.
            for entry in model_decision_entries(state):
                await runtime.context.audit.record(entry)
        return state

    return run
