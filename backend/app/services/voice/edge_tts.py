"""
Edge-TTS 语音服务（默认）
免费、零配置、国内可直连微软语音合成。输出 MP3，经 ffmpeg 转成与现有
/synthesize 一致的 WAV(16k/16bit/mono)，前端播放层无需改动。
"""
import subprocess

from app.core.config import settings
from app.services.voice.base import VoiceService


class EdgeTTSVoiceService(VoiceService):
    def __init__(self, voice: str | None = None):
        self.voice = voice or settings.EDGE_TTS_VOICE

    async def synthesize(self, text: str) -> bytes:
        import edge_tts

        communicate = edge_tts.Communicate(text, self.voice)
        mp3_chunks: list[bytes] = []
        async for chunk in communicate.stream():
            if chunk.get("type") == "audio":
                mp3_chunks.append(chunk["data"])

        if not mp3_chunks:
            raise RuntimeError("Edge-TTS 未返回音频数据")

        mp3_data = b"".join(mp3_chunks)
        return self._mp3_to_wav(mp3_data)

    def _mp3_to_wav(self, mp3_data: bytes) -> bytes:
        """MP3 -> WAV(16k/16bit/mono)，与 iflytek.pcm_to_wav 输出规格一致。"""
        proc = subprocess.run(
            [
                "ffmpeg", "-y", "-i", "pipe:0",
                "-ar", "16000", "-ac", "1", "-f", "wav", "pipe:1",
            ],
            input=mp3_data,
            capture_output=True,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg 转 WAV 失败: {proc.stderr.decode(errors='ignore')[:300]}")
        return proc.stdout
