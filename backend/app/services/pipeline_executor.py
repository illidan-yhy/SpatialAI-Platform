from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol

from app.models.task import Task
from app.models.upload import Upload


@dataclass
class PipelineExecutionResult:
    result_json: dict[str, Any]
    result_name: str
    result_type: str
    artifact_path: str | None = None
    file_size: int | None = None
    mime_type: str | None = None
    local_files_to_cleanup: list[Path] = field(default_factory=list)


class PipelineExecutor(Protocol):
    def run(
            self,
            task: Task,
            upload: Upload,
            progress_callback: Callable[[int, str, str], None] | None = None,
    ) -> PipelineExecutionResult:
        ...
