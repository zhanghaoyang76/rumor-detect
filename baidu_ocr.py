import httpx
import base64

BAIDU_API_KEY = "r5Q5XrsABBXDaT0yRoHbY6Pp"
BAIDU_SECRET_KEY = "7z4j5YGIxR9RScuX25bATfmOPcOMUoTe"

_access_token = None


async def get_access_token():
    global _access_token
    if _access_token:
        return _access_token

    url = "https://aip.baidubce.com/oauth/2.0/token"
    params = {
        "grant_type": "client_credentials",
        "client_id": BAIDU_API_KEY,
        "client_secret": BAIDU_SECRET_KEY
    }

    async with httpx.AsyncClient() as client:
        response = await client.post(url, params=params)
        result = response.json()
        _access_token = result.get("access_token")
        return _access_token


async def ocr_image(image_bytes: bytes) -> str:
    access_token = await get_access_token()
    if not access_token:
        raise Exception("获取百度OCR访问令牌失败")

    url = f"https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic?access_token={access_token}"

    img_base64 = base64.b64encode(image_bytes).decode("utf-8")

    headers = {"Content-Type": "application/x-www-form-urlencoded"}
    data = {"image": img_base64}

    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(url, headers=headers, data=data)
        result = response.json()

    words_result = result.get("words_result", [])
    if not words_result:
        return ""

    text = " ".join([item["words"] for item in words_result])
    return text
