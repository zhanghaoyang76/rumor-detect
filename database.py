import pymysql
from sqlalchemy import (
    create_engine,
    Column,
    Integer,
    String,
    Text,
    SmallInteger,
    Float,
    DateTime,
    inspect,
    text,
)
from sqlalchemy.orm import declarative_base, sessionmaker
from contextlib import contextmanager
from datetime import datetime

DB_CONFIG = {
    "host": "localhost",
    "port": 3306,
    "user": "root",
    "password": "zhy060504",
    "database": "weather_rumor",
    "charset": "utf8mb4"
}

DATABASE_URL = f"mysql+pymysql://{DB_CONFIG['user']}:{DB_CONFIG['password']}@{DB_CONFIG['host']}:{DB_CONFIG['port']}/{DB_CONFIG['database']}?charset={DB_CONFIG['charset']}"

Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password = Column(String(100), nullable=False)
    is_admin = Column(SmallInteger, default=0)


class ScienceContent(Base):
    __tablename__ = "science_content"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    category = Column(String(50), nullable=False)


class Record(Base):
    __tablename__ = "identification_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    content = Column(Text, nullable=False)
    is_rumor = Column(SmallInteger, default=1)
    rumor_type = Column(String(50), default="")
    confidence = Column(Float, default=0.0)
    risk_level = Column(String(20), default="")
    strategy = Column(Text, default="")
    publish_platform = Column(String(200), default="")
    publish_time = Column(String(50), default="")
    publish_url = Column(String(500), default="")
    spread_range = Column(Text, default="")
    record_source = Column(String(20), default="manual", nullable=False)
    title = Column(String(500), default="")
    summary = Column(Text, default="")
    all_confidences = Column(Text, default="{}")
    matched_keywords = Column(Text, default="[]")
    data_status = Column(String(20), default="realtime")
    content_fingerprint = Column(String(64), default="", index=True)
    article_status = Column(String(20), default="")
    verification_status = Column(String(20), default="")
    official_publish_time = Column(String(50), default="")
    official_platform = Column(String(200), default="")
    official_url = Column(String(500), default="")
    verification_message = Column(Text, default="")
    batch_id = Column(String(64), default="", index=True)
    created_at = Column(DateTime, default=datetime.now)


class MonitorRawItem(Base):
    __tablename__ = "monitor_raw_items"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(500), default="")
    summary = Column(Text, default="")
    content = Column(Text, default="")
    publish_platform = Column(String(200), default="")
    publish_time = Column(String(50), default="")
    publish_url = Column(String(500), default="")
    content_fingerprint = Column(String(64), default="", index=True)
    matched_keywords = Column(Text, default="[]")
    suspicious_score = Column(Integer, default=0)
    screening_status = Column(String(20), default="raw")
    screening_reason = Column(String(500), default="")
    batch_id = Column(String(64), default="", index=True)
    created_at = Column(DateTime, default=datetime.now)


class MonitorKeyword(Base):
    __tablename__ = "monitor_keywords"

    id = Column(Integer, primary_key=True, autoincrement=True)
    keyword = Column(String(100), unique=True, nullable=False)
    enabled = Column(SmallInteger, default=1, nullable=False)
    created_at = Column(DateTime, default=datetime.now)


class MonitorSetting(Base):
    __tablename__ = "monitor_settings"

    id = Column(Integer, primary_key=True, default=1)
    interval_minutes = Column(Integer, default=30, nullable=False)
    enabled_sources = Column(
        Text,
        default=(
            '["baidu","toutiao","thepaper","cma","weather_cn",'
            '"weibo_public","general_news_articles","self_media_articles",'
            '"official_weather_articles"]'
        ),
    )
    scheduler_enabled = Column(SmallInteger, default=1, nullable=False)
    last_run_at = Column(DateTime, nullable=True)
    last_run_status = Column(String(20), default="")
    last_run_message = Column(Text, default="")
    last_batch_id = Column(String(64), default="")


def init_database():
    conn = pymysql.connect(
        host=DB_CONFIG["host"],
        port=DB_CONFIG["port"],
        user=DB_CONFIG["user"],
        password=DB_CONFIG["password"],
        charset=DB_CONFIG["charset"]
    )
    cursor = conn.cursor()
    cursor.execute(f"CREATE DATABASE IF NOT EXISTS `{DB_CONFIG['database']}` DEFAULT CHARACTER SET utf8mb4")
    conn.commit()
    cursor.close()
    conn.close()

    engine = create_engine(DATABASE_URL, echo=False)
    Base.metadata.create_all(engine)
    migrate_monitoring_schema(engine)

    Session = sessionmaker(bind=engine)
    session = Session()

    user_count = session.query(User).count()
    if user_count == 0:
        admin = User(username="admin", password="admin123", is_admin=1)
        session.add(admin)
        session.commit()

    science_count = session.query(ScienceContent).count()
    if science_count == 0:
        default_data = [
            ScienceContent(
                title="什么是虚构型气象谣言？",
                content="虚构型气象谣言是指完全捏造、无中生有的气象信息。这类谣言通常以耸人听闻的标题和内容吸引眼球，如编造不存在的极端天气事件、虚构气象灾害等。虚构型谣言往往利用公众对极端天气的恐惧心理，制造不实信息以获取关注或传播量。\n\n识别方法：\n1. 核实信息来源，查看是否有权威气象部门发布的相关信息\n2. 对比多个权威渠道的天气预报和预警信息\n3. 关注中国气象局官方网站和各地气象台的官方发布\n4. 警惕来源不明、无法溯源的气象信息",
                category="虚构型谣言"
            ),
            ScienceContent(
                title="什么是夸大型气象谣言？",
                content="夸大型气象谣言是指对真实存在的气象事件进行夸大描述的谣言。这类谣言通常基于一定的真实事件，但通过夸大其程度、影响范围或严重性来制造恐慌。例如将普通暴雨描述为'百年一遇的特大洪灾'，或将正常降温说成'极端寒潮'。\n\n识别方法：\n1. 对比权威气象部门发布的实际数据与谣言描述的差异\n2. 了解常见气象现象的正常范围和等级划分\n3. 关注气象预警信号的准确含义，不要过度解读\n4. 查阅历史气象记录，判断所谓'极端'是否属实",
                category="夸大型谣言"
            ),
            ScienceContent(
                title="什么是误导型气象谣言？",
                content="误导型气象谣言是指对气象信息进行错误解读或故意误导的谣言。这类谣言通常断章取义，将正常的气象现象解释为异常事件，或用错误的科学原理解释气象现象。例如将正常的厄尔尼诺现象解释为'地球气候崩溃的征兆'，或将季节性降水变化说成'气候异变'。\n\n识别方法：\n1. 具备基本的气象科学知识，了解常见气象现象的成因\n2. 对'专家说'类信息核实专家身份和原始发言\n3. 注意区分气象预报和气象谣言的不同表述方式\n4. 对因果关系过于简单化的结论保持警惕",
                category="误导型谣言"
            ),
            ScienceContent(
                title="什么是伪科学型气象谣言？",
                content="伪科学型气象谣言是指用伪科学理论或方法来解释气象现象的谣言。这类谣言通常披着'科学'的外衣，使用似是而非的科学术语，但实质上违背了基本的气象科学原理。例如声称'某行星排列导致地球气候剧变'，或'某神秘力量控制天气'等。\n\n识别方法：\n1. 对照已知的气象科学理论进行验证\n2. 警惕使用大量专业术语但逻辑不通的论述\n3. 查证引用的'研究'是否真实存在，是否发表于正规学术期刊\n4. 对声称颠覆现有科学体系的'新理论'保持高度怀疑",
                category="伪科学型谣言"
            )
        ]
        session.add_all(default_data)
        session.commit()

    default_keywords = [
        "台风", "暴雨", "雷暴", "洪水", "内涝", "高温", "寒潮",
        "暴雪", "冰雹", "大风", "沙尘", "干旱", "气象预警", "极端天气",
        "人工增雨", "人工降雨", "人工影响天气", "气象武器",
        "控制天气", "天气谣言", "气象谣言",
        "降雨", "升温", "降温", "台风路径", "天气预报",
        "强对流", "龙卷风", "厄尔尼诺", "拉尼娜",
    ]
    existing_keywords = {
        row.keyword for row in session.query(MonitorKeyword).all()
    }
    session.add_all(
        MonitorKeyword(keyword=keyword)
        for keyword in default_keywords
        if keyword not in existing_keywords
    )
    if not session.query(MonitorSetting).filter(MonitorSetting.id == 1).first():
        session.add(MonitorSetting(id=1))
    session.commit()

    session.close()

    migrate_category_names(engine)

    engine.dispose()
    print("数据库初始化完成")


def migrate_monitoring_schema(engine):
    table_columns = {
        "identification_records": {
        "record_source": "VARCHAR(20) NOT NULL DEFAULT 'manual'",
        "title": "VARCHAR(500) NOT NULL DEFAULT ''",
        "summary": "TEXT",
        "all_confidences": "TEXT",
        "matched_keywords": "TEXT",
        "data_status": "VARCHAR(20) NOT NULL DEFAULT 'realtime'",
        "content_fingerprint": "VARCHAR(64) NOT NULL DEFAULT ''",
        "article_status": "VARCHAR(20) NOT NULL DEFAULT ''",
        "verification_status": "VARCHAR(20) NOT NULL DEFAULT ''",
        "official_publish_time": "VARCHAR(50) NOT NULL DEFAULT ''",
        "official_platform": "VARCHAR(200) NOT NULL DEFAULT ''",
        "official_url": "VARCHAR(500) NOT NULL DEFAULT ''",
        "verification_message": "TEXT",
        "batch_id": "VARCHAR(64) NOT NULL DEFAULT ''",
        },
        "monitor_raw_items": {
            "batch_id": "VARCHAR(64) NOT NULL DEFAULT ''",
        },
        "monitor_settings": {
            "last_batch_id": "VARCHAR(64) NOT NULL DEFAULT ''",
        },
    }
    with engine.begin() as connection:
        for table_name, required_columns in table_columns.items():
            if not inspect(engine).has_table(table_name):
                continue
            existing = {
                item["name"]
                for item in inspect(engine).get_columns(table_name)
            }
            for name, definition in required_columns.items():
                if name not in existing:
                    connection.execute(
                        text(
                            f"ALTER TABLE {table_name} "
                            f"ADD COLUMN {name} {definition}"
                        )
                    )


def migrate_category_names(engine):
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        old_to_new = {
            "虚构型": "虚构型谣言",
            "夸大型": "夸大型谣言",
            "误导型": "误导型谣言",
            "伪科学型": "伪科学型谣言"
        }
        for old_name, new_name in old_to_new.items():
            session.query(ScienceContent).filter(ScienceContent.category == old_name).update(
                {ScienceContent.category: new_name}
            )
        session.commit()
    except Exception:
        session.rollback()
    finally:
        session.close()


def get_engine():
    return create_engine(DATABASE_URL, echo=False)


@contextmanager
def get_session():
    engine = get_engine()
    Session = sessionmaker(bind=engine)
    session = Session()
    try:
        yield session
        session.commit()
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
        engine.dispose()
