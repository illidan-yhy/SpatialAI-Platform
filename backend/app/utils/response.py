from typing import Any


class ResponseUtil:

    @staticmethod
    def success(
            data: Any = None,
            message: str = "success"
    ) -> dict:

        return {
            "code": 200,
            "message": message,
            "data": data
        }

    @staticmethod
    def fail(
            message: str = "fail",
            code: int = 400,
            data: Any = None
    ) -> dict:

        return {
            "code": code,
            "message": message,
            "data": data
        }

    @staticmethod
    def error(
            message: str = "server error",
            code: int = 500
    ) -> dict:

        return {
            "code": code,
            "message": message,
            "data": None
        }

    @staticmethod
    def page(
            data: list,
            total: int,
            page: int,
            size: int,
            message: str = "success"
    ) -> dict:

        return {

            "code": 200,
            "message": message,

            "data": data,

            "total": total,

            "page": page,

            "size": size
        }