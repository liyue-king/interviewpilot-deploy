"""
科大讯飞语音服务封装
支持语音识别（STT）和语音合成（TTS）
"""
import base64
import hashlib
import hmac
import json
import time
import asyncio
import subprocess
import websockets
from datetime import datetime, timezone
from typing import Optional, Dict, Any
from urllib.parse import urlencode
import aiohttp


class IFlyTekService:
    """科大讯飞语音服务"""

    def __init__(self, app_id: str, api_secret: str, api_key: str):
        self.app_id = app_id
        self.api_secret = api_secret
        self.api_key = api_key

    @staticmethod
    def _get_rfc1123_date() -> str:
        """生成RFC 1123格式的日期字符串（不依赖系统语言）"""
        WEEKDAYS = ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun']
        MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
        now = datetime.now(timezone.utc)
        return f'{WEEKDAYS[now.weekday()]}, {now.day:02d} {MONTHS[now.month - 1]} {now.year} {now.hour:02d}:{now.minute:02d}:{now.second:02d} GMT'

    def _generate_auth_url(self, host: str, path: str) -> tuple:
        """
        生成科大讯飞WebSocket鉴权URL
        返回: (ws_url, date)
        """
        date = self._get_rfc1123_date()

        # 构造签名字符串（host 不加引号）
        signing_string = f'host: {host}\ndate: {date}\nGET {path} HTTP/1.1'

        # 使用hmac-sha256签名
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            signing_string.encode('utf-8'),
            hashlib.sha256
        ).digest()
        signature_b64 = base64.b64encode(signature).decode('utf-8')

        # 构造authorization
        authorization_origin = (
            f'api_key="{self.api_key}", '
            f'algorithm="hmac-sha256", '
            f'headers="host date request-line", '
            f'signature="{signature_b64}"'
        )
        authorization_b64 = base64.b64encode(authorization_origin.encode('utf-8')).decode('utf-8')

        # 构造WebSocket URL（date 需要 URL 编码）
        params = urlencode({'authorization': authorization_b64, 'date': date, 'host': host})
        ws_url = f'wss://{host}{path}?{params}'

        return ws_url, date

    async def recognize(self, audio_data: bytes) -> str:
        """语音识别（STT）- 将音频转为文字，使用科大讯飞实时语音听写API"""
        ws_url, _ = self._generate_auth_url('iat-api.xfyun.cn', '/v2/iat')

        chunk_size = 1280  # 40ms * 16kHz * 2bytes
        total_len = len(audio_data)
        print(f"[IAT DEBUG] audio_data size: {total_len} bytes, expected PCM 16kHz/16bit/mono")
        word_tracker = {}  # bg -> word, 用于去重增量结果

        async with websockets.connect(ws_url, max_size=10000000) as ws:
            # 1. 发送所有音频帧
            offset = 0
            while offset < total_len:
                if offset == 0:
                    status = 0
                elif offset + chunk_size >= total_len:
                    status = 2
                else:
                    status = 1

                chunk = audio_data[offset:offset + chunk_size]
                frame = {
                    "common": {"app_id": self.app_id},
                    "business": {
                        "domain": "iat",
                        "language": "zh_cn",
                        "accent": "mandarin",
                        "vinfo": 1,
                        "dwa": "wpgs"
                    },
                    "data": {
                        "status": status,
                        "format": "audio/L16;rate=16000",
                        "encoding": "raw",
                        "audio": base64.b64encode(chunk).decode('utf-8')
                    }
                }
                await ws.send(json.dumps(frame))
                offset += chunk_size

            # 2. 收完所有结果
            while True:
                try:
                    result = await asyncio.wait_for(ws.recv(), timeout=3.0)
                    result_data = json.loads(result)
                    print(f"[IAT RESPONSE] {json.dumps(result_data, ensure_ascii=False)}")
                    if result_data.get('code') == 0 and 'data' in result_data:
                        rd = result_data['data'].get('result', {})
                        for item in rd.get('ws', []):
                            cw = item.get('cw')
                            if cw and cw[0].get('w'):
                                bg = item.get('bg', 0)
                                word_tracker[bg] = cw[0]['w']
                    if result_data.get('data', {}).get('status') == 2:
                        break
                except asyncio.TimeoutError:
                    break

        return ''.join(word_tracker[bg] for bg in sorted(word_tracker))

    async def synthesize(self, text: str) -> bytes:
        """
        语音合成（TTS）- 将文字转为语音
        使用科大讯飞的语音合成API

        Args:
            text: 要合成的文字

        Returns:
            音频数据（PCM格式）
        """
        ws_url, _ = self._generate_auth_url('tts-api.xfyun.cn', '/v2/tts')

        audio_data = b''

        async with websockets.connect(ws_url, max_size=10000000) as ws:
            # 构造请求数据
            request_data = {
                "common": {
                    "app_id": self.app_id
                },
                "business": {
                    "aue": "raw",
                    "sfl": 1,
                    "auf": "audio/L16;rate=16000",
                    "vcn": "xiaoyan",
                    "speed": 50,
                    "volume": 50,
                    "pitch": 50,
                    "bgs": 0,
                    "tte": "utf8"
                },
                "data": {
                    "status": 2,
                    "text": base64.b64encode(text.encode('utf-8')).decode('utf-8')
                }
            }

            await ws.send(json.dumps(request_data))

            # 接收结果
            while True:
                try:
                    result = await asyncio.wait_for(ws.recv(), timeout=10.0)
                    result_data = json.loads(result)

                    if result_data.get('code') != 0:
                        error_msg = result_data.get('message', '未知错误')
                        raise Exception(f"TTS请求失败: {error_msg}")

                    if 'data' in result_data and 'audio' in result_data['data']:
                        audio_chunk = base64.b64decode(result_data['data']['audio'])
                        audio_data += audio_chunk

                    # 检查是否结束
                    if result_data.get('data', {}).get('status') == 2:
                        break

                except asyncio.TimeoutError:
                    break
                except Exception as e:
                    if "TTS请求失败" in str(e):
                        raise
                    break

        return audio_data

    async def recognize_from_wav(self, audio_data: bytes) -> str:
        """从音频文件中识别语音，支持 WAV/MP3 等格式，用 ffmpeg 转 PCM 16kHz/16bit/mono"""
        if len(audio_data) < 100:
            raise ValueError("音频文件太小")

        # 用 ffmpeg 统一转 PCM
        proc = subprocess.run(
            ['ffmpeg', '-y', '-i', 'pipe:0', '-f', 's16le', '-acodec', 'pcm_s16le',
             '-ar', '16000', '-ac', '1', 'pipe:1'],
            input=audio_data, capture_output=True
        )
        if proc.returncode != 0:
            raise RuntimeError(f"ffmpeg转换失败: {proc.stderr.decode(errors='ignore')[:300]}")

        pcm_data = proc.stdout
        print(f"[IAT DEBUG] converted to PCM: {len(pcm_data)} bytes, {len(pcm_data) / 32000:.1f}s")
        return await self.recognize(pcm_data)

    def pcm_to_wav(self, pcm_data: bytes, sample_rate: int = 16000,
                   channels: int = 1, bits_per_sample: int = 16) -> bytes:
        """
        将PCM数据转换为WAV格式

        Args:
            pcm_data: PCM音频数据
            sample_rate: 采样率
            channels: 声道数
            bits_per_sample: 位深

        Returns:
            WAV格式音频数据
        """
        byte_rate = sample_rate * channels * bits_per_sample // 8
        block_align = channels * bits_per_sample // 8
        data_size = len(pcm_data)

        wav_header = b'RIFF'
        wav_header += (36 + data_size).to_bytes(4, 'little')
        wav_header += b'WAVE'
        wav_header += b'fmt '
        wav_header += (16).to_bytes(4, 'little')  # fmt chunk size
        wav_header += (1).to_bytes(2, 'little')  # audio format (PCM)
        wav_header += channels.to_bytes(2, 'little')
        wav_header += sample_rate.to_bytes(4, 'little')
        wav_header += byte_rate.to_bytes(4, 'little')
        wav_header += block_align.to_bytes(2, 'little')
        wav_header += bits_per_sample.to_bytes(2, 'little')
        wav_header += b'data'
        wav_header += data_size.to_bytes(4, 'little')

        return wav_header + pcm_data


# 全局服务实例（在应用启动时初始化）
iflytek_service: Optional[IFlyTekService] = None


def init_iflytek_service(app_id: str, api_secret: str, api_key: str):
    """初始化科大讯飞语音服务"""
    global iflytek_service
    iflytek_service = IFlyTekService(app_id, api_secret, api_key)
    return iflytek_service