import cv2
import os
import asyncio
import httpx
import base64
from difflib import SequenceMatcher
from collections import Counter
from baidu_ocr import get_access_token

TEMP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_frames")


async def video_ocr(video_path: str) -> str:
    """对视频进行智能抽帧+OCR识别，返回提取的文本"""
    os.makedirs(TEMP_DIR, exist_ok=True)
    try:
        frame_count = _smart_extract_frames(video_path)
        if frame_count == 0:
            return ""
        texts = await _ocr_all_frames()
        final_texts = _deduplicate_and_vote(texts)
        return "\n".join(final_texts)
    finally:
        # 清理临时帧文件
        if os.path.exists(TEMP_DIR):
            for f in os.listdir(TEMP_DIR):
                fp = os.path.join(TEMP_DIR, f)
                if os.path.isfile(fp):
                    os.remove(fp)


def _smart_extract_frames(video_path, diff_threshold=15, max_interval_fps=30):
    """智能抽帧：基于场景切换检测"""
    cap = cv2.VideoCapture(video_path)
    if not cap.isOpened():
        return 0

    saved_count = 0
    frame_count = 0
    prev_gray = None
    last_saved_frame = -max_interval_fps

    while cap.isOpened():
        ret, frame = cap.read()
        if not ret:
            break

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.GaussianBlur(gray, (21, 21), 0)

        should_save = False

        if prev_gray is not None:
            diff = cv2.absdiff(gray, prev_gray)
            diff_score = diff.mean()
            if diff_score > diff_threshold:
                should_save = True
            elif (frame_count - last_saved_frame) >= max_interval_fps:
                should_save = True
        else:
            should_save = True

        if should_save:
            frame_path = os.path.join(TEMP_DIR, f"frame_{saved_count:04d}.jpg")
            cv2.imwrite(frame_path, frame)
            saved_count += 1
            last_saved_frame = frame_count
            prev_gray = gray

        frame_count += 1

    cap.release()
    return saved_count


async def _ocr_single_frame(image_path: str) -> str:
    """对单帧调用百度OCR"""
    access_token = await get_access_token()
    if not access_token:
        return ""

    url = f"https://aip.baidubce.com/rest/2.0/ocr/v1/general_basic?access_token={access_token}"

    with open(image_path, 'rb') as f:
        img = base64.b64encode(f.read()).decode()

    headers = {'Content-Type': 'application/x-www-form-urlencoded'}
    data = {'image': img}

    for attempt in range(3):
        try:
            async with httpx.AsyncClient(timeout=30) as client:
                response = await client.post(url, headers=headers, data=data)
                result = response.json()

            if 'error_code' in result and result['error_code'] == 18:
                await asyncio.sleep(2 ** attempt)
                continue

            if 'words_result' in result:
                return ''.join([item['words'] for item in result['words_result']])
            return ""
        except Exception:
            await asyncio.sleep(1)

    return ""


async def _ocr_all_frames() -> list:
    """对所有抽出的帧执行OCR，带并发控制"""
    frames = sorted([
        os.path.join(TEMP_DIR, f)
        for f in os.listdir(TEMP_DIR)
        if f.endswith('.jpg')
    ])

    all_texts = []
    # 限制并发数，避免百度API QPS超限
    semaphore = asyncio.Semaphore(2)

    async def _ocr_with_semaphore(frame_path):
        async with semaphore:
            text = await _ocr_single_frame(frame_path)
            await asyncio.sleep(0.5)  # QPS限制
            return text

    tasks = [_ocr_with_semaphore(fp) for fp in frames]
    results = await asyncio.gather(*tasks)

    for text in results:
        if text.strip():
            all_texts.append(text)

    return all_texts


def _deduplicate_and_vote(all_texts: list, similarity_threshold=0.6) -> list:
    """文本聚类与投票选优"""
    if not all_texts:
        return []

    clusters = []
    for text in all_texts:
        merged = False
        for cluster in clusters:
            sim = SequenceMatcher(None, text, cluster[0]).ratio()
            if sim >= similarity_threshold:
                cluster.append(text)
                merged = True
                break
        if not merged:
            clusters.append([text])

    final_texts = []
    for cluster in clusters:
        if len(cluster) == 1:
            best_text = cluster[0]
        else:
            counter = Counter(cluster)
            most_common = counter.most_common()
            max_count = most_common[0][1]
            candidates = [text for text, count in most_common if count == max_count]
            best_text = max(candidates, key=len)
        final_texts.append(best_text)

    return final_texts
