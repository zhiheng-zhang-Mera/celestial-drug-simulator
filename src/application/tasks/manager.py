"""Manage the current desktop task. Replaced jobs may finish I/O but cannot publish."""
from copy import deepcopy
from dataclasses import dataclass, replace
from threading import Lock, Thread
from typing import Generic, TypeVar

from src.application.contracts.simulation import TaskError, TaskState


Result = TypeVar("Result")


@dataclass(frozen=True)
class Task(Generic[Result]):
    identity: int
    state: TaskState
    result: Result | None = None
    error: TaskError | None = None


class TaskManager:
    def __init__(self, execute):
        self._execute = execute
        self._lock = Lock()
        self._task = Task(0, TaskState.CANCELLED)
        self._snapshot = None
        self._worker_active = False

    def create(self, request):
        snapshot = deepcopy(request)
        with self._lock:
            identity = self._task.identity + 1
            self._task = Task(identity, TaskState.CREATED)
            self._snapshot = snapshot
            return identity

    def start(self, identity):
        with self._lock:
            if self._task.identity != identity or self._task.state != TaskState.CREATED:
                return False
            self._task = replace(self._task, state=TaskState.QUEUED)
            if not self._worker_active:
                self._worker_active = True
                try:
                    Thread(target=self._work, daemon=True).start()
                except RuntimeError as exc:
                    self._worker_active = False
                    self._snapshot = None
                    self._task = Task(identity, TaskState.FAILED, error=TaskError(type(exc).__name__, str(exc)))
            return True

    def submit(self, request):
        identity = self.create(request)
        self.start(identity)
        return identity

    def _work(self):
        while True:
            with self._lock:
                if self._task.state != TaskState.QUEUED:
                    self._worker_active = False
                    return
                identity = self._task.identity
                snapshot, self._snapshot = self._snapshot, None
                self._task = Task(identity, TaskState.RUNNING)
            try:
                result = self._execute(snapshot)
                outcome = Task(identity, TaskState.COMPLETED, result=result)
            except Exception as exc:
                kind = getattr(exc, 'code', type(exc).__name__)
                outcome = Task(identity, TaskState.FAILED, error=TaskError(kind, str(exc) or kind))
            with self._lock:
                if self._task.identity == identity and self._task.state == TaskState.RUNNING:
                    self._task = outcome

    def cancel(self):
        with self._lock:
            if self._task.state in (TaskState.CREATED, TaskState.QUEUED, TaskState.RUNNING):
                self._snapshot = None
                self._task = Task(self._task.identity, TaskState.CANCELLED)

    def current(self):
        with self._lock:
            return self._task
