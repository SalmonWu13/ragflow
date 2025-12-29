#
#  Copyright 2024 The InfiniFlow Authors. All Rights Reserved.
#
#  Licensed under the Apache License, Version 2.0 (the "License");
#  you may not use this file except in compliance with the License.
#  You may obtain a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
#  Unless required by applicable law or agreed to in writing, software
#  distributed under the License is distributed on an "AS IS" BASIS,
#  WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
#  See the License for the specific language governing permissions and
#  limitations under the License.
#
import asyncio
import logging
import os
from abc import ABC

from agent.tools.base import ToolMeta, ToolParamBase, ToolBase
from api.db.services.file_service import FileService
from api.db.services.llm_service import LLMBundle
from common.constants import LLMType
from common.connection_utils import timeout


class VideoAnalyzerParam(ToolParamBase):
    """
    Define the Video Analyzer component parameters.
    """

    def __init__(self):
        self.meta: ToolMeta = {
            "name": "video_analyzer",
            "description": "Analyze video content using vision language models. Supports Qwen-VL and Gemini for video understanding tasks like summarization, object detection, and scene description.",
            "parameters": {
                "file_id": {"type": "string", "description": "The file ID of the uploaded video to analyze. Leave empty to auto-detect from uploaded files.", "default": "", "required": False},
                "prompt": {
                    "type": "string",
                    "description": "The analysis instruction or question about the video. Default is video summarization.",
                    "default": "Please summarize this video in detail, including main scenes, objects, actions, and key information.",
                    "required": False,
                },
                "user_id": {"type": "string", "description": "The user ID who uploaded the file. Auto-filled from system variable.", "default": "{sys.user_id}", "required": False},
            },
        }
        super().__init__()
        self.llm_id = ""  # Vision LLM model ID (e.g., qwen-vl-plus@Tongyi-Qianwen)
        self.max_retries = 3
        self.output_format = "text"  # text or json

    def check(self):
        self.check_empty(self.llm_id, "Vision LLM Model")
        self.check_positive_integer(self.max_retries, "Max Retries")

    def get_input_form(self) -> dict[str, dict]:
        return {"file_id": {"name": "Video File ID", "type": "line"}, "prompt": {"name": "Analysis Prompt", "type": "textarea"}, "user_id": {"name": "User ID", "type": "line"}}


class VideoAnalyzer(ToolBase, ABC):
    component_name = "VideoAnalyzer"

    @timeout(int(os.environ.get("COMPONENT_EXEC_TIMEOUT", 120)))
    async def _invoke_async(self, **kwargs):
        """
        Async video analysis using vision LLM.
        """
        if self.check_if_canceled("Video analysis processing"):
            return ""

        file_id = kwargs.get("file_id", "").strip()
        user_id = kwargs.get("user_id", "").strip()
        prompt = kwargs.get("prompt", self._param.meta["parameters"]["prompt"]["default"])
        filename = "video.mp4"

        # Auto-detect video file from sys.files if file_id not provided
        if not file_id:
            try:
                files = self._canvas.get_variable_value("sys.files")
                if files and len(files) > 0:
                    # Find first video file
                    for file_item in files:
                        if isinstance(file_item, dict):
                            mime_type = file_item.get("mime_type", "")
                            if mime_type.startswith("video/"):
                                file_id = file_item.get("id")
                                if not user_id:
                                    user_id = file_item.get("created_by", "")
                                filename = file_item.get("name", "video.mp4")
                                logging.info(f"Auto-detected video file: {filename} (ID: {file_id})")
                                break
            except Exception as e:
                logging.warning(f"Failed to auto-detect video from sys.files: {e}")

        # Validate inputs
        if not file_id:
            error_msg = "Error: No video file provided. Please upload a video file or specify file_id parameter."
            self.set_output("error", error_msg)
            self.set_output("content", error_msg)
            logging.error(error_msg)
            return error_msg

        if not user_id:
            # Try to get from tenant/canvas
            user_id = self._canvas.get_tenant_id()
            if not user_id:
                error_msg = "Error: user_id is required to access the file"
                self.set_output("error", error_msg)
                self.set_output("content", error_msg)
                logging.error(error_msg)
                return error_msg

        try:
            # 1. Get video binary data - support both file_id and data URLs
            logging.info(f"[VideoAnalyzer] Fetching video: {file_id[:100]}...")

            # Check if file_id is a data URL (base64 encoded video)
            if file_id.startswith("data:"):
                logging.info("[VideoAnalyzer] Detected data URL format, decoding base64 video")
                try:
                    import base64

                    # Extract base64 data from data URL
                    # Support both data:video/* and data:image/* (sometimes videos are misdetected as images)
                    if ";base64," in file_id:
                        video_b64 = file_id.split(";base64,")[1]
                        video_blob = base64.b64decode(video_b64)
                        logging.info(f"[VideoAnalyzer] Decoded base64 data, size: {len(video_blob)} bytes")

                        # Verify this is actually a video file by checking magic numbers
                        is_video = False
                        detected_format = "unknown"

                        # Check for common video file signatures
                        if video_blob[:4] == b"\x00\x00\x00\x1c" or video_blob[4:8] == b"ftyp":
                            is_video = True
                            detected_format = "MP4"
                        elif video_blob[:4] == b"RIFF" and video_blob[8:12] == b"AVI ":
                            is_video = True
                            detected_format = "AVI"
                        elif video_blob[:3] == b"\x1a\x45\xdf":
                            is_video = True
                            detected_format = "WebM/MKV"
                        elif video_blob[:4] == b"\x00\x00\x01\xba" or video_blob[:4] == b"\x00\x00\x01\xb3":
                            is_video = True
                            detected_format = "MPEG"

                        if is_video:
                            logging.info(f"[VideoAnalyzer] ✓ Verified video format: {detected_format}")
                        else:
                            logging.warning(f"[VideoAnalyzer] ⚠ Could not verify video format. Magic bytes: {video_blob[:16].hex()}")
                            logging.warning("[VideoAnalyzer] Proceeding anyway as video processing...")
                    else:
                        error_msg = "Error: Invalid data URL format. Expected 'data:*;base64,<data>'"
                        self.set_output("error", error_msg)
                        self.set_output("content", error_msg)
                        logging.error(error_msg)
                        return error_msg
                except Exception as e:
                    error_msg = f"Error: Failed to decode base64 video from data URL: {str(e)}"
                    self.set_output("error", error_msg)
                    self.set_output("content", error_msg)
                    logging.error(error_msg)
                    return error_msg
            else:
                # Traditional file_id path - retrieve from storage
                logging.info(f"[VideoAnalyzer] Fetching video file from storage: {file_id}")
                video_blob = FileService.get_blob(user_id, file_id)

                if not video_blob:
                    error_msg = f"Error: Failed to retrieve video file {file_id}. File may not exist or user has no access."
                    self.set_output("error", error_msg)
                    self.set_output("content", error_msg)
                    logging.error(error_msg)
                    return error_msg

            video_size_mb = len(video_blob) / (1024 * 1024)
            logging.info(f"[VideoAnalyzer] Video data ready: {filename}, size: {video_size_mb:.2f} MB")

            # 2. Initialize Vision LLM (IMAGE2TEXT type supports video)
            logging.info(f"[VideoAnalyzer] Initializing vision model: {self._param.llm_id}")
            vision_model = LLMBundle(self._canvas.get_tenant_id(), LLMType.IMAGE2TEXT, self._param.llm_id, max_retries=self._param.max_retries)

            # 3. Call vision model with video_bytes parameter
            logging.info(f"[VideoAnalyzer] Calling vision model with prompt: {prompt[:100]}...")

            result_text, num_tokens = await vision_model.async_chat(
                system="You are a professional video analyst. Provide detailed and accurate analysis based on the video content.", history=[], gen_conf={}, video_bytes=video_blob, filename=filename
            )

            logging.info(f"[VideoAnalyzer] Video analysis completed. Tokens used: {num_tokens}")

            # 4. Format output
            if self._param.output_format == "json":
                import json

                output = {
                    "analysis": result_text,
                    "prompt": prompt,
                    "filename": filename,
                    "file_id": file_id,
                    "tokens_used": num_tokens,
                    "model": self._param.llm_id,
                    "video_size_mb": round(video_size_mb, 2),
                }
                formatted_result = json.dumps(output, ensure_ascii=False, indent=2)
            else:
                formatted_result = result_text

            # 5. Set outputs for downstream components
            self.set_output("content", formatted_result)
            self.set_output("analysis", result_text)
            self.set_output("tokens_used", num_tokens)
            self.set_output("model", self._param.llm_id)
            self.set_output("filename", filename)
            self.set_output("file_id", file_id)

            return formatted_result

        except Exception as e:
            error_msg = f"Error during video analysis: {str(e)}"
            self.set_output("error", error_msg)
            self.set_output("content", error_msg)
            logging.exception(f"[VideoAnalyzer] {error_msg}")
            return error_msg

    def _invoke(self, **kwargs):
        """
        Synchronous wrapper for compatibility.
        """
        return asyncio.run(self._invoke_async(**kwargs))
