"""
语音服务抽象层 —— 替换科大讯飞，统一 TTS/STT 接口
通过 get_tts_service() 按 TTS_PROVIDER 配置切换厂商，业务代码零改动。
默认 TTS_PROVIDER=edge（Edge-TTS，免费零配置）。
如果 edge-tts 未安装，自动回退讯飞（需 IFLYTEK_* 已配置），不给堆栈错误。
"""
from app.core.config import settings
from app.services.voice.base import VoiceService


def get_tts_service() -> VoiceService:
    """按 TTS_PROVIDER 返回对应语音服务实例（懒加载）。"""
    provider = getattr(settings, "TTS_PROVIDER", "edge").lower()

    if provider == "iflytek":
        from app.services.voice.iflytek_adapter import IFlytekTTSAdapter
        return IFlytekTTSAdapter()

    # Edge-TTS / CosyVoice / Volcengine 都依赖 edge-tts 或未来扩展包
    if provider in ("edge", "cosyvoice", "volcengine"):
        try:
            import edge_tts  # noqa: 验证 edge-tts 已装；实际使用在 EdgeTTSVoiceService 内
        except ImportError:
            if provider in ("cosyvoice", "volcengine"):
                print(f"⚠️ TTS_PROVIDER={provider} 未实现，尝试回落讯飞 TTS")
            else:
                print("⚠️ edge-tts 未安装（请执行 pip install edge-tts），尝试回落讯飞 TTS")
            if settings.IFLYTEK_APP_ID and settings.IFLYTEK_API_KEY:
                from app.services.voice.iflytek_adapter import IFlytekTTSAdapter
                return IFlytekTTSAdapter()
            raise RuntimeError(
                "语音合成不可用：edge-tts 未安装且讯飞 IFLYTEK 未配置。"
                "请执行：pip install edge-tts；或在 .env 中配置 IFLYTEK_APP_ID / IFLYTEK_API_KEY / IFLYTEK_API_SECRET"
            )

        from app.services.voice.edge_tts import EdgeTTSVoiceService
        return EdgeTTSVoiceService()

    # 默认 edge
    from app.services.voice.edge_tts import EdgeTTSVoiceService
    return EdgeTTSVoiceService()
