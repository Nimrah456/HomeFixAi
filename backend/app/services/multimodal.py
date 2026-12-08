"""Multimodal image nameplate/fault analysis and Whisper audio transcription with safe fallbacks."""

import base64
import io
from typing import Any

from PIL import Image

from app.core.config import get_settings
from app.core.logging import get_logger


logger = get_logger(__name__)


class MultimodalService:
    """Wraps Groq Vision and Whisper APIs while providing local image inspection fallback."""

    def __init__(self) -> None:
        self.settings = get_settings()

    def analyze_image(
        self,
        *,
        filename: str,
        content_bytes: bytes,
        mime_type: str = "image/jpeg",
        prompt: str | None = None,
    ) -> dict[str, Any]:
        width, height, image_format = 0, 0, "unknown"
        try:
            with Image.open(io.BytesIO(content_bytes)) as img:
                width, height = img.size
                image_format = img.format or "unknown"
        except Exception as exc:
            raise ValueError(f"Uploaded file is not a valid image: {exc}") from exc

        effective_prompt = prompt or (
            "Analyze this appliance image. Extract:\n"
            "BRAND: <Detected Brand Name or 'Unknown'>\n"
            "MODEL: <Model Number or 'Unknown'>\n"
            "APPLIANCE TYPE: <Washing Machine, Refrigerator, Air Conditioner, Dishwasher, Microwave, Oven, or Unknown>\n"
            "ERROR CODE / VISIBLE SYMPTOM: <Visible display error code or damage>"
        )

        if self.settings.groq_api_key:
            try:
                from groq import Groq

                b64 = base64.b64encode(content_bytes).decode("utf-8")
                client = Groq(api_key=self.settings.groq_api_key, timeout=self.settings.llm_timeout_seconds)
                completion = client.chat.completions.create(
                    model=self.settings.vision_model,
                    messages=[
                        {
                            "role": "user",
                            "content": [
                                {"type": "text", "text": effective_prompt},
                                {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                            ],
                        }
                    ],
                    temperature=0.1,
                    max_tokens=300,
                )
                analysis_text = completion.choices[0].message.content or ""
                return {
                    "analysis": analysis_text,
                    "extracted_text": analysis_text,
                    "provider": f"groq:{self.settings.vision_model}",
                    "image_metadata": {"filename": filename, "width": width, "height": height, "format": image_format},
                }
            except Exception as exc:
                logger.warning("Groq Vision call failed; using local image inspection fallback: %s", exc)

        fallback_text = (
            f"Image frame '{filename}' verified ({image_format}, {width}x{height}px, {len(content_bytes)} bytes). "
            "Live Vision OCR requires GROQ_API_KEY; attach any visible error code or model number in text for instant causal matching."
        )
        return {
            "analysis": fallback_text,
            "extracted_text": fallback_text,
            "provider": "local-pillow-inspector",
            "image_metadata": {"filename": filename, "width": width, "height": height, "format": image_format},
        }

    def transcribe_audio(
        self,
        *,
        filename: str,
        content_bytes: bytes,
        mime_type: str = "audio/wav",
    ) -> dict[str, Any]:
        if not content_bytes:
            raise ValueError("Uploaded audio payload is empty.")

        if self.settings.groq_api_key:
            try:
                from groq import Groq

                client = Groq(api_key=self.settings.groq_api_key, timeout=self.settings.llm_timeout_seconds)
                transcription = client.audio.transcriptions.create(
                    file=(filename, content_bytes, mime_type),
                    model=self.settings.whisper_model,
                    response_format="json",
                )
                return {
                    "text": transcription.text,
                    "provider": f"groq:{self.settings.whisper_model}",
                }
            except Exception as exc:
                logger.warning("Groq Whisper transcription failed: %s", exc)
                raise RuntimeError(f"Audio transcription provider error: {exc}") from exc

        raise RuntimeError(
            "Audio transcription requires GROQ_API_KEY to be configured in backend environment."
        )
