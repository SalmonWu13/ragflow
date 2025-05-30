#
#  Copyright 2024 The InfiniFlow Authors. All Rights Reserved.
#
import logging
import requests
from typing import Optional, Dict, Any
from .oauth import UserInfo


class IIMakeTokenValidator:
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.provider_name = config.get("provider_name", "unknown")
        self.userinfo_url = config.get("userinfo_url")
        self.token_introspect_url = config.get("token_introspect_url")
        self.timeout = config.get("timeout", 10)

    def validate_token(self, access_token: str) -> bool:
        try:
            if self.token_introspect_url:
                response = requests.post(
                    self.token_introspect_url,
                    data={"token": access_token},
                    auth=(
                        self.config.get("client_id"),
                        self.config.get("client_secret"),
                    ),
                    timeout=self.timeout,
                )
                result = response.json()
                return result.get("active", False)
            else:
                user_info = self.get_user_info(access_token)
                return user_info is not None
        except Exception as e:
            logging.warning(f"Token validation failed for {self.provider_name}: {e}")
            return False

    def get_user_info(self, access_token: str) -> Optional[UserInfo]:
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            response = requests.get(
                self.userinfo_url, headers=headers, timeout=self.timeout
            )
            response.raise_for_status()
            user_data = (response.json())["data"]

            return self.normalize_user_info(user_data)
        except Exception as e:
            logging.warning(f"Failed to get user info from {self.provider_name}: {e}")
            return None

    def normalize_user_info(self, user_data: Dict[str, Any]) -> UserInfo:
        email = user_data.get("email")
        if not email:
            email = user_data.get("mobile", "")
        username = user_data.get(
            "username", email.split("@")[0] if email else "unknown"
        )
        nickname = user_data.get("name", user_data.get("nickname", username))
        avatar_url = user_data.get("picture", user_data.get("avatar", ""))

        return UserInfo(
            email=email, username=username, nickname=nickname, avatar_url=avatar_url
        )
