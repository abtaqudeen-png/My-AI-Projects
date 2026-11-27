
import os
import json
import re
import hmac
import logging
import sqlite3
import time

import base64
import io

import urllib.request
import urllib.error
import urllib.parse

from fastapi import FastAPI, HTTPException, Header, Depends, UploadFile, File, Request
from fastapi.responses import PlainTextResponse



from pathlib import Path
from datetime import datetime
from typing import Callable, Any

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Depends, UploadFile, File
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, EmailStr
import uuid
from agents.trend_agent import analyze_trend
from agents.competitor_agent import analyze_all_competitors, CompetitorRateLimitError
from agents.content_agent import generate_content
from agents.media_agent import generate_media
from agents.content_agent import generate_auto_content
from database.db import get_connection, initialize_database
from fastapi import Form

# ==========================================
# الإعدادات العامة
# ==========================================

ENV_FILE = Path(__file__).resolve().parent / ".env"

def get_public_base_url() -> str:
    load_dotenv(dotenv_path=ENV_FILE, override=True)
    return os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")



def build_public_media_url(filename: str) -> str:
    """Build the externally reachable media URL used by Workflow and Meta."""
    base_url = get_public_base_url()

    if not base_url.startswith("https://"):
        raise HTTPException(
            status_code=503,
            detail="PUBLIC_BASE_URL يجب أن يكون رابط HTTPS عاماً صالحاً."
        )

    return f"{base_url}/media/{urllib.parse.quote(filename)}"
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("shefzar")




app = FastAPI(
    title="Shefzar AI Marketing System",
    description="AI Marketing Automation Platform",
    version="3.0.0"
)

@app.get("/webhooks/instagram")
async def verify_instagram_webhook(request: Request):
    params = request.query_params

    mode = params.get("hub.mode")
    token = params.get("hub.verify_token")
    challenge = params.get("hub.challenge")

    expected_token = os.getenv("INSTAGRAM_VERIFY_TOKEN")

    if mode == "subscribe" and token and hmac.compare_digest(
        token, expected_token or ""
    ):
        return PlainTextResponse(challenge or "")

    raise HTTPException(status_code=403, detail="Verification failed")



@app.post("/webhooks/instagram")
async def receive_instagram_webhook(request: Request):
    app_secret = os.getenv("META_APP_SECRET")

    if not app_secret:
        raise HTTPException(
            status_code=500,
            detail="Webhook secret is not configured"
        )

    body = await request.body()
    signature = request.headers.get("X-Hub-Signature-256", "")

    expected_signature = "sha256=" + hmac.new(
        app_secret.encode("utf-8"),
        body,
        digestmod="sha256"
    ).hexdigest()

    if not hmac.compare_digest(signature, expected_signature):
        raise HTTPException(
            status_code=403,
            detail="Invalid webhook signature"
        )

    logging.info("Instagram webhook event received")

    return {"status": "success", "message": "Event received"}


MEDIA_DIR = Path("media/generated")
MEDIA_DIR.mkdir(parents=True, exist_ok=True)


def generate_image_file(prompt: str):
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()

    if not account_id or not api_token:
        raise HTTPException(
            status_code=503,
            detail="Cloudflare credentials are not configured"
        )

    model = os.getenv(
        "CLOUDFLARE_IMAGE_MODEL",
        "@cf/black-forest-labs/flux-1-schnell"
    )

    image_prompt = f"""
Ultra-photorealistic professional commercial food photography.

Create a REAL photograph, not an illustration or artwork.

{prompt}

STRICT VISUAL REQUIREMENTS:
- Realistic professional DSLR food photography.
- Natural food textures and physically accurate lighting.
- Real photographic shadows and reflections.
- Premium restaurant advertising photography.
- Authentic camera lens depth of field.
- Highly realistic details and natural colors.

ABSOLUTELY NO:
- Anime
- Cartoon
- Illustration
- Digital painting
- 3D render
- CGI
- Plastic-looking food
- Artificial textures
- Fantasy food

Do not invent ingredients, products, logos or prices.
Do not add text inside the image.
Platform: Instagram.
"""
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{model}"
    )

    payload = {
        "prompt": image_prompt[:2048],
        "steps": 8
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("success", True):
            raise RuntimeError(str(result.get("errors", "Cloudflare failed")))

        image_base64 = result.get("result", {}).get("image")

        if not image_base64:
            raise RuntimeError("Cloudflare returned no image")

        image_bytes = base64.b64decode(image_base64)

        filename = f"{uuid.uuid4().hex}.jpg"
        file_path = MEDIA_DIR / filename
        file_path.write_bytes(image_bytes)

        return {
            "filename": filename,
            "image_url": f"/media/{filename}"
        }

    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        logger.error("Cloudflare image API failed: %s", detail[:1500])

        raise HTTPException(
            status_code=502,
            detail="Cloudflare image generation failed"
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Cloudflare image generation failed")
        raise HTTPException(
            status_code=502,
            detail="Could not generate or save image"
        ) 
AGENTS = {
    "trend": "Trend Analysis Agent",
    "competitor": "Competitor Analysis Agent",
    "content": "Content Generation Agent",
    "media": "Media Preparation Agent"
}



# ==========================================
# الاتصال بـ Apify - TikTok
# ==========================================

APIFY_API_TOKEN = os.getenv("APIFY_API_TOKEN", "").strip()

APIFY_ACTOR_URL = (
    "https://api.apify.com/v2/acts/"
    "clockworks~tiktok-scraper/run-sync-get-dataset-items"
)



# ==========================================
# تهيئة قاعدة البيانات والترقيات الآمنة
# ==========================================


def ensure_database_extensions():
    """
    ترقيات آمنة لقاعدة البيانات دون حذف أي بيانات أو جداول موجودة.
    """
    connection = get_connection()

    try:
        cursor = connection.cursor()

        # إضافة scheduled_at إذا لم يكن موجوداً
        cursor.execute("PRAGMA table_info(content_items)")
        columns = [row["name"] for row in cursor.fetchall()]

        if "scheduled_at" not in columns:
            cursor.execute(
                "ALTER TABLE content_items ADD COLUMN scheduled_at TEXT"
            )

        # جدول ربط الصور والفيديوهات بعناصر المحتوى
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS content_media (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                content_id INTEGER NOT NULL,
                filename TEXT NOT NULL,
                media_type TEXT NOT NULL DEFAULT 'image',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (content_id)
                    REFERENCES content_items(id)
                    ON DELETE CASCADE
            )
        """)

        # حفظ النص التسويقي المرتبط بكل صورة بشكل مستقل
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS image_captions (
                filename TEXT PRIMARY KEY,
                caption TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # جدول التحكم في الوكلاء
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS agent_controls (
                agent_name TEXT PRIMARY KEY,
                enabled INTEGER NOT NULL DEFAULT 1,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # أحدث نسخة معتمدة من تحليل المنافسين؛ لا تتغير إلا بطلب تحديث صريح.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS competitor_analysis_cache (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                results_json TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # آخر نتائج TikTok الناجحة؛ لا تتغير إلا عند طلب تحديث يدوي ناجح.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS tiktok_trends_cache (
                id INTEGER PRIMARY KEY CHECK (id = 1),
                results_json TEXT NOT NULL,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)


        cursor.execute("""
            CREATE TABLE IF NOT EXISTS media_prompt_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                prompt TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # حالة مراجعة الصور المولّدة؛ الصور القديمة تظل معتمدة افتراضياً.
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS media_reviews (
                filename TEXT PRIMARY KEY,
                review_status TEXT NOT NULL DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed_at TIMESTAMP
            )
        """)

        connection.commit()

        for agent_name in AGENTS:
            cursor.execute("""
                INSERT OR IGNORE INTO agent_controls
                (agent_name, enabled)
                VALUES (?, 1)
            """, (agent_name,))

        connection.commit()

    finally:
        connection.close()

ensure_database_extensions()

def get_recent_media_prompts(limit=20):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT prompt
            FROM media_prompt_history
            ORDER BY id DESC
            LIMIT ?
        """, (limit,))

        return [row["prompt"] for row in cursor.fetchall()]

    finally:
        connection.close()


def save_media_prompt(prompt):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO media_prompt_history (prompt)
            VALUES (?)
        """, (prompt,))

        # الاحتفاظ بآخر 100 وصف فقط
        cursor.execute("""
            DELETE FROM media_prompt_history
            WHERE id NOT IN (
                SELECT id
                FROM media_prompt_history
                ORDER BY id DESC
                LIMIT 100
            )
        """)

        connection.commit()

    finally:
        connection.close()


# ==========================================
# حماية المدير
# ==========================================

def require_admin(
    x_admin_token: str | None = Header(
        default=None,
        alias="X-Admin-Token"
    )
):
    saved_token = os.getenv("SHEFZAR_ADMIN_TOKEN")

    if not saved_token:
        raise HTTPException(
            status_code=503,
            detail="Admin authentication is not configured"
        )

    if not x_admin_token or not hmac.compare_digest(
        x_admin_token,
        saved_token
    ):
        raise HTTPException(
            status_code=401,
            detail="Unauthorized: valid admin token required"
        )

    return "manager"


# ==========================================
# نماذج الطلبات
# ==========================================

class TrendRequest(BaseModel):
    trend_name: str = Field(min_length=1)
    platform: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    trend_data: dict | None = None


class TikTokSearchRequest(BaseModel):
    search_queries: list[str] = Field(min_length=1, max_length=7)
    results_per_query: int = Field(default=10, ge=1, le=10)


class ContentRequest(BaseModel):
    content_type: str = Field(min_length=1)
    campaign_goal: str = Field(min_length=1)
    audience: str = Field(min_length=1)
    platform: str | None = None


class MediaRequest(BaseModel):
    content_idea: str = ""
    media_type: str = Field(min_length=1)
    platform: str = Field(min_length=1)


class ReportRequest(BaseModel):
    report_data: dict


class ApprovalRequest(BaseModel):
    content_id: int = Field(gt=0)
    action_type: str = Field(min_length=1)


class ApprovalDecisionRequest(BaseModel):
    decision: str
    manager_notes: str | None = None


class ScheduleRequest(BaseModel):
    scheduled_at: str | None = None


class EmailContactRequest(BaseModel):
    email: EmailStr
    consent_status: str = "not_confirmed"


class EmailConsentRequest(BaseModel):
    consent_status: str


class AgentControlRequest(BaseModel):
    enabled: bool


class InstagramPublishRequest(BaseModel):
    content_id: int | None = Field(default=None, gt=0)
    filename: str | None = Field(default=None, max_length=255)
    caption: str | None = Field(default=None, max_length=2200)


class ImageCaptionRequest(BaseModel):
    tone: str = Field(default="شهية وقريبة من الجمهور السعودي", max_length=120)
    extra_context: str | None = Field(default=None, max_length=500)


class ImageCaptionSaveRequest(BaseModel):
    caption: str = Field(min_length=1, max_length=2000)


# ==========================================
# أدوات مساعدة
# ==========================================

def write_audit_log(
    cursor,
    actor,
    action,
    entity_type,
    entity_id,
    details
):
    cursor.execute("""
        INSERT INTO audit_logs
        (actor, action, entity_type, entity_id, details)
        VALUES (?, ?, ?, ?, ?)
    """, (
        actor,
        action,
        entity_type,
        entity_id,
        details
    ))


def json_safe(value: Any):
    return json.dumps(value, ensure_ascii=False, default=str)


def get_agent_control(agent_name: str) -> bool:
    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT enabled
            FROM agent_controls
            WHERE agent_name = ?
        """, (agent_name,))

        row = cursor.fetchone()

        if not row:
            return True

        return bool(row["enabled"])

    finally:
        connection.close()


def run_agent(
    agent_name: str,
    input_data: dict,
    function: Callable
):
    """
    يسجل تشغيل الوكيل ونتيجته أو الخطأ في agent_runs.
    """
    if agent_name not in AGENTS:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    if not get_agent_control(agent_name):
        raise HTTPException(
            status_code=423,
            detail="This agent is currently disabled"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO agent_runs
            (agent_name, status, input_data)
            VALUES (?, 'running', ?)
        """, (
            agent_name,
            json_safe(input_data)
        ))

        run_id = cursor.lastrowid
        connection.commit()

    finally:
        connection.close()

    try:
        result = function()

        connection = get_connection()

        try:
            cursor = connection.cursor()

            cursor.execute("""
                UPDATE agent_runs
                SET status = 'completed',
                    output_data = ?,
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (
                json_safe(result),
                run_id
            ))

            write_audit_log(
                cursor,
                "system",
                "agent_completed",
                "agent_run",
                run_id,
                f"{agent_name} completed successfully"
            )

            connection.commit()

        finally:
            connection.close()

        return result

    except Exception:
        connection = get_connection()

        try:
            cursor = connection.cursor()

            cursor.execute("""
                UPDATE agent_runs
                SET status = 'failed',
                    completed_at = CURRENT_TIMESTAMP
                WHERE id = ?
            """, (run_id,))

            write_audit_log(
                cursor,
                "system",
                "agent_failed",
                "agent_run",
                run_id,
                f"{agent_name} failed"
            )

            connection.commit()

        finally:
            connection.close()

        logger.exception("%s execution failed", agent_name)
        raise


# ==========================================
# الصفحة الرئيسية وفحص الصحة
# ==========================================

@app.get("/")
def home():
    return {
        "project": "Shefzar AI Marketing",
        "status": "running",
        "version": "3.0.0"
    }


@app.get("/health")
def health():
    return {"status": "healthy"}


# ==========================================
# وكيل تحليل الترندات
# ==========================================

@app.post("/analyze-trend")
def analyze_trend_endpoint(data: TrendRequest):
    try:
        result = run_agent(
            "trend",
            data.model_dump(),
            lambda: analyze_trend(
                data.trend_name,
                data.platform,
                data.audience,
                data.trend_data
            )
        )

        return {
            "status": "success",
            "analysis": result
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception("Trend analysis failed")
        raise HTTPException(
            status_code=500,
            detail="Trend analysis failed"
        )






# ==========================================
# أحدث الترندات التي جمعها Workflow
# ==========================================

# ==========================================
# TikTok live trends via Apify
# ==========================================

TIKTOK_TRENDS_CACHE_FILE = Path(__file__).resolve().parent / "tiktok_trends_cache.json"


def _load_saved_tiktok_trends():
    """Load the latest successful trends from JSON, migrating an older DB cache once."""
    if TIKTOK_TRENDS_CACHE_FILE.is_file():
        try:
            with TIKTOK_TRENDS_CACHE_FILE.open("r", encoding="utf-8") as cache_file:
                cached = json.load(cache_file)
            if isinstance(cached, dict) and isinstance(cached.get("trends"), list):
                return cached
            logger.warning("TikTok trends JSON cache has an invalid format")
        except (OSError, json.JSONDecodeError, TypeError):
            logger.exception("Could not read TikTok trends JSON cache")

    # Preserve previously saved results from older versions that used SQLite.
    connection = None
    try:
        connection = get_connection()
        cursor = connection.cursor()
        cursor.execute("SELECT results_json FROM tiktok_trends_cache WHERE id = 1")
        row = cursor.fetchone()
        if row:
            cached = json.loads(row["results_json"])
            if isinstance(cached, dict) and isinstance(cached.get("trends"), list):
                _save_tiktok_trends_cache(cached)
                return cached
    except (sqlite3.Error, json.JSONDecodeError, TypeError, KeyError):
        logger.info("No readable legacy TikTok database cache was found", exc_info=True)
    finally:
        if connection:
            connection.close()
    return None


def _save_tiktok_trends_cache(data):
    """Atomically replace the cache only with a successful, non-empty result."""
    if not isinstance(data, dict) or not isinstance(data.get("trends"), list) or not data["trends"]:
        return False

    temporary_file = TIKTOK_TRENDS_CACHE_FILE.with_suffix(".json.tmp")
    try:
        cached = dict(data)
        cached["cache_saved_at"] = time.time()
        TIKTOK_TRENDS_CACHE_FILE.parent.mkdir(parents=True, exist_ok=True)
        with temporary_file.open("w", encoding="utf-8") as cache_file:
            json.dump(cached, cache_file, ensure_ascii=False, indent=2)
        temporary_file.replace(TIKTOK_TRENDS_CACHE_FILE)
        return True
    except OSError:
        logger.exception("Could not save TikTok trends JSON cache; previous cache is preserved")
        try:
            temporary_file.unlink(missing_ok=True)
        except OSError:
            pass
        return False


def _cached_tiktok_response(cached):
    if not cached:
        return {
            "status": "success",
            "source": "none",
            "is_live": False,
            "is_cached": False,
            "message": "لا توجد ترندات محفوظة حالياً. اضغط زر البحث لجلب الترندات من TikTok.",
            "count": 0,
            "trends": []
        }

    response = {key: value for key, value in cached.items() if key != "cache_saved_at"}
    response.update({
        "status": "success",
        "source": "local_cache",
        "is_live": False,
        "is_cached": True,
        "message": "هذه آخر ترندات محفوظة محلياً وليست بيانات حية. لن يتم البحث مجدداً إلا عند الضغط على زر البحث.",
        "updated_at": cached.get("collected_at")
    })
    return response


def _get_tiktok_trends_with_fallback(search_queries, results_per_query=10, use_fresh_cache=False):
    """Only called by the explicit refresh endpoint; preserve JSON cache on any failure."""
    cached = _load_saved_tiktok_trends()
    try:
        return _fetch_live_tiktok_trends(search_queries, results_per_query)
    except Exception:
        logger.exception("Manual TikTok refresh failed; returning the last JSON cache")
        return _cached_tiktok_response(cached)


DEFAULT_TIKTOK_SEARCH_QUERIES = [
    "ترند السعودية",
    "ترندات الرياض",
    "ترندات جدة",
    "مطاعم السعودية",
]


def _clean_hashtag(value):
    value = str(value or "").strip()
    value = value.lstrip("#").strip()
    return ("#" + value) if value else ""


def _extract_tiktok_hashtags(item):
    """Extract only hashtags actually present in Apify's TikTok video result."""
    found = []
    raw_tags = item.get("hashtags") or item.get("challenges") or []

    if isinstance(raw_tags, str):
        raw_tags = re.findall(r"#[\w\u0600-\u06FF]+", raw_tags)

    if isinstance(raw_tags, list):
        for tag in raw_tags:
            if isinstance(tag, dict):
                tag = (
                    tag.get("name")
                    or tag.get("hashtagName")
                    or tag.get("title")
                    or ""
                )
            cleaned = _clean_hashtag(tag)
            if cleaned:
                found.append(cleaned)

    description = str(
        item.get("text") or item.get("desc") or item.get("description") or ""
    )
    found.extend(re.findall(r"#[\w\u0600-\u06FF]+", description))

    # Preserve order while removing duplicates within one video.
    unique = {}
    for tag in found:
        unique.setdefault(tag.casefold(), tag)
    return list(unique.values())


def _tiktok_video_views(item):
    stats = item.get("stats") or item.get("videoStats") or {}
    value = item.get(
        "playCount",
        stats.get("playCount", item.get("views", item.get("viewCount", 0)))
    )
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def _fetch_live_tiktok_trends(search_queries, results_per_query=10):
    token = os.getenv("APIFY_API_TOKEN", "").strip()
    if not token:
        raise HTTPException(
            status_code=503,
            detail="APIFY_API_TOKEN is not configured on the server"
        )

    queries = [str(q).strip() for q in search_queries if str(q).strip()]
    if not queries:
        raise HTTPException(status_code=400, detail="At least one TikTok search query is required")

    payload = {
        "searchQueries": queries,
        "searchSection": "/video",
        "resultsPerPage": max(1, min(int(results_per_query), 10)),
        "shouldDownloadVideos": False,
        "shouldDownloadCovers": False,
        "shouldDownloadSlideshowImages": False,
        "shouldDownloadAvatars": False,
        "shouldDownloadMusicCovers": False,
        "scrapeRelatedSearchWords": False,
        "commentsPerPost": 0,
        "topLevelCommentsPerPost": 0,
        "maxRepliesPerComment": 0,
        "aiVideoDescription": False,
        "aiVideoSummary": False
    }

    url = (
        "https://api.apify.com/v2/acts/"
        "clockworks~tiktok-scraper/run-sync-get-dataset-items?"
        + urllib.parse.urlencode({"token": token})
    )
    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            results = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as error:
        error_body = ""
        try:
            error_body = error.read().decode("utf-8", errors="replace")[:1000]
        except Exception:
            pass
        logger.error("Apify HTTP error %s: %s", error.code, error_body)
        raise HTTPException(status_code=502, detail=f"Apify request failed (HTTP {error.code})")
    except Exception as error:
        logger.exception("Apify TikTok request failed")
        raise HTTPException(status_code=502, detail=f"Could not retrieve live TikTok data: {type(error).__name__}")

    if not isinstance(results, list):
        raise HTTPException(status_code=502, detail="Apify returned an unexpected dataset format")

    # Build trends from real hashtags found in the returned TikTok videos.
    # No local trends_data.py, screenshot values, or fabricated metrics are used.
    aggregates = {}
    for item in results:
        if not isinstance(item, dict):
            continue

        views = _tiktok_video_views(item)
        video_url = (
            item.get("webVideoUrl")
            or item.get("shareUrl")
            or item.get("url")
            or ""
        )
        description = str(item.get("text") or item.get("desc") or item.get("description") or "")

        for hashtag in _extract_tiktok_hashtags(item):
            key = hashtag.casefold()
            row = aggregates.setdefault(key, {
                "hashtag": hashtag,
                "platform": "TikTok",
                "country": "السعودية",
                "category": ["TikTok"],
                "posts": 0,
                "views": 0,
                "link": video_url,
                "summary": description[:280],
                "source": "Apify TikTok",
            })
            row["posts"] += 1
            row["views"] += views
            if not row["link"] and video_url:
                row["link"] = video_url
            if not row["summary"] and description:
                row["summary"] = description[:280]

    collected_at = datetime.utcnow().isoformat(timespec="seconds") + "Z"
    trend_rows = sorted(
        aggregates.values(),
        key=lambda row: (row["views"], row["posts"]),
        reverse=True
    )[:10]

    for row in trend_rows:
        row["collected_at"] = collected_at

    response_data = {
        "status": "success",
        "source": "Apify TikTok",
        "is_live": True,
        "is_cached": False,
        "collected_at": collected_at,
        "count": len(trend_rows),
        "results_count": len(results),
        "search_queries": queries,
        "trends": trend_rows
    }

    if not trend_rows:
        previous = _load_saved_tiktok_trends()
        if previous:
            saved_response = _cached_tiktok_response(previous)
            saved_response["message"] = "لم تُرجع عملية البحث ترندات جديدة؛ تم الإبقاء على آخر ترندات محفوظة وعرضها."
            return saved_response
        response_data["message"] = "لم تُرجع عملية البحث أي ترندات، ولا توجد بيانات سابقة محفوظة."
        return response_data

    _save_tiktok_trends_cache(response_data)
    return response_data


@app.get("/trends/latest")
def get_latest_trends():
    """
    يعرض آخر بيانات TikTok المحفوظة محلياً فقط، دون الاتصال بـ Apify.
    الجلب الحي متاح حصرياً عبر مسار التحديث اليدوي /trends/refresh.
    """
    return _cached_tiktok_response(_load_saved_tiktok_trends())


@app.post("/trends/refresh")
def refresh_tiktok_trends(
    data: TikTokSearchRequest,
    admin: str = Depends(require_admin)
):
    """Manual live refresh; use the last successful cache if Apify is unavailable."""
    return _get_tiktok_trends_with_fallback(
        data.search_queries, data.results_per_query, use_fresh_cache=False
    )


# ==========================================
# وكيل تحليل المنافسين
# ==========================================

@app.get("/analyze-competitors")
def get_saved_competitors_analysis():
    """يعرض النسخة المحفوظة دون تشغيل الوكيل أو تغيير البيانات."""
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT results_json, updated_at
            FROM competitor_analysis_cache
            WHERE id = 1
        """)
        row = cursor.fetchone()
        if not row:
            return {
                "status": "success",
                "source": "database",
                "updated_at": None,
                "results": []
            }
        try:
            results = json.loads(row["results_json"])
        except (TypeError, json.JSONDecodeError):
            logger.exception("Saved competitor analysis is invalid JSON")
            raise HTTPException(status_code=500, detail="Saved competitor analysis is unreadable")
        return {
            "status": "success",
            "source": "database",
            "updated_at": row["updated_at"],
            "count": len(results) if isinstance(results, list) else 0,
            "results": results if isinstance(results, list) else []
        }
    finally:
        connection.close()


@app.post("/analyze-competitors/refresh")
def refresh_competitors_analysis(admin: str = Depends(require_admin)):
    """يعيد التحليل ويحفظ النسخة الجديدة فقط بعد اكتمال التحليل بنجاح."""
    try:
        results = run_agent(
            "competitor",
            {"task": "refresh_competitor_analysis"},
            analyze_all_competitors
        )
        if not isinstance(results, list):
            raise HTTPException(status_code=502, detail="Competitor analysis returned an invalid result")
        if not results:
            raise HTTPException(status_code=502, detail="No competitor results were returned; the previously saved data was preserved")

        connection = get_connection()
        try:
            cursor = connection.cursor()
            cursor.execute("""
                INSERT INTO competitor_analysis_cache (id, results_json, updated_at)
                VALUES (1, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(id) DO UPDATE SET
                    results_json = excluded.results_json,
                    updated_at = CURRENT_TIMESTAMP
            """, (json_safe(results),))
            write_audit_log(
                cursor, admin, "competitor_analysis_refreshed",
                "competitor_analysis", 1,
                f"Saved refreshed analysis for {len(results)} competitors"
            )
            connection.commit()
            cursor.execute("SELECT updated_at FROM competitor_analysis_cache WHERE id = 1")
            updated_at = cursor.fetchone()["updated_at"]
        finally:
            connection.close()

        return {
            "status": "success",
            "source": "database", "updated_at": updated_at,
            "count": len(results), "results": results
        }
    except HTTPException:
        raise
    except CompetitorRateLimitError as exc:
        logger.warning("Competitor refresh paused because Groq rate limit was reached")
        raise HTTPException(
            status_code=429,
            detail=f"{exc} البيانات السابقة محفوظة ولم يتم استبدالها."
        )
    except Exception as exc:
        logger.exception("Competitor analysis refresh failed; previous saved data remains unchanged")
        raise HTTPException(
            status_code=502,
            detail=f"تعذر إكمال تحديث المنافسين. البيانات السابقة محفوظة كما هي. السبب: {str(exc)[:250]}"
        )


# ==========================================
# وكيل صناعة المحتوى
# ==========================================

@app.post("/generate-content")
def generate_content_endpoint(data: ContentRequest):
    connection = None

    try:
        result = run_agent(
            "content",
            data.model_dump(),
            lambda: generate_content(
                data.content_type,
                data.campaign_goal,
                data.audience
            )
        )

        content_text = (
            result if isinstance(result, str)
            else json_safe(result)
        )

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO content_items
            (content_type, platform, content_text, status)
            VALUES (?, ?, ?, 'draft')
        """, (
            data.content_type,
            data.platform,
            content_text
        ))

        content_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO approvals
            (content_id, action_type, decision)
            VALUES (?, 'publish', 'pending')
        """ , (content_id,))

        approval_id = cursor.lastrowid

        write_audit_log(
            cursor,
            "system",
            "content_created",
            "content",
            content_id,
            "Content generated and saved as draft"
        )

        write_audit_log(
            cursor,
            "system",
            "approval_requested",
            "approval",
            approval_id,
            "Content submitted for manager review"
        )

        connection.commit()

        return {
            "status": "success",
            "content_id": content_id,
            "approval_id": approval_id,
            "content_status": "draft",
            "approval_status": "pending",
            "content": result
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except Exception:
        if connection:
            connection.rollback()

        logger.exception("Content generation or saving failed")

        raise HTTPException(
            status_code=500,
            detail="Content generation or saving failed"
        )

    finally:
        if connection:
            connection.close()

#للتوليد الآلي للمحتوى

@app.post("/generate-content-auto")
def generate_content_auto_endpoint():
    connection = None

    try:
        result = run_agent(
            "content",
            {"mode": "automatic"},
            lambda: generate_auto_content()
        )

        content_text = (
            result if isinstance(result, str)
            else json_safe(result)
        )

        if isinstance(result, dict):
            content_type = result.get("content_type", "منشور تسويقي")
            platform = result.get("platform", "Instagram")
        else:
            content_type = "منشور تسويقي"
            platform = "Instagram"

        connection = get_connection()
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO content_items
            (content_type, platform, content_text, status)
            VALUES (?, ?, ?, 'draft')
        """, (
            content_type,
            platform,
            content_text
        ))

        content_id = cursor.lastrowid

        cursor.execute("""
            INSERT INTO approvals
            (content_id, action_type, decision)
            VALUES (?, 'publish', 'pending')
        """, (content_id,))

        approval_id = cursor.lastrowid

        write_audit_log(
            cursor,
            "system",
            "auto_content_created",
            "content",
            content_id,
            "Automatic content generated and saved as draft"
        )

        write_audit_log(
            cursor,
            "system",
            "approval_requested",
            "approval",
            approval_id,
            "Automatic content submitted for manager review"
        )

        connection.commit()

        return {
            "status": "success",
            "content_id": content_id,
            "approval_id": approval_id,
            "content_status": "draft",
            "approval_status": "pending",
            "content": result
        }

    except HTTPException:
        if connection:
            connection.rollback()
        raise

    except Exception:
        if connection:
            connection.rollback()

        logger.exception("Automatic content generation or saving failed")

        raise HTTPException(
            status_code=500,
            detail="Automatic content generation or saving failed"
        )

    finally:
        if connection:
            connection.close()


# ==========================================
# عرض المحتوى
# ==========================================

@app.get("/content")
def get_content():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                report_id,
                content_type,
                platform,
                content_text,
                status,
                scheduled_at,
                created_at
            FROM content_items
            ORDER BY id DESC
        """)

        items = [dict(row) for row in cursor.fetchall()]

        # جلب الوسائط المرتبطة بكل محتوى
        for item in items:
            cursor.execute("""
                SELECT
                    id,
                    filename,
                    media_type,
                    created_at
                FROM content_media
                WHERE content_id = ?
                ORDER BY id DESC
            """, (item["id"],))

            media_items = [dict(row) for row in cursor.fetchall()]

            for media in media_items:
                media["url"] = f"/media/{media['filename']}"

            item["media"] = media_items

        return {
            "status": "success",
            "count": len(items),
            "content": items
        }

    finally:
        connection.close()


# ==========================================
# وكيل إعداد الوسائط
# ==========================================

def generate_image_file(prompt: str, platform: str = "Instagram"):
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID", "").strip()
    api_token = os.getenv("CLOUDFLARE_API_TOKEN", "").strip()

    if not account_id or not api_token:
        raise HTTPException(
            status_code=503,
            detail="أضف CLOUDFLARE_ACCOUNT_ID و CLOUDFLARE_API_TOKEN إلى ملف .env"
        )

    model = os.getenv(
        "CLOUDFLARE_IMAGE_MODEL",
        "@cf/black-forest-labs/flux-1-schnell"
    )

    image_prompt = f"""
أنشئ تصميماً إعلانياً احترافياً لمطعم شفزار.

وصف التصميم:
{prompt}

المنصة المستهدفة: {platform}

التعليمات:
- لا تخترع شعاراً أو هوية بصرية غير معتمدة.
- لا تخترع مكونات أو منتجات غير مؤكدة.
- لا تكتب نصوصاً أو أسعاراً داخل الصورة.
- اترك مساحة مناسبة لإضافة النص والشعار لاحقاً.
- اجعل التصميم مناسباً للمنصة المحددة.
"""

    url = (
        f"https://api.cloudflare.com/client/v4/accounts/"
        f"{account_id}/ai/run/{model}"
    )

    payload = {
        "prompt": image_prompt[:2048],
        "steps": 8
    }

    request = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_token}",
            "Content-Type": "application/json"
        },
        method="POST"
    )

    try:
        with urllib.request.urlopen(request, timeout=240) as response:
            result = json.loads(response.read().decode("utf-8"))

        if not result.get("success", False):
            raise RuntimeError(str(result.get("errors", "Cloudflare failed")))

        image_data = result.get("result", {}).get("image")

        if not image_data:
            raise RuntimeError("Cloudflare did not return an image")

        image_bytes = base64.b64decode(image_data)

        # Cloudflare قد يعيد PNG؛ نحفظ نسخة JPEG فعلية لتكون جاهزة للنشر على Instagram.
        from PIL import Image
        with Image.open(io.BytesIO(image_bytes)) as generated_image:
            if generated_image.mode not in ("RGB", "L"):
                generated_image = generated_image.convert("RGB")
            elif generated_image.mode == "L":
                generated_image = generated_image.convert("RGB")
            filename = f"{uuid.uuid4().hex}.jpg"
            file_path = MEDIA_DIR / filename
            generated_image.save(file_path, format="JPEG", quality=92, optimize=True)

        return {
            "filename": filename,
            "image_url": build_public_media_url(filename),
            "media_path": f"/media/{filename}"
        }

    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        logger.error("Cloudflare image API failed: %s", detail[:1000])

        raise HTTPException(
            status_code=502,
            detail="فشل توليد الصورة من Cloudflare"
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Cloudflare image generation failed")
        raise HTTPException(
            status_code=502,
            detail="تعذر إنشاء الصورة أو حفظها"
        )

@app.post("/generate-media")
def generate_media_endpoint(data: MediaRequest):
    try:
        # تحديد ما إذا كان التوليد تلقائياً أم بوصف يدوي
        content_idea = (data.content_idea or "").strip()
        is_auto_generation = not content_idea

        if is_auto_generation:
            content_idea = (
                "ابتكر فكرة إعلانية جديدة ومختلفة لمطعم شفزار "
                "بالاعتماد على بيانات المطعم وقائمة منتجاته المعتمدة."
            )

        media_type = data.media_type.strip().lower()
        platform = data.platform.strip()

        # قراءة آخر 20 وصفاً عند التوليد التلقائي فقط
        previous_prompts = (
            get_recent_media_prompts(20)
            if is_auto_generation and media_type == "image"
            else []
        )

        input_data = {
            **data.model_dump(),
            "content_idea": content_idea,
            "media_type": media_type,
            "platform": platform
        }

        result = run_agent(
            "media",
            input_data,
            lambda: generate_media(
                content_idea,
                media_type,
                platform,
                previous_prompts=previous_prompts
            )
        )

        output = {
            "status": "success",
            "media_prompt": result
        }

        if media_type == "image":
            image = generate_image_file(result)
            output.update(image)

            # إنشاء سجل محتوى مستقل للصورة وربطها به؛ لا نستخدم أحدث محتوى
            # سابق لأنه قد يكون منشوراً بالفعل.
            connection = get_connection()
            try:
                cursor = connection.cursor()
                cursor.execute("""
                    INSERT INTO content_items
                    (content_type, platform, content_text, status)
                    VALUES ('image', ?, ?, 'draft')
                """, (platform, content_idea))
                image_content_id = cursor.lastrowid

                cursor.execute("""
                    INSERT INTO content_media
                    (content_id, filename, media_type)
                    VALUES (?, ?, 'image')
                """, (image_content_id, image["filename"]))

                # لا تظهر الصورة ضمن الوسائط المعتمدة قبل قرار المدير.
                cursor.execute("""
                    INSERT OR REPLACE INTO media_reviews
                    (filename, review_status, created_at, reviewed_at)
                    VALUES (?, 'pending', CURRENT_TIMESTAMP, NULL)
                """, (image["filename"],))
                connection.commit()
                output["content_id"] = image_content_id
            finally:
                connection.close()

            # تسجيل الوصف بعد نجاح إنشاء الصورة
            if is_auto_generation:
                save_media_prompt(result)

        return output

    except HTTPException:
        raise

    except Exception:
        logger.exception("Media generation failed")

        raise HTTPException(
            status_code=500,
            detail="Media generation failed"
        )



@app.post("/upload-media")
def upload_media(
    image: UploadFile = File(...),
    content_id: int = Form(...),
    admin: str = Depends(require_admin)
):
    allowed_types = {
        "image/png": ".png",
        "image/jpeg": ".jpg",
        "image/webp": ".webp"
    }

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Unsupported image format"
        )

    extension = allowed_types[image.content_type]
    filename = f"{uuid.uuid4().hex}{extension}"
    file_path = MEDIA_DIR / filename

    try:
        content = image.file.read()

        if len(content) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Image exceeds 10 MB"
            )

        connection = get_connection()
        try:
            cursor = connection.cursor()

            # التأكد من وجود المحتوى
            cursor.execute(
                "SELECT id FROM content_items WHERE id = ?",
                (content_id,)
            )

            if not cursor.fetchone():
                raise HTTPException(
                    status_code=404,
                    detail="Content item not found"
                )

            # حفظ الصورة
            file_path.write_bytes(content)

            # ربط الصورة بالمحتوى
            cursor.execute("""
                INSERT INTO content_media
                (content_id, filename, media_type)
                VALUES (?, ?, ?)
            """, (content_id, filename, "image"))

            connection.commit()

        finally:
            connection.close()

        return {
            "status": "success",
            "content_id": content_id,
            "filename": filename,
            "url": f"/media/{filename}",
            "media_type": "image"
        }

    except HTTPException:
        if file_path.exists():
            file_path.unlink()
        raise

    except Exception:
        if file_path.exists():
            file_path.unlink()

        logger.exception("Image upload failed")
        raise HTTPException(
            status_code=500,
            detail="Image upload failed"
        )

    finally:
        image.file.close()


@app.get("/media/{filename}")
def get_media(filename: str):
    if Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")

    file_path = MEDIA_DIR / filename
    if not file_path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")

    # Check the actual file signature; the extension alone is not proof of an image.
    try:
        from PIL import Image
        with Image.open(file_path) as image:
            image_format = image.format
            image.verify()
    except Exception:
        logger.exception("Rejected invalid media file: %s", filename)
        raise HTTPException(status_code=415, detail="Stored media is not a valid image")

    mime_types = {"JPEG": "image/jpeg", "PNG": "image/png", "WEBP": "image/webp"}
    media_type = mime_types.get(image_format)
    if not media_type:
        raise HTTPException(status_code=415, detail="Unsupported image format")

    return FileResponse(
        file_path,
        media_type=media_type,
        headers={"Cache-Control": "public, max-age=300"}
    )

@app.get("/media-assets")
def get_media_assets():
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT filename, caption, updated_at FROM image_captions")
        captions = {row["filename"]: {"caption": row["caption"], "caption_updated_at": row["updated_at"]} for row in cursor.fetchall()}
        cursor.execute("SELECT filename, review_status FROM media_reviews")
        reviews = {row["filename"]: row["review_status"] for row in cursor.fetchall()}
        cursor.execute("""
            SELECT filename, content_id FROM content_media
            WHERE media_type = 'image' ORDER BY id DESC
        """)
        content_ids = {}
        for row in cursor.fetchall():
            content_ids.setdefault(row["filename"], row["content_id"])
    finally:
        connection.close()

    files = []
    for file_path in MEDIA_DIR.iterdir():
        if file_path.is_file() and file_path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
            # ملفات JPEG المشتقة للنشر لا تظهر كوسائط جديدة في المعرض.
            if file_path.name.startswith("publish-"):
                continue
            item = {
                "filename": file_path.name,
                "url": f"/media/{file_path.name}",
                "created_at": file_path.stat().st_mtime,
                "review_status": reviews.get(file_path.name, "approved"),
                "content_id": content_ids.get(file_path.name)
            }
            item.update(captions.get(file_path.name, {}))
            files.append(item)
    files.sort(key=lambda item: item["created_at"], reverse=True)
    return {"status": "success", "images": files}


@app.patch("/media-assets/{filename}/decision")
def decide_media_asset(
    filename: str,
    data: ApprovalDecisionRequest,
    admin: str = Depends(require_admin)
):
    if Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    if data.decision not in {"approved", "rejected"}:
        raise HTTPException(status_code=422, detail="القرار يجب أن يكون approved أو rejected.")

    image_path = MEDIA_DIR / filename
    if not image_path.is_file():
        raise HTTPException(status_code=404, detail="Image not found")

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("SELECT review_status FROM media_reviews WHERE filename = ?", (filename,))
        review = cursor.fetchone()
        if not review or review["review_status"] != "pending":
            raise HTTPException(status_code=409, detail="هذه الصورة ليست بانتظار المراجعة.")

        if data.decision == "approved":
            cursor.execute("""
                UPDATE media_reviews
                SET review_status = 'approved', reviewed_at = CURRENT_TIMESTAMP
                WHERE filename = ?
            """, (filename,))
            write_audit_log(cursor, admin, "media_approved", "media", None, filename)
            connection.commit()
            return {"status": "success", "filename": filename, "review_status": "approved"}

        # الرفض يحذف الملف وسجلاته المرتبطة حتى لا يظهر مجدداً.
        image_path.unlink()
        cursor.execute("DELETE FROM image_captions WHERE filename = ?", (filename,))
        cursor.execute("DELETE FROM media_reviews WHERE filename = ?", (filename,))
        cursor.execute("DELETE FROM content_media WHERE filename = ?", (filename,))
        write_audit_log(cursor, admin, "media_rejected_deleted", "media", None, filename)
        connection.commit()
        return {"status": "success", "filename": filename, "review_status": "rejected", "deleted": True}
    except HTTPException:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        logger.exception("Media review decision failed")
        raise HTTPException(status_code=500, detail="تعذر حفظ قرار مراجعة الوسائط")
    finally:
        connection.close()


@app.post("/media-assets/{filename}/caption")
def generate_image_caption(
    filename: str,
    data: ImageCaptionRequest,
    admin: str = Depends(require_admin)
):
    if Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    image_path = MEDIA_DIR / filename
    if not image_path.is_file() or image_path.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
        raise HTTPException(status_code=404, detail="Image not found")

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="لإنشاء نص من الصورة، أضف OPENAI_API_KEY إلى متغيرات البيئة.")

    mime_type = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp"}[image_path.suffix.lower()]
    image_data = base64.b64encode(image_path.read_bytes()).decode("ascii")
    model = os.getenv("OPENAI_VISION_MODEL", "gpt-4.1-mini").strip()
    prompt = (
        "أنت كاتب محتوى تسويقي لمطعم شفزار في السعودية. حلّل ما يظهر في الصورة فقط، "
        "ثم اكتب تعليقاً تسويقياً عربياً قصيراً مناسباً لإنستجرام. لا تخمّن اسم المنتج أو مكوناته "
        "أو السعر أو العرض أو الموقع إذا لم تكن واضحة أو مذكورة. إذا لم تتأكد من المنتج فاستخدم "
        "وصفاً عاماً أميناً للصورة. اجعل النص جذاباً وطبيعياً وغير مبالغ، مع دعوة تفاعل خفيفة، "
        "و3 إلى 5 وسوم مناسبة. لا تذكر أنك ذكاء اصطناعي. أعد النص النهائي فقط.\n"
        f"النبرة المطلوبة: {data.tone}.\n"
        f"معلومات إضافية مؤكدة من صاحب المطعم: {data.extra_context or 'لا توجد'}."
    )
    payload = {
        "model": model,
        "messages": [{"role": "user", "content": [
            {"type": "text", "text": prompt},
            {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{image_data}", "detail": "high"}}
        ]}],
        "max_tokens": 350,
        "temperature": 0.7
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=90) as response:
            result = json.loads(response.read().decode("utf-8"))
        caption = result["choices"][0]["message"]["content"].strip()
        if not caption:
            raise ValueError("Empty caption")
    except urllib.error.HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        logger.error("Image caption API failed: HTTP %s", error.code)
        raise HTTPException(status_code=502, detail={"message": "تعذر تحليل الصورة وإنشاء النص", "provider_status": error.code, "provider_response": detail[:800]})
    except (KeyError, IndexError, ValueError, urllib.error.URLError) as error:
        logger.exception("Image caption generation failed")
        raise HTTPException(status_code=502, detail="تعذر إنشاء النص من الصورة حالياً")

    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO image_captions (filename, caption, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(filename) DO UPDATE SET
                caption = excluded.caption,
                updated_at = CURRENT_TIMESTAMP
        """, (filename, caption))
        write_audit_log(cursor, admin, "image_caption_generated", "media", None, filename)
        connection.commit()
    except Exception:
        connection.rollback()
        logger.exception("Saving image caption failed")
        raise HTTPException(status_code=500, detail="تم إنشاء النص لكن تعذر حفظه")
    finally:
        connection.close()
    return {"status": "success", "filename": filename, "caption": caption, "model": model}


@app.put("/media-assets/{filename}/caption")
def save_image_caption(
    filename: str,
    data: ImageCaptionSaveRequest,
    admin: str = Depends(require_admin)
):
    if Path(filename).name != filename:
        raise HTTPException(status_code=400, detail="Invalid filename")
    if not (MEDIA_DIR / filename).is_file():
        raise HTTPException(status_code=404, detail="Image not found")
    caption = data.caption.strip()
    if not caption:
        raise HTTPException(status_code=422, detail="Caption cannot be empty")
    connection = get_connection()
    try:
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO image_captions (filename, caption, updated_at)
            VALUES (?, ?, CURRENT_TIMESTAMP)
            ON CONFLICT(filename) DO UPDATE SET
                caption = excluded.caption,
                updated_at = CURRENT_TIMESTAMP
        """, (filename, caption))
        write_audit_log(cursor, admin, "image_caption_edited", "media", None, filename)
        connection.commit()
        return {"status": "success", "filename": filename, "caption": caption}
    except Exception:
        connection.rollback()
        logger.exception("Saving edited image caption failed")
        raise HTTPException(status_code=500, detail="تعذر حفظ تعديل النص")
    finally:
        connection.close()

# ==========================================
# النشر اليدوي على Instagram (بعد ضغط المدير)
# ==========================================

@app.post("/publish/instagram")
def publish_to_instagram(
    data: InstagramPublishRequest,
    admin: str = Depends(require_admin)
):
    # هذا التنفيذ مهيأ لمسار Instagram Graph API عبر Facebook Login.
    access_token = (
        os.getenv("INSTAGRAM_ACCESS_TOKEN", "").strip()
        or os.getenv("META_ACCESS_TOKEN", "").strip()
    )
    instagram_user_id = (
        os.getenv("INSTAGRAM_USER_ID", "").strip()
        or os.getenv("Instagram_User_ID", "").strip()
    )
    base_url = get_public_base_url()

    api_version = os.getenv("INSTAGRAM_GRAPH_API_VERSION", "v27.0").strip()

    if not access_token or not instagram_user_id:
        raise HTTPException(status_code=503, detail="إعدادات Instagram ناقصة: تحقق من INSTAGRAM_ACCESS_TOKEN و INSTAGRAM_USER_ID.")
    if not base_url.startswith("https://"):
        raise HTTPException(status_code=503, detail="PUBLIC_BASE_URL يجب أن يكون رابط HTTPS عاماً ويمكن الوصول إليه من الإنترنت.")
    if not re.fullmatch(r"v\d+\.\d+", api_version):
        raise HTTPException(status_code=503, detail="صيغة INSTAGRAM_GRAPH_API_VERSION غير صحيحة.")

    connection = get_connection()
    try:
        cursor = connection.cursor()
        content = None
        if data.content_id is not None:
            cursor.execute("SELECT id, content_text, status FROM content_items WHERE id = ?", (data.content_id,))
            content = cursor.fetchone()
            if not content:
                raise HTTPException(status_code=404, detail="Content item not found")
            if content["status"] == "published":
                raise HTTPException(status_code=409, detail="هذا المحتوى مسجل مسبقاً كمنشور.")

        filename = (data.filename or "").strip()
        if not filename and data.content_id is not None:
            cursor.execute("""SELECT filename FROM content_media
                WHERE content_id = ? AND media_type = 'image' ORDER BY id DESC LIMIT 1""", (data.content_id,))
            media = cursor.fetchone()
            if media:
                filename = media["filename"]
        if not filename or Path(filename).name != filename:
            raise HTTPException(status_code=400, detail="حدد اسم ملف الصورة الصحيح للنشر.")

        image_path = MEDIA_DIR / filename
        if not image_path.is_file():
            raise HTTPException(status_code=404, detail="ملف الصورة غير موجود على الخادم.")

        caption_filename = filename
        cursor.execute("SELECT review_status FROM media_reviews WHERE filename = ?", (filename,))
        media_review = cursor.fetchone()
        if media_review and media_review["review_status"] != "approved":
            raise HTTPException(status_code=409, detail="يجب قبول الصورة من صفحة الوسائط قبل نشرها.")

        # Validate the actual image bytes, not only the extension, then ensure JPEG/RGB.
        try:
            from PIL import Image
            with Image.open(image_path) as source_image:
                source_image.verify()
            with Image.open(image_path) as source_image:
                if source_image.format != "JPEG" or source_image.mode != "RGB":
                    publish_filename = f"publish-{uuid.uuid4().hex}.jpg"
                    publish_path = MEDIA_DIR / publish_filename
                    source_image.convert("RGB").save(
                        publish_path, format="JPEG", quality=90, optimize=True
                    )
                    filename = publish_filename
                    image_path = publish_path
        except Exception:
            logger.exception("Image validation or JPEG conversion failed")
            raise HTTPException(status_code=400, detail="ملف الصورة تالف أو تعذر تحويله إلى JPEG صالح للنشر.")

        if image_path.stat().st_size > 8 * 1024 * 1024:
            raise HTTPException(status_code=413, detail="حجم صورة Instagram يجب ألا يتجاوز 8 ميجابايت.")

        caption = (data.caption or "").strip()
        if not caption:
            cursor.execute("SELECT caption FROM image_captions WHERE filename = ?", (caption_filename,))
            saved = cursor.fetchone()
            if saved:
                caption = (saved["caption"] or "").strip()
        if not caption and content:
            caption = (content["content_text"] or "").strip()
        try:
            parsed = json.loads(caption)
            if isinstance(parsed, dict):
                caption = str(parsed.get("caption") or parsed.get("content") or parsed.get("text") or parsed.get("post") or caption).strip()
        except (json.JSONDecodeError, TypeError):
            pass
        if not caption:
            raise HTTPException(status_code=400, detail="اكتب وصفاً للصورة قبل النشر.")
        if len(caption) > 2200:
            raise HTTPException(status_code=400, detail="الوصف يتجاوز الحد المسموح به في Instagram (2200 حرف).")

        image_url = build_public_media_url(filename)

        # Verify the exact public HTTPS URL that Meta will fetch.
        try:
            public_request = urllib.request.Request(
                image_url,
                headers={
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36",
    "Accept": "image/avif,image/webp,image/apng,image/*,*/*;q=0.8"
},
                method="GET"
            )
            with urllib.request.urlopen(public_request, timeout=25) as public_response:
                public_content_type = public_response.headers.get_content_type()
                public_image_bytes = public_response.read(8 * 1024 * 1024 + 1)
                public_status = public_response.status

            if public_status != 200:
                raise ValueError(f"Public media endpoint returned HTTP {public_status}")
            if public_content_type != "image/jpeg":
                raise ValueError(f"Expected image/jpeg from public URL, got {public_content_type}")
            if not public_image_bytes.startswith(b"\xff\xd8\xff"):
                raise ValueError("Public URL did not return JPEG file bytes")
            if len(public_image_bytes) > 8 * 1024 * 1024:
                raise ValueError("Public JPEG exceeds Instagram's 8 MB image limit")
        except Exception as error:
            logger.exception("Public Cloudflare media URL check failed: %s", image_url)
            raise HTTPException(status_code=502, detail={
                "message": "تعذر جلب ملف JPEG الحقيقي عبر رابط Cloudflare العام؛ لم يتم إرسال الطلب إلى Meta.",
                "public_image_url": image_url,
                "cause": str(error)[:500]
            })

        def meta_post(endpoint: str, fields: dict) -> dict:
            url = f"https://graph.facebook.com/{api_version}/{endpoint}"
            req = urllib.request.Request(url, data=urllib.parse.urlencode(fields).encode("utf-8"),
                headers={"Content-Type": "application/x-www-form-urlencoded"}, method="POST")
            try:
                with urllib.request.urlopen(req, timeout=60) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                provider_body = error.read().decode("utf-8", errors="replace")
                logger.error("Instagram Graph API rejected %s (HTTP %s): %s", endpoint, error.code, provider_body[:1500])
                try:
                    provider_json = json.loads(provider_body)
                    provider_error = provider_json.get("error", {})
                    provider_message = provider_error.get("message") or provider_json.get("message") or provider_body[:1000]
                    provider_code = provider_error.get("code")
                    provider_subcode = provider_error.get("error_subcode")
                except (ValueError, AttributeError):
                    provider_message, provider_code, provider_subcode = provider_body[:1000], None, None
                raise HTTPException(status_code=502, detail={
                    "message": f"رفضت Meta طلب {endpoint}: {provider_message}",
                    "provider_status": error.code,
                    "provider_code": provider_code,
                    "provider_subcode": provider_subcode,
                    "provider_response": provider_body[:1500]
                })

        def meta_get(endpoint: str, fields: dict) -> dict:
            query = urllib.parse.urlencode(fields)
            url = f"https://graph.facebook.com/{api_version}/{endpoint}?{query}"
            req = urllib.request.Request(url, headers={"Accept": "application/json"}, method="GET")
            try:
                with urllib.request.urlopen(req, timeout=30) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                provider_body = error.read().decode("utf-8", errors="replace")
                logger.error("Instagram Graph API status check failed (HTTP %s): %s", error.code, provider_body[:1200])
                raise HTTPException(status_code=502, detail=f"تعذر التحقق من حالة حاوية Instagram: {provider_body[:800]}")

        user_id = urllib.parse.quote(instagram_user_id, safe="")
        container = meta_post(f"{user_id}/media", {
            "image_url": image_url,
            "caption": caption,
            "access_token": access_token
        })
        creation_id = container.get("id")
        if not creation_id:
            raise HTTPException(status_code=502, detail="Meta لم تُرجع creation_id عند إنشاء حاوية الصورة.")

        # Meta processes the remote image asynchronously; wait for FINISHED before publishing.
        container_status = None
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            status_result = meta_get(creation_id, {
                "fields": "status_code",
                "access_token": access_token
            })
            container_status = str(status_result.get("status_code") or "").upper()
            if container_status == "FINISHED":
                break
            if container_status in {"ERROR", "EXPIRED"}:
                raise HTTPException(status_code=502, detail=f"فشلت معالجة حاوية Instagram (status_code={container_status}).")
            time.sleep(2)

        if container_status != "FINISHED":
            raise HTTPException(status_code=504, detail=f"انتهت مهلة انتظار معالجة صورة Instagram؛ الحالة الأخيرة: {container_status or 'UNKNOWN'}.")

        published = meta_post(f"{user_id}/media_publish", {
            "creation_id": creation_id,
            "access_token": access_token
        })
        published_id = published.get("id")

        if data.content_id is not None:
            cursor.execute("UPDATE content_items SET status = 'published' WHERE id = ?", (data.content_id,))
        write_audit_log(cursor, admin, "instagram_published", "content", data.content_id,
            f"Instagram media id: {published_id or 'unknown'}; image: {filename}")
        connection.commit()
        return {"status": "success", "message": "تم نشر الصورة والوصف على Instagram.",
            "content_id": data.content_id, "filename": filename,
            "creation_id": creation_id, "instagram_media_id": published_id}
    except HTTPException:
        connection.rollback()
        raise
    except Exception:
        connection.rollback()
        logger.exception("Unexpected Instagram publishing failure")
        raise HTTPException(status_code=500, detail="حدث خطأ داخلي أثناء تجهيز النشر.")
    finally:
        connection.close()


# ==========================================
# إنشاء طلب موافقة
# ==========================================

@app.post("/approvals")
def create_approval(request: ApprovalRequest):
    allowed_actions = [
        "publish",
        "email_campaign",
        "paid_campaign",
        "price_change"
    ]

    if request.action_type not in allowed_actions:
        raise HTTPException(
            status_code=400,
            detail="Invalid approval action"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute(
            "SELECT id FROM content_items WHERE id = ?",
            (request.content_id,)
        )

        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Content not found"
            )

        cursor.execute("""
            INSERT INTO approvals
            (content_id, action_type, decision)
            VALUES (?, ?, 'pending')
        """, (
            request.content_id,
            request.action_type
        ))

        approval_id = cursor.lastrowid

        write_audit_log(
            cursor,
            "system",
            "approval_requested",
            "approval",
            approval_id,
            "Manager approval requested"
        )

        connection.commit()

        return {
            "status": "success",
            "approval_id": approval_id,
            "decision": "pending"
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        logger.exception("Creating approval failed")

        raise HTTPException(
            status_code=500,
            detail="Creating approval failed"
        )

    finally:
        connection.close()


# ==========================================
# قرار المدير بشأن الموافقة
# ==========================================

@app.patch("/approvals/{approval_id}")
def decide_approval(
    approval_id: int,
    request: ApprovalDecisionRequest,
    admin: str = Depends(require_admin)
):
    allowed_decisions = [
        "approved",
        "rejected",
        "revision_requested"
    ]

    if request.decision not in allowed_decisions:
        raise HTTPException(
            status_code=400,
            detail="Invalid decision"
        )

    if (
        request.decision == "revision_requested"
        and not (request.manager_notes or "").strip()
    ):
        raise HTTPException(
            status_code=400,
            detail="Manager notes are required for revision requests"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT content_id, decision
            FROM approvals
            WHERE id = ?
        """, (approval_id,))

        approval = cursor.fetchone()

        if not approval:
            raise HTTPException(
                status_code=404,
                detail="Approval not found"
            )

        if approval["decision"] != "pending":
            raise HTTPException(
                status_code=409,
                detail="This approval has already been decided"
            )

        cursor.execute("""
            UPDATE approvals
            SET decision = ?,
                manager_notes = ?,
                decided_at = CURRENT_TIMESTAMP
            WHERE id = ?
            AND decision = 'pending'
        """, (
            request.decision,
            request.manager_notes,
            approval_id
        ))

        if cursor.rowcount != 1:
            raise HTTPException(
                status_code=409,
                detail="Approval could not be updated"
            )

        # تحديث حالة المحتوى فقط، دون نشره.
        if approval["content_id"]:
            cursor.execute("""
                UPDATE content_items
                SET status = ?
                WHERE id = ?
            """, (
                request.decision,
                approval["content_id"]
            ))

        write_audit_log(
            cursor,
            admin,
            "approval_" + request.decision,
            "approval",
            approval_id,
            request.manager_notes or "Manager decision recorded"
        )

        connection.commit()

        return {
            "status": "success",
            "approval_id": approval_id,
            "decision": request.decision,
            "external_action_performed": False
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        logger.exception("Approval decision failed")

        raise HTTPException(
            status_code=500,
            detail="Approval decision failed"
        )

    finally:
        connection.close()


# ==========================================
# عرض طلبات الموافقة
# ==========================================

@app.get("/approvals")
def get_approvals():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                a.id,
                a.content_id,
                a.action_type,
                a.decision,
                a.manager_notes,
                a.created_at,
                a.decided_at,
                c.content_type,
                c.content_text,
                c.platform
            FROM approvals a
            LEFT JOIN content_items c
                ON a.content_id = c.id
            ORDER BY a.id DESC
        """)

        approvals = [dict(row) for row in cursor.fetchall()]

        return {
            "status": "success",
            "count": len(approvals),
            "approvals": approvals
        }

    finally:
        connection.close()


# ==========================================
# التقارير
# ==========================================

@app.post("/reports")
def save_report(data: ReportRequest):
    connection = get_connection()

    try:
        cursor = connection.cursor()

        report_json = json_safe(data.report_data)

        cursor.execute("""
            INSERT INTO marketing_reports
            (report_data, status)
            VALUES (?, 'ready_for_review')
        """, (report_json,))

        report_id = cursor.lastrowid

        write_audit_log(
            cursor,
            "system",
            "report_created",
            "marketing_report",
            report_id,
            "Marketing report saved successfully"
        )

        connection.commit()

        return {
            "status": "success",
            "report_id": report_id
        }

    except Exception:
        connection.rollback()
        logger.exception("Saving report failed")
        raise HTTPException(
            status_code=500,
            detail="Saving report failed"
        )

    finally:
        connection.close()


@app.post("/reports/refresh-executive-analysis")
def refresh_executive_analysis(admin: str = Depends(require_admin)):
    """Re-run only the executive analysis branch using the latest saved source data."""
    webhook_url = os.getenv("N8N_EXECUTIVE_REFRESH_WEBHOOK_URL", "").strip()

    if not webhook_url:
        raise HTTPException(
            status_code=503,
            detail="N8N_EXECUTIVE_REFRESH_WEBHOOK_URL is not configured"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()
        cursor.execute("""
            SELECT id, report_data
            FROM marketing_reports
            ORDER BY id DESC
            LIMIT 1
        """)
        row = cursor.fetchone()
    finally:
        connection.close()

    if not row:
        raise HTTPException(
            status_code=404,
            detail="No saved report is available to refresh"
        )

    try:
        source_report = json.loads(row["report_data"])
    except (TypeError, json.JSONDecodeError):
        raise HTTPException(
            status_code=422,
            detail="The latest saved report is not valid JSON"
        )

    if not isinstance(source_report, dict) or not isinstance(source_report.get("results"), dict):
        raise HTTPException(
            status_code=422,
            detail="The latest saved report does not contain the expected source data"
        )

    if not isinstance(source_report.get("executive_input"), str) or not source_report["executive_input"].strip():
        raise HTTPException(
            status_code=422,
            detail="The latest report has no prepared executive input; run the main collection workflow once first"
        )

    payload = json.dumps(
        {"report_data": source_report},
        ensure_ascii=False
    ).encode("utf-8")

    webhook_request = urllib.request.Request(
        webhook_url,
        data=payload,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST"
    )

    try:
        with urllib.request.urlopen(webhook_request, timeout=600) as response:
            response_body = response.read().decode("utf-8", errors="replace")
            workflow_result = json.loads(response_body) if response_body else {}
    except urllib.error.HTTPError as exc:
        error_body = exc.read().decode("utf-8", errors="replace")
        logger.error("Executive refresh webhook returned HTTP %s: %s", exc.code, error_body[:1000])
        raise HTTPException(
            status_code=502,
            detail=f"n8n workflow returned HTTP {exc.code}"
        ) from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        logger.exception("Could not reach the executive refresh webhook")
        raise HTTPException(
            status_code=502,
            detail="Could not reach n8n or the executive refresh timed out"
        ) from exc
    except json.JSONDecodeError as exc:
        raise HTTPException(
            status_code=502,
            detail="n8n returned a non-JSON response"
        ) from exc

    write_connection = get_connection()
    try:
        write_cursor = write_connection.cursor()
        write_audit_log(
            write_cursor,
            admin,
            "executive_report_refreshed",
            "marketing_report",
            row["id"],
            "Executive analysis refreshed from the latest saved source data"
        )
        write_connection.commit()
    except Exception:
        write_connection.rollback()
        logger.exception("Could not write executive refresh audit log")
    finally:
        write_connection.close()

    return {
        "status": "success",
        "source_report_id": row["id"],
        "workflow_result": workflow_result
    }


@app.get("/reports")
def get_reports():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id, report_data, status, created_at
            FROM marketing_reports
            ORDER BY id DESC
        """)

        reports = []

        for row in cursor.fetchall():
            try:
                report_data = json.loads(row["report_data"])
            except (TypeError, json.JSONDecodeError):
                report_data = row["report_data"]

            reports.append({
                "id": row["id"],
                "report_data": report_data,
                "status": row["status"],
                "created_at": row["created_at"]
            })

        return {
            "status": "success",
            "count": len(reports),
            "reports": reports
        }

    finally:
        connection.close()


# ==========================================
# التقويم وجدولة المحتوى
# ==========================================

@app.get("/calendar")
def get_calendar():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                content_type,
                platform,
                content_text,
                status,
                scheduled_at,
                created_at
            FROM content_items
            WHERE scheduled_at IS NOT NULL
            ORDER BY scheduled_at ASC
        """)

        items = [dict(row) for row in cursor.fetchall()]

        return {
            "status": "success",
            "count": len(items),
            "items": items
        }

    finally:
        connection.close()


@app.patch("/calendar/{content_id}")
def schedule_content(
    content_id: int,
    request: ScheduleRequest,
    admin: str = Depends(require_admin)
):
    scheduled_at = request.scheduled_at

    if scheduled_at:
        try:
            datetime.fromisoformat(scheduled_at.replace("Z", "+00:00"))
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Invalid date format. Use ISO 8601."
            )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id
            FROM content_items
            WHERE id = ?
        """, (content_id,))

        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Content not found"
            )

        cursor.execute("""
            UPDATE content_items
            SET scheduled_at = ?
            WHERE id = ?
        """, (scheduled_at, content_id))

        write_audit_log(
            cursor,
            admin,
            "content_schedule_updated",
            "content",
            content_id,
            scheduled_at or "Schedule removed"
        )

        connection.commit()

        return {
            "status": "success",
            "content_id": content_id,
            "scheduled_at": scheduled_at,
            "published": False
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        logger.exception("Scheduling content failed")
        raise HTTPException(
            status_code=500,
            detail="Scheduling content failed"
        )

    finally:
        connection.close()


# ==========================================
# إدارة جهات البريد
# ==========================================

@app.get("/email/contacts")
def get_email_contacts():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                id,
                email,
                consent_status,
                unsubscribed_at,
                created_at
            FROM email_contacts
            ORDER BY id DESC
        """)

        contacts = [dict(row) for row in cursor.fetchall()]

        return {
            "status": "success",
            "count": len(contacts),
            "contacts": contacts
        }

    finally:
        connection.close()


@app.post("/email/contacts")
def add_email_contact(request: EmailContactRequest):
    allowed_statuses = [
        "not_confirmed",
        "confirmed",
        "unsubscribed"
    ]

    if request.consent_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid consent status"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            INSERT INTO email_contacts
            (email, consent_status, unsubscribed_at)
            VALUES (
                ?,
                ?,
                CASE WHEN ? = 'unsubscribed'
                     THEN CURRENT_TIMESTAMP
                     ELSE NULL
                END
            )
        """, (
            request.email,
            request.consent_status,
            request.consent_status
        ))

        contact_id = cursor.lastrowid

        write_audit_log(
            cursor,
            "system",
            "email_contact_added",
            "email_contact",
            contact_id,
            "Email contact added"
        )

        connection.commit()

        return {
            "status": "success",
            "contact_id": contact_id,
            "consent_status": request.consent_status
        }

    except sqlite3.IntegrityError:
        connection.rollback()
        raise HTTPException(
            status_code=409,
            detail="This email address already exists"
        )

    except Exception:
        connection.rollback()
        logger.exception("Adding email contact failed")
        raise HTTPException(
            status_code=500,
            detail="Adding email contact failed"
        )

    finally:
        connection.close()


@app.patch("/email/contacts/{contact_id}/consent")
def update_email_consent(
    contact_id: int,
    request: EmailConsentRequest,
    admin: str = Depends(require_admin)
):
    allowed_statuses = [
        "not_confirmed",
        "confirmed",
        "unsubscribed"
    ]

    if request.consent_status not in allowed_statuses:
        raise HTTPException(
            status_code=400,
            detail="Invalid consent status"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT id
            FROM email_contacts
            WHERE id = ?
        """, (contact_id,))

        if not cursor.fetchone():
            raise HTTPException(
                status_code=404,
                detail="Email contact not found"
            )

        cursor.execute("""
            UPDATE email_contacts
            SET consent_status = ?,
                unsubscribed_at = CASE
                    WHEN ? = 'unsubscribed'
                    THEN CURRENT_TIMESTAMP
                    ELSE NULL
                END
            WHERE id = ?
        """, (
            request.consent_status,
            request.consent_status,
            contact_id
        ))

        write_audit_log(
            cursor,
            admin,
            "email_consent_updated",
            "email_contact",
            contact_id,
            request.consent_status
        )

        connection.commit()

        return {
            "status": "success",
            "contact_id": contact_id,
            "consent_status": request.consent_status
        }

    except HTTPException:
        connection.rollback()
        raise

    except Exception:
        connection.rollback()
        logger.exception("Updating email consent failed")
        raise HTTPException(
            status_code=500,
            detail="Updating email consent failed"
        )

    finally:
        connection.close()


# ==========================================
# سجل تشغيل الوكلاء والتحكم بهم
# ==========================================

@app.get("/agents")
def get_agents():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                agent_name,
                enabled,
                updated_at
            FROM agent_controls
            ORDER BY agent_name
        """)

        controls = {
            row["agent_name"]: {
                "enabled": bool(row["enabled"]),
                "updated_at": row["updated_at"]
            }
            for row in cursor.fetchall()
        }

        cursor.execute("""
            SELECT
                agent_name,
                status,
                COUNT(*) AS total_runs
            FROM agent_runs
            GROUP BY agent_name, status
        """)

        run_stats = [
            dict(row) for row in cursor.fetchall()
        ]

        agents = []

        for key, display_name in AGENTS.items():
            control = controls.get(
                key,
                {"enabled": True, "updated_at": None}
            )

            agents.append({
                "name": key,
                "display_name": display_name,
                "enabled": control["enabled"],
                "updated_at": control["updated_at"]
            })

        return {
            "status": "success",
            "agents": agents,
            "run_stats": run_stats
        }

    finally:
        connection.close()


@app.patch("/agents/{agent_name}/control")
def control_agent(
    agent_name: str,
    request: AgentControlRequest,
    admin: str = Depends(require_admin)
):
    if agent_name not in AGENTS:
        raise HTTPException(
            status_code=404,
            detail="Agent not found"
        )

    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            UPDATE agent_controls
            SET enabled = ?,
                updated_at = CURRENT_TIMESTAMP
            WHERE agent_name = ?
        """, (
            1 if request.enabled else 0,
            agent_name
        ))

        write_audit_log(
            cursor,
            admin,
            "agent_enabled" if request.enabled else "agent_disabled",
            "agent",
            None,
            agent_name
        )

        connection.commit()

        return {
            "status": "success",
            "agent": agent_name,
            "enabled": request.enabled
        }

    except Exception:
        connection.rollback()
        logger.exception("Agent control failed")
        raise HTTPException(
            status_code=500,
            detail="Agent control failed"
        )

    finally:
        connection.close()


@app.get("/agent-runs")
def get_agent_runs():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM agent_runs
            ORDER BY id DESC
            LIMIT 100
        """)

        runs = []

        for row in cursor.fetchall():
            item = dict(row)

            for field in ("input_data", "output_data"):
                if item.get(field):
                    try:
                        item[field] = json.loads(item[field])
                    except (TypeError, json.JSONDecodeError):
                        pass

            runs.append(item)

        return {
            "status": "success",
            "count": len(runs),
            "runs": runs
        }

    finally:
        connection.close()


# ==========================================
# ملخص لوحة التحكم
# ==========================================

@app.get("/dashboard/summary")
def dashboard_summary():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        tables = {
            "agent_runs": "agent_runs",
            "marketing_reports": "marketing_reports",
            "content_items": "content_items",
            "approvals": "approvals",
            "email_contacts": "email_contacts"
        }

        counts = {}

        for key, table in tables.items():
            cursor.execute(f"SELECT COUNT(*) FROM {table}")
            counts[key] = cursor.fetchone()[0]

        cursor.execute("""
            SELECT decision, COUNT(*) AS total
            FROM approvals
            GROUP BY decision
        """)

        approval_status = {
            row["decision"]: row["total"]
            for row in cursor.fetchall()
        }

        cursor.execute("""
            SELECT COUNT(*)
            FROM agent_controls
            WHERE enabled = 1
        """)

        enabled_agents = cursor.fetchone()[0]

        dashboard = {
            "total_agent_runs": counts["agent_runs"],
            "total_agents": enabled_agents,
            "total_reports": counts["marketing_reports"],
            "total_content": counts["content_items"],
            "total_approvals": counts["approvals"],
            "total_email_contacts": counts["email_contacts"],
            "approval_status": approval_status
        }

        # نعيد القيم داخل dashboard وأيضاً في المستوى الأعلى
        # لتسهيل ربط واجهات العرض المختلفة.
        return {
            "status": "success",
            "dashboard": dashboard,
            **dashboard
        }

    finally:
        connection.close()


# ==========================================
# سجل العمليات
# ==========================================

@app.get("/audit-logs")
def get_audit_logs():
    connection = get_connection()

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT *
            FROM audit_logs
            ORDER BY id DESC
            LIMIT 100
        """)

        logs = [dict(row) for row in cursor.fetchall()]

        return {
            "status": "success",
            "count": len(logs),
            "logs": logs
        }

    finally:
        connection.close()


# ==========================================
# واجهة لوحة التحكم
# ==========================================

@app.get("/dashboard-ui", include_in_schema=False)
def dashboard_ui():
    dashboard_file = (
        Path(__file__).parent
        / "dashboard"
        / "index.html"
    )

    if not dashboard_file.exists():
        raise HTTPException(
            status_code=404,
            detail="Dashboard file not found"
        )

    return FileResponse(dashboard_file)
