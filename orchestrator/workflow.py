"""Small workflow engine borrowed from the concepts in Mantis's Jarvis
Workflow Builder (agent/conditional/loop/merge nodes) — reimplemented here as
plain dict-shaped steps run against our own agent registry, not their
platform. Four step types cover what dispatch() alone can't:

  agent       — call one agent, e.g. {"type": "agent", "agent": "stocks", "text": "..."}
  sequence    — run steps in order, each sees the previous result as {prev}
  merge       — run steps in parallel, fan out to N agents, collect all results
  loop        — run one step once per item in a list
  conditional — branch on a field of the previous result

Steps compose: a sequence step can contain a merge step, a loop can contain
a sequence, etc.
"""
import concurrent.futures
from typing import Any

from registry import Registry


class WorkflowError(Exception):
    pass


class WorkflowEngine:
    def __init__(self, registry: Registry):
        self.registry = registry

    def run(self, step: dict, context: dict | None = None) -> Any:
        context = context or {}
        step_type = step.get("type")

        if step_type == "agent":
            text = step["text"].format(**context)
            return self.registry.call(step["agent"], text)

        if step_type == "sequence":
            result = None
            for sub_step in step["steps"]:
                result = self.run(sub_step, {**context, "prev": result})
            return result

        if step_type == "merge":
            with concurrent.futures.ThreadPoolExecutor(max_workers=len(step["steps"])) as pool:
                futures = [pool.submit(self.run, sub_step, context) for sub_step in step["steps"]]
                return [f.result() for f in futures]

        if step_type == "loop":
            return [self.run(step["step"], {**context, "item": item}) for item in step["over"]]

        if step_type == "conditional":
            branch = step["if_true"] if self._evaluate(step["condition"], context) else step.get("if_false")
            return self.run(branch, context) if branch else None

        raise WorkflowError(f"Unknown workflow step type: {step_type!r}")

    def _evaluate(self, condition: dict, context: dict) -> bool:
        prev = context.get("prev") or {}
        actual = prev.get(condition["field"])
        op = condition["op"]
        value = condition["value"]
        if op == "eq":
            return actual == value
        if op == "neq":
            return actual != value
        if op == "contains":
            return value in (actual or "")
        raise WorkflowError(f"Unknown condition operator: {op!r}")
