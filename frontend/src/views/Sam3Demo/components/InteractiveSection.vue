<template>
  <div class="tool-section">
    <div class="section-header">
      <h3>
        <el-icon><Aim /></el-icon>
        交互式分割
      </h3>
      <el-switch 
        :modelValue="interactiveEnabled"
        @update:modelValue="$emit('update:interactiveEnabled', $event)"
        size="small"
        active-text="开"
        inactive-text="关"
      />
    </div>
    
    <template v-if="interactiveEnabled">
      <el-radio-group 
        :modelValue="interactionMode"
        @update:modelValue="$emit('update:interactionMode', $event)"
        class="mode-selector"
      >
        <el-radio-button value="point">
          <el-icon><Aim /></el-icon>
          点击提示
        </el-radio-button>
        <el-radio-button value="box">
          <el-icon><FullScreen /></el-icon>
          框选提示
        </el-radio-button>
      </el-radio-group>

      <!-- 点击模式说明 -->
      <div v-if="interactionMode === 'point'" class="mode-hint">
        <el-icon><InfoFilled /></el-icon>
        <span>左键点击添加前景点，右键添加背景点</span>
      </div>
      
      <!-- 框选模式说明 -->
      <div v-if="interactionMode === 'box'" class="mode-hint">
        <el-icon><InfoFilled /></el-icon>
        <span>在图像上拖拽绘制边界框</span>
      </div>

      <!-- 提示列表 -->
      <div class="prompts-container" v-if="promptPoints.length > 0 || promptBox">
        <div class="prompts-header">
          <span>当前提示</span>
          <el-button size="small" text type="danger" @click="$emit('clearPrompts')">
            清空
          </el-button>
        </div>
        <div class="prompts-list">
          <div
            v-for="(point, index) in promptPoints"
            :key="index"
            class="prompt-chip"
            :class="{ positive: point.label === 1, negative: point.label === 0 }"
          >
            <span class="chip-icon">{{ point.label === 1 ? '+' : '-' }}</span>
            <span>({{ point.x }}, {{ point.y }})</span>
            <el-icon class="chip-close" @click="$emit('removePoint', index)"><Close /></el-icon>
          </div>
          <div v-if="promptBox" class="prompt-chip box">
            <span class="chip-icon">□</span>
            <span>{{ promptBox.x1 }},{{ promptBox.y1 }} → {{ promptBox.x2 }},{{ promptBox.y2 }}</span>
            <el-icon class="chip-close" @click="$emit('clearBox')"><Close /></el-icon>
          </div>
        </div>
        
        <el-button 
          type="primary" 
          class="segment-btn"
          :loading="isSegmenting && currentMode === 'interactive'"
          @click="$emit('runInteractiveSegmentation')"
          :disabled="promptPoints.length === 0 && !promptBox"
        >
          执行分割
        </el-button>
      </div>
    </template>
  </div>
</template>

<script setup>
import { Aim, FullScreen, Close, InfoFilled } from '@element-plus/icons-vue'

defineProps({
  interactiveEnabled: Boolean,
  interactionMode: String,
  promptPoints: Array,
  promptBox: Object,
  isSegmenting: Boolean,
  currentMode: String
})

defineEmits([
  'update:interactiveEnabled',
  'update:interactionMode',
  'removePoint',
  'clearPrompts',
  'clearBox',
  'runInteractiveSegmentation'
])
</script>

<style scoped>
.tool-section h3 {
  font-size: 14px;
  font-weight: 600;
  margin: 0;
  color: #f1f5f9;
  display: flex;
  align-items: center;
  gap: 8px;
}

.section-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 12px;
}

/* 模式选择器 */
.mode-selector {
  width: 100%;
  display: flex;
  margin-bottom: 12px;
}

.mode-selector :deep(.el-radio-button) {
  flex: 1;
}

.mode-selector :deep(.el-radio-button__inner) {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  background: rgba(15, 23, 42, 0.6);
  border-color: rgba(139, 92, 246, 0.3);
}

.mode-selector :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #8b5cf6, #a855f7);
  border-color: #8b5cf6;
}

.mode-hint {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  color: #64748b;
  background: rgba(15, 23, 42, 0.4);
  padding: 8px 12px;
  border-radius: 8px;
}

/* 提示容器 */
.prompts-container {
  margin-top: 12px;
  background: rgba(15, 23, 42, 0.4);
  border-radius: 10px;
  padding: 12px;
}

.prompts-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
  font-size: 12px;
  color: #94a3b8;
}

.prompts-list {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-bottom: 12px;
}

.prompt-chip {
  display: flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  border-radius: 20px;
  font-size: 11px;
  background: rgba(100, 116, 139, 0.3);
}

.prompt-chip.positive {
  background: rgba(34, 197, 94, 0.3);
  color: #86efac;
}

.prompt-chip.negative {
  background: rgba(239, 68, 68, 0.3);
  color: #fca5a5;
}

.prompt-chip.box {
  background: rgba(139, 92, 246, 0.3);
  color: #c4b5fd;
}

.chip-icon {
  font-weight: bold;
}

.chip-close {
  cursor: pointer;
  opacity: 0.6;
  transition: opacity 0.2s;
}

.chip-close:hover {
  opacity: 1;
}

.segment-btn {
  width: 100%;
  background: linear-gradient(135deg, #8b5cf6, #a855f7);
  border: none;
}

.segment-btn:hover {
  background: linear-gradient(135deg, #7c3aed, #9333ea);
}
</style>
