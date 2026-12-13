from app.modules.hooks import ActionNode
from app.modules.workflows import WorkflowDetail, WorkflowUpdate


class WorkflowSave(WorkflowUpdate):
    """The new content of a workflow: its name, REActions and, optionally, its action.

    `action` missing: the current action is kept. `null`: the action is removed.
    A value: it replaces the current action.
    """

    action: ActionNode | None = None


class WorkflowFull(WorkflowDetail):
    """A whole workflow: its fields, its action and its REActions, in order."""

    action: ActionNode | None
