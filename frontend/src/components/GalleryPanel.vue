<template>
  <div class="overlay" @click.self="$emit('close')">
    <div class="panel gallery-panel">
      <header class="gallery-head">
        <div class="title-block">
          <span class="eyebrow">ILLUSTRATION ARCHIVE</span>
          <h2>绘卷回廊</h2>
          <p class="hint">CG、立绘与背景分门别类收藏 · 共 {{ items.length }} 张</p>
        </div>
        <div class="head-actions">
          <button class="icon-btn" title="刷新画廊" :disabled="loading" @click="load">
            <span :class="{ spin: loading }">↻</span>
          </button>
          <button class="btn ghost small" @click="$emit('close')">关闭</button>
        </div>
      </header>

      <nav class="kind-tabs" role="tablist">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          class="kind-tab"
          :class="{ active: activeKind === tab.key }"
          role="tab"
          :aria-selected="activeKind === tab.key"
          @click="selectKind(tab.key)"
        >
          <span class="tab-icon">{{ tab.icon }}</span>
          <span class="tab-label">{{ tab.label }}</span>
          <span class="tab-count">{{ counts[tab.key] ?? 0 }}</span>
        </button>
      </nav>

      <div class="gallery-toolbar">
        <label class="search-box">
          <span>⌕</span>
          <input
            v-model="query"
            type="search"
            placeholder="搜索文件名 / 提示词 / 角色…"
            aria-label="搜索画廊"
          />
          <button v-if="query" class="clear" title="清空" @click="query = ''">×</button>
        </label>
        <select v-model="sortOrder" class="mini-select" aria-label="排序方式">
          <option value="newest">最新生成</option>
          <option value="oldest">最早生成</option>
          <option value="name">按名称</option>
          <option value="size">按体积</option>
        </select>
        <div class="density-toggle" role="group" aria-label="网格密度">
          <button :class="{ on: density === 'cozy' }" title="舒适视图" @click="density = 'cozy'">▦</button>
          <button :class="{ on: density === 'compact' }" title="紧凑视图" @click="density = 'compact'">▤</button>
        </div>
      </div>

      <p v-if="error" class="banner bad">
        {{ error }}
        <button class="link" @click="load">重试</button>
      </p>

      <div v-if="loading && !items.length" class="skeleton-grid" aria-hidden="true">
        <div v-for="n in 8" :key="n" class="skeleton"></div>
      </div>

      <div v-else-if="filtered.length" class="grid scroll" :class="[density, activeKind]" @scroll="onScroll">
        <article
          v-for="(item, index) in filtered"
          :key="item.name"
          class="card"
          :class="`kind-${item.kind}`"
          @click="openAt(index)"
        >
          <div class="frame" :class="{ checker: item.kind === 'sprite' }">
            <img :src="item.url" :alt="item.name" loading="lazy" decoding="async" />
            <span class="kind-badge">{{ kindLabel(item.kind) }}</span>
            <div class="card-actions" @click.stop>
              <button title="查看大图" @click="openAt(index)">⤢</button>
              <a :href="item.url" :download="item.name" title="下载原图">⇩</a>
              <button title="删除这张图" class="danger" @click="removeItem(item)">✕</button>
            </div>
          </div>
          <div class="card-meta">
            <span class="meta-name" :title="item.name">{{ displayName(item) }}</span>
            <span class="meta-sub">{{ formatDate(item.mtime) }} · {{ formatSize(item.size) }}</span>
          </div>
        </article>
      </div>

      <div v-else class="empty-state">
        <div class="empty-icon">{{ activeKind === "sprite" ? "👤" : activeKind === "cg" ? "🖼" : activeKind === "bg" ? "🌄" : "🌸" }}</div>
        <h3>{{ query ? "没有匹配的图片" : emptyTitle }}</h3>
        <p>{{ query ? "换个关键词试试，或清空搜索框。" : emptyHint }}</p>
        <button v-if="query" class="btn ghost small" @click="query = ''">清空搜索</button>
      </div>

      <footer class="gallery-foot">
        <span>显示 {{ filtered.length }} / {{ items.length }} 张</span>
        <span class="hint">点击缩略图查看大图 · 支持 ← → 切换 · Esc 关闭</span>
      </footer>
    </div>

    <transition name="fade">
      <div v-if="preview" class="lightbox" @click.self="closePreview">
        <button class="lb-close" title="关闭 (Esc)" @click="closePreview">✕</button>
        <button v-if="filtered.length > 1" class="lb-nav prev" title="上一张 (←)" @click.stop="step(-1)">‹</button>
        <button v-if="filtered.length > 1" class="lb-nav next" title="下一张 (→)" @click.stop="step(1)">›</button>

        <div class="lb-stage" :class="{ checker: preview.kind === 'sprite' }">
          <img :src="preview.url" :alt="preview.name" />
        </div>

        <aside class="lb-info">
          <div class="lb-top">
            <span class="kind-badge large">{{ kindLabel(preview.kind) }}</span>
            <span class="lb-index">{{ selectedIndex + 1 }} / {{ filtered.length }}</span>
          </div>
          <h3>{{ displayName(preview) }}</h3>
          <p class="lb-file">{{ preview.name }}</p>
          <dl class="lb-facts">
            <div><dt>尺寸体积</dt><dd>{{ formatSize(preview.size) }}</dd></div>
            <div><dt>生成时间</dt><dd>{{ formatDate(preview.mtime, true) }}</dd></div>
            <div v-if="preview.story_id"><dt>所属剧本</dt><dd>{{ preview.story_id }}</dd></div>
            <div v-if="preview.character"><dt>角色</dt><dd>{{ preview.character }}</dd></div>
          </dl>
          <div class="lb-prompt">
            <span class="lb-prompt-label">生成提示词</span>
            <p v-if="preview.prompt">{{ preview.prompt }}</p>
            <p v-else class="faint">这张图生成于旧版本或没有记录提示词。</p>
          </div>
          <div class="lb-actions">
            <a class="btn primary small" :href="preview.url" :download="preview.name">下载原图</a>
            <button
              class="btn ghost small danger-btn"
              :class="{ armed: confirmDelete }"
              @click="deletePreview"
            >
              {{ confirmDelete ? "再点一次确认删除" : "删除图片" }}
            </button>
          </div>
          <p v-if="deleteError" class="lb-error">{{ deleteError }}</p>
        </aside>
      </div>
    </transition>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch } from "vue";
import { api } from "@/api";
import { audio } from "@/composables/useAudio";
import type { GalleryItem } from "@/types";

type KindKey = "all" | "cg" | "sprite" | "bg";

const props = defineProps<{ initialItems?: GalleryItem[] }>();
const emit = defineEmits<{
  close: [];
  updated: [items: GalleryItem[]];
}>();

const items = ref<GalleryItem[]>([...(props.initialItems || [])]);
const loading = ref(false);
const error = ref("");
const activeKind = ref<KindKey>("all");
const query = ref("");
const sortOrder = ref<"newest" | "oldest" | "name" | "size">("newest");
const density = ref<"cozy" | "compact">("cozy");
const selectedIndex = ref(-1);
const confirmDelete = ref(false);
const deleteError = ref("");

const tabs: { key: KindKey; label: string; icon: string }[] = [
  { key: "all", label: "全部", icon: "✦" },
  { key: "cg", label: "CG 插画", icon: "🖼" },
  { key: "sprite", label: "角色立绘", icon: "👤" },
  { key: "bg", label: "背景场景", icon: "🌄" },
];

const KIND_LABELS: Record<string, string> = {
  all: "全部",
  cg: "CG",
  sprite: "立绘",
  bg: "背景",
};

const counts = computed<Record<KindKey, number>>(() => {
  const result: Record<KindKey, number> = {
    all: items.value.length,
    cg: 0,
    sprite: 0,
    bg: 0,
  };
  for (const item of items.value) {
    if (item.kind in result) result[item.kind] += 1;
  }
  return result;
});

const emptyTitle = computed(() => {
  if (activeKind.value === "cg") return "还没有 CG 插画";
  if (activeKind.value === "sprite") return "还没有角色立绘";
  if (activeKind.value === "bg") return "还没有背景场景";
  return "还没有画下任何一幕";
});

const emptyHint = computed(() => {
  if (!items.value.length) return "开始游戏后，自动绘制的每一张图都会收藏到这里喵~";
  return "切换到其他分类看看吧。";
});

const filtered = computed(() => {
  const q = query.value.trim().toLowerCase();
  const list = items.value.filter((item) => {
    if (activeKind.value !== "all" && item.kind !== activeKind.value) return false;
    if (!q) return true;
    return `${item.name} ${item.prompt || ""} ${item.character || ""} ${item.story_id || ""}`
      .toLowerCase()
      .includes(q);
  });
  const sorted = [...list];
  if (sortOrder.value === "newest") sorted.sort((a, b) => b.mtime - a.mtime);
  else if (sortOrder.value === "oldest") sorted.sort((a, b) => a.mtime - b.mtime);
  else if (sortOrder.value === "name") sorted.sort((a, b) => a.name.localeCompare(b.name));
  else if (sortOrder.value === "size") sorted.sort((a, b) => b.size - a.size);
  return sorted;
});

const preview = computed<GalleryItem | null>(() => {
  const index = selectedIndex.value;
  if (index < 0 || index >= filtered.value.length) return null;
  return filtered.value[index];
});

function kindLabel(kind: string): string {
  return KIND_LABELS[kind] || "图片";
}

function displayName(item: GalleryItem): string {
  if (item.prompt) {
    const short = item.prompt.replace(/^.*?[，,]\s*/, "").slice(0, 34);
    return short || item.name;
  }
  return item.name;
}

function formatSize(bytes: number): string {
  if (!Number.isFinite(bytes)) return "";
  if (bytes >= 1024 * 1024) return `${(bytes / 1024 / 1024).toFixed(1)} MB`;
  if (bytes >= 1024) return `${Math.round(bytes / 1024)} KB`;
  return `${bytes} B`;
}

function formatDate(value: number, full = false): string {
  if (!value) return "";
  const date = new Date(value * 1000);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (n: number) => String(n).padStart(2, "0");
  const base = `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
  return full ? `${base} ${pad(date.getHours())}:${pad(date.getMinutes())}` : base;
}

async function load() {
  if (loading.value) return;
  loading.value = true;
  error.value = "";
  try {
    const res = await api.gallery();
    items.value = res.items || [];
    emit("updated", items.value);
    if (selectedIndex.value >= filtered.value.length) selectedIndex.value = -1;
  } catch (err) {
    error.value = `画廊读取失败：${(err as Error).message}`;
  } finally {
    loading.value = false;
  }
}

function selectKind(kind: KindKey) {
  activeKind.value = kind;
  selectedIndex.value = -1;
  audio.playCue("click");
}

function openAt(index: number) {
  selectedIndex.value = index;
  confirmDelete.value = false;
  deleteError.value = "";
  audio.playCue("page", { volume: 0.4 });
}

function closePreview() {
  selectedIndex.value = -1;
  confirmDelete.value = false;
  deleteError.value = "";
}

function step(delta: number) {
  const total = filtered.value.length;
  if (total < 2) return;
  selectedIndex.value = (selectedIndex.value + delta + total) % total;
  confirmDelete.value = false;
  deleteError.value = "";
}

async function removeItem(item: GalleryItem) {
  if (!window.confirm(`确定要删除「${item.name}」吗？\n已保存的存档若是引用这张图，会使用固定的副本。`)) return;
  try {
    const res = await api.deleteGallery(item.name);
    if (!res.ok) throw new Error("文件不存在或无法删除");
    items.value = res.items || items.value.filter((entry) => entry.name !== item.name);
    emit("updated", items.value);
    if (preview.value?.name === item.name) closePreview();
  } catch (err) {
    error.value = `删除失败：${(err as Error).message}`;
  }
}

async function deletePreview() {
  const item = preview.value;
  if (!item) return;
  if (!confirmDelete.value) {
    confirmDelete.value = true;
    return;
  }
  deleteError.value = "";
  const index = selectedIndex.value;
  try {
    const res = await api.deleteGallery(item.name);
    if (!res.ok) throw new Error("文件不存在或无法删除");
    items.value = res.items || items.value.filter((entry) => entry.name !== item.name);
    emit("updated", items.value);
    const total = filtered.value.length;
    if (!total) closePreview();
    else selectedIndex.value = Math.min(index, total - 1);
    confirmDelete.value = false;
    audio.playCue("select");
  } catch (err) {
    deleteError.value = `删除失败：${(err as Error).message}`;
    confirmDelete.value = false;
  }
}

function onKey(event: KeyboardEvent) {
  const target = event.target as HTMLElement | null;
  if (target && (target.tagName === "INPUT" || target.tagName === "TEXTAREA")) {
    if (event.key === "Escape") (target as HTMLInputElement).blur();
    return;
  }
  if (preview.value) {
    if (event.key === "Escape") {
      event.stopPropagation();
      closePreview();
    } else if (event.key === "ArrowLeft") {
      event.preventDefault();
      step(-1);
    } else if (event.key === "ArrowRight") {
      event.preventDefault();
      step(1);
    }
  } else if (event.key === "Escape") {
    emit("close");
  }
}

function onScroll() {
  /* placeholder for future lazy pagination hooks */
}

watch([activeKind, query, sortOrder], () => {
  if (preview.value) closePreview();
});

onMounted(() => {
  window.addEventListener("keydown", onKey);
  void load();
});
onUnmounted(() => window.removeEventListener("keydown", onKey));
</script>

<style scoped>
.overlay {
  z-index: 62;
}

.gallery-panel {
  width: min(1180px, 95vw);
  height: min(880px, 91vh);
  display: flex;
  flex-direction: column;
  padding: 22px 24px 14px;
  overflow: hidden;
  background:
    radial-gradient(circle at 92% -10%, rgba(255, 183, 209, 0.12), transparent 38%),
    linear-gradient(160deg, rgba(12, 17, 32, 0.94), rgba(6, 9, 18, 0.97));
}

.gallery-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 16px;
  padding-bottom: 14px;
}

.eyebrow {
  display: block;
  margin-bottom: 6px;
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

.title-block .hint {
  margin: 6px 0 0;
}

.head-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.icon-btn {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  border: 1px solid rgba(247, 241, 232, 0.16);
  background: rgba(8, 12, 24, 0.5);
  color: var(--mist);
  font-size: 15px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  transition: all 0.18s ease;
}

.icon-btn:hover {
  color: #fff;
  border-color: rgba(255, 183, 209, 0.5);
  background: rgba(255, 183, 209, 0.12);
}

.icon-btn .spin {
  display: inline-block;
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to {
    transform: rotate(360deg);
  }
}

.kind-tabs {
  display: flex;
  gap: 6px;
  padding: 5px;
  border-radius: 15px;
  border: 1px solid rgba(240, 209, 154, 0.16);
  background: rgba(4, 7, 14, 0.46);
  overflow-x: auto;
}

.kind-tab {
  flex: 1;
  min-width: 120px;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 9px 12px;
  border-radius: 11px;
  color: rgba(247, 241, 232, 0.55);
  font-size: 12.5px;
  letter-spacing: 0.06em;
  transition: color 0.18s ease, background 0.18s ease, box-shadow 0.18s ease;
}

.kind-tab:hover {
  color: var(--cream);
  background: rgba(255, 255, 255, 0.045);
}

.kind-tab.active {
  color: #fff7f4;
  background: linear-gradient(120deg, rgba(255, 123, 168, 0.24), rgba(240, 209, 154, 0.14));
  box-shadow: inset 0 0 0 1px rgba(255, 183, 209, 0.32), 0 8px 20px rgba(0, 0, 0, 0.22);
}

.tab-icon {
  font-size: 13px;
  opacity: 0.9;
}

.tab-count {
  min-width: 22px;
  padding: 1px 7px;
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.08);
  font-size: 10.5px;
  font-variant-numeric: tabular-nums;
  color: var(--gold);
}

.kind-tab.active .tab-count {
  background: rgba(255, 183, 209, 0.22);
  color: #fff;
}

.gallery-toolbar {
  display: flex;
  align-items: center;
  gap: 10px;
  margin-top: 12px;
  flex-wrap: wrap;
}

.search-box {
  flex: 1;
  min-width: 190px;
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-radius: 11px;
  border: 1px solid rgba(247, 241, 232, 0.12);
  background: rgba(4, 7, 14, 0.56);
  color: var(--faint);
  transition: border-color 0.18s ease;
}

.search-box:focus-within {
  border-color: rgba(255, 183, 209, 0.48);
}

.search-box input {
  flex: 1;
  min-width: 0;
  border: none;
  outline: none;
  background: transparent;
  color: var(--cream);
  font-size: 12.5px;
}

.search-box .clear {
  color: var(--faint);
  font-size: 15px;
  line-height: 1;
}

.mini-select {
  padding: 8px 10px;
  border-radius: 11px;
  border: 1px solid rgba(247, 241, 232, 0.12);
  background: rgba(4, 7, 14, 0.56);
  color: var(--cream);
  font-size: 12px;
  outline: none;
}

.density-toggle {
  display: flex;
  padding: 3px;
  border-radius: 11px;
  border: 1px solid rgba(247, 241, 232, 0.12);
  background: rgba(4, 7, 14, 0.56);
}

.density-toggle button {
  width: 30px;
  height: 26px;
  border-radius: 8px;
  font-size: 13px;
  color: var(--faint);
}

.density-toggle button.on {
  background: rgba(255, 183, 209, 0.18);
  color: #fff;
}

.banner {
  margin: 10px 0 0;
  padding: 8px 12px;
  border-radius: 10px;
  font-size: 12px;
  background: rgba(255, 140, 120, 0.12);
  border: 1px solid rgba(255, 140, 120, 0.28);
  color: rgba(255, 190, 175, 0.92);
}

.banner .link {
  margin-left: 8px;
  color: var(--sakura);
  text-decoration: underline;
  font-size: 12px;
}

.grid {
  flex: 1;
  min-height: 0;
  margin-top: 14px;
  padding-right: 5px;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  grid-auto-rows: max-content;
  gap: 14px;
  align-content: start;
}

.grid.compact {
  grid-template-columns: repeat(auto-fill, minmax(150px, 1fr));
  gap: 10px;
}

.card {
  display: flex;
  flex-direction: column;
  align-self: start;
  border-radius: 15px;
  border: 1px solid rgba(240, 209, 154, 0.15);
  background: rgba(10, 14, 26, 0.62);
  overflow: hidden;
  cursor: zoom-in;
  transition: transform 0.22s ease, border-color 0.22s ease, box-shadow 0.22s ease;
}

.card:hover {
  transform: translateY(-3px);
  border-color: rgba(255, 183, 209, 0.5);
  box-shadow: 0 18px 36px rgba(0, 0, 0, 0.4);
}

.frame {
  position: relative;
  overflow: hidden;
  background: rgba(8, 11, 20, 0.86);
}

.frame.checker,
.lb-stage.checker {
  background-color: rgba(10, 14, 26, 0.9);
  background-image:
    linear-gradient(45deg, rgba(255, 255, 255, 0.05) 25%, transparent 25%),
    linear-gradient(-45deg, rgba(255, 255, 255, 0.05) 25%, transparent 25%),
    linear-gradient(45deg, transparent 75%, rgba(255, 255, 255, 0.05) 75%),
    linear-gradient(-45deg, transparent 75%, rgba(255, 255, 255, 0.05) 75%);
  background-size: 22px 22px;
  background-position: 0 0, 0 11px, 11px -11px, -11px 0;
}

.kind-cg .frame,
.kind-bg .frame {
  aspect-ratio: 16 / 10;
}

.kind-sprite .frame {
  aspect-ratio: 4 / 3;
}

.grid.sprite .kind-sprite .frame {
  aspect-ratio: 3 / 4;
}

.frame img {
  width: 100%;
  height: 100%;
  object-fit: cover;
  display: block;
  transition: transform 0.4s ease;
}

.kind-sprite .frame img {
  object-fit: contain;
  padding: 6px;
}

.card:hover .frame img {
  transform: scale(1.035);
}

.kind-badge {
  position: absolute;
  top: 9px;
  left: 9px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 10px;
  letter-spacing: 0.12em;
  color: var(--gold);
  background: rgba(4, 7, 14, 0.76);
  border: 1px solid rgba(240, 209, 154, 0.28);
  backdrop-filter: blur(8px);
}

.kind-badge.large {
  position: static;
  font-size: 11px;
  padding: 4px 12px;
  color: var(--sakura);
  border-color: rgba(255, 183, 209, 0.35);
}

.card-actions {
  position: absolute;
  right: 8px;
  bottom: 8px;
  display: flex;
  gap: 5px;
  opacity: 0;
  transform: translateY(4px);
  transition: opacity 0.18s ease, transform 0.18s ease;
}

.card:hover .card-actions {
  opacity: 1;
  transform: none;
}

.card-actions button,
.card-actions a {
  width: 27px;
  height: 27px;
  border-radius: 8px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  background: rgba(5, 8, 16, 0.86);
  border: 1px solid rgba(247, 241, 232, 0.18);
  color: var(--cream);
  font-size: 12px;
  text-decoration: none;
  transition: all 0.16s ease;
}

.card-actions button:hover,
.card-actions a:hover {
  border-color: rgba(255, 183, 209, 0.55);
  background: rgba(255, 183, 209, 0.18);
}

.card-actions .danger:hover {
  border-color: rgba(255, 130, 120, 0.65);
  background: rgba(255, 120, 110, 0.24);
  color: #ffd5cf;
}

.card-meta {
  display: flex;
  flex-direction: column;
  gap: 3px;
  padding: 9px 11px 10px;
}

.meta-name {
  font-size: 11.5px;
  color: rgba(247, 241, 232, 0.86);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.meta-sub {
  font-size: 10px;
  color: var(--faint);
  letter-spacing: 0.04em;
}

.empty-state {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 8px;
  text-align: center;
  color: var(--faint);
  padding: 30px;
}

.empty-icon {
  font-size: 40px;
  opacity: 0.7;
  margin-bottom: 6px;
}

.empty-state h3 {
  margin: 0;
  font-family: var(--serif);
  font-weight: 500;
  font-size: 17px;
  letter-spacing: 0.12em;
  color: rgba(247, 241, 232, 0.78);
}

.empty-state p {
  margin: 0 0 10px;
  font-size: 12px;
}

.skeleton-grid {
  flex: 1;
  margin-top: 14px;
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(210px, 1fr));
  gap: 14px;
  align-content: start;
}

.skeleton {
  aspect-ratio: 16 / 10;
  border-radius: 15px;
  background: linear-gradient(100deg, rgba(255, 255, 255, 0.04) 30%, rgba(255, 255, 255, 0.09) 50%, rgba(255, 255, 255, 0.04) 70%);
  background-size: 220% 100%;
  animation: shimmer 1.4s linear infinite;
}

@keyframes shimmer {
  to {
    background-position: -220% 0;
  }
}

.gallery-foot {
  display: flex;
  justify-content: space-between;
  gap: 12px;
  padding-top: 10px;
  margin-top: 8px;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  font-size: 10.5px;
  color: var(--faint);
  letter-spacing: 0.04em;
}

/* -------------------------------------------------------------- lightbox */
.lightbox {
  position: fixed;
  inset: 0;
  z-index: 90;
  display: flex;
  align-items: stretch;
  justify-content: center;
  gap: 0;
  padding: 3vh 3vw;
  background: rgba(3, 5, 10, 0.93);
  backdrop-filter: blur(14px);
}

.lb-stage {
  flex: 1;
  min-width: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 16px;
  overflow: hidden;
  background: rgba(255, 255, 255, 0.015);
}

.lb-stage.checker {
  border: 1px solid rgba(255, 255, 255, 0.06);
}

.lb-stage img {
  max-width: 100%;
  max-height: 90vh;
  object-fit: contain;
  border-radius: 10px;
  box-shadow: 0 30px 90px rgba(0, 0, 0, 0.7);
}

.lb-info {
  width: 290px;
  flex-shrink: 0;
  margin-left: 16px;
  padding: 20px 18px;
  border-radius: 16px;
  background: rgba(12, 17, 32, 0.86);
  border: 1px solid rgba(240, 209, 154, 0.18);
  display: flex;
  flex-direction: column;
  gap: 10px;
  overflow-y: auto;
}

.lb-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
}

.lb-index {
  font-size: 11px;
  color: var(--faint);
  font-variant-numeric: tabular-nums;
}

.lb-info h3 {
  margin: 4px 0 0;
  font-family: var(--serif);
  font-size: 16px;
  font-weight: 500;
  line-height: 1.5;
  color: var(--cream);
  word-break: break-word;
}

.lb-file {
  margin: 0;
  font-size: 10.5px;
  color: var(--faint);
  word-break: break-all;
}

.lb-facts {
  margin: 4px 0;
  padding: 10px 0;
  border-top: 1px solid rgba(255, 255, 255, 0.06);
  border-bottom: 1px solid rgba(255, 255, 255, 0.06);
  display: grid;
  gap: 7px;
}

.lb-facts div {
  display: flex;
  justify-content: space-between;
  gap: 10px;
  font-size: 11px;
}

.lb-facts dt {
  color: var(--faint);
}

.lb-facts dd {
  margin: 0;
  color: rgba(247, 241, 232, 0.82);
  text-align: right;
  word-break: break-word;
}

.lb-prompt {
  flex: 1;
  min-height: 60px;
}

.lb-prompt-label {
  display: block;
  margin-bottom: 6px;
  font-size: 9.5px;
  letter-spacing: 0.2em;
  color: var(--gold);
  opacity: 0.72;
}

.lb-prompt p {
  margin: 0;
  font-size: 11.5px;
  line-height: 1.75;
  color: rgba(247, 241, 232, 0.74);
  word-break: break-word;
}

.lb-prompt p.faint {
  color: var(--faint);
  font-style: italic;
}

.lb-actions {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin-top: auto;
}

.lb-actions .btn {
  justify-content: center;
  text-decoration: none;
}

.danger-btn.armed {
  border-color: rgba(255, 130, 120, 0.65);
  background: rgba(255, 120, 110, 0.22);
  color: #ffd5cf;
}

.lb-error {
  margin: 0;
  font-size: 11px;
  color: rgba(255, 160, 145, 0.9);
}

.lb-close {
  position: absolute;
  top: 18px;
  right: 22px;
  z-index: 5;
  width: 38px;
  height: 38px;
  border-radius: 50%;
  border: 1px solid rgba(247, 241, 232, 0.2);
  background: rgba(8, 12, 24, 0.72);
  color: var(--cream);
  font-size: 15px;
  transition: all 0.18s ease;
}

.lb-close:hover {
  border-color: rgba(255, 183, 209, 0.55);
  background: rgba(255, 183, 209, 0.18);
}

.lb-nav {
  position: absolute;
  top: 50%;
  z-index: 5;
  width: 42px;
  height: 62px;
  transform: translateY(-50%);
  border-radius: 12px;
  border: 1px solid rgba(247, 241, 232, 0.16);
  background: rgba(8, 12, 24, 0.66);
  color: var(--cream);
  font-size: 28px;
  line-height: 1;
  transition: all 0.18s ease;
}

.lb-nav:hover {
  background: rgba(255, 183, 209, 0.2);
  border-color: rgba(255, 183, 209, 0.5);
}

.lb-nav.prev {
  left: 1.2vw;
}

.lb-nav.next {
  right: 322px;
}

@media (max-width: 820px) {
  .gallery-panel {
    width: 96vw;
    padding: 16px 14px 10px;
  }
  .kind-tab {
    min-width: max-content;
    padding: 8px 10px;
  }
  .grid {
    grid-template-columns: repeat(auto-fill, minmax(140px, 1fr));
    gap: 10px;
  }
  .lightbox {
    padding: 10px;
    flex-direction: column;
  }
  .lb-stage {
    min-height: 52vh;
  }
  .lb-info {
    width: auto;
    margin: 10px 0 0;
    max-height: 34vh;
  }
  .lb-nav {
    top: 34vh;
  }
  .lb-nav.next {
    right: 10px;
  }
  .gallery-foot .hint {
    display: none;
  }
}
</style>
