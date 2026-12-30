from app.modules.hooks import ActionNode
from app.modules.workflows import WorkflowDetail, WorkflowUpdate


class WorkflowSave(WorkflowUpdate):
    """The new content of a workflow: name, nodes, edges and, optionally, its action.

    `action` missing: the current action is kept. `null`: the action is removed.
    A value: it replaces the current action.
    """

    action: ActionNode | None = None


class WorkflowFull(WorkflowDetail):
    """A whole workflow: its fields, its action, its nodes and its edges."""

    action: ActionNode | None
