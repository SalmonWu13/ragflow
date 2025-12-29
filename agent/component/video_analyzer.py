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
import logging
import os
from abc import ABC

from openai import OpenAI

from agent.component.base import ComponentBase, ComponentParamBase
from common.connection_utils import timeout


class VideoAnalyzerParam(ComponentParamBase):
    """
    Define the Video Analyzer component parameters.
    """

    def __init__(self):
        super().__init__()
        self.llm_id = ""
        self.video_url = ""
        self.prompt = "Please analyze this video comprehensively and provide:\\n1. Main scenes and settings\\n2. People, objects, and their characteristics\\n3. Key actions and events (with timeline if possible)\\n4. Important dialogues or text visible in the video\\n5. Overall theme and context\\n6. Any other notable information"
        self.max_retries = 3
        self.output_format = "text"

    def check(self):
        self.check_empty(self.llm_id, "Vision LLM Model")
        self.check_empty(self.video_url, "Video URL")
        self.check_positive_integer(self.max_retries, "Max Retries")

    def get_input_form(self) -> dict[str, dict]:
        return {
            "video_url": {"name": "Video URL", "type": "line"},
            "prompt": {"name": "Analysis Prompt", "type": "textarea"},
        }


class VideoAnalyzer(ComponentBase, ABC):
    component_name = "VideoAnalyzer"

    def thoughts(self) -> str:
        """
        Return a message about what the component is doing.
        """
        return "🎬 Analyzing video content using vision model..."

    @timeout(int(os.environ.get("COMPONENT_EXEC_TIMEOUT", 120)))
    async def _invoke_async(self, **kwargs):
        """
        Async video analysis using vision LLM.
        """
        if self.check_if_canceled("Video analysis processing"):
            return

        video_url = kwargs.get("video_url", self._param.video_url).strip()
        prompt = kwargs.get("prompt", self._param.prompt).strip()

        # Validate inputs
        if not video_url:
            error_msg = "Error: No video URL provided. Please specify a video URL parameter."
            self.set_output("content", error_msg)
            self.set_output("analysis", error_msg)
            self.set_output("_ERROR", error_msg)
            logging.error(f"[VideoAnalyzer] {error_msg}")
            return

        try:
            # # Initialize Vision LLM (IMAGE2TEXT type supports video)
            # logging.info(f"[VideoAnalyzer] Initializing vision model: {self._param.llm_id}")
            # vision_model = LLMBundle(
            #     self._canvas.get_tenant_id(),
            #     LLMType.IMAGE2TEXT,
            #     self._param.llm_id,
            #     max_retries=self._param.max_retries
            # )

            # # Call vision model with video_url parameter
            # logging.info(f"[VideoAnalyzer] Analyzing video from URL: {video_url}")
            # logging.info(f"[VideoAnalyzer] Prompt: {prompt[:100]}...")

            # result_text, num_tokens = await vision_model.async_chat(
            #     system="You are a professional video analyst. Provide detailed and accurate analysis based on the video content.",
            #     history=[{"role": "user", "content": prompt}],
            #     gen_conf={},
            #     video_url=video_url
            # )

            # logging.info(f"[VideoAnalyzer] Video analysis completed. Tokens used: {num_tokens}")
            client = OpenAI(
                # 若没有配置环境变量，请用百炼API Key将下行替换为：api_key="sk-xxx",
                # 新加坡和北京地域的API Key不同。获取API Key：https://help.aliyun.com/zh/model-studio/get-api-key
                api_key="sk-a2fd9b5c561146c7bf4875ad4fb6a086",
                # 以下是北京地域base_url，如果使用新加坡地域的模型，需要将base_url替换为：https://dashscope-intl.aliyuncs.com/compatible-mode/v1
                base_url="https://dashscope.aliyuncs.com/compatible-mode/v1",
            )
            completion = client.chat.completions.create(
                model="qwen3-vl-plus",
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                # 直接传入视频文件时，请将type的值设置为video_url
                                # 使用OpenAI SDK时，视频文件默认每间隔0.5秒抽取一帧，且不支持修改，如需自定义抽帧频率，请使用DashScope SDK.
                                "type": "video_url",
                                "video_url": {"url": video_url},
                            },
                            {"type": "text", "text": "这段视频的内容是什么?"},
                        ],
                    }
                ],
            )

            # Format output
            if self._param.output_format == "json":
                import json

                output = {
                    "analysis": completion.choices[0].message.content,
                    "prompt": prompt,
                    "video_url": video_url,
                    "tokens_used": completion.usage.total_tokens,
                    "model": self._param.llm_id,
                }
                formatted_result = json.dumps(output, ensure_ascii=False, indent=2)
            else:
                formatted_result = f"Video Analysis Result:\n{completion.choices[0].message.content}"

            # Set outputs for downstream components
            self.set_output("content", formatted_result)
            self.set_output("analysis", completion.choices[0].message.content)
            self.set_output("video_url", video_url)
            self.set_output("tokens_used", completion.usage.total_tokens)

        except Exception as e:
            error_msg = f"Error during video analysis: {str(e)}"
            self.set_output("content", error_msg)
            self.set_output("analysis", error_msg)
            self.set_output("_ERROR", error_msg)
            logging.exception(f"[VideoAnalyzer] {error_msg}")
