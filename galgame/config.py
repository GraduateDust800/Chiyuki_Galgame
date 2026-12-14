"""Configuration for the standalone visual novel project.

Defaults live in code; ``config.yaml`` at the project root overrides them.
When no ``config.yaml`` exists the bundled ``config.example.yaml`` (if any)
is read so a fresh checkout still starts with sensible defaults. Everything
runtime-related lives under ``data/`` in the project directory.
"""
from __future__ import annotations

import copy
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .logger import get_logger

log = get_logger("config")

_PROJECT_ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = _PROJECT_ROOT / "config.yaml"
CONFIG_EXAMPLE_PATH = _PROJECT_ROOT / "config.example.yaml"
DATA_DIR = _PROJECT_ROOT / "data"
SAVES_DIR = DATA_DIR / "saves"
GENERATED_DIR = DATA_DIR / "generated"
AUDIO_DIR = DATA_DIR / "audio"
DYNAMIC_DIR = DATA_DIR / "dynamic"
TTS_DIR = DATA_DIR / "tts"
STATIC_DIR = Path(__file__).resolve().parent / "static"
STORY_DIR = Path(__file__).resolve().parent / "story"

DEFAULT_CONFIG: Dict[str, Any] = {  # i18n: keep
    "enabled": True,
    "server": {
        "host": "0.0.0.0",
        "port": 8096,
        "open_browser": False,
    },
    "story": {
        "default": "default",
        "replay_messages": 24,
        "offline_reply": "（千雪歪了歪头，耳朵轻轻抖了一下）……信号好像有点飘，能再说一次吗？",
    },
    "character": {
        "name": "猫宫千雪",
        "display_name": "千雪",
        "address_user": "主人",
        "emotions": ["normal", "smile", "shy", "sad", "surprised", "angry", "think"],
        "voice": "",
        "sprite_prompt": "",
    },
    "language": {
        "ui": "zh",
        "tts": "ja",
    },
    # Text model: OpenAI-compatible endpoint used for free chat, AI branches,
    # option refinement, suggestions and translation.
    "llm": {
        "provider": "custom",
        "api_key": "",
        "base_url": "",
        "model": "",
        "params": {},
        "timeout": 0,
        "max_retries": None,
    },
    "autodraw": {
        "enabled": True,
        "api_key": "",
        "base_url": "",
        "model": "",
        "timeout": 180,
        "background_size": "1216x832",
        "sprite_size": "896x1152",
        "cg_size": "1344x768",
        "sprite_cutout": True,
        "sprite_key_color": "#00b140",
        "num_inference_steps": 28,
        "guidance_scale": 7,
        "negative_prompt": (
            "lowres, bad anatomy, bad hands, text, error, missing fingers, "
            "extra digit, fewer digits, cropped, worst quality, low quality, "
            "normal quality, jpeg artifacts, signature, watermark, username, blurry"
        ),
        "style_suffix": "，日系视觉小说插画风格，细腻色彩，高质量，干净构图，无文字",
        "max_images": 200,
        "cg_negative_prompt": "",
        "reuse_similar": True,
        "reuse_ratio": 0.72,
        "prefetch": True,
        "prefetch_backgrounds": 4,
        "prefetch_sprites": ["normal"],
    },
    "audio": {
        "use_blue_archive": True,
        "bgm_volume": 0.35,
        "sfx_volume": 0.6,
    },
    "tts": {
        "enabled": True,
        # auto | stepfun | openai
        "provider": "auto",
        # --- StepFun open platform ----------------------------------------
        "api_key": "",
        "base_url": "https://api.stepfun.com/v1",
        "model": "stepaudio-3-tts",
        "voice": "yuanqishaonv",
        "clone_model": "step-tts-2",
        "response_format": "mp3",
        "sample_rate": 24000,
        "speed": 1.0,
        "volume": 1.0,
        "timeout": 60,
        "cache_max": 600,
        "auto_play": True,
        "instruction": "用温柔、轻快、带一点俏皮的少女语气朗读，像在跟喜欢的人说话，语速自然。",
        "line_instruction": True,
        "emotion_instructions": {
            "normal": "语气平静温柔。",
            "smile": "嘴角带着笑意，声音轻快。",
            "happy": "开心得语调上扬，尾音带着笑。",
            "shy": "害羞地小声说话，气息有点不稳。",
            "sad": "声音低下去，带一点鼻音。",
            "surprised": "惊讶地轻轻吸气，语速变快。",
            "angry": "鼓起脸颊，语气带着不服气。",
            "think": "若有所思地放慢语速。",
            "love": "声音软下来，像在耳边低语。",
            "question": "带着疑问的上扬尾音。",
            "sigh": "轻轻叹气，语气放松。",
            "sweat": "尴尬地干笑，语速有点乱。",
            "awkward": "局促地吞吞吐吐。",
            "speechless": "无奈地停顿一下。",
            "shock": "震惊得失声。",
            "disgust": "嫌弃地皱眉说话。",
        },
        # --- Generic OpenAI-compatible /audio/speech provider -------------
        "openai_api_key": "",
        "openai_base_url": "",
        "openai_model": "",
        "openai_voice": "alloy",
    },
    "branch": {
        "enabled": True,
        "max_nodes": 600,
        "context_messages": 16,
        "options": 3,
        "offline_text": "（她眨了眨眼，像是在重新组织语言）……唔，那我们换个话题，好不好？",
        "scene_change": True,
        "scene_reuse_ratio": 0.72,
        "narration": True,
        "music": True,
        "cg": True,
        "cg_max_hold": 3,
        "cg_min_gap": 3,
        "refine": {"enabled": True},
        "suggest": {
            "enabled": True,
            "count": 3,
            "offline": [
                "轻轻握住她的手",
                "笑着把话题岔开",
                "什么也不说，安静地看着她",
            ],
        },
    },
}

SUPPORTED_LANGUAGES = ("zh", "ja")


def normalise_language(value: Any, default: str = "zh") -> str:
    raw = str(value or "").strip().lower()
    if raw in ("zh", "zh-cn", "zh_cn", "cn", "chinese", "chinese simplified",
               "中文", "简体中文", "汉语", "国语"):
        return "zh"
    if raw in ("ja", "jp", "ja-jp", "ja_jp", "japanese", "日语", "日文",
               "日本語", "にほんご"):
        return "ja"
    return default if default in SUPPORTED_LANGUAGES else "zh"


def _deep_merge(base: Dict[str, Any], override: Dict[str, Any]) -> Dict[str, Any]:
    result = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(result.get(key), dict):
            result[key] = _deep_merge(result[key], value)
        else:
            result[key] = copy.deepcopy(value)
    return result


def load_config(path: Optional[Path] = None) -> Dict[str, Any]:
    cfg_path = Path(path) if path else CONFIG_PATH
    if path is None and not cfg_path.exists() and CONFIG_EXAMPLE_PATH.exists():
        cfg_path = CONFIG_EXAMPLE_PATH
    user_cfg: Dict[str, Any] = {}
    if cfg_path.exists():
        try:
            import yaml

            with open(cfg_path, "r", encoding="utf-8") as fh:
                user_cfg = yaml.safe_load(fh) or {}
        except Exception as exc:  # pragma: no cover - best effort
            log.error("读取配置失败 %s: %s", cfg_path, exc)
            user_cfg = {}
    if not isinstance(user_cfg, dict):
        user_cfg = {}
    cfg = _deep_merge(DEFAULT_CONFIG, user_cfg)
    _apply_env(cfg)
    language = cfg.setdefault("language", {})
    if not isinstance(language, dict):
        language = {}
        cfg["language"] = language
    language["ui"] = normalise_language(language.get("ui"), "zh")
    language["tts"] = normalise_language(language.get("tts"), "ja")
    return cfg


def _apply_env(cfg: Dict[str, Any]) -> None:
    draw = cfg.setdefault("autodraw", {})
    if not str(draw.get("api_key") or "").strip():
        draw["api_key"] = os.getenv("IMAGE_API_KEY", "")
    if not str(draw.get("base_url") or "").strip():
        draw["base_url"] = os.getenv("IMAGE_BASE_URL", "")
    if not str(draw.get("model") or "").strip():
        draw["model"] = os.getenv("IMAGE_MODEL", "")

    llm = cfg.setdefault("llm", {})
    if not isinstance(llm, dict):
        llm = {}
        cfg["llm"] = llm
    if not str(llm.get("api_key") or "").strip():
        llm["api_key"] = (os.getenv("OPENAI_API_KEY", "")
                          or os.getenv("LLM_API_KEY", "")
                          or os.getenv("DEEPSEEK_API_KEY", ""))
    if not str(llm.get("base_url") or "").strip():
        llm["base_url"] = (os.getenv("OPENAI_BASE_URL", "")
                           or os.getenv("LLM_BASE_URL", ""))

    tts = cfg.setdefault("tts", {})
    if not isinstance(tts, dict):
        tts = {}
        cfg["tts"] = tts
    if not str(tts.get("api_key") or "").strip():
        tts["api_key"] = (os.getenv("STEPFUN_API_KEY", "")
                          or os.getenv("STEP_API_KEY", ""))
    if not str(tts.get("base_url") or "").strip():
        tts["base_url"] = os.getenv("STEPFUN_BASE_URL", "")


def tts_credentials(cfg: Dict[str, Any], provider: str = "stepfun") -> Dict[str, Any]:
    """Resolve credentials for the selected TTS backend."""
    tts = cfg.get("tts", {}) or {}
    if provider == "openai":
        return {
            "provider": "openai",
            "api_key": str(tts.get("openai_api_key") or "").strip(),
            "base_url": (str(tts.get("openai_base_url") or "").strip()
                         or "https://api.openai.com/v1"),
            "model": str(tts.get("openai_model") or "").strip() or "tts-1",
            "voice": str(tts.get("openai_voice") or "").strip() or "alloy",
            "timeout": float(tts.get("timeout") or 60),
        }
    return {
        "provider": "stepfun",
        "api_key": str(tts.get("api_key") or "").strip(),
        "base_url": (str(tts.get("base_url") or "").strip()
                     or "https://api.stepfun.com/v1"),
        "model": str(tts.get("model") or "").strip() or "stepaudio-3-tts",
        "voice": str(tts.get("voice") or "").strip(),
        "clone_model": str(tts.get("clone_model") or "step-tts-2").strip(),
        "timeout": float(tts.get("timeout") or 60),
    }


def image_credentials(cfg: Dict[str, Any]) -> Dict[str, Any]:
    draw = cfg.get("autodraw", {}) or {}
    api_key = str(draw.get("api_key") or "").strip()
    base_url = str(draw.get("base_url") or "").strip()
    model = str(draw.get("model") or "").strip()
    timeout = float(draw.get("timeout") or 180)
    return {
        "api_key": api_key,
        "base_url": base_url or "https://api.siliconflow.cn/v1",
        "model": model or "Kwai-Kolors/Kolors",
        "timeout": timeout,
    }
