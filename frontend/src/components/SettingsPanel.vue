<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="panel settings-shell">
      <header class="settings-head">
        <div class="head-title">
          <span class="eyebrow">PREFERENCES</span>
          <h2>设置</h2>
          <p class="hint">声音、文字、画面与绘卷，所有更改都会自动保存</p>
        </div>
        <div class="head-right">
          <span class="save-pill" :class="{ pulse: saving }">
            <i></i>{{ saving ? "同步中…" : "已保存" }}
          </span>
          <button class="btn ghost small" @click="$emit('close')">关闭</button>
        </div>
      </header>

      <div class="settings-body">
        <aside class="settings-nav">
          <button
            v-for="tab in tabs"
            :key="tab.key"
            class="nav-item"
            :class="{ active: activeTab === tab.key }"
            @click="switchTab(tab.key)"
          >
            <span class="nav-icon">{{ tab.icon }}</span>
            <span class="nav-text">
              <strong>{{ tab.label }}</strong>
              <small>{{ tab.desc }}</small>
            </span>
            <span class="nav-arrow">›</span>
          </button>
        </aside>

        <main class="settings-content scroll">
          <!-- ================================================== sound -->
          <section v-if="activeTab === 'sound'" class="tab-pane">
            <div class="pane-head">
              <h3>声音</h3>
              <p>调整背景音乐、界面音效与静音状态。</p>
            </div>

            <div class="setting-card">
              <div class="card-title-row">
                <div>
                  <h4>音量</h4>
                  <p class="card-sub">拖动时立即生效，下次打开仍会保留</p>
                </div>
                <button class="switch" :class="{ on: !muted }" @click="toggleMute" :title="muted ? '点击取消静音' : '点击静音'">
                  <span>{{ muted ? "已静音" : "声音开启" }}</span>
                </button>
              </div>

              <div class="slider-row">
                <label>背景音乐</label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  :value="settings.bgm_volume"
                  :style="fillStyle(settings.bgm_volume, 0, 1)"
                  @input="onVolume('bgm_volume', $event)"
                />
                <span class="val">{{ Math.round(settings.bgm_volume * 100) }}%</span>
              </div>
              <div class="slider-row">
                <label>界面音效</label>
                <input
                  type="range"
                  min="0"
                  max="1"
                  step="0.01"
                  :value="settings.sfx_volume"
                  :style="fillStyle(settings.sfx_volume, 0, 1)"
                  @input="onVolume('sfx_volume', $event)"
                />
                <span class="val">{{ Math.round(settings.sfx_volume * 100) }}%</span>
              </div>
            </div>

            <div class="setting-card">
              <h4>试听音效</h4>
              <p class="card-sub">点击按钮试听当前音效配置</p>
              <div class="chip-row">
                <button v-for="cue in soundTests" :key="cue.key" class="test-chip" @click="tryCue(cue.key)">
                  <span>{{ cue.icon }}</span>{{ cue.label }}
                </button>
              </div>
            </div>

            <div class="setting-card info-card">
              <div class="info-row">
                <span class="info-label">音效来源</span>
                <span class="info-value">{{ audioMode }}</span>
              </div>
              <div v-if="packNote" class="info-row">
                <span class="info-label">音效包</span>
                <span class="info-value">{{ packNote }}</span>
              </div>
              <p class="note">
                未下载《蔚蓝档案》音效包时会自动使用程序合成的提示音，游戏照常可玩。
              </p>
            </div>
          </section>

          <!-- =================================================== text -->
          <section v-else-if="activeTab === 'text'" class="tab-pane">
            <div class="pane-head">
              <h3>文字与阅读</h3>
              <p>控制打字机速度、分页、自动播放与对话框排版。</p>
            </div>

            <div class="setting-card">
              <h4>阅读节奏</h4>
              <div class="slider-row">
                <label>打字速度</label>
                <input
                  type="range"
                  min="0"
                  max="90"
                  step="2"
                  :value="settings.text_speed"
                  :style="fillStyle(settings.text_speed, 0, 90)"
                  @input="onNumber('text_speed', $event)"
                />
                <span class="val">{{ settings.text_speed === 0 ? "瞬间" : `${settings.text_speed} 字/秒` }}</span>
              </div>
              <div class="option-row">
                <label>每页行数</label>
                <div class="segment">
                  <button
                    v-for="lines in [1, 2, 3, 4]"
                    :key="lines"
                    :class="{ on: Number(settings.text_page_lines) === lines }"
                    @click="emit('change', { text_page_lines: lines })"
                  >
                    {{ lines }} 行
                  </button>
                </div>
              </div>
              <div class="slider-row">
                <label>自动播放间隔</label>
                <input
                  type="range"
                  min="0.4"
                  max="4"
                  step="0.1"
                  :value="settings.auto_delay"
                  :style="fillStyle(settings.auto_delay, 0.4, 4)"
                  @input="onNumber('auto_delay', $event)"
                />
                <span class="val">{{ Number(settings.auto_delay).toFixed(1) }}s</span>
              </div>
            </div>

            <div class="setting-card">
              <h4>字体大小</h4>
              <p class="card-sub">对话框文字大小会实时应用到游戏画面</p>
              <div class="slider-row">
                <label>字号</label>
                <input
                  type="range"
                  min="14"
                  max="28"
                  step="1"
                  :value="textSize"
                  :style="fillStyle(textSize, 14, 28)"
                  @input="onNumber('text_size', $event)"
                />
                <span class="val">{{ textSize }} px</span>
              </div>
              <div class="text-preview" :style="{ fontSize: `${textSize}px` }">
                <span class="preview-name">千雪</span>
                <p>晚风拂过缘侧，灯笼轻轻摇晃。主人，今天也辛苦了。</p>
              </div>
            </div>

            <div class="setting-card">
              <div class="toggle-row">
                <div>
                  <h4>显示好感度</h4>
                  <p class="card-sub">在游戏页面右上角显示好感度进度条</p>
                </div>
                <button class="switch" :class="{ on: settings.show_affection }" @click="toggle('show_affection')">
                  <span>{{ settings.show_affection ? "开启" : "关闭" }}</span>
                </button>
              </div>
              <div class="toggle-row">
                <div>
                  <h4>首次全屏提示</h4>
                  <p class="card-sub">在标题界面提示可以使用全屏游玩</p>
                </div>
                <button class="switch" :class="{ on: settings.fullscreen_hint }" @click="toggle('fullscreen_hint')">
                  <span>{{ settings.fullscreen_hint ? "开启" : "关闭" }}</span>
                </button>
              </div>
            </div>
          </section>

          <!-- ================================================ display -->
          <section v-else-if="activeTab === 'display'" class="tab-pane">
            <div class="pane-head">
              <h3>画面与主题</h3>
              <p>选择喜欢的配色、调整对话框透明度与全屏显示。</p>
            </div>

            <div class="setting-card">
              <h4>主题色</h4>
              <p class="card-sub">切换后按钮、装饰与高亮会立即换色</p>
              <div class="theme-grid">
                <button
                  v-for="theme in themes"
                  :key="theme.key"
                  class="theme-swatch"
                  :class="{ active: settings.theme === theme.key }"
                  @click="chooseTheme(theme.key)"
                >
                  <span class="swatch-dots">
                    <i :style="{ background: theme.sakura }"></i>
                    <i :style="{ background: theme.gold }"></i>
                    <i :style="{ background: theme.deep }"></i>
                  </span>
                  <span class="swatch-name">{{ theme.label }}</span>
                  <span v-if="settings.theme === theme.key" class="swatch-check">✓</span>
                </button>
              </div>
            </div>

            <div class="setting-card">
              <h4>对话框透明度</h4>
              <div class="slider-row">
                <label>不透明度</label>
                <input
                  type="range"
                  min="0.5"
                  max="1"
                  step="0.02"
                  :value="dialogOpacity"
                  :style="fillStyle(dialogOpacity, 0.5, 1)"
                  @input="onNumber('dialog_opacity', $event)"
                />
                <span class="val">{{ Math.round(dialogOpacity * 100) }}%</span>
              </div>
              <div
                class="dialog-preview"
                :style="{
                  '--demo-opacity': dialogOpacity,
                  '--demo-size': `${textSize}px`,
                }"
              >
                <span class="demo-name">❖ 千雪</span>
                <p>夜色正好，要一起在廊下坐一会儿吗？</p>
              </div>
            </div>

            <div class="setting-card">
              <div class="toggle-row">
                <div>
                  <h4>减少动态效果</h4>
                  <p class="card-sub">关闭背景推近、樱花飘落等装饰动画，适合晕动敏感</p>
                </div>
                <button class="switch" :class="{ on: settings.reduced_motion }" @click="toggle('reduced_motion')">
                  <span>{{ settings.reduced_motion ? "开启" : "关闭" }}</span>
                </button>
              </div>
              <div class="toggle-row">
                <div>
                  <h4>全屏游戏</h4>
                  <p class="card-sub">进入或退出浏览器全屏模式</p>
                </div>
                <button class="btn ghost small" @click="toggleFullscreen">
                  {{ isFullscreen ? "退出全屏" : "进入全屏" }}
                </button>
              </div>
            </div>

            <div class="setting-card info-card">
              <h4>快捷键一览</h4>
              <div class="shortcut-grid">
                <div v-for="item in shortcuts" :key="item.keys">
                  <kbd>{{ item.keys }}</kbd>
                  <span>{{ item.action }}</span>
                </div>
              </div>
            </div>
          </section>

          <!-- ================================================== voice -->
          <section v-else-if="activeTab === 'voice'" class="tab-pane">
            <div class="pane-head">
              <h3>角色语音</h3>
              <p>选择语音语言、音色并管理线上音色克隆。</p>
            </div>
            <div class="setting-card voice-embed">
              <VoicePanel
                :status="tts"
                :voice="settings.tts_voice"
                :auto="settings.tts_auto"
                :volume="settings.tts_volume"
                :character-voice="characterVoice"
                :clone-model="tts.clone_model"
                :ui-language="settings.ui_language"
                :tts-language="settings.tts_language"
                @change="$emit('change', $event)"
              />
            </div>
          </section>

          <!-- ==================================================== art -->
          <section v-else-if="activeTab === 'art'" class="tab-pane">
            <div class="pane-head">
              <h3>绘卷与生成</h3>
              <p>管理自动绘图，并快速进入 CG、立绘和背景画廊。</p>
            </div>

            <div class="setting-card">
              <div class="toggle-row">
                <div>
                  <h4>自动绘图</h4>
                  <p class="card-sub">
                    首次进入场景或表情时现场生成并永久缓存；关闭后只显示渐变占位
                  </p>
                </div>
                <button
                  class="switch"
                  :class="{ on: drawAvailable && settings.autodraw }"
                  :disabled="!drawAvailable"
                  @click="toggle('autodraw')"
                >
                  <span>{{ !drawAvailable ? "不可用" : settings.autodraw ? "开启" : "关闭" }}</span>
                </button>
              </div>
              <div class="status-banner" :class="{ ok: drawAvailable, bad: !drawAvailable }">
                <span class="dot"></span>
                <span v-if="drawAvailable">绘图模型：{{ drawModel || "跟随配置" }}</span>
                <span v-else>{{ drawError || "未配置图片接口（config.yaml → autodraw）" }}</span>
              </div>
            </div>

            <div class="setting-card">
              <div class="card-title-row">
                <div>
                  <h4>绘卷回廊</h4>
                  <p class="card-sub">CG、立绘与背景各自独立成册，可预览、下载与删除</p>
                </div>
                <button class="btn primary small" @click="openGallery">打开画廊</button>
              </div>
              <div class="gallery-stats">
                <div class="stat">
                  <span class="stat-num">{{ galleryCounts?.cg ?? 0 }}</span>
                  <span class="stat-label">CG 插画</span>
                </div>
                <div class="stat">
                  <span class="stat-num">{{ galleryCounts?.sprite ?? 0 }}</span>
                  <span class="stat-label">角色立绘</span>
                </div>
                <div class="stat">
                  <span class="stat-num">{{ galleryCounts?.bg ?? 0 }}</span>
                  <span class="stat-label">背景场景</span>
                </div>
                <div class="stat accent">
                  <span class="stat-num">{{ galleryCounts?.all ?? 0 }}</span>
                  <span class="stat-label">总计</span>
                </div>
              </div>
            </div>

            <div class="setting-card info-card">
              <h4>文件位置</h4>
              <p class="note">
                生成图保存在项目目录 <code>data/generated/</code>，存档在
                <code>data/saves/</code>，语音缓存在 <code>data/tts/</code>。
                删除画廊图片不会影响存档，存档使用的图片会固定保存在 <code>pinned/</code> 中。
              </p>
            </div>
          </section>
        </main>
      </div>

      <footer class="settings-foot">
        <button class="btn ghost small reset-btn" :class="{ armed: resetAsk }" @click="askReset">
          {{ resetAsk ? "再点一次确认重置全部设置" : "恢复默认设置" }}
        </button>
        <span class="foot-note">Esc 关闭面板 · 设置保存在本地 data/settings.json</span>
      </footer>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import VoicePanel from "./VoicePanel.vue";
import { audio } from "@/composables/useAudio";
import type { BootSettings, GalleryCounts, TTSStatus } from "@/types";

type TabKey = "sound" | "text" | "display" | "voice" | "art";

const props = defineProps<{
  settings: BootSettings;
  audioMode: string;
  packNote?: string;
  drawAvailable: boolean;
  drawModel?: string;
  drawError?: string;
  tts: TTSStatus;
  characterVoice?: string;
  galleryCounts?: GalleryCounts;
}>();

const emit = defineEmits<{
  close: [];
  change: [patch: Record<string, unknown>];
  reset: [];
  "open-gallery": [];
}>();

const tabs: { key: TabKey; label: string; desc: string; icon: string }[] = [
  { key: "sound", label: "声音", desc: "音乐与音效", icon: "♪" },
  { key: "text", label: "文字", desc: "节奏与排版", icon: "✎" },
  { key: "display", label: "画面", desc: "主题与显示", icon: "◈" },
  { key: "voice", label: "语音", desc: "音色与朗读", icon: "◉" },
  { key: "art", label: "绘卷", desc: "绘图与画廊", icon: "❖" },
];

const themes = [
  { key: "sakura", label: "樱粉", sakura: "#ffb7d1", gold: "#f0d19a", deep: "#ff7ba8" },
  { key: "gold", label: "金茶", sakura: "#f4d7a1", gold: "#fff0cf", deep: "#e2b466" },
  { key: "violet", label: "藤紫", sakura: "#cdb9ff", gold: "#eee3ff", deep: "#a487ff" },
  { key: "mint", label: "薄荷", sakura: "#aef0d6", gold: "#e9fff6", deep: "#62d6ad" },
] as const;

const soundTests = [
  { key: "click", label: "点击", icon: "✦" },
  { key: "select", label: "选择", icon: "❖" },
  { key: "page", label: "翻页", icon: "▤" },
  { key: "bell", label: "铃音", icon: "❀" },
];

const shortcuts = [
  { keys: "空格 / 回车", action: "推进对话" },
  { keys: "L", action: "对话记录" },
  { keys: "S", action: "存档面板" },
  { keys: "A", action: "自动播放" },
  { keys: "M", action: "静音切换" },
  { keys: "H / 右键", action: "隐藏界面" },
  { keys: "Esc", action: "关闭面板" },
  { keys: "1 ~ 9", action: "快速选择选项" },
];

const activeTab = ref<TabKey>("sound");
const resetAsk = ref(false);
const saving = ref(false);
const isFullscreen = ref(false);
const muted = computed(() => audio.state.muted);
const textSize = computed(() => Number(props.settings.text_size ?? 18));
const dialogOpacity = computed(() => Number(props.settings.dialog_opacity ?? 0.92));

let resetTimer = 0;
let saveTimer = 0;
let fullscreenListener = () => {
  isFullscreen.value = Boolean(document.fullscreenElement);
};

watch(
  () => props.settings,
  () => {
    saving.value = true;
    window.clearTimeout(saveTimer);
    saveTimer = window.setTimeout(() => {
      saving.value = false;
    }, 480);
  },
  { deep: true }
);

function switchTab(key: TabKey) {
  activeTab.value = key;
  resetAsk.value = false;
  audio.playCue("click", { volume: 0.45 });
}

function pct(value: number, min: number, max: number): number {
  const span = max - min || 1;
  return Math.max(0, Math.min(100, ((Number(value) - min) / span) * 100));
}

function fillStyle(value: number, min: number, max: number) {
  return { "--pct": `${pct(value, min, max)}%` };
}

function onVolume(key: "bgm_volume" | "sfx_volume", event: Event) {
  const value = Number((event.target as HTMLInputElement).value);
  audio.setVolumes(
    key === "bgm_volume" ? value : props.settings.bgm_volume,
    key === "sfx_volume" ? value : props.settings.sfx_volume
  );
  emit("change", { [key]: value });
  if (key === "sfx_volume") audio.playCue("hover", { volume: 0.8 });
}

function onNumber(key: "text_speed" | "auto_delay" | "text_page_lines" | "text_size" | "dialog_opacity", event: Event) {
  const value = Number((event.target as HTMLInputElement).value);
  emit("change", { [key]: value });
  if (key !== "text_speed" && key !== "auto_delay") audio.playCue("click", { volume: 0.4 });
}

function toggle(key: "show_affection" | "fullscreen_hint" | "reduced_motion" | "autodraw") {
  if (key === "autodraw" && !props.drawAvailable) return;
  emit("change", { [key]: !props.settings[key] });
  audio.playCue("click");
}

function chooseTheme(theme: string) {
  emit("change", { theme });
  audio.playCue("select", { volume: 0.5 });
}

function toggleMute() {
  audio.toggleMute();
  audio.playCue("click");
}

function tryCue(cue: string) {
  audio.playCue(cue, { volume: 0.9 });
}

function toggleFullscreen() {
  if (!document.fullscreenElement) {
    void document.documentElement.requestFullscreen?.().catch(() => undefined);
  } else {
    void document.exitFullscreen?.().catch(() => undefined);
  }
  audio.playCue("click");
}

function openGallery() {
  emit("open-gallery");
  audio.playCue("page");
}

function askReset() {
  if (!resetAsk.value) {
    resetAsk.value = true;
    window.clearTimeout(resetTimer);
    resetTimer = window.setTimeout(() => {
      resetAsk.value = false;
    }, 3600);
    audio.playCue("click");
    return;
  }
  resetAsk.value = false;
  window.clearTimeout(resetTimer);
  emit("reset");
  audio.playCue("confirm");
}

function onKey(event: KeyboardEvent) {
  if (event.key === "Escape") {
    const target = event.target as HTMLElement | null;
    if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA") && target.tagName === "TEXTAREA") return;
    emit("close");
  }
}

onMounted(() => {
  window.addEventListener("keydown", onKey);
  window.addEventListener("fullscreenchange", fullscreenListener);
  fullscreenListener();
});
onUnmounted(() => {
  window.removeEventListener("keydown", onKey);
  window.removeEventListener("fullscreenchange", fullscreenListener);
  window.clearTimeout(resetTimer);
  window.clearTimeout(saveTimer);
});
</script>

<style scoped>
.settings-shell {
  width: min(1020px, 95vw);
  height: min(760px, 90vh);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  padding: 0;
  background:
    radial-gradient(circle at 100% 0%, rgba(255, 183, 209, 0.1), transparent 36%),
    linear-gradient(155deg, rgba(12, 17, 32, 0.96), rgba(6, 9, 18, 0.98));
}

.settings-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding: 22px 26px 16px;
  border-bottom: 1px solid rgba(240, 209, 154, 0.14);
}

.eyebrow {
  display: block;
  margin-bottom: 5px;
  font-size: 9.5px;
  letter-spacing: 0.34em;
  color: var(--gold);
  opacity: 0.72;
}

h2 {
  margin: 0;
  font-family: var(--serif);
  font-size: 22px;
  font-weight: 500;
  letter-spacing: 0.22em;
  color: var(--gold);
}

.head-title .hint {
  margin: 6px 0 0;
}

.head-right {
  display: flex;
  align-items: center;
  gap: 10px;
}

.save-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 5px 11px;
  border-radius: 999px;
  border: 1px solid rgba(160, 235, 190, 0.24);
  background: rgba(160, 235, 190, 0.07);
  font-size: 10.5px;
  letter-spacing: 0.08em;
  color: rgba(180, 240, 205, 0.82);
}

.save-pill i {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: rgba(160, 235, 190, 0.9);
}

.save-pill.pulse {
  border-color: rgba(255, 183, 209, 0.35);
  background: rgba(255, 183, 209, 0.1);
  color: var(--sakura);
}

.save-pill.pulse i {
  background: var(--sakura);
  animation: blink 0.9s ease-in-out infinite;
}

@keyframes blink {
  50% {
    opacity: 0.3;
  }
}

.settings-body {
  flex: 1;
  min-height: 0;
  display: flex;
}

.settings-nav {
  width: 208px;
  flex-shrink: 0;
  padding: 16px 12px;
  border-right: 1px solid rgba(255, 255, 255, 0.06);
  display: flex;
  flex-direction: column;
  gap: 6px;
  background: rgba(4, 7, 14, 0.28);
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 11px 11px;
  border-radius: 12px;
  text-align: left;
  color: rgba(247, 241, 232, 0.58);
  transition: all 0.18s ease;
}

.nav-item:hover {
  color: var(--cream);
  background: rgba(255, 255, 255, 0.04);
}

.nav-item.active {
  color: #fff;
  background: linear-gradient(120deg, rgba(255, 123, 168, 0.2), rgba(240, 209, 154, 0.08));
  box-shadow: inset 0 0 0 1px rgba(255, 183, 209, 0.26);
}

.nav-item.active::before {
  content: "";
  position: absolute;
  left: 0;
  top: 22%;
  bottom: 22%;
  width: 2px;
  border-radius: 99px;
  background: var(--sakura);
  box-shadow: 0 0 10px var(--sakura);
}

.nav-icon {
  width: 28px;
  height: 28px;
  border-radius: 9px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  font-size: 13px;
  background: rgba(255, 255, 255, 0.05);
  color: var(--gold);
}

.nav-item.active .nav-icon {
  background: rgba(255, 183, 209, 0.16);
  color: var(--sakura);
}

.nav-text {
  flex: 1;
  min-width: 0;
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-text strong {
  font-size: 12.5px;
  font-weight: 500;
  letter-spacing: 0.1em;
}

.nav-text small {
  font-size: 10px;
  color: var(--faint);
  letter-spacing: 0.03em;
}

.nav-arrow {
  font-size: 14px;
  opacity: 0;
  transition: opacity 0.18s ease;
}

.nav-item.active .nav-arrow {
  opacity: 0.8;
}

.settings-content {
  flex: 1;
  min-width: 0;
  padding: 20px 26px 24px;
}

.tab-pane {
  display: flex;
  flex-direction: column;
  gap: 14px;
  animation: pane-in 0.26s ease both;
}

@keyframes pane-in {
  from {
    opacity: 0;
    transform: translateY(6px);
  }
}

.pane-head h3 {
  margin: 0;
  font-family: var(--serif);
  font-size: 17px;
  font-weight: 500;
  letter-spacing: 0.14em;
  color: var(--cream);
}

.pane-head p {
  margin: 5px 0 0;
  font-size: 11.5px;
  color: var(--faint);
}

.setting-card {
  padding: 16px 17px;
  border-radius: 15px;
  border: 1px solid rgba(240, 209, 154, 0.13);
  background: rgba(255, 255, 255, 0.028);
}

.setting-card.info-card {
  background: rgba(4, 7, 14, 0.3);
}

.setting-card h4 {
  margin: 0 0 4px;
  font-size: 12.5px;
  font-weight: 500;
  letter-spacing: 0.08em;
  color: rgba(247, 241, 232, 0.9);
}

.card-sub {
  margin: 0 0 10px;
  font-size: 10.5px;
  color: var(--faint);
  line-height: 1.6;
}

.card-title-row,
.toggle-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
}

.toggle-row + .toggle-row {
  margin-top: 14px;
  padding-top: 14px;
  border-top: 1px solid rgba(255, 255, 255, 0.05);
}

.toggle-row .card-sub {
  margin-bottom: 0;
}

.slider-row {
  display: grid;
  grid-template-columns: 104px 1fr auto;
  align-items: center;
  gap: 14px;
  min-height: 40px;
  font-size: 12px;
  color: rgba(247, 241, 232, 0.76);
}

.slider-row label {
  color: var(--faint);
  letter-spacing: 0.06em;
}

.slider-row .val {
  min-width: 68px;
  text-align: right;
  font-size: 11px;
  color: var(--gold);
  font-variant-numeric: tabular-nums;
}

input[type="range"] {
  appearance: none;
  -webkit-appearance: none;
  width: 100%;
  height: 4px;
  border-radius: 99px;
  background: linear-gradient(
    90deg,
    var(--sakura) 0 var(--pct, 50%),
    rgba(247, 241, 232, 0.14) var(--pct, 50%) 100%
  );
  outline: none;
}

input[type="range"]::-webkit-slider-thumb {
  appearance: none;
  -webkit-appearance: none;
  width: 15px;
  height: 15px;
  border-radius: 50%;
  background: var(--sakura);
  border: 2px solid rgba(15, 10, 22, 0.9);
  box-shadow: 0 0 12px rgba(255, 183, 209, 0.55);
  cursor: pointer;
  transition: transform 0.14s ease;
}

input[type="range"]::-webkit-slider-thumb:hover {
  transform: scale(1.15);
}

input[type="range"]::-moz-range-thumb {
  width: 13px;
  height: 13px;
  border-radius: 50%;
  background: var(--sakura);
  border: 2px solid rgba(15, 10, 22, 0.9);
  cursor: pointer;
}

.option-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  min-height: 42px;
  font-size: 12px;
  color: var(--faint);
  letter-spacing: 0.06em;
}

.segment {
  display: flex;
  gap: 4px;
  padding: 3px;
  border-radius: 10px;
  border: 1px solid rgba(247, 241, 232, 0.12);
  background: rgba(4, 7, 14, 0.5);
}

.segment button {
  padding: 5px 12px;
  border-radius: 8px;
  font-size: 11px;
  color: var(--faint);
  transition: all 0.16s ease;
}

.segment button.on {
  background: rgba(255, 183, 209, 0.18);
  color: #fff;
}

.switch {
  display: inline-flex;
  align-items: center;
  padding: 6px 14px;
  border-radius: 999px;
  border: 1px solid rgba(247, 241, 232, 0.16);
  background: rgba(4, 7, 14, 0.5);
  color: var(--faint);
  font-size: 11px;
  letter-spacing: 0.06em;
  transition: all 0.18s ease;
  white-space: nowrap;
}

.switch.on {
  color: #2a1020;
  border-color: transparent;
  background: linear-gradient(120deg, rgba(255, 123, 168, 0.9), rgba(255, 183, 209, 0.78));
  box-shadow: 0 6px 18px rgba(255, 123, 168, 0.24);
  font-weight: 600;
}

.switch:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 8px;
}

.test-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 13px;
  border-radius: 999px;
  border: 1px solid rgba(240, 209, 154, 0.2);
  background: rgba(4, 7, 14, 0.42);
  color: rgba(247, 241, 232, 0.78);
  font-size: 11.5px;
  transition: all 0.16s ease;
}

.test-chip:hover {
  border-color: rgba(255, 183, 209, 0.55);
  background: rgba(255, 183, 209, 0.12);
  transform: translateY(-1px);
}

.info-row {
  display: flex;
  justify-content: space-between;
  gap: 16px;
  padding: 4px 0;
  font-size: 11.5px;
}

.info-label {
  color: var(--faint);
}

.info-value {
  color: var(--gold);
  text-align: right;
}

.note {
  margin: 9px 0 0;
  font-size: 10.5px;
  line-height: 1.75;
  color: var(--faint);
}

.note code {
  padding: 1px 5px;
  border-radius: 5px;
  background: rgba(255, 255, 255, 0.07);
  color: var(--gold);
  font-size: 10px;
}

.text-preview {
  margin-top: 8px;
  padding: 14px 16px;
  border-radius: 12px;
  border: 1px dashed rgba(240, 209, 154, 0.22);
  background: rgba(4, 7, 14, 0.36);
  line-height: 1.8;
}

.preview-name {
  display: block;
  margin-bottom: 4px;
  font-family: var(--serif);
  font-size: 12px;
  letter-spacing: 0.18em;
  color: var(--gold);
}

.text-preview p {
  margin: 0;
  font-family: var(--serif);
  color: rgba(247, 241, 232, 0.86);
}

.theme-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 10px;
  margin-top: 8px;
}

.theme-swatch {
  position: relative;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 7px;
  padding: 12px 8px 10px;
  border-radius: 12px;
  border: 1px solid rgba(247, 241, 232, 0.12);
  background: rgba(4, 7, 14, 0.4);
  transition: all 0.18s ease;
}

.theme-swatch:hover {
  transform: translateY(-2px);
  border-color: rgba(255, 183, 209, 0.4);
}

.theme-swatch.active {
  border-color: rgba(255, 183, 209, 0.65);
  background: rgba(255, 183, 209, 0.09);
  box-shadow: 0 8px 22px rgba(0, 0, 0, 0.28);
}

.swatch-dots {
  display: flex;
  align-items: center;
}

.swatch-dots i {
  width: 16px;
  height: 16px;
  border-radius: 50%;
  border: 1px solid rgba(0, 0, 0, 0.25);
  margin-left: -4px;
}

.swatch-dots i:first-child {
  margin-left: 0;
}

.swatch-name {
  font-size: 11px;
  letter-spacing: 0.08em;
  color: var(--mist);
}

.swatch-check {
  position: absolute;
  top: 6px;
  right: 7px;
  font-size: 10px;
  color: var(--sakura);
}

.dialog-preview {
  margin-top: 8px;
  padding: 15px 18px;
  border-radius: 14px;
  border: 1px solid rgba(240, 209, 154, 0.26);
  background: linear-gradient(
    180deg,
    rgba(13, 18, 34, var(--demo-opacity, 0.92)),
    rgba(8, 12, 24, var(--demo-opacity, 0.94))
  );
  border-color: rgba(240, 209, 154, calc(0.26 + (1 - var(--demo-opacity, 0.92)) * 0.3));
}

.demo-name {
  display: block;
  margin-bottom: 6px;
  font-family: var(--serif);
  font-size: 12px;
  letter-spacing: 0.16em;
  color: var(--gold);
}

.dialog-preview p {
  margin: 0;
  font-family: var(--serif);
  font-size: var(--demo-size, 18px);
  line-height: 1.8;
  color: rgba(247, 241, 232, 0.9);
}

.shortcut-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 8px 18px;
  margin-top: 8px;
}

.shortcut-grid div {
  display: flex;
  align-items: center;
  gap: 10px;
  font-size: 11px;
  color: var(--faint);
}

kbd {
  min-width: 66px;
  padding: 3px 7px;
  border-radius: 6px;
  border: 1px solid rgba(247, 241, 232, 0.16);
  background: rgba(4, 7, 14, 0.5);
  color: var(--gold);
  font-family: inherit;
  font-size: 10px;
  text-align: center;
}

.voice-embed {
  padding: 0 16px;
}

:deep(.voice-embed section) {
  padding: 14px 0;
}

.status-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 9px 12px;
  border-radius: 10px;
  font-size: 11px;
  line-height: 1.5;
  border: 1px solid rgba(247, 241, 232, 0.1);
  background: rgba(4, 7, 14, 0.36);
  color: var(--faint);
}

.status-banner .dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  flex-shrink: 0;
  background: rgba(247, 241, 232, 0.35);
}

.status-banner.ok {
  border-color: rgba(160, 235, 190, 0.22);
  color: rgba(185, 240, 210, 0.85);
}

.status-banner.ok .dot {
  background: rgba(160, 235, 190, 0.9);
  box-shadow: 0 0 8px rgba(160, 235, 190, 0.6);
}

.status-banner.bad {
  border-color: rgba(255, 140, 120, 0.24);
  color: rgba(255, 185, 170, 0.85);
}

.status-banner.bad .dot {
  background: rgba(255, 140, 120, 0.9);
}

.gallery-stats {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 8px;
  margin-top: 12px;
}

.stat {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 11px 6px;
  border-radius: 11px;
  border: 1px solid rgba(240, 209, 154, 0.15);
  background: rgba(4, 7, 14, 0.36);
}

.stat.accent {
  border-color: rgba(255, 183, 209, 0.3);
  background: rgba(255, 183, 209, 0.08);
}

.stat-num {
  font-family: var(--serif);
  font-size: 20px;
  color: var(--gold);
  font-variant-numeric: tabular-nums;
}

.stat-label {
  font-size: 9.5px;
  letter-spacing: 0.08em;
  color: var(--faint);
}

.settings-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 14px;
  padding: 12px 26px;
  border-top: 1px solid rgba(240, 209, 154, 0.14);
  background: rgba(4, 7, 14, 0.3);
}

.reset-btn.armed {
  border-color: rgba(255, 130, 120, 0.6);
  background: rgba(255, 120, 110, 0.2);
  color: #ffd5cf;
}

.foot-note {
  font-size: 10px;
  color: var(--faint);
  letter-spacing: 0.04em;
}

@media (max-width: 760px) {
  .settings-shell {
    width: 96vw;
    height: 92vh;
  }
  .settings-head {
    padding: 16px 16px 12px;
  }
  .head-title .hint,
  .save-pill {
    display: none;
  }
  .settings-body {
    flex-direction: column;
  }
  .settings-nav {
    width: auto;
    flex-direction: row;
    padding: 8px 10px;
    border-right: none;
    border-bottom: 1px solid rgba(255, 255, 255, 0.06);
    overflow-x: auto;
  }
  .nav-item {
    padding: 8px 10px;
    flex-shrink: 0;
  }
  .nav-text small,
  .nav-arrow {
    display: none;
  }
  .settings-content {
    padding: 14px 14px 18px;
  }
  .slider-row {
    grid-template-columns: 82px 1fr auto;
    gap: 8px;
  }
  .slider-row .val {
    min-width: 52px;
  }
  .theme-grid,
  .gallery-stats {
    grid-template-columns: repeat(2, 1fr);
  }
  .shortcut-grid {
    grid-template-columns: 1fr;
  }
  .settings-foot {
    padding: 10px 14px;
  }
  .foot-note {
    display: none;
  }
}
</style>
