<template>
  <aside class="tool-panel">
    <!-- 上传区域 -->
    <div class="tool-section">
      <h3>📤 上传图像</h3>
      <el-upload
        ref="uploadRef"
        class="image-uploader"
        :auto-upload="false"
        :show-file-list="false"
        :on-change="handleImageSelect"
        accept="image/*,.tif,.tiff"
        drag
      >
        <el-icon class="upload-icon"><UploadFilled /></el-icon>
        <div class="upload-text">
          拖拽图像到此处，或
          <em>点击上传</em>
        </div>
        <div class="upload-hint">支持 JPG/PNG/TIF 格式</div>
      </el-upload>
      
      <!-- GeoTIFF 信息显示 -->
      <GeoInfoCard v-if="geoInfo" :geoInfo="geoInfo" />
      
      <!-- 示例图像 -->
      <div class="sample-images" v-if="sampleImages.length > 0">
        <span class="sample-label">或使用示例:</span>
        <div class="sample-grid">
          <div 
            v-for="sample in sampleImages" 
            :key="sample.name"
            class="sample-item"
            @click="$emit('loadSample', sample)"
          >
            <img :src="sample.thumb" :alt="sample.name" />
            <span>{{ sample.name }}</span>
          </div>
        </div>
      </div>
    </div>

    <el-divider />

    <!-- SAM 3 核心功能：文本分割 -->
    <TextSegmentSection
      :selectedCategories="selectedCategories"
      :textPrompt="textPrompt"
      :categoryGroups="categoryGroups"
      :quickPresets="quickPresets"
      :isSegmenting="isSegmenting"
      :currentMode="currentMode"
      :imageUrl="imageUrl"
      :progressInfo="progressInfo"
      :isGeoTiff="isGeoTiff"
      :processingMode="processingMode"
      @update:selectedCategories="$emit('update:selectedCategories', $event)"
      @update:textPrompt="$emit('update:textPrompt', $event)"
      @runTextSegmentation="$emit('runTextSegmentation')"
      @update:processingMode="$emit('update:processingMode', $event)"
    />

    <el-divider />

    <!-- 交互式分割 -->
    <InteractiveSection
      :interactiveEnabled="interactiveEnabled"
      :interactionMode="interactionMode"
      :promptPoints="promptPoints"
      :promptBox="promptBox"
      :isSegmenting="isSegmenting"
      :currentMode="currentMode"
      @update:interactiveEnabled="$emit('update:interactiveEnabled', $event)"
      @update:interactionMode="$emit('update:interactionMode', $event)"
      @removePoint="$emit('removePoint', $event)"
      @clearPrompts="$emit('clearPrompts')"
      @clearBox="$emit('clearBox')"
      @runInteractiveSegmentation="$emit('runInteractiveSegmentation')"
    />

    <el-divider />

    <!-- 分割结果 -->
    <SegmentResultSection
      v-if="segmentResult"
      :segmentResult="segmentResult"
      :bestScore="bestScore"
      :selectedMaskIndex="selectedMaskIndex"
      :isRegularizing="isRegularizing"
      :isRegularized="isRegularized"
      @update:selectedMaskIndex="$emit('update:selectedMaskIndex', $event)"
      @exportMask="$emit('exportMask')"
      @regularize="$emit('regularize')"
    />
  </aside>
</template>

<script setup>
import { UploadFilled } from '@element-plus/icons-vue'
import GeoInfoCard from './GeoInfoCard.vue'
import TextSegmentSection from './TextSegmentSection.vue'
import InteractiveSection from './InteractiveSection.vue'
import SegmentResultSection from './SegmentResultSection.vue'

const props = defineProps({
  geoInfo: Object,
  sampleImages: Array,
  selectedCategories: Array,
  textPrompt: String,
  categoryGroups: Array,
  quickPresets: Array,
  isSegmenting: Boolean,
  currentMode: String,
  imageUrl: String,
  progressInfo: Object,
  interactiveEnabled: Boolean,
  interactionMode: String,
  promptPoints: Array,
  promptBox: Object,
  segmentResult: Object,
  bestScore: [String, Number],
  selectedMaskIndex: Number,
  isRegularizing: Boolean,
  isRegularized: Boolean,
  isGeoTiff: Boolean,
  processingMode: String
})

const emit = defineEmits([
  'imageSelect',
  'loadSample',
  'update:selectedCategories',
  'update:textPrompt',
  'runTextSegmentation',
  'update:interactiveEnabled',
  'update:interactionMode',
  'removePoint',
  'clearPrompts',
  'clearBox',
  'runInteractiveSegmentation',
  'update:selectedMaskIndex',
  'exportMask',
  'regularize',
  'update:processingMode'
])

const handleImageSelect = (file) => {
  emit('imageSelect', file)
}
</script>

<style scoped>
.tool-panel {
  width: 100%;
  height: 100%;
  background: rgba(30, 41, 59, 0.6);
  backdrop-filter: blur(10px);
  padding: 20px;
  overflow-y: auto;
  box-sizing: border-box;
}

.tool-section {
  margin-bottom: 8px;
}

.tool-section h3 {
  font-size: 14px;
  font-weight: 600;
  margin: 0 0 12px 0;
  color: #f1f5f9;
  display: flex;
  align-items: center;
  gap: 8px;
}

/* 上传区域 */
.image-uploader {
  width: 100%;
}

.image-uploader :deep(.el-upload-dragger) {
  background: rgba(15, 23, 42, 0.6);
  border: 2px dashed rgba(139, 92, 246, 0.4);
  border-radius: 12px;
  padding: 24px;
  transition: all 0.3s;
}

.image-uploader :deep(.el-upload-dragger:hover) {
  border-color: #8b5cf6;
  background: rgba(139, 92, 246, 0.1);
}

.upload-icon {
  font-size: 40px;
  color: #8b5cf6;
  margin-bottom: 8px;
}

.upload-text {
  color: #94a3b8;
  font-size: 13px;
}

.upload-text em {
  color: #a855f7;
  font-style: normal;
}

.upload-hint {
  margin-top: 8px;
  font-size: 11px;
  color: #64748b;
}

/* 示例图像 */
.sample-images {
  margin-top: 12px;
}

.sample-label {
  font-size: 12px;
  color: #64748b;
}

.sample-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-top: 8px;
}

.sample-item {
  cursor: pointer;
  border-radius: 8px;
  overflow: hidden;
  border: 2px solid transparent;
  transition: all 0.2s;
}

.sample-item:hover {
  border-color: #8b5cf6;
}

.sample-item img {
  width: 100%;
  aspect-ratio: 1;
  object-fit: cover;
}

.sample-item span {
  display: block;
  text-align: center;
  font-size: 11px;
  padding: 4px;
  background: rgba(0, 0, 0, 0.5);
}

.el-divider {
  margin: 16px 0;
  border-color: rgba(139, 92, 246, 0.2);
}
</style>
