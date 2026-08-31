"""
语音服务抽象基类
- synthesize: TTS，文本 -> 音频字节（WAV 16k/16bit/mono，与现有 /synthesize 契约一致）
- transcribe: STT，音频字节 -> 文本（不支持的服务抛 NotImplementedError）
"""
from abc import ABC, abstractmethod


class VoiceService(ABC):
    @abstractmethod
    async def synthesize(self, text: str) -> bytes:
        """文本合成语音，返回 WAV(16k/16bit/mono) 字节。"""
        ...

    async def transcribe(self, audio_data: bytes) -> str:
        """语音转文本。不支持该能力的服务抛 NotImplementedError。"""
        raise NotImplementedError("当前语音服务不支持 STT")
