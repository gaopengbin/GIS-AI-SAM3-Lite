<template>
  <div 
    class="resizable-panel"
    :class="[`panel-${side}`, { collapsed: isCollapsed }]"
    :style="panelStyle"
  >
    <!-- 收缩按钮 -->
    <div 
      class="collapse-btn"
      @click="toggleCollapse"
      :title="isCollapsed ? '展开面板' : '收起面板'"
    >
      <el-icon :size="12">
        <component :is="collapseIcon" />
      </el-icon>
    </div>

    <!-- 拖拽调整宽度的把手 -->
    <div 
      v-if="!isCollapsed"
      class="resize-handle"
      @mousedown.prevent="startResize"
    >
      <div class="handle-line"></div>
    </div>

    <!-- 面板内容 -->
    <div class="panel-content" v-show="!isCollapsed">
      <slot></slot>
    </div>

    <!-- 收缩状态下的标签 -->
    <div v-if="isCollapsed" class="collapsed-label" @click="toggleCollapse">
      <span>{{ title }}</span>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { DArrowLeft, DArrowRight } from '@element-plus/icons-vue'

const props = defineProps({
  side: { type: String, default: 'left', validator: v => ['left', 'right'].includes(v) },
  title: { type: String, default: '' },
  defaultWidth: { type: Number, default: 320 },
  minWidth: { type: Number, default: 200 },
  maxWidth: { type: Number, default: 500 },
  collapsed: { type: Boolean, default: false }
})

const emit = defineEmits(['update:collapsed', 'resize'])

const isCollapsed = ref(props.collapsed)
const currentWidth = ref(props.defaultWidth)
const isResizing = ref(false)
const startX = ref(0)
const startWidth = ref(0)

const panelStyle = computed(() => ({
  width: isCollapsed.value ? '40px' : `${currentWidth.value}px`,
  transition: isResizing.value ? 'none' : undefined
}))

const collapseIcon = computed(() => {
  if (props.side === 'left') {
    return isCollapsed.value ? DArrowRight : DArrowLeft
  } else {
    return isCollapsed.value ? DArrowLeft : DArrowRight
  }
})

const toggleCollapse = () => {
  isCollapsed.value = !isCollapsed.value
  emit('update:collapsed', isCollapsed.value)
}

const startResize = (e) => {
  isResizing.value = true
  startX.value = e.clientX
  startWidth.value = currentWidth.value
  document.addEventListener('mousemove', onResize)
  document.addEventListener('mouseup', stopResize)
  document.body.style.cursor = 'col-resize'
  document.body.style.userSelect = 'none'
}

const onResize = (e) => {
  if (!isResizing.value) return
  
  let delta = e.clientX - startX.value
  if (props.side === 'right') {
    delta = -delta
  }
  
  let newWidth = startWidth.value + delta
  newWidth = Math.max(props.minWidth, Math.min(props.maxWidth, newWidth))
  currentWidth.value = newWidth
  emit('resize', newWidth)
}

const stopResize = () => {
  isResizing.value = false
  document.removeEventListener('mousemove', onResize)
  document.removeEventListener('mouseup', stopResize)
  document.body.style.cursor = ''
  document.body.style.userSelect = ''
}

onUnmounted(() => {
  document.removeEventListener('mousemove', onResize)
  document.removeEventListener('mouseup', stopResize)
})
</script>

<style scoped>
.resizable-panel {
  position: relative;
  display: flex;
  flex-shrink: 0;
  transition: width 0.25s ease;
  overflow: visible;
}

.resizable-panel.collapsed {
  transition: width 0.2s ease;
}

.panel-left {
  border-right: 1px solid rgba(139, 92, 246, 0.2);
}

.panel-right {
  border-left: 1px solid rgba(139, 92, 246, 0.3);
}

.panel-content {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  width: 100%;
}

/* 拖拽把手 */
.resize-handle {
  position: absolute;
  top: 0;
  bottom: 0;
  width: 8px;
  cursor: col-resize;
  z-index: 100;
  display: flex;
  align-items: center;
  justify-content: center;
  background: transparent;
}

.resize-handle:hover,
.resize-handle:active {
  background: rgba(139, 92, 246, 0.15);
}

.resize-handle:hover .handle-line,
.resize-handle:active .handle-line {
  background: #8b5cf6;
  width: 4px;
  height: 80px;
  box-shadow: 0 0 8px rgba(139, 92, 246, 0.5);
}

.handle-line {
  width: 3px;
  height: 50px;
  background: rgba(139, 92, 246, 0.5);
  border-radius: 2px;
  transition: all 0.15s ease;
}

/* 左侧面板的拖拽把手在右边缘 */
.panel-left .resize-handle {
  right: -4px;
}

/* 右侧面板的拖拽把手在左边缘 */
.panel-right .resize-handle {
  left: -4px;
}

/* 收缩按钮 */
.collapse-btn {
  position: absolute;
  top: 50%;
  transform: translateY(-50%);
  width: 16px;
  height: 56px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(30, 41, 59, 0.95);
  border: 1px solid rgba(139, 92, 246, 0.3);
  cursor: pointer;
  z-index: 101;
  transition: all 0.2s ease;
  color: #94a3b8;
}

.collapse-btn:hover {
  background: rgba(139, 92, 246, 0.3);
  color: #c4b5fd;
  border-color: rgba(139, 92, 246, 0.6);
}

/* 左侧面板的收缩按钮在右边 */
.panel-left .collapse-btn {
  right: -16px;
  border-radius: 0 6px 6px 0;
  border-left: none;
}

/* 右侧面板的收缩按钮在左边 */
.panel-right .collapse-btn {
  left: -16px;
  border-radius: 6px 0 0 6px;
  border-right: none;
}

/* 收缩状态下的标签 */
.collapsed-label {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%) rotate(-90deg);
  white-space: nowrap;
  color: #94a3b8;
  font-size: 12px;
  font-weight: 500;
  cursor: pointer;
  user-select: none;
  letter-spacing: 1px;
}

.collapsed-label:hover {
  color: #c4b5fd;
}

/* 收缩状态下的背景 */
.resizable-panel.collapsed {
  background: rgba(30, 41, 59, 0.8);
}
</style>
