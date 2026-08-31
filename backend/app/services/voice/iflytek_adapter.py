"""
科大讯飞适配层（TTS_PROVIDER=iflytek 时启用，作为兜底/回退）
保留 iflytek.py 能力，通过统一 VoiceService 接口暴露，避免业务代码直接依赖讯飞 SDK。
STT 同样走这里，直到 P2 统一到 Whisper/FunASR。
"""
import app.services.iflytek as iflytek_mod

from app.services.voice.base import VoiceService


class IFlytekTTSAdapter(VoiceService):
    async def synthesize(self, text: str) -> bytes:
        svc = iflytek_mod.iflytek_service
        if svc is None:
            raise RuntimeError("科大讯飞语音服务未初始化（请检查 IFLYTEK_* 配置）")
        pcm = await svc.synthesize(text)
        return svc.pcm_to_wav(pcm)

    async def transcribe(self, audio_data: bytes) -> str:
        svc = iflytek_mod.iflytek_service
        if svc is None:
            raise RuntimeError("科大讯飞语音服务未初始化（请检查 IFLYTEK_* 配置）")
        return await svc.recognize_from_wav(audio_data)
