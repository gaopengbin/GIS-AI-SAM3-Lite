<template>
  <div 
    class="detection-panel"
    :class="{ 'collapsed': isCollapsed }"
  >
    <div class="detection-panel-header" @click="isCollapsed = !isCollapsed">
      <span class="panel-title">🎯 检测目标</span>
      <div class="panel-actions" @click.stop>
        <el-button size="small" text @click="$emit('showAllMasks')">全显</el-button>
        <el-button size="small" text @click="$emit('hideAllMasks')">全隐</el-button>
        <el-icon class="collapse-icon">
          <ArrowUp v-if="!isCollapsed" />
          <ArrowDown v-else />
        </el-icon>
      </div>
    </div>
    
    <div class="detection-categories" v-show="!isCollapsed">
      <el-collapse :model-value="expandedCategories" @update:model-value="$emit('update:expandedCategories', $event)" class="category-tree">
        <el-collapse-item 
          v-for="cat in detectedCategories" 
          :key="cat.label"
          :name="cat.label"
        >
          <template #title>
            <div class="category-header" @click.stop>
              <div 
                class="category-color" 
                :style="{ backgroundColor: cat.color }"
              ></div>
              <span class="category-name">{{ cat.label }}</span>
              <span class="category-count">({{ cat.count }})</span>
              <el-icon 
                class="category-visibility"
                @click.stop="$emit('toggleCategoryVisibility', cat.label)"
              >
                <View v-if="cat.visible" />
                <Hide v-else />
              </el-icon>
            </div>
          </template>
          
          <!-- 该类别下的检测目标列表 -->
          <div class="category-items">
            <div 
              v-for="item in getCategoryItems(cat.label)"
              :key="item.maskIndex"
              class="detection-item"
              :class="{ 
                'item-hidden': !item.visible,
                'item-selected': selectedMaskIndex === item.maskIndex,
                'item-hovered': hoveredMaskIndex === item.maskIndex
              }"
              @click="$emit('focusOnMask', item.maskIndex)"
              @mouseenter="$emit('update:hoveredMaskIndex', item.maskIndex)"
              @mouseleave="$emit('update:hoveredMaskIndex', -1)"
            >
              <span class="item-index">#{{ item.maskIndex + 1 }}</span>
              <span class="item-score">{{ (item.score * 100).toFixed(0) }}%</span>
              <el-icon 
                class="item-visibility"
                @click.stop="$emit('toggleMaskVisibility', item.maskIndex)"
              >
                <View v-if="item.visible" />
                <Hide v-else />
              </el-icon>
            </div>
          </div>
        </el-collapse-item>
      </el-collapse>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { View, Hide, ArrowUp, ArrowDown } from '@element-plus/icons-vue'

const props = defineProps({
  detectedCategories: Array,
  expandedCategories: Array,
  selectedMaskIndex: Number,
  hoveredMaskIndex: Number,
  categoryVisibility: Object,
  maskVisibility: Object,
  filteredBoxes: Array
})

defineEmits([
  'update:expandedCategories',
  'update:hoveredMaskIndex',
  'focusOnMask',
  'toggleCategoryVisibility',
  'toggleMaskVisibility',
  'showAllMasks',
  'hideAllMasks'
])

const isCollapsed = ref(false)

// 获取指定类别下的所有检测目标
const getCategoryItems = (label) => {
  return props.filteredBoxes
    .filter(box => box.label === label)
    .map(box => ({
      maskIndex: box.maskIndex,
      label: box.label,
      score: box.score,
      visible: props.maskVisibility[box.maskIndex] !== false
    }))
}
</script>

<style scoped>
.detection-panel {
  position: absolute;
  bottom: 16px;
  left: 16px;
  width: 280px;
  max-height: 300px;
  background: rgba(30, 41, 59, 0.95);
  border-radius: 12px;
  border: 1px solid rgba(139, 92, 246, 0.3);
  overflow: hidden;
  z-index: 100;
  backdrop-filter: blur(10px);
}

.detection-panel.collapsed {
  max-height: 44px;
}

.detection-panel-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: rgba(139, 92, 246, 0.15);
  cursor: pointer;
  user-select: none;
}

.panel-title {
  font-weight: 600;
  font-size: 13px;
  color: #e2e8f0;
}

.panel-actions {
  display: flex;
  align-items: center;
  gap: 4px;
}

.collapse-icon {
  margin-left: 8px;
  color: #94a3b8;
}

.detection-categories {
  max-height: 256px;
  overflow-y: auto;
  padding: 8px;
}

.category-tree :deep(.el-collapse-item__header) {
  background: transparent;
  border: none;
  height: 36px;
  line-height: 36px;
  padding: 0 8px;
}

.category-tree :deep(.el-collapse-item__content) {
  padding: 0;
  background: transparent;
}

.category-header {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 100%;
}

.category-color {
  width: 12px;
  height: 12px;
  border-radius: 3px;
  flex-shrink: 0;
  cursor: pointer;
  transition: transform 0.15s;
}

.category-color:hover {
  transform: scale(1.2);
}

.category-name {
  font-size: 12px;
  color: #e2e8f0;
}

.category-count {
  font-size: 11px;
  color: #64748b;
  margin-left: auto;
}

.category-visibility {
  color: #64748b;
  cursor: pointer;
  transition: color 0.15s;
  margin-left: 8px;
}

.category-visibility:hover {
  color: #8b5cf6;
}

.category-items {
  padding: 4px 0 4px 20px;
}

.detection-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 10px;
  margin: 2px 0;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  background: rgba(255, 255, 255, 0.03);
}

.detection-item:hover {
  background: rgba(139, 92, 246, 0.15);
}

.detection-item.item-selected {
  background: rgba(139, 92, 246, 0.3);
  border: 1px solid rgba(139, 92, 246, 0.5);
}

.detection-item.item-hovered {
  background: rgba(139, 92, 246, 0.2);
}

.detection-item.item-hidden {
  opacity: 0.4;
}

.item-index {
  font-size: 11px;
  font-weight: 600;
  color: #8b5cf6;
  min-width: 28px;
}

.item-score {
  font-size: 11px;
  color: #94a3b8;
  flex: 1;
}

.item-visibility {
  color: #64748b;
  font-size: 14px;
  cursor: pointer;
  transition: color 0.15s;
}

.item-visibility:hover {
  color: #8b5cf6;
}
</style>
