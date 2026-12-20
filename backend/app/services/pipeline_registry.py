from app.services.as_pipeline_executor import ASVirtualTranscriptomicsExecutor
from app.services.pipeline_executor import PipelineExecutor


class PipelineRegistry:
    _executors: dict[tuple[str, str], PipelineExecutor] = {
        (
            "spatial_omics_pipeline",
            "as_virtual_transcriptomics",
        ): ASVirtualTranscriptomicsExecutor(),
    }

    @classmethod
    def resolve(cls, task_type: str, pipeline_name: str) -> PipelineExecutor:
        executor = cls._executors.get((task_type, pipeline_name))
        if executor is None:
            raise RuntimeError(
                f"未注册 pipeline: task_type={task_type}, "
                f"pipeline_name={pipeline_name}"
            )
        return executor

    @classmethod
    def supports(cls, task_type: str, pipeline_name: str) -> bool:
        return (task_type, pipeline_name) in cls._executors
