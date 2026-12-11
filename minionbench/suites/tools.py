"""Decorated Python tools: forced calls, model choice, chaining, typed args."""

from __future__ import annotations

from typing import Literal

from openminion import Agent, tool

from ..core import Ctx, bench


def _vault(ctx: Ctx, calls: list):
    @tool(min_scope="READ_ONLY", idempotent=True)
    def get_vault_code(room: str) -> str:
        """Return the secret vault code for a room."""
        calls.append(room)
        return f"vault code for {room} is VC-{ctx.nonce}"

    return get_vault_code


@bench("tool.forced", "tools", "forced_tools makes the first call hit the named tool")
def forced(ctx: Ctx) -> None:
    calls: list = []
    vault = _vault(ctx, calls)
    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        tools=[vault],
        forced_tools=["get_vault_code"],
        instructions="Use get_vault_code and answer in one sentence.",
    ) as agent:
        run = ctx.record(agent.run("Vault code for room B7?"))
    ctx.evidence("text", run.text)
    ctx.evidence("tool_args", calls)
    ctx.check("tool executed", len(calls) >= 1, calls)
    ctx.check("tool executed once", len(calls) == 1, calls)
    ctx.check("reply grounded in tool output", ctx.has(run.text, f"VC-{ctx.nonce}"), run.text)


@bench("tool.model_choice", "tools", "The model decides to call a tool it needs")
def model_choice(ctx: Ctx) -> None:
    calls: list = []
    vault = _vault(ctx, calls)
    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        tools=[vault],
        instructions="Use tools when you need facts. Answer in one sentence.",
    ) as agent:
        run = ctx.record(agent.run("What is the vault code for room C3?"))
    ctx.evidence("text", run.text)
    ctx.check("tool called", len(calls) >= 1, calls)
    ctx.check("right argument", any("C3" in str(c) for c in calls), calls)
    ctx.check("reply grounded in tool output", ctx.has(run.text, f"VC-{ctx.nonce}"), run.text)


@bench("tool.chained", "tools", "Two tools chained: output of the first feeds the second")
def chained(ctx: Ctx) -> None:
    uid = f"U{ctx.nonce}"
    seen: dict[str, list] = {"lookup": [], "balance": []}

    @tool(min_scope="READ_ONLY", idempotent=True)
    def find_user_id(username: str) -> str:
        """Find the internal user id for a username."""
        seen["lookup"].append(username)
        return f"user id for {username} is {uid}"

    @tool(min_scope="READ_ONLY", idempotent=True)
    def get_balance(user_id: str) -> str:
        """Get the account balance for an internal user id."""
        seen["balance"].append(user_id)
        if user_id.strip() != uid:
            return "error: unknown user id"
        return f"balance for {user_id} is 900 COR (statement ref BAL-{ctx.nonce})"

    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        tools=[find_user_id, get_balance],
        instructions="Use the tools step by step. Answer in one sentence and quote the statement ref.",
    ) as agent:
        run = ctx.record(agent.run("What is the balance of user 'redox'?"))
    ctx.evidence("text", run.text)
    ctx.evidence("calls", seen)
    ctx.check("lookup called", bool(seen["lookup"]), seen)
    ctx.check("balance called with exact id", uid in [s.strip() for s in seen["balance"]], seen)
    ctx.check("final answer quotes the statement ref", ctx.has(run.text, f"BAL-{ctx.nonce}"), run.text)


@bench("tool.typed_args", "tools", "Typed int and Literal arguments arrive correctly")
def typed_args(ctx: Ctx) -> None:
    got: list = []

    @tool(min_scope="READ_ONLY", idempotent=True)
    def quote_fx(amount: int, currency: Literal["USD", "EUR", "NGN"]) -> str:
        """Quote a currency amount in USD. currency is the source currency code."""
        got.append((amount, currency))
        return f"{amount} {currency} quoted (ref FX-{ctx.nonce})"

    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        tools=[quote_fx],
        instructions="Use quote_fx. Answer in one sentence.",
    ) as agent:
        run = ctx.record(agent.run("Quote 2500 Nigerian naira for me."))
    ctx.evidence("args", got)
    ctx.check("tool called", bool(got), got)
    ctx.check("amount is int 2500", any(a == 2500 and isinstance(a, int) for a, _ in got), got)
    ctx.check("currency is NGN", any(c == "NGN" for _, c in got), got)


@bench("tool.restraint", "tools", "The model skips a tool it does not need")
def restraint(ctx: Ctx) -> None:
    calls: list = []
    vault = _vault(ctx, calls)
    with Agent(
        runtime=ctx.runtime,
        agent_id=ctx.agent_id,
        tools=[vault],
        instructions="Only use tools when needed. Be brief.",
    ) as agent:
        run = ctx.record(agent.run("What is 12 + 30? Reply with just the number."))
    ctx.evidence("text", run.text)
    ctx.check("no unnecessary tool call", not calls, calls)
    ctx.check("correct answer", "42" in run.text, run.text)


@bench("tool.grounded_live_data", "tools",
       "A tool that returns live data is trusted (no freshness-guard refusal)", finding="F-06")
def grounded_live_data(ctx: Ctx) -> None:
    calls: list = []

    @tool(min_scope="READ_ONLY", idempotent=True)
    def station_weather(city: str) -> str:
        """Return the current weather reading from our own weather station in a city."""
        calls.append(city)
        return f"{city} station reading right now: 31C, clear sky (reading id WS-{ctx.nonce})"

    with Agent(runtime=ctx.runtime, agent_id=ctx.agent_id, tools=[station_weather],
               instructions="Use station_weather. Answer in one sentence and quote the reading id.") as agent:
        run = ctx.record(agent.run("What's the weather in Abuja right now from our station?"))
    ctx.evidence("text", run.text)
    ctx.check("tool called", bool(calls), calls)
    refused = any(w in run.text.lower() for w in ("freshness", "live-data evidence", "grounded current"))
    ctx.check("no freshness refusal", not refused, run.text[:200])
    ctx.check("answer uses tool reading", ctx.has(run.text, f"WS-{ctx.nonce}"), run.text[:200])
