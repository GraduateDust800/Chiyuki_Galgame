#!/usr/bin/env python3
"""Command line entry point for the standalone Galgame project."""
from __future__ import annotations

import argparse
import threading
import webbrowser
from pathlib import Path
from typing import List, Optional

from .audio import audio_manifest, fetch_pack
from .config import (AUDIO_DIR, DATA_DIR, DYNAMIC_DIR, GENERATED_DIR, SAVES_DIR,
                     STATIC_DIR, TTS_DIR, load_config)
from .logger import get_logger
from .server import build_app, first_free_port

log = get_logger("cli")


def _prepare_dirs() -> None:
    for directory in (DATA_DIR, SAVES_DIR, GENERATED_DIR, AUDIO_DIR, TTS_DIR, DYNAMIC_DIR):
        try:
            directory.mkdir(parents=True, exist_ok=True)
        except OSError:
            pass


def _print_status(runtime) -> None:
    from galgame.store import list_saves

    story = runtime.story()
    audio_data = audio_manifest(runtime.config)
    draw = runtime.autodraw_status()
    voice = runtime.tts_status()
    llm = runtime.llm_status()
    gallery = runtime.gallery()
    counts = gallery.get("counts") or {}
    print("🎮 视觉小说 · 健康检查")
    print(f"📖 剧本：{story.get('title')}（{len(story.get('nodes') or {})} 节点）")
    print(f"🎧 音效：{audio_data.get('mode')} · {len(audio_data.get('cues') or {})} 种提示音")
    print("🎨 绘图：" + (f"可用 · {draw.get('model') or ''}" if draw.get("available")
                        else f"不可用（{draw.get('error') or '未配置'}）"))
    print("🔊 语音：" + (f"{voice.get('provider')} · {voice.get('model')}"
                        if voice.get("available")
                        else f"不可用（{voice.get('error') or '未配置'}）"))
    print("🧠 文本模型：" + (f"{llm.get('model')} · {llm.get('provider')}"
                            if llm.get("available")
                            else f"不可用（{llm.get('error') or '未配置'}）"))
    print(f"🖼 画廊：共 {counts.get('all', 0)} 张 "
          f"(CG {counts.get('cg', 0)} · 立绘 {counts.get('sprite', 0)} · 背景 {counts.get('bg', 0)})")
    print(f"💾 存档：{len(list_saves(str(story.get('id') or runtime.story_id())))} 个")


def run(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="galgame",
        description="缘结绘卷 · 独立运行的日系视觉小说",
    )
    parser.add_argument("--host", default=None, help="监听地址（默认读 config.yaml）")
    parser.add_argument("--port", type=int, default=None, help="端口（默认读 config.yaml，占用时自动顺延）")
    parser.add_argument("--open", action="store_true", help="启动后打开浏览器")
    parser.add_argument("--config", default=None, help="配置文件路径（默认 ./config.yaml）")
    parser.add_argument("--fetch-audio", action="store_true", help="下载《蔚蓝档案》音效包到 data/")
    parser.add_argument("--force", action="store_true", help="配合 --fetch-audio 重新下载已有文件")
    parser.add_argument("--status", action="store_true", help="打印剧本/模型/绘图/语音/画廊状态")
    parser.add_argument("--clear-branch", action="store_true", help="清除当前剧本的 AI 即兴剧情")
    parser.add_argument("--prefetch", action="store_true", help="启动时预生成前几幕背景与常驻立绘")
    args = parser.parse_args(argv)

    _prepare_dirs()
    config = load_config(Path(args.config) if args.config else None)
    if not bool(config.get("enabled", True)):
        print("config.yaml 里 enabled: false，游戏未启动。")
        return 0

    if args.fetch_audio:
        results = fetch_pack(force=args.force)
        ok = sum(1 for status in results.values() if status in ("ok", "exists"))
        failed = [name for name, status in results.items() if status.startswith("failed")]
        print(f"🎧 音效包处理完成：{ok}/{len(results)} 就绪")
        if failed:
            print("失败：" + ", ".join(failed))
        return 0 if not failed else 1

    from galgame import GalgameRuntime

    runtime = GalgameRuntime(config)
    try:
        import uvicorn  # noqa: F401
        import fastapi  # noqa: F401
    except Exception as exc:
        print("缺少依赖：请先运行 `pip install -r requirements.txt`（或 `uv sync`）。")
        print(f"详情：{exc}")
        return 1

    if args.clear_branch:
        target = runtime.story_id()
        from galgame.store import load_dynamic

        count = len(load_dynamic(target))
        runtime.clear_branch(target)
        print(f"🧹 已清除「{target}」的 {count} 条即兴剧情。")
        return 0

    if args.status:
        _print_status(runtime)
        return 0

    server_cfg = config.get("server") or {}
    host = args.host or str(server_cfg.get("host") or "0.0.0.0")
    wanted = int(args.port if args.port is not None else (server_cfg.get("port") or 8096))
    port = first_free_port(host, wanted) if wanted > 0 else 0
    if wanted > 0 and port != wanted:
        print(f"端口 {wanted} 已被占用，改用 {port}")
    if not (STATIC_DIR / "index.html").is_file():
        print("⚠ 前端尚未构建：请在 frontend/ 目录执行 npm install && npm run build")

    app = build_app(runtime)
    shown = "127.0.0.1" if host in ("0.0.0.0", "::") else host
    url = f"http://{shown}:{port}/"
    print(f"🎮 缘结绘卷已启动：{url}")
    print("   按 Ctrl+C 停止服务")

    if bool(server_cfg.get("prefetch")) or args.prefetch:
        threading.Thread(target=runtime.prefetch_art, name="prefetch", daemon=True).start()
    if args.open or bool(server_cfg.get("open_browser")):
        threading.Timer(1.2, lambda: webbrowser.open(url)).start()

    import uvicorn

    uvicorn.run(app, host=host, port=port, log_level="warning", access_log=False)
    return 0


def main() -> None:
    raise SystemExit(run())


if __name__ == "__main__":
    main()
