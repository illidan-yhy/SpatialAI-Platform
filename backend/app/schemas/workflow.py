from pydantic import BaseModel


class WorkflowProgressResponse(BaseModel):
    upload_id: str
    overall_progress: int
    stage: str
    stage_label: str
    message: str
    upload_status: str
    upload_progress: int
    task_id: str | None = None
    task_status: str | None = None
    task_progress: int | None = None
    result_id: str | None = None
    downloadable: bool = False
    download_url: str | None = None
