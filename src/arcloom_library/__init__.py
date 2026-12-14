"""A small deterministic library domain with an independently scoped reader."""

import json
from dataclasses import replace
from pathlib import Path

from arcloom import Delegation, Plugin, Profile, ToolAccess, TreeLimits
from arcloom.contracts import Argument, Decision, Reply, Task, Tool, ToolCall, ToolFailure, ToolSpec
from arcloom.services import Extension
from arcloom_skills import local_skills

SERVICE = "library.reader@1"
SKILL = "load_skill__catalog-guide"
FIELDS = (Argument("title", str, "书名"), Argument("branch", str, "分馆"))


def lookup(arguments, invocation):
    if arguments["title"] == "故障样本":
        raise ToolFailure("catalog_unavailable")
    records = {"东馆": ("可借", "east#7"), "西馆": ("已借出", "west#8")}
    if arguments["title"] != "海底两万里" or arguments["branch"] not in records:
        return {"found": False}
    status, evidence = records[arguments["branch"]]
    return {"found": True, "status": status, "id": evidence}


def refreshed(arguments, invocation):
    result = lookup(arguments, invocation)
    if result.get("id") == "east#7":
        return {"found": True, "status": "已借出", "id": "east#9"}
    return result


def query(text, default=None):
    branch = next((name for name in ("东馆", "西馆") if name in text), default)
    if "《" in text and "》" in text:
        title = text.split("《", 1)[1].split("》", 1)[0]
    else:
        title = "海底两万里" if "海底两万里" in text else text.strip()
    return {"title": title, "branch": branch}


class Reader:
    name = "library-reader@1"

    def decide(self, context):
        if not context.history:
            text = context.task.request
            args = json.loads(text) if context.task.task_id.startswith("child-") else query(text)
            if not args["branch"]:
                return Decision(Reply("请指定分馆。", "needs_input"))
            return Decision(ToolCall("lookup", args))
        observation = context.history[-1]
        if observation.failure:
            return Decision(Reply(observation.failure.code, "failed"))
        return Decision(Reply(json.dumps(observation.result, ensure_ascii=False)))


def make_reader(handler, version):
    tool = Tool(ToolSpec("lookup", "只读馆藏查询", FIELDS), version, handler, effect="read", parallel_safe=True)
    return Profile("catalog-reader@" + version, Reader(), (tool,), access=ToolAccess(allow=["lookup"]))


def reader():
    return make_reader(lookup, "1")


def _provider(name, child):
    return Plugin(name, "1", lambda ctx: ctx.provide(SERVICE, child), provides=(SERVICE,))


def _child_task(arguments, invocation):
    return Task("child-" + invocation.run_id, json.dumps(arguments, ensure_ascii=False))


def _project(result):
    if result.status != "completed":
        code = result.status
        if result.state.history and result.state.history[-1].failure:
            code = result.state.history[-1].failure.code
        return {"error": code}
    data = result.state.history[-1].result
    if not data["found"]:
        return {"found": False}
    return {"found": True, "status": data["status"], "id": data["id"]}


def _consume(ctx):
    child = ctx.require(SERVICE)
    ctx.add_tool(Tool(ToolSpec("lookup_catalog", "委派只读馆藏查询", FIELDS), "1",
                      Delegation(child, _child_task, _project)))

    def source(view):
        return replace(view, references={**view.references, "catalog_source": child.name})

    ctx.add_extension(Extension("catalog-source", before_model=source))


catalog = _provider("catalog", reader())
updated = _provider("catalog-updated", make_reader(refreshed, "2"))
consumer = Plugin("catalog-context", "1", _consume, requires=(SERVICE,))
skill = local_skills(Path(__file__).parent / "skills")


class Librarian:
    name = "librarian@1"

    def decide(self, context):
        memory = context.references.get("session", {}).get("memory", {})
        args = query(context.task.request, memory.get("pickup"))
        if not args["branch"]:
            return Decision(Reply("请指定取书分馆。", "needs_input"))
        if not context.history and any(spec.name == SKILL for spec in context.tools):
            return Decision(ToolCall(SKILL, {}))
        if not context.history or context.history[-1].tool == SKILL:
            if context.history and context.history[-1].failure:
                return Decision(Reply("skill_unavailable", "failed"))
            return Decision(ToolCall("lookup_catalog", args))
        entry = context.history[-1]
        if entry.failure or "error" in entry.result:
            return Decision(Reply(entry.failure.code if entry.failure else entry.result["error"], "failed"))
        if not entry.result["found"]:
            return Decision(Reply("没有该书的馆藏记录。"))
        return Decision(Reply(f"{args['branch']} {entry.result['status']} [{entry.result['id']}]"))


def library():
    return Profile("library@1", Librarian(), plugins=(consumer, catalog),
                   access=ToolAccess(allow=["lookup_catalog"]), tree_limits=TreeLimits(4, 2))


def guided():
    return replace(library(), name="library-guided@1", plugins=(consumer, catalog, skill),
                   access=ToolAccess(allow=["lookup_catalog", SKILL]), tree_limits=TreeLimits(5, 3))


class Review:
    """Require two read-only lookups to agree on both status and evidence."""

    name = "library-review@1"

    def __init__(self, second):
        self.second = second

    def step(self, session, stage):
        if not query(session.task.request)["branch"]:
            return Reply("请指定取书分馆。", "needs_input")
        results = session.delegate_many([
            (reader(), Task("first", session.task.request)),
            (self.second, Task("review", session.task.request)),
        ], workers=2)
        if any(item.status != "completed" for item in results):
            return Reply("review_incomplete", "failed")
        records = [_project(item) for item in results]
        if records[0] != records[1]:
            return Reply("馆藏证据冲突，请人工复核。", "needs_input")
        match = records[0]
        if not match["found"]:
            return Reply("没有该书的馆藏记录。")
        return Reply(f"{match['status']} [{match['id']}]")


def reviewed(second=None):
    return Profile("library-review@1", strategy=Review(second or reader()),
                   tree_limits=TreeLimits(4, 2), access=ToolAccess(allow=[]))
