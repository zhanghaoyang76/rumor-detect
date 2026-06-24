import os
import json
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from database import get_session, User, ScienceContent, Record, init_database
from rumor_model import predict_rumor, load_model
from baidu_ocr import ocr_image
from video import video_ocr
from doubao_api import get_strategy, verify_official_publish, get_spread_range
from doc_generator import generate_strategy_doc
from typing import Optional
from monitoring.routes.monitoring import (
    router as monitoring_router,
    set_scheduler,
)
from monitoring.repositories.setting_repository import SettingRepository
from monitoring.runtime import create_scheduler
from admin_record_service import delete_records_by_ids
from generation_service import require_generated_text

ADMIN_CODE = "METEO_ADMIN_2024"
DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "downloads")


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("正在初始化数据库...")
    init_database()
    print("正在加载AI模型...")
    load_model()
    scheduler = create_scheduler()
    with get_session() as session:
        setting = SettingRepository(session).get_or_create()
        scheduler.start(
            setting.interval_minutes,
            bool(setting.scheduler_enabled),
        )
    set_scheduler(scheduler)
    print("系统启动完成！")
    try:
        yield
    finally:
        scheduler.shutdown()
        set_scheduler(None)


app = FastAPI(title="气象谣言识别系统", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(
    monitoring_router,
    prefix="/api/monitoring",
    tags=["monitoring"],
)


class LoginRequest(BaseModel):
    username: str
    password: str


class RegisterRequest(BaseModel):
    username: str
    password: str
    is_admin: int = 0
    admin_code: str = ""


class PredictRequest(BaseModel):
    text: str


class StrategyRequest(BaseModel):
    rumor_type: str
    rumor_text: str
    confidence: float = 0.0


class VerifyOfficialRequest(BaseModel):
    text: str


class SpreadRangeRequest(BaseModel):
    text: str


class DownloadDocRequest(BaseModel):
    rumor_text: str
    rumor_type: str
    confidence: float
    risk_level: str
    strategy: str
    spread_range: str = ""
    official_info: Optional[dict] = None


class UpdateUserRequest(BaseModel):
    username: str = ""
    password: str = ""
    is_admin: int = -1


class ScienceContentRequest(BaseModel):
    title: str
    content: str
    category: str


class BatchDeleteRecordsRequest(BaseModel):
    ids: list[int]


def get_risk_level(confidence: float) -> str:
    if confidence <= 0.33:
        return "低风险"
    elif confidence <= 0.66:
        return "中风险"
    else:
        return "高风险"


@app.post("/api/login")
def login(req: LoginRequest):
    with get_session() as session:
        user = session.query(User).filter(User.username == req.username).first()
        if not user:
            return {"success": False, "message": "请先注册"}
        if user.password != req.password:
            return {"success": False, "message": "账号或密码错误"}
        return {"success": True, "is_admin": user.is_admin, "message": "登录成功"}


@app.post("/api/register")
def register(req: RegisterRequest):
    if req.is_admin == 1 and req.admin_code != ADMIN_CODE:
        return {"success": False, "message": "内部识别码不正确，无法注册为管理员"}

    with get_session() as session:
        existing = session.query(User).filter(User.username == req.username).first()
        if existing:
            return {"success": False, "message": "该账号已存在"}

        user = User(username=req.username, password=req.password, is_admin=req.is_admin)
        session.add(user)
        return {"success": True, "message": "注册成功"}


@app.post("/api/verify-official")
async def verify_official(req: VerifyOfficialRequest):
    try:
        result = await verify_official_publish(req.text)
        return {"success": True, **result}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"核查失败: {str(e)}")


@app.post("/api/predict")
def predict(req: PredictRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="文本不能为空")
    try:
        label, confidence, all_confidences = predict_rumor(req.text)
        risk_level = get_risk_level(confidence)
        return {
            "success": True,
            "category": label,
            "confidence": round(confidence, 4),
            "risk_level": risk_level,
            "all_confidences": {k: round(v, 4) for k, v in all_confidences.items()}
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"预测失败: {str(e)}")


@app.post("/api/ocr")
async def ocr(file: UploadFile = File(...)):
    try:
        image_bytes = await file.read()
        text = await ocr_image(image_bytes)
        if not text:
            return {"success": False, "message": "未能识别到文字", "text": ""}
        return {"success": True, "text": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"OCR识别失败: {str(e)}")


@app.post("/api/video-ocr")
async def video_ocr_endpoint(file: UploadFile = File(...)):
    try:
        # 保存上传的视频到临时文件
        temp_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temp_uploads")
        os.makedirs(temp_dir, exist_ok=True)
        temp_path = os.path.join(temp_dir, file.filename or "temp_video.mp4")

        with open(temp_path, "wb") as f:
            content = await file.read()
            f.write(content)

        try:
            text = await video_ocr(temp_path)
        finally:
            # 清理临时视频文件
            if os.path.exists(temp_path):
                os.remove(temp_path)

        if not text:
            return {"success": False, "message": "未能从视频中识别到文字", "text": ""}
        return {"success": True, "text": text}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"视频OCR识别失败: {str(e)}")


@app.post("/api/strategy")
async def strategy(req: StrategyRequest):
    try:
        strategy_text = await get_strategy(req.rumor_type, req.rumor_text, req.confidence)
        strategy_text = require_generated_text(strategy_text, "治理策略")
        return {"success": True, "strategy": strategy_text}
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取策略失败: {str(e)}")


@app.post("/api/spread-range")
async def spread_range(req: SpreadRangeRequest):
    try:
        result = await get_spread_range(req.text)
        result = require_generated_text(result, "传播范围")
        return {"success": True, "spread_range": result}
    except ValueError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"获取传播范围失败: {str(e)}")


@app.post("/api/download-strategy")
def download_strategy(req: DownloadDocRequest):
    try:
        filename = generate_strategy_doc(
            rumor_text=req.rumor_text,
            rumor_type=req.rumor_type,
            confidence=req.confidence,
            risk_level=req.risk_level,
            strategy=req.strategy,
            spread_range=req.spread_range,
            official_info=req.official_info
        )
        filepath = os.path.join(DOWNLOAD_DIR, filename)
        return FileResponse(filepath, filename=filename, media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"生成文档失败: {str(e)}")


@app.post("/api/save-record")
def save_record(data: dict):
    try:
        with get_session() as session:
            record = Record(
                content=data.get("text", ""),
                is_rumor=1 if data.get("category", "") != "非谣言" else 0,
                rumor_type=data.get("category", ""),
                confidence=data.get("confidence", 0.0),
                risk_level=data.get("risk_level", ""),
                strategy=data.get("strategy", ""),
                publish_platform=data.get("publish_platform", ""),
                publish_time=data.get("publish_time", ""),
                publish_url=data.get("publish_url", ""),
                spread_range=data.get("spread_range", ""),
                record_source=data.get("record_source", "manual"),
                title=data.get("title", ""),
                summary=data.get("summary", ""),
                all_confidences=json.dumps(
                    data.get("all_confidences", {}),
                    ensure_ascii=False,
                ),
                matched_keywords=json.dumps(
                    data.get("matched_keywords", []),
                    ensure_ascii=False,
                ),
                data_status=data.get("data_status", "realtime"),
                content_fingerprint=data.get("content_fingerprint", ""),
            )
            session.add(record)
            session.commit()
        return {"success": True, "message": "记录保存成功"}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"保存记录失败: {str(e)}")


@app.get("/api/categories")
def get_categories():
    with get_session() as session:
        contents = session.query(ScienceContent).all()
        result = []
        for c in contents:
            result.append({
                "id": c.id,
                "title": c.title,
                "category": c.category,
                "content": c.content
            })
        return {"success": True, "data": result}


@app.get("/api/categories/{category}")
def get_category_detail(category: str):
    with get_session() as session:
        contents = session.query(ScienceContent).filter(ScienceContent.category == category).all()
        if not contents:
            return {"success": False, "message": "未找到该类别", "data": None}
        result = [{
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "content": c.content
        } for c in contents]
        return {"success": True, "data": result}


@app.get("/api/admin/users")
def get_users():
    with get_session() as session:
        users = session.query(User).all()
        result = [{
            "id": u.id,
            "username": u.username,
            "password": u.password,
            "is_admin": u.is_admin
        } for u in users]
        return {"success": True, "data": result}


@app.put("/api/admin/users/{user_id}")
def update_user(user_id: int, req: UpdateUserRequest):
    with get_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        if req.username:
            user.username = req.username
        if req.password:
            user.password = req.password
        if req.is_admin >= 0:
            user.is_admin = req.is_admin
        return {"success": True, "message": "修改成功"}


@app.delete("/api/admin/users/{user_id}")
def delete_user(user_id: int):
    with get_session() as session:
        user = session.query(User).filter(User.id == user_id).first()
        if not user:
            raise HTTPException(status_code=404, detail="用户不存在")
        session.delete(user)
        return {"success": True, "message": "删除成功"}


@app.get("/api/admin/science")
def get_science_list():
    with get_session() as session:
        contents = session.query(ScienceContent).all()
        result = [{
            "id": c.id,
            "title": c.title,
            "category": c.category,
            "content": c.content
        } for c in contents]
        return {"success": True, "data": result}


@app.get("/api/admin/records")
def get_records():
    with get_session() as session:
        records = session.query(Record).order_by(Record.created_at.desc()).all()
        result = [{
            "id": r.id,
            "content": r.content,
            "is_rumor": r.is_rumor,
            "rumor_type": r.rumor_type,
            "confidence": r.confidence,
            "risk_level": r.risk_level,
            "strategy": r.strategy,
            "publish_platform": r.publish_platform,
            "publish_time": r.publish_time,
            "publish_url": r.publish_url,
            "spread_range": r.spread_range,
            "created_at": r.created_at.strftime("%Y-%m-%d %H:%M:%S") if r.created_at else ""
        } for r in records]
        return {"success": True, "data": result}


@app.delete("/api/admin/records/{record_id}")
def delete_record(record_id: int):
    with get_session() as session:
        record = session.query(Record).filter(Record.id == record_id).first()
        if not record:
            raise HTTPException(status_code=404, detail="记录不存在")
        session.delete(record)
        return {"success": True, "message": "删除成功"}


@app.post("/api/admin/records/batch-delete")
def batch_delete_records(req: BatchDeleteRecordsRequest):
    record_ids = [record_id for record_id in req.ids if record_id > 0]
    if not record_ids:
        raise HTTPException(status_code=400, detail="请选择要删除的记录")
    with get_session() as session:
        deleted_count = delete_records_by_ids(session, record_ids)
        return {
            "success": True,
            "message": f"已删除 {deleted_count} 条记录",
            "deleted_count": deleted_count,
        }


@app.post("/api/admin/science")
def add_science(req: ScienceContentRequest):
    with get_session() as session:
        content = ScienceContent(title=req.title, content=req.content, category=req.category)
        session.add(content)
        return {"success": True, "message": "添加成功"}


@app.put("/api/admin/science/{content_id}")
def update_science(content_id: int, req: ScienceContentRequest):
    with get_session() as session:
        content = session.query(ScienceContent).filter(ScienceContent.id == content_id).first()
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在")
        content.title = req.title
        content.content = req.content
        content.category = req.category
        return {"success": True, "message": "修改成功"}


@app.delete("/api/admin/science/{content_id}")
def delete_science(content_id: int):
    with get_session() as session:
        content = session.query(ScienceContent).filter(ScienceContent.id == content_id).first()
        if not content:
            raise HTTPException(status_code=404, detail="内容不存在")
        session.delete(content)
        return {"success": True, "message": "删除成功"}


frontend_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "frontend")

if os.path.isdir(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

    @app.get("/app.js")
    async def serve_app_js():
        return FileResponse(
            os.path.join(frontend_dir, "app.js"),
            media_type="application/javascript",
        )

    @app.get("/")
    async def serve_index():
        return FileResponse(
            os.path.join(frontend_dir, "index.html"),
            media_type="text/html",
        )

    @app.get("/{full_path:path}")
    async def serve_frontend(full_path: str):
        file_path = os.path.join(frontend_dir, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(
            os.path.join(frontend_dir, "index.html"),
            media_type="text/html",
        )
