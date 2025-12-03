<template>
  <aside class="info-panel">
    <!-- 图例和过滤控制 -->
    <div class="info-section legend-section" v-if="detectedCategories.length > 0">
      <h3>🏷️ 识别结果图例</h3>
      
      <!-- 置信率过滤 -->
      <div class="confidence-filter">
        <div class="filter-label">
          <span>置信率过滤</span>
          <span class="filter-value">{{ confidenceRange[0] }}% - {{ confidenceRange[1] }}%</span>
        </div>
        <el-slider 
          :model-value="confidenceRange"
          @update:model-value="$emit('update:confidenceRange', $event)"
          range 
          :min="0" 
          :max="100"
          :step="5"
          :marks="{ 0: '0%', 50: '50%', 100: '100%' }"
        />
      </div>
      
      <!-- 简化参数（仅 GeoTIFF） -->
      <div class="simplify-control" v-if="isGeoTiff">
        <div class="filter-label">
          <span>边界简化</span>
          <span class="filter-value">
            {{ simplifyMode === 'auto' ? '自动' : simplifyMode === 'none' ? '不简化' : simplifyTolerance + ' 米' }}
          </span>
        </div>
        <el-radio-group 
          :model-value="simplifyMode"
          @update:model-value="$emit('update:simplifyMode', $event)"
          size="small" 
          class="simplify-mode"
        >
          <el-radio-button value="auto">自动</el-radio-button>
          <el-radio-button value="none">精确</el-radio-button>
          <el-radio-button value="custom">自定义</el-radio-button>
        </el-radio-group>
        <el-slider 
          v-if="simplifyMode === 'custom'"
          :model-value="simplifyTolerance"
          @update:model-value="$emit('update:simplifyTolerance', $event)"
          :min="0" 
          :max="10"
          :step="0.1"
          :format-tooltip="(val) => val + ' 米'"
          class="simplify-slider"
        />
      </div>
      
      <!-- 类别图例 -->
      <div class="category-legend">
        <div class="legend-header">
          <span>类别图例</span>
          <div class="legend-actions-inline">
            <el-button size="small" text @click="$emit('showAllCategories')">全显</el-button>
            <el-button size="small" text @click="$emit('hideAllCategories')">全隐</el-button>
          </div>
        </div>
        <div class="legend-items">
          <div 
            v-for="cat in detectedCategories" 
            :key="cat.label"
            class="legend-item-compact"
            :class="{ 'legend-hidden': !cat.visible }"
            @click="$emit('toggleCategoryVisibility', cat.label)"
          >
            <div class="legend-color-dot" :style="{ backgroundColor: cat.color }"></div>
            <span class="legend-name">{{ cat.label }}</span>
            <span class="legend-count">{{ cat.count }}</span>
            <el-icon class="legend-toggle">
              <View v-if="cat.visible" />
              <Hide v-else />
            </el-icon>
          </div>
        </div>
      </div>
      
      <!-- GeoJSON 导出 -->
      <div v-if="geojsonResult" class="geojson-export">
        <el-divider />
        <div class="export-header">
          <el-icon><MapLocation /></el-icon>
          <span>矢量结果 (GeoJSON)</span>
        </div>
        <div class="export-info">
          <span>{{ geojsonResult.features?.length || 0 }} 个要素</span>
          <span v-if="geoInfo?.crs">· {{ geoInfo.crs }}</span>
          <span v-if="geojsonResult.processing_info?.pipeline_version" class="pipeline-badge">· 已处理</span>
        </div>
        <div class="export-actions">
          <el-button type="primary" size="small" @click="$emit('downloadGeoJSON')">
            <el-icon><Download /></el-icon>
            下载 GeoJSON
          </el-button>
          <el-button size="small" @click="$emit('copyGeoJSON')">
            复制到剪贴板
          </el-button>
        </div>
        
        <!-- 标准化处理按钮 -->
        <el-button 
          class="processing-btn"
          type="success"
          size="default"
          @click="$emit('openProcessingPanel')"
        >
          <el-icon><Setting /></el-icon>
          标准化处理
        </el-button>
      </div>
    </div>

    <el-divider v-if="detectedCategories.length > 0" />

    <!-- 分割历史 -->
    <div class="info-section" v-if="segmentHistory.length > 0">
      <h3>📜 历史记录</h3>
      <div class="history-list">
        <div 
          v-for="(item, idx) in segmentHistory" 
          :key="idx"
          class="history-item"
          @click="$emit('restoreHistory', item)"
        >
          <img :src="item.thumbnail" class="history-thumb" />
          <div class="history-info">
            <span class="history-prompt">{{ item.prompt }}</span>
            <span class="history-time">{{ item.time }}</span>
          </div>
        </div>
      </div>
    </div>
  </aside>
</template>

<script setup>
import { View, Hide, Download, MapLocation, Setting } from '@element-plus/icons-vue'

defineProps({
  detectedCategories: { type: Array, default: () => [] },
  confidenceRange: { type: Array, default: () => [0, 100] },
  categoryVisibility: { type: Object, default: () => ({}) },
  simplifyMode: { type: String, default: 'auto' },
  simplifyTolerance: { type: Number, default: 1.0 },
  isGeoTiff: { type: Boolean, default: false },
  geoInfo: { type: Object, default: null },
  geojsonResult: { type: Object, default: null },
  segmentHistory: { type: Array, default: () => [] }
})

defineEmits([
  'update:confidenceRange',
  'update:simplifyMode',
  'update:simplifyTolerance',
  'toggleCategoryVisibility',
  'showAllCategories',
  'hideAllCategories',
  'downloadGeoJSON',
  'copyGeoJSON',
  'openProcessingPanel',
  'restoreHistory'
])
</script>

<style scoped>
.info-panel {
  width: 100%;
  height: 100%;
  background: rgba(30, 41, 59, 0.95);
  padding: 16px;
  overflow-y: auto;
  box-sizing: border-box;
}

.info-section {
  margin-bottom: 16px;
}

.info-section h3 {
  font-size: 14px;
  font-weight: 600;
  color: #e2e8f0;
  margin: 0 0 12px;
}

.info-section.highlight {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), rgba(168, 85, 247, 0.1));
  margin: -16px -16px 16px;
  padding: 16px;
  border-bottom: 1px solid rgba(139, 92, 246, 0.2);
}

.feature-cards {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.feature-card {
  display: flex;
  gap: 10px;
  padding: 8px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 8px;
}

.feature-icon {
  font-size: 20px;
  flex-shrink: 0;
}

.feature-content strong {
  display: block;
  font-size: 12px;
  color: #e2e8f0;
  margin-bottom: 2px;
}

.feature-content p {
  font-size: 11px;
  color: #94a3b8;
  margin: 0;
  line-height: 1.4;
}

.tips-list {
  margin: 0;
  padding: 0 0 0 16px;
  font-size: 12px;
  color: #94a3b8;
  line-height: 1.8;
}

.tips-list strong {
  color: #e2e8f0;
}

.confidence-filter,
.simplify-control {
  margin-bottom: 16px;
}

.filter-label {
  display: flex;
  justify-content: space-between;
  font-size: 12px;
  color: #94a3b8;
  margin-bottom: 8px;
}

.filter-value {
  color: #8b5cf6;
  font-weight: 500;
}

.simplify-mode {
  margin-bottom: 8px;
}

.simplify-slider {
  margin-top: 8px;
}

.category-legend {
  margin-top: 16px;
}

.legend-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 12px;
  color: #94a3b8;
  margin-bottom: 8px;
}

.legend-items {
  display: flex;
  flex-direction: column;
  gap: 4px;
}

.legend-item-compact {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 6px 8px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.legend-item-compact:hover {
  background: rgba(139, 92, 246, 0.15);
}

.legend-item-compact.legend-hidden {
  opacity: 0.4;
}

.legend-color-dot {
  width: 10px;
  height: 10px;
  border-radius: 50%;
  flex-shrink: 0;
}

.legend-name {
  flex: 1;
  font-size: 12px;
  color: #e2e8f0;
}

.legend-count {
  font-size: 11px;
  color: #64748b;
}

.legend-toggle {
  color: #64748b;
  font-size: 14px;
}

.geojson-export {
  margin-top: 12px;
}

.export-header {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 13px;
  font-weight: 500;
  color: #e2e8f0;
  margin-bottom: 8px;
}

.export-info {
  font-size: 11px;
  color: #94a3b8;
  margin-bottom: 12px;
}

.pipeline-badge {
  color: #10b981;
  font-weight: 500;
}

.export-actions {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.processing-btn {
  width: 100%;
}

.history-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.history-item {
  display: flex;
  gap: 10px;
  padding: 8px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 8px;
  cursor: pointer;
  transition: background 0.15s ease;
}

.history-item:hover {
  background: rgba(139, 92, 246, 0.15);
}

.history-thumb {
  width: 40px;
  height: 40px;
  object-fit: cover;
  border-radius: 4px;
  flex-shrink: 0;
}

.history-info {
  display: flex;
  flex-direction: column;
  justify-content: center;
  min-width: 0;
}

.history-prompt {
  font-size: 12px;
  color: #e2e8f0;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.history-time {
  font-size: 10px;
  color: #64748b;
}
</style>
