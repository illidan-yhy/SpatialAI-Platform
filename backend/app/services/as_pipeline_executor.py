from __future__ import annotations

import subprocess
import sys
import queue
import threading
import time
from pathlib import Path
from typing import Callable

from app.core.config import settings
from app.models.task import Task
from app.models.upload import Upload
from app.services.object_storage_service import ObjectStorageService
from app.services.pipeline_executor import PipelineExecutionResult


class ASVirtualTranscriptomicsExecutor:
    artifact_specs = {
        "h5ad": (
            "virtual_spatial_adata.h5ad",
            "application/octet-stream",
        ),
        "predictions": (
            "virtual_spatial_transcriptomics_results.jsonl",
            "application/x-ndjson",
        ),
        "requests": (
            "blind_inference_requests.json",
            "application/json",
        ),
        "metadata": (
            "run_metadata.json",
            "application/json",
        ),
    }

    def run(
            self,
            task: Task,
            upload: Upload,
            progress_callback: Callable[[int, str, str], None] | None = None,
    ) -> PipelineExecutionResult:
        parameters = task.parameters or {}
        self._report(
            progress_callback,
            20,
            "preparing_input",
            "正在准备医学影像输入文件",
        )
        input_path = self._materialize_input(task, upload)
        task_root = Path(settings.pipeline_runtime_root).resolve() / task.task_id
        task_root.mkdir(parents=True, exist_ok=True)

        if settings.ai_provider.strip().lower() == "mock":
            self._report(
                progress_callback,
                85,
                "result_building",
                "Mock模式正在生成结果",
            )
            return PipelineExecutionResult(
                result_json={
                    "pipeline_name": "as_virtual_transcriptomics",
                    "provider": "mock",
                    "disease_name": parameters["disease_name"],
                    "panel_name": parameters["panel_name"],
                    "input_file": upload.original_filename,
                    "message": "模拟任务已完成，未调用真实模型，不生成 H5AD 文件。",
                },
                result_name="Virtual spatial transcriptomics result",
                result_type="spatial_omics",
                local_files_to_cleanup=[task_root],
            )

        command = self._build_command(task, parameters, input_path, task_root)
        return_code, output = self._run_process(
            command,
            progress_callback,
        )
        if return_code != 0:
            detail = output.strip()
            raise RuntimeError(
                "空间组学 pipeline 执行失败: " + detail[-4000:]
            )

        output_files = self._find_outputs(task_root)
        self._report(
            progress_callback,
            92,
            "uploading_artifacts",
            "分析产物已生成，正在保存结果文件",
        )
        artifact_uris = self._persist_outputs(task, output_files)
        primary_path = output_files["h5ad"]
        primary_uri = artifact_uris["h5ad"]
        return PipelineExecutionResult(
            result_json={
                "pipeline_name": "as_virtual_transcriptomics",
                "disease_name": parameters["disease_name"],
                "panel_name": parameters["panel_name"],
                "artifacts": artifact_uris,
                "stdout_tail": output[-4000:],
            },
            result_name="Virtual spatial transcriptomics result",
            result_type="spatial_omics_h5ad",
            artifact_path=primary_uri,
            file_size=primary_path.stat().st_size,
            mime_type="application/octet-stream",
            local_files_to_cleanup=(
                [task_root] if ObjectStorageService.uses_minio() else []
            ),
        )

    @staticmethod
    def _materialize_input(task: Task, upload: Upload) -> Path:
        if not upload.final_path:
            raise RuntimeError("上传文件存储地址为空")
        if ObjectStorageService.is_minio_uri(upload.final_path):
            destination = (
                Path(settings.pipeline_runtime_root).resolve()
                / task.task_id
                / "input"
                / upload.stored_filename
            )
            return ObjectStorageService.download_file(
                upload.final_path,
                destination,
            )
        path = Path(upload.final_path).resolve()
        if not path.exists():
            raise RuntimeError("上传文件不存在")
        return path

    @staticmethod
    def _build_command(
            task: Task,
            parameters: dict,
            input_path: Path,
            task_root: Path,
    ) -> list[str]:
        if not settings.pipeline_script_path.strip():
            raise RuntimeError("未配置外部执行器，请使用 AI_PROVIDER=mock")
        script = Path(settings.pipeline_script_path).resolve()
        if not script.is_file():
            raise RuntimeError(f"pipeline 脚本不存在: {script}")
        python_path = settings.pipeline_python_path or sys.executable
        command = [
            python_path,
            "-u",
            str(script),
            "--data", str(input_path),
            "--disease-name", parameters["disease_name"],
            "--panel-name", parameters["panel_name"],
            "--output-tag", task.task_id,
            "--runtime-root", str(task_root),
            "--output-parent-name", "dataset",
            "--gpu-ids", settings.spatialomics_gpu_ids,
        ]
        if settings.spatialomics_model_path:
            command.extend(["--model-path", settings.spatialomics_model_path])
        if settings.spatialomics_cellpose_gpu_ids:
            command.extend([
                "--cellpose-gpu-ids",
                settings.spatialomics_cellpose_gpu_ids,
            ])
        return command

    @classmethod
    def _run_process(
            cls,
            command: list[str],
            progress_callback: Callable[[int, str, str], None] | None,
    ) -> tuple[int, str]:
        process = subprocess.Popen(
            command,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        output_queue: queue.Queue[str | None] = queue.Queue()

        def read_output() -> None:
            assert process.stdout is not None
            for line in process.stdout:
                output_queue.put(line)
            output_queue.put(None)

        threading.Thread(target=read_output, daemon=True).start()
        started_at = time.monotonic()
        output_lines: list[str] = []
        stream_finished = False
        while not stream_finished:
            if (
                    time.monotonic() - started_at
                    > settings.spatialomics_timeout_seconds
            ):
                process.kill()
                process.wait()
                raise RuntimeError("空间组学 pipeline 执行超时")
            try:
                line = output_queue.get(timeout=1)
            except queue.Empty:
                if process.poll() is not None:
                    continue
                continue
            if line is None:
                stream_finished = True
                continue
            output_lines.append(line)
            stage = cls._stage_from_output(line)
            if stage:
                cls._report(progress_callback, *stage)

        return process.wait(), "".join(output_lines)

    @staticmethod
    def _stage_from_output(line: str) -> tuple[int, str, str] | None:
        if "阶段 1:" in line or "阶段一:" in line:
            return 35, "image_preprocessing", "正在扫描组织并进行细胞分割"
        if "阶段 2:" in line or "阶段二:" in line:
            return 60, "model_inference", "正在进行空间转录组模型推理"
        if "阶段 3:" in line or "阶段三:" in line:
            return 82, "result_building", "正在构建空间转录组结果矩阵"
        if "H5AD 文件已保存" in line or "最终 H5AD" in line:
            return 88, "output_generated", "H5AD结果已生成"
        return None

    @staticmethod
    def _report(
            callback: Callable[[int, str, str], None] | None,
            progress: int,
            stage: str,
            message: str,
    ) -> None:
        if callback:
            callback(progress, stage, message)

    @classmethod
    def _find_outputs(cls, task_root: Path) -> dict[str, Path]:
        outputs: dict[str, Path] = {}
        for name, (filename, _) in cls.artifact_specs.items():
            matches = list(task_root.rglob(filename))
            if matches:
                outputs[name] = matches[0]
        if "h5ad" not in outputs:
            raise RuntimeError("pipeline 未生成 virtual_spatial_adata.h5ad")
        return outputs

    @classmethod
    def _persist_outputs(
            cls,
            task: Task,
            files: dict[str, Path],
    ) -> dict[str, str]:
        if not ObjectStorageService.uses_minio():
            return {name: str(path) for name, path in files.items()}

        uris: dict[str, str] = {}
        for name, path in files.items():
            _, content_type = cls.artifact_specs[name]
            object_name = f"tasks/{task.task_id}/{path.name}"
            uris[name] = ObjectStorageService.upload_file(
                path,
                settings.s3_result_bucket_name,
                object_name,
                content_type,
            )
        return uris
