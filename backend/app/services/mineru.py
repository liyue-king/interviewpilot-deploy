"""
MinerU v4 云端 API 客户端
PDF 专业解析：上传→轮询→下载 zip→提取 markdown，替代 pypdf 做简历文字提取。
"""
import asyncio
import io
import uuid
import zipfile

import httpx

from app.core.config import settings


class MinerUClient:
    ROOT = settings.MINERU_BASE_URL.rsplit("/api/", 1)[0]  # e.g. https://mineru.net

    def __init__(self):
        if not settings.MINERU_API_KEY:
            raise ValueError("MINERU_API_KEY 未配置")
        self._headers = {
            "Authorization": f"Bearer {settings.MINERU_API_KEY}",
            "Content-Type": "application/json",
        }
        self._timeout = httpx.Timeout(300, connect=15)

    async def extract_text(self, filename: str, content: bytes) -> str:
        """上传文件→等待解析→返回 markdown 文本。"""
        async with httpx.AsyncClient(timeout=self._timeout) as client:
            # 1. 批上传申请
            batch_resp = await client.post(
                f"{self.ROOT}/api/v4/file-urls/batch",
                json={
                    "enable_formula": True,
                    "language": "ch",
                    "enable_table": True,
                    "files": [
                        {"name": filename, "is_ocr": False, "data_id": str(uuid.uuid4())}
                    ],
                },
                headers=self._headers,
            )
            batch_resp.raise_for_status()
            batch_data = batch_resp.json()
            if batch_data.get("code") != 0:
                raise RuntimeError(f"MinerU 上传失败: {batch_data.get('msg', '未知错误')}")

            batch_id = batch_data["data"]["batch_id"]
            file_url = batch_data["data"]["file_urls"][0]

            # 2. PUT 文件
            put_resp = await client.put(file_url, content=content)
            put_resp.raise_for_status()

            # 3. 轮询结果
            md_text = None
            for _ in range(40):  # 最多等待 ~120s
                await asyncio.sleep(3)
                poll_resp = await client.get(
                    f"{self.ROOT}/api/v4/extract-results/batch/{batch_id}",
                    headers=self._headers,
                )
                poll_resp.raise_for_status()
                poll_data = poll_resp.json()
                results = poll_data.get("data", {}).get("extract_result", [])
                if results:
                    r = results[0]
                    state = r.get("state", "")
                    if state == "done":
                        md_text = await self._download_md(client, r.get("full_zip_url"))
                        break
                    if state == "failed":
                        raise RuntimeError(f"MinerU 解析失败: {r.get('err_msg', '未知错误')}")
                # else: still "processing"

            if md_text is None:
                raise TimeoutError("MinerU 解析超时（超过 2 分钟）")

            return md_text

    async def _download_md(self, client: httpx.AsyncClient, zip_url: str) -> str:
        resp = await client.get(zip_url)
        resp.raise_for_status()
        with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
            for name in zf.namelist():
                if name.endswith(".md"):
                    return zf.read(name).decode("utf-8")
            raise RuntimeError("MinerU 返回的 zip 中未找到 .md 文件")


mineru_client = MinerUClient() if settings.MINERU_API_KEY else None
