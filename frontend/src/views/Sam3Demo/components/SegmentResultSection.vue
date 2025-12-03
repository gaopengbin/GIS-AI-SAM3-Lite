<template>
  <div class="tool-section">
    <h3>📊 分割结果</h3>
    <div class="result-stats">
      <div class="stat-item">
        <span class="stat-value">{{ segmentResult.count || segmentResult.masks?.length || 0 }}</span>
        <span class="stat-label">检测目标</span>
      </div>
      <div class="stat-item">
        <span class="stat-value">{{ bestScore }}%</span>
        <span class="stat-label">置信度</span>
      </div>
    </div>
    
    <!-- 多掩膜选择 -->
    <div v-if="segmentResult.masks?.length > 1" class="mask-selector">
      <span class="selector-label">选择掩膜:</span>
      <div class="mask-options">
        <div 
          v-for="(mask, idx) in segmentResult.masks" 
          :key="idx"
          class="mask-option"
          :class="{ active: selectedMaskIndex === idx }"
          @click="$emit('update:selectedMaskIndex', idx)"
        >
          <span class="mask-num">#{{ idx + 1 }}</span>
          <span class="mask-score">{{ (mask.score * 100).toFixed(0) }}%</span>
        </div>
      </div>
    </div>
    
    <!-- 操作按钮组 -->
    <div class="action-buttons">
      <el-button 
        class="regularize-btn" 
        :loading="isRegularizing"
        :disabled="!segmentResult.count && !segmentResult.masks?.length"
        @click="$emit('regularize')"
      >
        <el-icon v-if="!isRegularizing"><Grid /></el-icon>
        {{ isRegularizing ? '规整化中...' : '建筑物规整化' }}
      </el-button>
      
      <el-button class="export-btn" @click="$emit('exportMask')">
        <el-icon><Download /></el-icon>
        导出掩膜
      </el-button>
    </div>
    
    <!-- 规整化提示 -->
    <div v-if="isRegularized" class="regularize-tip">
      <el-icon><SuccessFilled /></el-icon>
      <span>已完成规整化处理</span>
    </div>
  </div>
</template>

<script setup>
import { Download, Grid, SuccessFilled } from '@element-plus/icons-vue'

defineProps({
  segmentResult: Object,
  bestScore: [String, Number],
  selectedMaskIndex: Number,
  isRegularizing: Boolean,
  isRegularized: Boolean
})

defineEmits(['update:selectedMaskIndex', 'exportMask', 'regularize'])
</script>

<style scoped>
.tool-section h3 {
  font-size: 14px;
  font-weight: 600;
  margin: 0 0 12px 0;
  color: #f1f5f9;
}

.result-stats {
  display: flex;
  gap: 16px;
  margin-bottom: 16px;
}

.stat-item {
  flex: 1;
  text-align: center;
  padding: 12px;
  background: rgba(139, 92, 246, 0.1);
  border-radius: 10px;
}

.stat-value {
  display: block;
  font-size: 24px;
  font-weight: 700;
  color: #a855f7;
}

.stat-label {
  font-size: 12px;
  color: #94a3b8;
}

.mask-selector {
  margin-bottom: 16px;
}

.selector-label {
  font-size: 12px;
  color: #94a3b8;
  display: block;
  margin-bottom: 8px;
}

.mask-options {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(60px, 1fr));
  gap: 8px;
  max-height: 200px;
  overflow-y: auto;
  padding: 8px;
  background: rgba(15, 23, 42, 0.4);
  border: 1px solid rgba(139, 92, 246, 0.2);
  border-radius: 8px;
}

.mask-option {
  text-align: center;
  padding: 6px 4px;
  background: rgba(15, 23, 42, 0.6);
  border: 1px solid rgba(139, 92, 246, 0.3);
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
}

.mask-option:hover {
  border-color: #8b5cf6;
}

.mask-option.active {
  background: rgba(139, 92, 246, 0.3);
  border-color: #8b5cf6;
}

.mask-num {
  display: block;
  font-size: 14px;
  font-weight: 600;
}

.mask-score {
  font-size: 11px;
  color: #94a3b8;
}

.export-btn {
  width: 100%;
  background: transparent;
  border: 1px solid rgba(139, 92, 246, 0.4);
  color: #a855f7;
}

.export-btn:hover {
  background: rgba(139, 92, 246, 0.1);
  border-color: #8b5cf6;
}

.action-buttons {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.regularize-btn {
  width: 100%;
  background: linear-gradient(135deg, #059669, #10b981);
  border: none;
  color: white;
  font-weight: 600;
}

.regularize-btn:hover {
  background: linear-gradient(135deg, #047857, #059669);
}

.regularize-btn:disabled {
  background: rgba(5, 150, 105, 0.3);
  cursor: not-allowed;
}

.regularize-tip {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 12px;
  padding: 10px;
  background: rgba(34, 197, 94, 0.1);
  border: 1px solid rgba(34, 197, 94, 0.3);
  border-radius: 8px;
  color: #22c55e;
  font-size: 13px;
}

.regularize-tip .el-icon {
  font-size: 16px;
}
</style>
