<template>
  <main class="canvas-area" ref="canvasArea">
    <!-- 工具栏 -->
    <div class="canvas-toolbar">
      <!-- 视图切换 -->
      <div class="view-switcher" v-if="isGeoTiff && geojsonResult">
        <el-radio-group :model-value="viewMode" @update:model-value="$emit('update:viewMode', $event)" size="small">
          <el-radio-button value="image">
            <el-icon><Picture /></el-icon>
            图像
          </el-radio-button>
          <el-radio-button value="map">
            <el-icon><MapLocation /></el-icon>
            地图
          </el-radio-button>
        </el-radio-group>
      </div>
      
      <!-- 缩放控制 -->
      <div class="zoom-controls" v-show="viewMode === 'image'">
        <el-button-group>
          <el-button size="small" @click="$emit('zoomOut')" :disabled="zoomLevel <= 0.25">
            <el-icon><ZoomOut /></el-icon>
          </el-button>
          <el-button size="small" @click="$emit('resetZoom')">
            {{ Math.round(zoomLevel * 100) }}%
          </el-button>
          <el-button size="small" @click="$emit('zoomIn')" :disabled="zoomLevel >= 5">
            <el-icon><ZoomIn /></el-icon>
          </el-button>
        </el-button-group>
        <span class="zoom-hint">滚轮缩放 | 拖拽平移</span>
      </div>
      
      <!-- 显示控制 -->
      <div class="display-controls" v-if="segmentResult && viewMode === 'image'">
        <el-tooltip content="显示/隐藏检测框" placement="bottom">
          <el-switch 
            :model-value="showBoxes"
            @update:model-value="$emit('update:showBoxes', $event)"
            size="small"
            active-text="框"
          />
        </el-tooltip>
        <el-tooltip content="显示/隐藏掩膜" placement="bottom">
          <el-switch 
            :model-value="showMasks"
            @update:model-value="$emit('update:showMasks', $event)"
            size="small"
            active-text="膜"
          />
        </el-tooltip>
      </div>
    </div>
    
    <!-- 画布容器 -->
    <div
      class="canvas-container"
      ref="canvasContainer"
      v-show="viewMode === 'image'"
      @mousedown="$emit('mouseDown', $event)"
      @mousemove="$emit('mouseMove', $event)"
      @mouseup="$emit('mouseUp', $event)"
      @contextmenu.prevent="$emit('rightClick', $event)"
      @wheel.prevent="$emit('wheel', $event)"
    >
      <div class="zoomable-content" :style="zoomableStyle">
        <!-- 原图 -->
        <img
          v-if="imageUrl"
          ref="imageEl"
          :src="imageUrl"
          class="source-image"
          @load="$emit('imageLoad')"
          draggable="false"
        />
        
        <!-- 掩膜叠加层 -->
        <template v-if="showMasks">
          <img
            v-for="(mask, idx) in filteredMasks"
            :key="'mask-' + idx"
            :src="mask.url"
            class="mask-overlay"
            :class="{ 'mask-interactive': true }"
            draggable="false"
            @mouseenter="$emit('update:hoveredMaskIndex', mask.maskIndex)"
            @mouseleave="$emit('update:hoveredMaskIndex', -1)"
            @click="$emit('update:selectedMaskIndex', mask.maskIndex)"
          />
        </template>
        
        <!-- SVG 检测框层 -->
        <svg 
          v-if="showBoxes && filteredBoxes.length > 0"
          class="detection-svg-layer"
          :width="displaySize.width"
          :height="displaySize.height"
          :viewBox="`0 0 ${displaySize.width} ${displaySize.height}`"
        >
          <g v-for="(box, idx) in filteredBoxes" :key="idx">
            <rect
              :x="box.coords[0] / scale"
              :y="box.coords[1] / scale"
              :width="(box.coords[2] - box.coords[0]) / scale"
              :height="(box.coords[3] - box.coords[1]) / scale"
              class="detection-rect"
              :style="{ 
                stroke: getBoxColor(box.label),
                strokeWidth: (hoveredBoxIndex === idx || selectedMaskIndex === box.maskIndex) ? 3 / zoomLevel : 2 / zoomLevel
              }"
              vector-effect="non-scaling-stroke"
              @mouseenter="$emit('update:hoveredBoxIndex', idx)"
              @mouseleave="$emit('update:hoveredBoxIndex', -1)"
              @click="$emit('focusOnMask', box.maskIndex)"
            />
            <!-- 角标装饰 -->
            <g class="corner-markers" :style="{ fill: getBoxColor(box.label) }">
              <rect :x="box.coords[0] / scale - 3 / zoomLevel" :y="box.coords[1] / scale - 3 / zoomLevel" :width="6 / zoomLevel" :height="6 / zoomLevel" />
              <rect :x="(box.coords[2] / scale) - 3 / zoomLevel" :y="box.coords[1] / scale - 3 / zoomLevel" :width="6 / zoomLevel" :height="6 / zoomLevel" />
              <rect :x="box.coords[0] / scale - 3 / zoomLevel" :y="(box.coords[3] / scale) - 3 / zoomLevel" :width="6 / zoomLevel" :height="6 / zoomLevel" />
              <rect :x="(box.coords[2] / scale) - 3 / zoomLevel" :y="(box.coords[3] / scale) - 3 / zoomLevel" :width="6 / zoomLevel" :height="6 / zoomLevel" />
            </g>
            <!-- 标签 -->
            <rect
              :x="box.coords[0] / scale"
              :y="box.coords[1] / scale - 20 / zoomLevel"
              :width="getLabelWidth(box) / zoomLevel"
              :height="18 / zoomLevel"
              :rx="4 / zoomLevel"
              class="label-bg"
              :style="{ fill: getBoxColor(box.label) }"
            />
            <text
              :x="box.coords[0] / scale + 5 / zoomLevel"
              :y="box.coords[1] / scale - 6 / zoomLevel"
              class="label-text"
              :style="{ fontSize: (11 / zoomLevel) + 'px' }"
            >
              #{{ box.maskIndex + 1 }} {{ box.label }} {{ (box.score * 100).toFixed(0) }}%
            </text>
          </g>
        </svg>
        
        <!-- 十字聚焦 -->
        <svg 
          v-if="showFocusCross && focusPosition"
          class="focus-cross-layer"
          :width="displaySize.width"
          :height="displaySize.height"
        >
          <line :x1="0" :y1="focusPosition.y" :x2="displaySize.width" :y2="focusPosition.y" class="focus-line" />
          <line :x1="focusPosition.x" :y1="0" :x2="focusPosition.x" :y2="displaySize.height" class="focus-line" />
          <circle :cx="focusPosition.x" :cy="focusPosition.y" r="20" class="focus-circle" />
          <circle :cx="focusPosition.x" :cy="focusPosition.y" r="8" class="focus-center" />
        </svg>
        
        <!-- 交互层 Canvas -->
        <canvas ref="interactionCanvas" class="interaction-layer"></canvas>
      </div>
      
      <!-- 空状态 -->
      <div v-if="!imageUrl" class="empty-state">
        <div class="empty-icon-container">
          <el-icon class="empty-icon"><Picture /></el-icon>
          <span class="sam3-watermark">SAM 3</span>
        </div>
        <h2>开始体验 SAM 3</h2>
        <p>上传图像，使用文本或点击进行智能分割</p>
      </div>
      
      <!-- 加载状态 -->
      <div v-if="isLoading" class="loading-overlay">
        <div class="loading-spinner"></div>
        <p>{{ loadingText }}</p>
      </div>
    </div>
    
    <!-- 地图视图 -->
    <div v-show="viewMode === 'map'" class="map-container" ref="mapContainer">
      <div ref="mapboxMap" class="mapbox-map"></div>
      
      <!-- 地图控制面板 -->
      <div class="map-controls-panel">
        <!-- 底图切换 -->
        <div class="map-control-group">
          <div class="control-title">底图</div>
          <div class="basemap-switcher">
            <div 
              v-for="basemap in basemapOptions" 
              :key="basemap.id"
              class="basemap-option"
              :class="{ active: currentBasemap === basemap.id }"
              @click="switchBasemap(basemap.id)"
              :title="basemap.name"
            >
              <el-icon :size="16"><component :is="basemap.icon" /></el-icon>
              <span>{{ basemap.label }}</span>
            </div>
          </div>
        </div>
        
        <!-- 图层控制 -->
        <div class="map-control-group" v-if="detectedCategories.length > 0 || imageUrl">
          <div class="control-title">
            <span>图层</span>
            <div class="layer-actions" v-if="detectedCategories.length > 0">
              <el-button size="small" text @click="$emit('showAllCategories')">全显</el-button>
              <el-button size="small" text @click="$emit('hideAllCategories')">全隐</el-button>
            </div>
          </div>
          <div class="layer-list">
            <!-- 影像图层 -->
            <div 
              v-if="imageUrl"
              class="layer-item image-layer"
              :class="{ hidden: !imageLayerVisible }"
            >
              <el-checkbox 
                :model-value="imageLayerVisible"
                @update:model-value="$emit('toggleImageLayer', $event)"
                size="small"
              />
              <el-icon class="layer-icon"><Picture /></el-icon>
              <span class="layer-name">影像图层</span>
            </div>
            
            <!-- 分隔线 -->
            <div v-if="imageUrl && detectedCategories.length > 0" class="layer-divider"></div>
            
            <!-- 类别图层 -->
            <div 
              v-for="cat in detectedCategories" 
              :key="cat.label"
              class="layer-item"
              :class="{ hidden: !cat.visible }"
            >
              <el-checkbox 
                :model-value="cat.visible"
                @update:model-value="$emit('toggleCategoryVisibility', cat.label)"
                size="small"
              />
              <span class="layer-color" :style="{ backgroundColor: cat.color }"></span>
              <span class="layer-name">{{ cat.label }}</span>
              <span class="layer-count">{{ cat.count }}</span>
            </div>
          </div>
        </div>
        
        <!-- 视图控制 -->
        <div class="map-control-group">
          <div class="control-title">视图</div>
          <div class="view-buttons">
            <el-tooltip content="切换 3D 视图" placement="left">
              <el-button 
                :class="['view-btn', { active: is3DMode }]"
                size="small"
                @click="$emit('toggle3D')"
              >
                <el-icon><View /></el-icon>
                <span>{{ is3DMode ? '3D' : '2D' }}</span>
              </el-button>
            </el-tooltip>
          </div>
        </div>
      </div>
      
      <!-- 地图信息 -->
      <div class="map-info" v-if="geoInfo">
        <el-icon><MapLocation /></el-icon>
        <span>{{ geoInfo.crs || '未知坐标系' }}</span>
        <span v-if="is3DMode" class="mode-badge">3D</span>
      </div>
    </div>
    
    <!-- 左下角检测目标面板 -->
    <DetectionPanel
      v-if="detectedCategories.length > 0 && viewMode === 'image'"
      :detectedCategories="detectedCategories"
      :expandedCategories="expandedCategories"
      :selectedMaskIndex="selectedMaskIndex"
      :hoveredMaskIndex="hoveredMaskIndex"
      :categoryVisibility="categoryVisibility"
      :maskVisibility="maskVisibility"
      :filteredBoxes="filteredBoxes"
      @update:expandedCategories="$emit('update:expandedCategories', $event)"
      @update:hoveredMaskIndex="$emit('update:hoveredMaskIndex', $event)"
      @focusOnMask="$emit('focusOnMask', $event)"
      @toggleCategoryVisibility="$emit('toggleCategoryVisibility', $event)"
      @toggleMaskVisibility="$emit('toggleMaskVisibility', $event)"
      @showAllMasks="$emit('showAllMasks')"
      @hideAllMasks="$emit('hideAllMasks')"
      @getCategoryColor="$emit('getCategoryColor', $event)"
    />
    
    <!-- 处理配置弹窗 -->
    <ProcessingModal
      :visible="processingPanelVisible"
      :processingPreset="processingPreset"
      :config="processingConfig"
      :presetDescriptions="presetDescriptions"
      :isProcessing="isProcessing"
      :processingProgress="processingProgress"
      :processingMessage="processingMessage"
      :lastProcessingResult="lastProcessingResult"
      @close="$emit('update:processingPanelVisible', false)"
      @update:processingPreset="$emit('update:processingPreset', $event)"
      @reset="$emit('resetProcessingConfig')"
      @run="$emit('runProcessing')"
    />
  </main>
</template>

<script setup>
import { ref, computed } from 'vue'
import { Picture, MapLocation, ZoomIn, ZoomOut, View, Sunny, Moon, Place } from '@element-plus/icons-vue'
import DetectionPanel from './DetectionPanel.vue'
import ProcessingModal from './ProcessingModal.vue'

const props = defineProps({
  imageUrl: String,
  isGeoTiff: Boolean,
  geoInfo: Object,
  geojsonResult: Object,
  segmentResult: Object,
  displaySize: Object,
  scale: Number,
  zoomLevel: Number,
  panOffset: Object,
  isPanning: Boolean,
  showBoxes: Boolean,
  showMasks: Boolean,
  filteredBoxes: Array,
  filteredMasks: Array,
  hoveredBoxIndex: Number,
  selectedMaskIndex: Number,
  focusPosition: Object,
  showFocusCross: Boolean,
  interactiveEnabled: Boolean,
  interactionMode: String,
  isLoading: Boolean,
  loadingText: String,
  detectedCategories: Array,
  viewMode: String,
  processingPanelVisible: Boolean,
  processingPreset: String,
  processingConfig: Object,
  presetDescriptions: Object,
  isProcessing: Boolean,
  processingProgress: Number,
  processingMessage: String,
  lastProcessingResult: Object,
  expandedCategories: Array,
  categoryVisibility: Object,
  maskVisibility: Object,
  hoveredMaskIndex: Number,
  is3DMode: Boolean,
  imageLayerVisible: {
    type: Boolean,
    default: true
  }
})

// DOM refs
const canvasArea = ref(null)
const canvasContainer = ref(null)
const imageEl = ref(null)
const interactionCanvas = ref(null)
const mapContainer = ref(null)
const mapboxMap = ref(null)

// 底图选项
const basemapOptions = [
  { id: 'streets', name: '街道地图', label: '街道', icon: Place },
  { id: 'satellite', name: '卫星影像', label: '卫星', icon: Sunny },
  { id: 'dark', name: '深色地图', label: '深色', icon: Moon }
]
const currentBasemap = ref('satellite')

const emit = defineEmits([
  'update:viewMode', 'update:zoomLevel', 'update:panOffset',
  'update:showBoxes', 'update:showMasks', 'update:hoveredBoxIndex',
  'update:selectedMaskIndex', 'update:expandedCategories', 'update:hoveredMaskIndex',
  'update:processingPanelVisible', 'update:processingPreset',
  'imageLoad', 'mouseDown', 'mouseMove', 'mouseUp', 'rightClick', 'wheel',
  'focusOnMask', 'toggleCategoryVisibility', 'toggleMaskVisibility',
  'showAllMasks', 'hideAllMasks', 'getCategoryColor',
  'resetProcessingConfig', 'runProcessing', 'zoomIn', 'zoomOut', 'resetZoom',
  'toggle3D', 'switchBasemap', 'showAllCategories', 'hideAllCategories', 'toggleImageLayer'
])

const switchBasemap = (basemapId) => {
  currentBasemap.value = basemapId
  emit('switchBasemap', basemapId)
}

// 缩放样式
const zoomableStyle = computed(() => {
  let cursor = 'grab'
  if (props.isPanning) {
    cursor = 'grabbing'
  } else if (props.interactiveEnabled) {
    cursor = 'crosshair'
  }
  
  return {
    transform: `translate(${props.panOffset.x}px, ${props.panOffset.y}px) scale(${props.zoomLevel})`,
    transformOrigin: 'center center',
    cursor
  }
})

// 获取框颜色（调用父组件传入的方法或使用默认）
const getBoxColor = (label) => {
  // 简化颜色获取，使用 HSL 生成
  const hash = label.split('').reduce((acc, c) => acc + c.charCodeAt(0), 0)
  return `hsl(${hash % 360}, 70%, 50%)`
}

// 获取标签宽度
const getLabelWidth = (box) => {
  const text = `#${box.maskIndex + 1} ${box.label} ${(box.score * 100).toFixed(0)}%`
  return Math.max(60, text.length * 7 + 16)
}

// 暴露 refs 给父组件
defineExpose({
  getRefs: () => ({
    canvasArea: canvasArea.value,
    canvasContainer: canvasContainer.value,
    imageEl: imageEl.value,
    interactionCanvas: interactionCanvas.value,
    mapContainer: mapContainer.value,
    leafletMap: mapboxMap.value  // 保持向后兼容的命名
  })
})
</script>

<style scoped>
.canvas-area {
  flex: 1;
  display: flex;
  flex-direction: column;
  background: #0f0f23;
  position: relative;
  overflow: hidden;
  min-width: 0;  /* 防止 flex 子元素溢出 */
}

.canvas-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 8px 16px;
  background: rgba(30, 41, 59, 0.9);
  border-bottom: 1px solid rgba(139, 92, 246, 0.2);
  gap: 16px;
  flex-wrap: wrap;
}

.zoom-controls {
  display: flex;
  align-items: center;
  gap: 8px;
}

.zoom-hint {
  font-size: 11px;
  color: #94a3b8;
  margin-left: 8px;
}

.display-controls {
  display: flex;
  gap: 12px;
}

.canvas-container {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  overflow: hidden;
  position: relative;
}

.zoomable-content {
  position: relative;
  display: inline-block;
  will-change: transform;
}

.source-image {
  display: block;
  max-width: 100%;
  height: auto;
  user-select: none;
  -webkit-user-drag: none;
}

.mask-overlay {
  position: absolute;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  pointer-events: auto;
  opacity: 0.75;
  mix-blend-mode: normal;
  transition: opacity 0.15s ease, filter 0.15s ease;
  filter: saturate(1.2);
}

.mask-overlay.mask-interactive:hover {
  opacity: 0.9;
  filter: saturate(1.5) brightness(1.1);
}

.detection-svg-layer {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.detection-svg-layer g {
  pointer-events: auto;
}

.detection-rect {
  fill: none;
  cursor: pointer;
  transition: stroke-width 0.15s ease;
}

.label-bg {
  opacity: 0.95;
}

.label-text {
  fill: white;
  font-weight: 500;
}

.focus-cross-layer {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.focus-line {
  stroke: rgba(139, 92, 246, 0.6);
  stroke-width: 1;
  stroke-dasharray: 4 2;
}

.focus-circle {
  fill: none;
  stroke: #8b5cf6;
  stroke-width: 2;
  animation: pulse 1s ease-out infinite;
}

.focus-center {
  fill: #8b5cf6;
  opacity: 0.8;
}

@keyframes pulse {
  0% { opacity: 1; transform: scale(1); }
  100% { opacity: 0; transform: scale(1.5); }
}

.interaction-layer {
  position: absolute;
  top: 0;
  left: 0;
  pointer-events: none;
}

.empty-state {
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  text-align: center;
  color: #64748b;
}

.empty-icon-container {
  position: relative;
  width: 100px;
  height: 100px;
  margin: 0 auto 20px;
}

.empty-icon {
  font-size: 80px;
  color: #475569;
}

.sam3-watermark {
  position: absolute;
  bottom: 5px;
  right: 5px;
  font-size: 14px;
  font-weight: 700;
  color: rgba(139, 92, 246, 0.5);
}

.loading-overlay {
  position: absolute;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  background: rgba(15, 15, 35, 0.9);
  z-index: 100;
}

.loading-spinner {
  width: 50px;
  height: 50px;
  border: 3px solid #334155;
  border-top-color: #8b5cf6;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.map-container {
  flex: 1;
  position: relative;
  min-height: 400px;
}

.mapbox-map {
  width: 100%;
  height: 100%;
  min-height: 400px;
  background: #1a1a2e;
}

/* Mapbox GL 控件样式覆盖 */
:deep(.mapboxgl-ctrl-group) {
  background: rgba(30, 41, 59, 0.9);
  border-radius: 8px;
}

:deep(.mapboxgl-ctrl-group button) {
  background-color: transparent;
  border-color: rgba(139, 92, 246, 0.3);
}

:deep(.mapboxgl-ctrl-group button:hover) {
  background-color: rgba(139, 92, 246, 0.2);
}

:deep(.mapboxgl-ctrl-scale) {
  background: rgba(30, 41, 59, 0.9);
  border-color: rgba(139, 92, 246, 0.5);
  color: #e2e8f0;
  font-size: 11px;
}

:deep(.mapboxgl-popup-content) {
  background: rgba(30, 41, 59, 0.95);
  color: #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.3);
}

:deep(.mapboxgl-popup-tip) {
  border-top-color: rgba(30, 41, 59, 0.95);
}

/* 地图控制面板 */
.map-controls-panel {
  position: absolute;
  top: 10px;
  right: 10px;
  width: 180px;
  background: rgba(30, 41, 59, 0.95);
  border-radius: 10px;
  padding: 12px;
  z-index: 1000;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(139, 92, 246, 0.2);
  box-shadow: 0 4px 16px rgba(0, 0, 0, 0.3);
}

.map-control-group {
  margin-bottom: 12px;
}

.map-control-group:last-child {
  margin-bottom: 0;
}

.control-title {
  font-size: 11px;
  font-weight: 600;
  color: #94a3b8;
  margin-bottom: 8px;
  text-transform: uppercase;
  letter-spacing: 0.5px;
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.layer-actions {
  display: flex;
  gap: 4px;
}

.layer-actions .el-button {
  padding: 2px 6px;
  font-size: 10px;
  color: #8b5cf6;
}

/* 底图切换器 */
.basemap-switcher {
  display: flex;
  gap: 6px;
}

.basemap-option {
  flex: 1;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 8px 4px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(139, 92, 246, 0.2);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.2s ease;
  color: #94a3b8;
}

.basemap-option:hover {
  background: rgba(139, 92, 246, 0.1);
  border-color: rgba(139, 92, 246, 0.4);
  color: #c4b5fd;
}

.basemap-option.active {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.2), rgba(99, 102, 241, 0.2));
  border-color: #8b5cf6;
  color: #e2e8f0;
}

.basemap-option span {
  font-size: 10px;
}

/* 图层列表 */
.layer-list {
  max-height: 150px;
  overflow-y: auto;
}

.layer-item {
  display: flex;
  align-items: center;
  gap: 6px;
  padding: 6px 8px;
  margin: 2px 0;
  background: rgba(255, 255, 255, 0.02);
  border-radius: 6px;
  transition: all 0.15s ease;
}

.layer-item:hover {
  background: rgba(139, 92, 246, 0.1);
}

.layer-item.hidden {
  opacity: 0.5;
}

.layer-item.image-layer {
  background: rgba(59, 130, 246, 0.1);
  border: 1px solid rgba(59, 130, 246, 0.2);
}

.layer-item.image-layer:hover {
  background: rgba(59, 130, 246, 0.15);
}

.layer-icon {
  color: #3b82f6;
  font-size: 12px;
}

.layer-divider {
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(148, 163, 184, 0.2), transparent);
  margin: 6px 0;
}

.layer-color {
  width: 10px;
  height: 10px;
  border-radius: 3px;
  flex-shrink: 0;
}

.layer-name {
  flex: 1;
  font-size: 11px;
  color: #e2e8f0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.layer-count {
  font-size: 10px;
  color: #64748b;
  background: rgba(100, 116, 139, 0.2);
  padding: 1px 5px;
  border-radius: 8px;
}

/* 视图按钮 */
.view-buttons {
  display: flex;
  gap: 8px;
}

.view-btn {
  flex: 1;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.03);
  border: 1px solid rgba(139, 92, 246, 0.2);
  border-radius: 8px;
  color: #94a3b8;
  transition: all 0.2s ease;
}

.view-btn:hover {
  background: rgba(139, 92, 246, 0.1);
  border-color: rgba(139, 92, 246, 0.4);
  color: #c4b5fd;
}

.view-btn.active {
  background: linear-gradient(135deg, #8b5cf6, #6366f1);
  border-color: transparent;
  color: white;
  box-shadow: 0 2px 8px rgba(139, 92, 246, 0.4);
}

.view-btn span {
  font-size: 12px;
  font-weight: 500;
}

/* 地图信息 */
.map-info {
  position: absolute;
  bottom: 20px;
  left: 10px;
  background: rgba(30, 41, 59, 0.9);
  padding: 8px 14px;
  border-radius: 8px;
  font-size: 12px;
  color: #94a3b8;
  z-index: 1000;
  display: flex;
  align-items: center;
  gap: 8px;
  backdrop-filter: blur(10px);
  border: 1px solid rgba(139, 92, 246, 0.2);
}

.map-info .el-icon {
  color: #8b5cf6;
}

.mode-badge {
  background: linear-gradient(135deg, #8b5cf6, #6366f1);
  color: white;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: bold;
  text-transform: uppercase;
}
</style>
