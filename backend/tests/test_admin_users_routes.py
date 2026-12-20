from datetime import datetime
from types import SimpleNamespace
from unittest import IsolatedAsyncioTestCase
from unittest.mock import patch

from app.api.v1.admin_users import reset_password
from app.api.v1.admin_users import update_user
from app.schemas.user import UserPasswordReset
from app.schemas.user import UserUpdate


def _user(user_id: int, nickname: str) -> SimpleNamespace:
    return SimpleNamespace(
        id=user_id,
        username=f"user{user_id}",
        nickname=nickname,
        email=None,
        avatar=None,
        is_active=True,
        is_admin=False,
        last_login=None,
        created_at=datetime(2026, 1, 1),
        password_hash="old-hash",
    )


class AdminUsersRoutesTest(IsolatedAsyncioTestCase):
    async def test_update_user_returns_updated_user(self) -> None:
        target = _user(2, "旧昵称")
        admin = _user(1, "管理员")

        def apply_update(db, user, request, current_admin):
            user.nickname = request.nickname
            return user

        with (
            patch(
                "app.api.v1.admin_users.UserService.get_user_or_404",
                return_value=target,
            ),
            patch(
                "app.api.v1.admin_users.UserService.update_user",
                side_effect=apply_update,
            ),
        ):
            response = await update_user(
                2,
                UserUpdate(nickname="新昵称"),
                SimpleNamespace(),
                admin,
            )

        self.assertEqual(response["code"], 200)
        self.assertEqual(response["message"], "更新用户成功")
        self.assertEqual(response["data"]["nickname"], "新昵称")

    async def test_reset_password_returns_reset_user(self) -> None:
        target = _user(2, "普通用户")
        admin = _user(1, "管理员")

        def apply_password_reset(db, user, request, current_admin):
            user.password_hash = "new-hash"
            return user

        with (
            patch(
                "app.api.v1.admin_users.UserService.get_user_or_404",
                return_value=target,
            ),
            patch(
                "app.api.v1.admin_users.UserService.reset_password",
                side_effect=apply_password_reset,
            ),
        ):
            response = await reset_password(
                2,
                UserPasswordReset(password="new-password"),
                SimpleNamespace(),
                admin,
            )

        self.assertEqual(target.password_hash, "new-hash")
        self.assertEqual(response["code"], 200)
        self.assertEqual(response["message"], "重置密码成功")
        self.assertEqual(response["data"]["id"], 2)
