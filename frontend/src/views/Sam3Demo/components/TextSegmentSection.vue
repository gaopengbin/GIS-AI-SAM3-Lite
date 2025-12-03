<template>
  <div class="tool-section feature-section">
    <h3>
      <el-icon><ChatDotRound /></el-icon>
      文本分割 
      <el-tag type="success" size="small">SAM 3 独有</el-tag>
    </h3>
    <p class="feature-desc">
      选择类别或输入描述，支持多类别同时识别
    </p>
    
    <!-- 分类下拉选择器（多选） -->
    <el-select
      :modelValue="selectedCategories"
      @update:modelValue="$emit('update:selectedCategories', $event)"
      multiple
      collapse-tags
      collapse-tags-tooltip
      placeholder="选择要识别的类别..."
      class="category-select"
      size="large"
      clearable
    >
      <el-option-group
        v-for="group in categoryGroups"
        :key="group.name"
        :label="group.icon + ' ' + group.name"
      >
        <el-option
          v-for="item in group.items"
          :key="item.text"
          :label="item.icon + ' ' + item.text"
          :value="item.text"
        >
          <span class="category-option">
            <span>{{ item.icon }} {{ item.text }}</span>
            <span class="color-dot" :style="{ background: group.color }"></span>
          </span>
        </el-option>
      </el-option-group>
    </el-select>
    
    <!-- 自定义输入 -->
    <el-input
      :modelValue="textPrompt"
      @update:modelValue="$emit('update:textPrompt', $event)"
      placeholder="或输入自定义描述（逗号分隔多个）..."
      clearable
      size="default"
      class="text-input"
      @keyup.enter="$emit('runTextSegmentation')"
    >
      <template #prefix>
        <el-icon><Search /></el-icon>
      </template>
    </el-input>
    
    <!-- 处理模式选择（GeoTIFF 专用） -->
    <div v-if="isGeoTiff" class="processing-mode-selector">
      <span class="mode-label">处理模式:</span>
      <el-radio-group 
        :model-value="processingMode" 
        @update:model-value="$emit('update:processingMode', $event)"
        size="small"
      >
        <el-radio-button value="auto">
          <el-icon><Aim /></el-icon>
          自动
        </el-radio-button>
        <el-radio-button value="normal">
          <el-icon><Picture /></el-icon>
          整图
        </el-radio-button>
        <el-radio-button value="tiling">
          <el-icon><Grid /></el-icon>
          分块
        </el-radio-button>
      </el-radio-group>
      <el-tooltip placement="top">
        <template #content>
          <div style="max-width: 280px;">
            <p><strong>自动</strong>: 根据图像大小自动选择最优模式</p>
            <p style="margin-top: 4px;"><strong>整图模式</strong>: 对预览图整体处理，速度快</p>
            <p style="margin-top: 4px;"><strong>分块模式</strong>: 对原图分块处理后合并，精度高但较慢</p>
          </div>
        </template>
        <el-icon class="help-icon"><QuestionFilled /></el-icon>
      </el-tooltip>
    </div>
    
    <!-- 执行分割按钮 -->
    <el-button 
      type="primary"
      size="large"
      class="segment-btn full-width"
      :loading="isSegmenting && currentMode === 'text'"
      @click="$emit('runTextSegmentation')"
      :disabled="(!textPrompt.trim() && selectedCategories.length === 0) || !imageUrl"
    >
      <el-icon><Search /></el-icon>
      执行分割 
      <el-tag v-if="selectedCategories.length > 0" size="small" type="info">
        {{ selectedCategories.length }}个类别
      </el-tag>
    </el-button>
    
    <!-- 进度条 -->
    <div v-if="progressInfo.is_running || progressInfo.stage" class="progress-container">
      <div class="progress-header">
        <span class="progress-stage">{{ progressInfo.stage }}</span>
        <span class="progress-percent">{{ progressInfo.overall_progress }}%</span>
      </div>
      <el-progress 
        :percentage="progressInfo.overall_progress" 
        :status="progressInfo.error ? 'exception' : (progressInfo.is_complete ? 'success' : '')"
        :stroke-width="8"
      />
      <div class="progress-message">{{ progressInfo.message }}</div>
      <div class="progress-details" v-if="progressInfo.total_tiles > 0 && progressInfo.stage?.includes('分块')">
        <span>分块: {{ progressInfo.current_tile }}/{{ progressInfo.total_tiles }}</span>
      </div>
      <div class="progress-details" v-if="progressInfo.total_targets > 0 && progressInfo.stage?.includes('精细')">
        <span>目标: {{ progressInfo.current_target }}/{{ progressInfo.total_targets }}</span>
      </div>
    </div>
    
    <!-- 快捷预设 -->
    <div class="quick-presets">
      <span class="preset-label">快捷:</span>
      <el-tag
        v-for="preset in quickPresets"
        :key="preset.text"
        class="quick-tag"
        @click="toggleCategory(preset.text)"
        :type="selectedCategories.includes(preset.text) ? '' : 'info'"
        :effect="selectedCategories.includes(preset.text) ? 'dark' : 'plain'"
      >
        {{ preset.icon }} {{ preset.text }}
      </el-tag>
    </div>
  </div>
</template>

<script setup>
import { ChatDotRound, Search, Picture, Grid, QuestionFilled, Aim } from '@element-plus/icons-vue'

const props = defineProps({
  selectedCategories: Array,
  textPrompt: String,
  categoryGroups: Array,
  quickPresets: Array,
  isSegmenting: Boolean,
  currentMode: String,
  imageUrl: String,
  progressInfo: Object,
  isGeoTiff: Boolean,
  processingMode: {
    type: String,
    default: 'auto'
  }
})

const emit = defineEmits([
  'update:selectedCategories',
  'update:textPrompt',
  'update:processingMode',
  'runTextSegmentation'
])

const toggleCategory = (text) => {
  const categories = [...props.selectedCategories]
  const idx = categories.indexOf(text)
  if (idx > -1) {
    categories.splice(idx, 1)
  } else {
    categories.push(text)
  }
  emit('update:selectedCategories', categories)
}
</script>

<style scoped>
.feature-section {
  background: rgba(139, 92, 246, 0.1);
  border: 1px solid rgba(139, 92, 246, 0.3);
  border-radius: 12px;
  padding: 16px;
  margin-bottom: 16px;
}

.feature-section h3 {
  font-size: 14px;
  font-weight: 600;
  margin: 0 0 12px 0;
  color: #f1f5f9;
  display: flex;
  align-items: center;
  gap: 8px;
}

.feature-desc {
  font-size: 12px;
  color: #a5b4fc;
  margin-bottom: 12px;
}

.category-select {
  width: 100%;
  margin-bottom: 10px;
}

.category-select :deep(.el-select__wrapper) {
  background: rgba(15, 23, 42, 0.6);
  border-color: rgba(139, 92, 246, 0.3);
}

.category-select :deep(.el-select__wrapper:hover) {
  border-color: rgba(139, 92, 246, 0.6);
}

.category-option {
  display: flex;
  justify-content: space-between;
  align-items: center;
  width: 100%;
}

.color-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
}

.text-input {
  margin-bottom: 12px;
}

.text-input :deep(.el-input__wrapper) {
  background: rgba(15, 23, 42, 0.8);
  border: 1px solid rgba(139, 92, 246, 0.3);
}

.text-input :deep(.el-input__wrapper:focus-within) {
  border-color: #8b5cf6;
  box-shadow: 0 0 0 2px rgba(139, 92, 246, 0.2);
}

.segment-btn {
  width: 100%;
  background: linear-gradient(135deg, #8b5cf6, #a855f7);
  border: none;
}

.segment-btn:hover {
  background: linear-gradient(135deg, #7c3aed, #9333ea);
}

.full-width {
  width: 100%;
}

/* 处理模式选择器 */
.processing-mode-selector {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 12px;
  padding: 8px 10px;
  background: rgba(30, 41, 59, 0.6);
  border-radius: 8px;
  border: 1px solid rgba(139, 92, 246, 0.2);
}

.mode-label {
  font-size: 12px;
  color: #94a3b8;
  white-space: nowrap;
}

.processing-mode-selector :deep(.el-radio-group) {
  flex: 1;
}

.processing-mode-selector :deep(.el-radio-button__inner) {
  background: rgba(15, 23, 42, 0.6);
  border-color: rgba(139, 92, 246, 0.3);
  color: #94a3b8;
  padding: 6px 12px;
  display: flex;
  align-items: center;
  gap: 4px;
}

.processing-mode-selector :deep(.el-radio-button__original-radio:checked + .el-radio-button__inner) {
  background: linear-gradient(135deg, #8b5cf6, #6366f1);
  border-color: #8b5cf6;
  color: white;
}

.help-icon {
  color: #64748b;
  cursor: help;
  font-size: 14px;
}

.help-icon:hover {
  color: #8b5cf6;
}

/* 进度条 */
.progress-container {
  margin-top: 12px;
  padding: 12px;
  background: linear-gradient(135deg, rgba(59, 130, 246, 0.15), rgba(59, 130, 246, 0.05));
  border: 1px solid rgba(59, 130, 246, 0.3);
  border-radius: 10px;
}

.progress-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.progress-stage {
  color: #3b82f6;
  font-weight: 600;
  font-size: 12px;
}

.progress-percent {
  color: #94a3b8;
  font-size: 12px;
}

.progress-message {
  margin-top: 8px;
  color: #cbd5e1;
  font-size: 11px;
}

.progress-details {
  margin-top: 4px;
  color: #64748b;
  font-size: 10px;
}

/* 快捷预设 */
.quick-presets {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 10px;
}

.preset-label {
  font-size: 12px;
  color: #64748b;
}

.quick-tag {
  cursor: pointer;
  transition: all 0.2s;
}

.quick-tag:hover {
  transform: translateY(-2px);
}
</style>
