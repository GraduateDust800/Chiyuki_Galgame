# 缘结绘卷 · 独立 Galgame 项目

从原 [Agent 项目](https://github.com/GraduateDust800/Chiyuki_Agent) 中完整抽出的视觉小说前端与后端，**不依赖任何 Agent 框架即可单独运行**。
包含剧本、选项分支、存档、AI 自由对话/即兴续写、自动绘图、角色语音、音效与完整的绘卷画廊。

- 后端：Python + FastAPI（独立 HTTP 服务）
- 前端：Vue 3 + TypeScript + Vite（构建产物已放在 `galgame/static/`，无需构建即可启动）
- 数据与配置全部在项目目录内，无宿主依赖

## 快速开始

```bash
cd Chiyuki_Galgame

# 1) 安装 Python 依赖（任选其一）
pip install -r requirements.txt
# 或者：uv sync

# 2) 配置密钥（首次使用）
cp config.example.yaml config.yaml
# 编辑 config.yaml，填写文本模型 / 图片生成 / StepFun TTS 的 API Key
# 也可以使用环境变量：OPENAI_API_KEY、IMAGE_API_KEY、STEPFUN_API_KEY 等

# 3) 启动
python main.py
# 打开 http://127.0.0.1:8096/
```

本机目录中如果已经有从原插件迁移的 `config.yaml` 和 `data/`（存档、生成图、音效包、TTS 缓存），
可以直接 `python main.py`，原有画廊与存档会一并保留。`config.yaml` 与 `data/` 已在 `.gitignore` 中，
不会提交到仓库。

常用命令：

```bash
python main.py --port 9000 --open   # 指定端口并自动打开浏览器
python main.py --status             # 健康检查：剧本 / 模型 / 绘图 / 语音 / 画廊 / 存档
python main.py --fetch-audio        # 下载可选的《蔚蓝档案》音效包到 data/audio/
python main.py --prefetch           # 启动时预生成前几幕背景与常驻立绘
python main.py --clear-branch       # 清除当前剧本的 AI 即兴剧情
python -m galgame                   # 等价启动方式；也可 pip install -e . 后使用 galgame 命令
python -m pytest -q                 # 运行测试
```

## 功能一览

### 游戏
- 全屏舞台、背景交叉淡入、去背立绘、打字机对话框、选项与自由输入
- 四篇内置剧本：`default`（猫宫千雪 · 缘结绘卷）、`chiyuki_sunny`（晴日拾光）、`miyu`（白羽美优）、`weiyou`（未有）
- 按剧本隔离存档（自动存档 + 1~9 槽位），存档自动固定当前场景图片
- 好感度、多结局分支、AI 生成结局、选项细化、让 AI 想几个
- AI 自由对话与即兴续写（环境/配乐/CG 自动跟随剧情）
- 角色语音：StepFun TTS（音色列表、逐句指示、线上音色克隆与试听）或 OpenAI 兼容 `/audio/speech`
- 界面语言 / 配音语言独立（简体中文 / 日语），翻译按需缓存
- 自动绘图：背景 / 立绘 / CG，立绘自动抠成透明 PNG，近似背景复用与永久缓存
- 原版交互：加载转场、标题页、对话记录、隐藏界面、快捷键等

### 全新设置界面
设置改为独立的侧边栏标签式面板，玻璃拟态风格，所有更改自动保存：

| 标签 | 内容 |
| --- | --- |
| 声音 | BGM / 音效音量滑杆、静音开关、试听音效、音效来源状态 |
| 文字 | 打字速度、每页行数分段选择、自动播放间隔、**字体大小（实时预览并应用到对话框）**、好感度显示、全屏提示 |
| 画面 | **4 套主题色（樱粉 / 金茶 / 藤紫 / 薄荷）实时换肤**、**对话框透明度（实时预览）**、**减少动态效果**、全屏切换、快捷键一览 |
| 语音 | 语音服务状态、界面/配音语言、自动朗读、音量、音色搜索与试听、线上音色克隆 |
| 绘卷 | 自动绘图开关与模型状态、画廊统计（CG / 立绘 / 背景 / 总计）、一键打开画廊、文件位置说明 |

底部提供「恢复默认设置」（二次确认）。所有设置通过 `/api/settings` 持久化到 `data/settings.json`。

### 完整画廊「绘卷回廊」
- **CG、立绘、背景独立菜单**：全部 / CG 插画 / 角色立绘 / 背景场景四个标签，各自显示数量
- 顶部搜索（文件名 / 提示词 / 角色 / 所属剧本）、排序（最新 / 最早 / 名称 / 体积）、舒适/紧凑视图
- 卡片显示类型徽标、提示词摘要、日期与体积；立绘使用透明棋盘格背景
- 大图灯箱：上一张/下一张（支持 `←` `→` 键）、`Esc` 关闭、图片信息与完整生成提示词、原图下载
- 支持删除图片（行内二次确认），旧版本生成的图片按 `cg_` / `sprite_` / `bg_` 前缀自动归类
- 新生成的图片会记录类型、提示词、角色与所属剧本；提示词元数据保存在 `data/generated/.meta.json`
- 画廊状态在设置页与游戏内标题/结局页均可直接打开

## 配置说明

`config.example.yaml` 是完整注释示例，主要区块：

```yaml
server: { host: 0.0.0.0, port: 8096, open_browser: false }
story: { default: default, replay_messages: 24 }

# 文本模型：任何 OpenAI 兼容 /chat/completions 接口
llm:
  provider: custom
  api_key: ""
  base_url: "https://api.deepseek.com/v1"
  model: "deepseek-chat"
  params: { temperature: 0.8, max_tokens: 4096 }

# 自动绘图：SiliconFlow / 火山 Ark / 兼容 images/generations 的接口
autodraw:
  enabled: true
  api_key: ""
  base_url: "https://api.siliconflow.cn/v1"
  model: "Kwai-Kolors/Kolors"
  background_size: "1216x832"
  sprite_size: "896x1152"
  cg_size: "1344x768"

# 角色语音：auto 优先 StepFun，其次 OpenAI 兼容 TTS
tts:
  enabled: true
  provider: auto      # auto | stepfun | openai
  api_key: ""         # StepFun
  base_url: "https://api.stepfun.com/v1"
  model: "stepaudio-3-tts"
  voice: "yuanqishaonv"
  openai_api_key: ""
  openai_base_url: ""
  openai_model: ""
  openai_voice: "alloy"

branch:
  enabled: true
  cg: true
  cg_min_gap: 3
  cg_max_hold: 3
  refine: { enabled: true }
  suggest: { enabled: true, count: 3 }
```

环境变量也可填充未设置的密钥：`OPENAI_API_KEY` / `OPENAI_BASE_URL`、
`IMAGE_API_KEY` / `IMAGE_BASE_URL` / `IMAGE_MODEL`、`STEPFUN_API_KEY` / `STEPFUN_BASE_URL`。
即使所有外部模型都不配置，游戏仍可离线游玩（使用内置剧本与合成音效）。

## 剧本

剧本位于 `galgame/story/<id>.json`，直接把新 JSON 放进去即可在标题页「物语选择」里看到。
格式与原版一致，包含 `character`、`nodes`（`line` / `choice` / `free` / `end`）、
`ending.branches` 多结局分支、`cg_prompt`、`delivery` 等字段。

## 目录结构

```
Chiyuki_Galgame/
├── main.py                启动入口（等价 python -m galgame）
├── config.example.yaml    配置示例（不含密钥）
├── config.yaml            本地配置（gitignored）
├── data/                  运行时数据（gitignored，保存存档/生成图/音效/缓存）
├── galgame/               Python 后端包
│   ├── cli.py             命令行与 Uvicorn 启动
│   ├── server.py          FastAPI 路由 + 静态资源
│   ├── config.py          YAML 配置与路径
│   ├── llm.py / model_client.py   提示词与 OpenAI 兼容客户端
│   ├── autodraw.py / image_client.py  自动绘图队列与图片客户端
│   ├── tts.py             语音合成 / 音色克隆
│   ├── audio.py           音效表、合成兜底、素材包下载
│   ├── store.py           存档 / 设置 / 画廊元数据
│   ├── story.py / translate.py / sprite_cutout.py
│   ├── story/             内置剧本 JSON
│   └── static/            Vue 构建产物（后端直接托管）
├── frontend/              Vue 3 + TypeScript + Vite 源码
│   └── src/components/    SettingsPanel.vue / GalleryPanel.vue 等
├── tests/                 pytest 测试（128 项）
├── requirements.txt
├── pyproject.toml
└── LICENSE
```

## 前端开发

```bash
cd frontend
npm install
npm run dev        # http://127.0.0.1:5199，/api 与 /assets 代理到 8096
npm run typecheck
npm run build      # 输出到 ../galgame/static
```

## 主要 API

| 方法 | 路径 | 说明 |
| --- | --- | --- |
| GET | `/api/bootstrap` | 启动数据：剧本、设置、存档、音频、画廊、模型/绘图/语音状态 |
| GET | `/api/story/{id}` | 读取并本地化剧本 |
| GET / POST / DELETE | `/api/saves` `/api/save` `/api/save/delete` | 存档列表、保存、读档、删除 |
| GET / POST | `/api/settings` `/api/settings/reset` | 读取/修改/重置设置 |
| GET / POST | `/api/gallery` `/api/gallery/delete` | 画廊列表（支持 `?kind=cg|sprite|bg`）与删除 |
| POST | `/api/autodraw`、`/api/branch`、`/api/free`、`/api/refine`、`/api/suggest` | AI 绘图与续写 |
| POST | `/api/tts/speak`、`/api/tts/clone`、`/api/tts/preview` | 语音合成与音色克隆 |
| GET | `/api/health` | 健康检查 |

## 版权说明

- 代码基于原项目 `plugins/galgame` 插件抽取并改造为独立项目，遵循仓库 `LICENSE`（MIT）。
- 音效包（《蔚蓝档案》/ Blue Archive 素材）版权归 NEXON Games / Yostar 所有，
  **不随仓库分发**；`python main.py --fetch-audio` 仅下载到本机 `data/audio/`，仅供个人本地游玩。
  未下载时自动使用程序合成的提示音。
- 交互设计参考开源项目 LingChat 的思路，代码与界面为独立实现。
