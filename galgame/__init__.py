"""Standalone runtime for the visual novel project.

No host agent framework is required: ``GalgameRuntime`` owns the story
loader, persistence, LLM, auto-illustration queue, TTS and the HTTP server.
"""
from __future__ import annotations

import json
import threading
from typing import Any, Dict, List, Optional

from . import store as store_mod
from . import story as story_mod
from .audio import audio_manifest, ensure_audio, fetch_pack
from .autodraw import EMOTION_PROMPTS, AutoDraw
from .config import (AUDIO_DIR, DATA_DIR, DYNAMIC_DIR, GENERATED_DIR, SAVES_DIR,
                     STATIC_DIR, STORY_DIR, TTS_DIR, load_config,
                     normalise_language)
from .llm import GalgameLLM
from .logger import get_logger
from .server import GalgameServer, ensure_frontend_ready
from .store import gallery_counts, generated_index, list_saves, load_settings
from .tts import GalgameTTS

log = get_logger("runtime")

_DEFAULT_SPRITE_PROMPT = (  # i18n: keep
    "银白色及腰长发，毛茸茸的猫耳，耳尖一小撮浅灰绒毛，蓝紫色清澈眼睛，"
    "浅色和风小短裙（白底淡蓝紫碎花），层层荷叶边，红色铃铛项圈与金色小铃铛，"
    "头发上别着白色小花与红色流苏发饰，日系动画立绘，干净构图"
)


class GalgameRuntime:
    """Everything the HTTP layer needs, independent of the plugin lifecycle."""

    def __init__(self, config: Dict[str, Any], main_model_config: Any = None):
        for directory in (DATA_DIR, SAVES_DIR, GENERATED_DIR, AUDIO_DIR, TTS_DIR):
            try:
                directory.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass
        self.config = config
        self._story_cache: Dict[str, Dict[str, Any]] = {}
        self._lock = threading.RLock()
        self._persona_cache: Dict[str, str] = {}
        self.autodraw = AutoDraw(config)
        self.llm = GalgameLLM(config, main_model_config)
        self.tts = GalgameTTS(config)
        self.server: Optional[GalgameServer] = None

    # ------------------------------------------------------------------ story
    def story_id(self) -> str:
        return str((self.config.get("story") or {}).get("default") or "default")

    def find_story(self, story_id: str) -> Optional[Dict[str, Any]]:
        """Load one story by id, without falling back to the default."""
        target = str(story_id or "").strip()
        if not target:
            return None
        with self._lock:
            cached = self._story_cache.get(target)
        if cached is not None:
            return cached
        data = story_mod.load_story(target)
        if data is not None:
            self._merge_dynamic(target, data)
            with self._lock:
                self._story_cache[target] = data
        return data

    def _merge_dynamic(self, story_id: str, data: Dict[str, Any]) -> None:
        try:
            improvised = store_mod.load_dynamic(story_id)
        except Exception:
            improvised = {}
        if improvised:
            data.setdefault("nodes", {}).update(improvised)

    def story(self, story_id: str = "") -> Dict[str, Any]:
        target = str(story_id or self.story_id())
        found = self.find_story(target)
        if found is None and not str(story_id or "").strip():
            found = self.find_story("default")
        if found is not None:
            return found
        return {  # i18n: keep
            "id": target, "title": target, "subtitle": "", "start": "",
            "affection_max": 20, "nodes": {}, "warnings": ["剧本为空"],
        }

    def story_node(self, story_id: str, node_id: str) -> Optional[Dict[str, Any]]:
        return (self.story(story_id).get("nodes") or {}).get(node_id)

    def story_list(self) -> List[Dict[str, Any]]:
        return story_mod.list_stories()

    def invalidate(self) -> None:
        with self._lock:
            self._story_cache.clear()

    # -------------------------------------------------------------- character
    def _persona_text(self, story: Dict[str, Any]) -> str:
        raw = story.get("character") or {}
        text = str(raw.get("persona") or "").strip()
        if text:
            return text
        persona_id = str(raw.get("persona_id") or "").strip()
        if not persona_id:
            return ""
        with self._lock:
            cached = self._persona_cache.get(persona_id)
        if cached is not None:
            return cached
        # Standalone build has no persona library: allow inline personas in
        # config as ``character.personas: {id: "..."}`` for compatibility.
        base = self.config.get("character") or {}
        personas = base.get("personas") if isinstance(base.get("personas"), dict) else {}
        text = str(personas.get(persona_id) or "").strip()[:1600]
        with self._lock:
            self._persona_cache[persona_id] = text
        return text

    def public_character(self, story_id: str = "") -> Dict[str, Any]:
        base = self.config.get("character") or {}
        story = self.story(story_id) if story_id else self.story()
        raw = story.get("character") or {}

        def pick(key: str, fallback: str = "") -> str:
            return str(raw.get(key) or base.get(key) or fallback)

        return {  # i18n: keep
            "name": pick("name", "千雪"),
            "display_name": pick("display_name", pick("name", "千雪")),
            "address_user": pick("address_user", "主人"),
            "emotions": list(base.get("emotions") or list(EMOTION_PROMPTS)),
            "portrait_prompt": pick("sprite_prompt", _DEFAULT_SPRITE_PROMPT),
            "voice": pick("voice", ""),
            "story_id": str(story.get("id") or story_id or ""),
            "persona": self._persona_text(story),
            "tagline": str(raw.get("tagline") or ""),
        }

    def sprite_prompt(self, emotion: str, story_id: str = "") -> str:
        base = self.public_character(story_id)["portrait_prompt"]
        fragment = EMOTION_PROMPTS.get(emotion or "normal") or EMOTION_PROMPTS["normal"]
        # No scene here: :meth:`AutoDraw._compose` appends the flat chroma
        # backdrop that gets keyed out, so the bust never carries a background.
        return f"{base}，{fragment}，上半身立绘"  # i18n: keep

    # ------------------------------------------------------------------- draw
    def request_draw(self, kind: str, prompt: str, scene: str = "",
                     story_id: str = "") -> Dict[str, Any]:
        target = str(story_id or "").strip() or self.story_id()
        character = str(self.public_character(target).get("name") or "")
        return self.autodraw.request(kind, prompt, scene,
                                     character=character, scope=target)

    def draw_job(self, key: str) -> Optional[Dict[str, Any]]:
        return self.autodraw.job_status(key)

    def autodraw_status(self) -> Dict[str, Any]:
        return self.autodraw.status()

    def prefetch_art(self) -> int:
        """Warm backgrounds/sprites in the background; returns how many queued."""
        draw_cfg = self.config.get("autodraw") or {}
        if not bool(draw_cfg.get("prefetch", True)) or not self.autodraw.available:
            return 0
        target = self.story_id()
        story = self.story(target)
        character = self.public_character(target)
        who = str(character.get("name") or "")
        items: List[Dict[str, str]] = []
        limit = max(0, int(draw_cfg.get("prefetch_backgrounds") or 0))
        seen: Dict[str, str] = {}
        for node in (story.get("nodes") or {}).values():
            prompt = str(node.get("bg_prompt") or "").strip()
            key = str(node.get("bg") or node.get("id") or "")
            if prompt and key and key not in seen:
                seen[key] = prompt
            if len(seen) >= limit:
                break
        for key, prompt in seen.items():
            items.append({"kind": "bg", "prompt": prompt, "scene": key,
                          "character": who, "scope": target})
        emotions = draw_cfg.get("prefetch_sprites") or ["normal"]
        for emotion in emotions:
            label = str(emotion or "normal")
            items.append({"kind": "sprite",
                          "prompt": self.sprite_prompt(label, target),
                          "scene": f"sprite_{label}",
                          "character": who,
                          "scope": target})
        self.autodraw.prefetch(items)
        return len(items)

    # -------------------------------------------------------------------- LLM
    def llm_available(self) -> bool:
        return self.llm.available

    def llm_status(self) -> Dict[str, Any]:
        return self.llm.status()
    def localize_story(self, story_id: str = "", language: str = "") -> Dict[str, Any]:
        """Return a translated view without mutating the cached source script."""
        target = normalise_language(
            language or (store_mod.load_settings(self.config).get("ui_language")), "zh")
        story = self.story(story_id)
        if target == "zh":
            return story
        character = self.public_character(str(story.get("id") or story_id))
        nodes = story.get("nodes") or {}
        texts: List[str] = []
        for node in nodes.values():
            for key in ("text", "hint", "placeholder", "prompt", "custom_hint",
                        "custom_placeholder"):
                value = str(node.get(key) or "").strip()
                if value:
                    texts.append(value)
            for option in node.get("options") or []:
                value = str(option.get("text") or "").strip()
                if value:
                    texts.append(value)
        translated = self.llm.translate(texts, target, character)
        mapping = dict(zip(texts, translated))
        view = json.loads(json.dumps(story))
        for node in (view.get("nodes") or {}).values():
            for key in ("text", "hint", "placeholder", "prompt", "custom_hint",
                        "custom_placeholder"):
                if node.get(key) in mapping:
                    node[key] = mapping[node[key]]
            for option in node.get("options") or []:
                if option.get("text") in mapping:
                    option["text"] = mapping[option["text"]]
        return view


    def talk(self, node: Dict[str, Any], history: List[Dict[str, Any]],
             text: str, story_id: str = "", language: str = "") -> Dict[str, Any]:
        if not str(text or "").strip():
            return {"text": "（歪头）……主人什么都没说呢。", "emotion": "question"}  # i18n: keep
        character = self.public_character(story_id)
        result = self.llm.reply(node, history, text, character, language=language)
        result.setdefault("emotion", "normal")
        return result

    # ------------------------------------------------------------- AI branch
    def branch(self, story_id: str, node_id: str, action: str,
               history: List[Dict[str, Any]], affection: int = 0,
               base_bg: str = "", base_bg_prompt: str = "",
               ending_request: bool = False, base_cg: bool = False,
               since_cg: int = 0, language: str = "") -> Dict[str, Any]:
        """Improvise the next beat and remember it in the story graph."""
        target = str(story_id or self.story_id())
        if not bool((self.config.get("branch") or {}).get("enabled", True)):
            return {"ok": False, "error": "AI 续写已在配置中关闭"}  # i18n: keep
        action_text = str(action or "").strip()
        if not action_text:
            return {"ok": False, "error": "没有收到玩家的行动"}  # i18n: keep
        story = self.story(target)
        node = (story.get("nodes") or {}).get(str(node_id or ""))
        character = self.public_character(target)
        meta = {"id": story.get("id"), "title": story.get("title"),
                "subtitle": story.get("subtitle"),
                "ending": story.get("ending") or {}}
        result = self.llm.branch(node, history, action_text, int(affection or 0),
                                 character, meta,
                                 base_bg=base_bg, base_bg_prompt=base_bg_prompt,
                                 ending_request=ending_request,
                                 base_cg=bool(base_cg),
                                 since_cg=int(since_cg or 0), language=language)
        nodes = result.get("nodes") or {}
        if nodes:
            cap = int((self.config.get("branch") or {}).get("max_nodes") or 600)
            store_mod.append_dynamic(target, nodes, cap=cap)
            with self._lock:
                cached = self._story_cache.get(target)
                if cached is not None:
                    cached.setdefault("nodes", {}).update(nodes)
        return result

    def refine(self, story_id: str, node_id: str, text: str,
               history: Optional[List[Dict[str, Any]]] = None,
               affection: int = 0, tone: str = "",
               bg_prompt: str = "", language: str = "") -> Dict[str, Any]:
        """Expand a short chosen option into the player's actual move.

        The refined sentence is what the player's own line shows and what feeds
        the next beat; if the model (or the feature) is unavailable the option
        text comes back unchanged, so the choice always works.
        """
        target = str(story_id or self.story_id())
        raw = str(text or "").strip()
        cfg = (self.config.get("branch") or {}).get("refine") or {}
        if not raw:
            return {"text": "", "offline": False}
        if not bool(cfg.get("enabled", True)):
            return {"text": raw, "offline": False, "disabled": True}
        story = self.story(target)
        node = (story.get("nodes") or {}).get(str(node_id or ""))
        character = self.public_character(target)
        meta = {"id": story.get("id"), "title": story.get("title"),
                "subtitle": story.get("subtitle")}
        return self.llm.refine(raw, node, history or [], int(affection or 0),
                               character, str(tone or ""), meta,
                               bg_prompt=str(bg_prompt or ""), language=language)

    def clear_branch(self, story_id: str) -> bool:
        target = str(story_id or self.story_id())
        ok = store_mod.clear_dynamic(target)
        self.invalidate()
        return ok

    # ---------------------------------------------------- player suggestions
    def suggest(self, story_id: str = "", node_id: str = "",
                history: Optional[List[Dict[str, Any]]] = None,
                affection: int = 0,
                avoid: Optional[List[str]] = None,
                bg_prompt: str = "", language: str = "") -> Dict[str, Any]:
        """What could the player do right now? (free input helper)"""
        target = str(story_id or self.story_id())
        cfg = (self.config.get("branch") or {}).get("suggest") or {}
        if not bool(cfg.get("enabled", True)):
            return {"options": [], "offline": True, "disabled": True}
        story = self.story(target)
        node = (story.get("nodes") or {}).get(str(node_id or "")) or {}
        character = self.public_character(target)
        meta = {"id": story.get("id"), "title": story.get("title"),
                "subtitle": story.get("subtitle")}
        return self.llm.suggest(node, history or [], int(affection or 0),
                                character, meta, avoid or [],
                                bg_prompt=str(bg_prompt or ""), language=language)

    # -------------------------------------------------------------------- TTS
    def tts_status(self) -> Dict[str, Any]:
        return self.tts.status()

    def tts_voices(self, refresh: bool = False) -> Dict[str, Any]:
        return self.tts.voices(refresh=refresh)

    def speak(self, text: str, emotion: str = "normal", voice: str = "",
              story_id: str = "", instruction: str = "", language: str = "") -> Dict[str, Any]:
        chosen = str(voice or "").strip()
        if not chosen:
            chosen = str(self.public_character(story_id).get("voice") or "")
        target = normalise_language(
            language or (store_mod.load_settings(self.config).get("tts_language")), "ja")
        script = self.llm.translate([str(text or "")], target,
                                   self.public_character(story_id), emotion, instruction)[0]
        return self.tts.speak(script, emotion, chosen, instruction)

    def clone_voice(self, name: str, audio: Any, text: str = "") -> Dict[str, Any]:
        return self.tts.clone_voice(name, audio, text)

    def preview_voice(self, sample_text: str, audio: Any = "", text: str = "",
                      voice: str = "", language: str = "") -> Dict[str, Any]:
        target = normalise_language(
            language or (store_mod.load_settings(self.config).get("tts_language")), "ja")
        character = self.public_character()
        sample = self.llm.translate([str(sample_text or "")], target, character)[0]
        return self.tts.preview(sample, audio, text, voice)

    def set_voice(self, voice: str) -> Dict[str, Any]:
        return store_mod.save_settings({"tts_voice": str(voice or "")}, self.config)

    def reload(self, config: Optional[Dict[str, Any]] = None) -> None:
        """Adopt new settings and drop caches so changes take effect live."""
        self.config = config or load_config()
        self.autodraw.reload(self.config)
        self.tts.reload(self.config)
        self.llm.reload(self.config)
        with self._lock:
            self._persona_cache.clear()
        self.invalidate()

    def gallery(self) -> Dict[str, Any]:
        items = generated_index()
        return {"items": items, "counts": gallery_counts(items)}

    def gallery_delete(self, name: str) -> Dict[str, Any]:
        from .store import delete_generated

        ok = delete_generated(name)
        data = self.gallery()
        return {"ok": ok, **data}

    def reset_settings(self) -> Dict[str, Any]:
        return store_mod.reset_settings(self.config)

    def settings_defaults(self) -> Dict[str, Any]:
        return load_settings(self.config)

    # ----------------------------------------------------------------- server
    def start_server(self, host: str, port: int) -> bool:
        if self.server is not None:
            return True
        self.server = GalgameServer(self, host=host, port=port)
        return self.server.start()

    def stop_server(self) -> None:
        if self.server is not None:
            self.server.stop()
            self.server = None

    def url(self) -> str:
        return self.server.url if self.server else ""
