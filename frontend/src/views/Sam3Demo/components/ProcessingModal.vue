<template>
  <Teleport to="body">
    <Transition name="modal-fade">
      <div v-if="visible" class="custom-modal-overlay" @click.self="$emit('close')">
        <div class="custom-modal processing-modal">
          <!-- 弹框头部 -->
          <div class="custom-modal-header">
            <h3 class="custom-modal-title">🔧 标准化处理配置</h3>
            <button class="custom-modal-close" @click="$emit('close')">
              <el-icon><Close /></el-icon>
            </button>
          </div>
          
          <!-- 弹框内容 -->
          <div class="custom-modal-body">
            <!-- 预设选择 -->
            <div class="modal-section">
              <h4 class="modal-section-title">🎯 处理预设</h4>
              <div class="preset-buttons">
                <button 
                  v-for="preset in ['default', 'buildings', 'roads', 'water']" 
                  :key="preset"
                  class="preset-btn"
                  :class="{ active: processingPreset === preset }"
                  @click="$emit('update:processingPreset', preset)"
                >
                  {{ { default: '默认', buildings: '建筑物', roads: '道路', water: '水体' }[preset] }}
                </button>
              </div>
              <p class="modal-hint">{{ presetDescriptions[processingPreset] }}</p>
            </div>
            
            <div class="modal-divider"></div>
            
            <!-- 掩膜预处理参数 -->
            <div class="modal-section">
              <div class="modal-section-header">
                <h4 class="modal-section-title">🔬 掩膜预处理</h4>
                <label class="custom-switch">
                  <input type="checkbox" v-model="config.morphology_enabled">
                  <span class="switch-slider"></span>
                </label>
              </div>
              <div class="modal-grid" v-if="config.morphology_enabled">
                <div class="modal-field">
                  <label class="modal-label">形态学核大小</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.morphology_kernel_size" 
                    :min="1" 
                    :max="15" 
                    step="2"
                  />
                </div>
                <div class="modal-field">
                  <label class="modal-label">最小面积(px)</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.min_area_pixels" 
                    :min="0" 
                    :max="10000"
                    step="10"
                  />
                </div>
                <div class="modal-field">
                  <label class="modal-label">填充孔洞</label>
                  <label class="custom-switch">
                    <input type="checkbox" v-model="config.fill_holes">
                    <span class="switch-slider"></span>
                  </label>
                </div>
                <div class="modal-field" v-if="config.fill_holes">
                  <label class="modal-label">最大孔洞面积</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.max_hole_area" 
                    :min="0" 
                    :max="5000"
                    step="50"
                  />
                </div>
              </div>
            </div>
            
            <div class="modal-divider"></div>
            
            <!-- 几何优化参数 -->
            <div class="modal-section">
              <h4 class="modal-section-title">📐 几何优化</h4>
              <div class="modal-grid">
                <div class="modal-field">
                  <label class="modal-label">简化容差(px)</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.simplify_tolerance" 
                    :min="0" 
                    :max="10" 
                    step="0.1"
                  />
                </div>
                <div class="modal-field">
                  <label class="modal-label">平滑迭代</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.smooth_iterations" 
                    :min="0" 
                    :max="10" 
                    step="1"
                  />
                </div>
                <div class="modal-field full-width highlight-field">
                  <label class="modal-label">
                    🏢 建筑物正交化（横平竖直）
                    <span class="modal-tip" title="启用后，建筑物边界将调整为水平/垂直方向，符合GIS数据规范">?</span>
                  </label>
                  <div class="switch-with-desc">
                    <label class="custom-switch">
                      <input type="checkbox" v-model="config.regularize_enabled">
                      <span class="switch-slider"></span>
                    </label>
                    <span class="switch-desc">{{ config.regularize_enabled ? '已启用' : '已禁用' }}</span>
                  </div>
                </div>
                <div class="modal-field" v-if="config.regularize_enabled">
                  <label class="modal-label">角度阈值(°)</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.regularize_threshold" 
                    :min="1" 
                    :max="30" 
                    step="1"
                  />
                </div>
              </div>
            </div>
            
            <div class="modal-divider"></div>
            
            <!-- 拓扑处理参数 -->
            <div class="modal-section">
              <h4 class="modal-section-title">🔗 拓扑处理</h4>
              <div class="modal-grid">
                <div class="modal-field">
                  <label class="modal-label">移除重叠</label>
                  <label class="custom-switch">
                    <input type="checkbox" v-model="config.remove_overlaps">
                    <span class="switch-slider"></span>
                  </label>
                </div>
                <div class="modal-field" v-if="config.remove_overlaps">
                  <label class="modal-label">
                    重叠阈值(%)
                    <span class="modal-tip" title="当重叠面积占要素的比例超过此阈值时，才会消除重叠部分">?</span>
                  </label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.overlap_threshold" 
                    :min="0" 
                    :max="100"
                    step="5"
                  />
                </div>
                <div class="modal-field">
                  <label class="modal-label">填充间隙</label>
                  <label class="custom-switch">
                    <input type="checkbox" v-model="config.fill_gaps">
                    <span class="switch-slider"></span>
                  </label>
                </div>
                <div class="modal-field" v-if="config.fill_gaps">
                  <label class="modal-label">间隙阈值(px)</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.gap_threshold" 
                    :min="0" 
                    :max="50"
                    step="1"
                  />
                </div>
                <div class="modal-field">
                  <label class="modal-label">合并相邻</label>
                  <label class="custom-switch">
                    <input type="checkbox" v-model="config.merge_adjacent">
                    <span class="switch-slider"></span>
                  </label>
                </div>
                <div class="modal-field" v-if="config.merge_adjacent">
                  <label class="modal-label">合并距离</label>
                  <input 
                    type="number" 
                    class="modal-input"
                    v-model.number="config.merge_distance" 
                    :min="0" 
                    :max="20"
                    step="0.5"
                  />
                </div>
              </div>
            </div>
            
            <!-- 处理进度 -->
            <div v-if="isProcessing" class="modal-progress">
              <div class="progress-bar">
                <div class="progress-fill" :style="{ width: processingProgress + '%' }"></div>
              </div>
              <p class="progress-text">{{ processingMessage }}</p>
            </div>
            
            <!-- 处理结果 -->
            <div v-if="lastProcessingResult" class="modal-result">
              <div 
                class="result-alert"
                :class="lastProcessingResult.success ? 'result-success' : 'result-error'"
              >
                <span class="result-icon">{{ lastProcessingResult.success ? '✓' : '✗' }}</span>
                <div class="result-content">
                  <strong>{{ lastProcessingResult.success ? '处理完成' : '处理失败' }}</strong>
                  <p>{{ lastProcessingResult.message }}</p>
                </div>
              </div>
              <div v-if="lastProcessingResult.quality_report" class="quality-report">
                <h5>📊 质量报告</h5>
                <div class="report-grid">
                  <div class="report-item">
                    <span class="report-label">总要素</span>
                    <span class="report-value">{{ lastProcessingResult.quality_report.total_features }}</span>
                  </div>
                  <div class="report-item">
                    <span class="report-label">有效要素</span>
                    <span class="report-value">{{ lastProcessingResult.quality_report.valid_features }}</span>
                  </div>
                  <div class="report-item">
                    <span class="report-label">平均顶点</span>
                    <span class="report-value">{{ lastProcessingResult.quality_report.avg_vertices?.toFixed(1) || 'N/A' }}</span>
                  </div>
                  <div class="report-item">
                    <span class="report-label">平均面积</span>
                    <span class="report-value">{{ lastProcessingResult.quality_report.avg_area?.toFixed(0) || 'N/A' }}</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
          
          <!-- 弹框底部 -->
          <div class="custom-modal-footer">
            <button class="modal-btn modal-btn-default" @click="$emit('reset')">重置配置</button>
            <button class="modal-btn modal-btn-default" @click="$emit('close')">关闭</button>
            <button 
              class="modal-btn modal-btn-primary" 
              :disabled="isProcessing"
              @click="$emit('run')"
            >
              <span v-if="isProcessing" class="btn-loading"></span>
              <span v-else>🔄</span>
              执行处理
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { Close } from '@element-plus/icons-vue'

const props = defineProps({
  visible: Boolean,
  processingPreset: String,
  config: Object,
  presetDescriptions: Object,
  isProcessing: Boolean,
  processingProgress: Number,
  processingMessage: String,
  lastProcessingResult: Object
})

defineEmits(['close', 'update:processingPreset', 'reset', 'run'])
</script>

<style scoped>
/* 弹框过渡动画 */
.modal-fade-enter-active,
.modal-fade-leave-active {
  transition: opacity 0.3s ease;
}

.modal-fade-enter-active .custom-modal,
.modal-fade-leave-active .custom-modal {
  transition: transform 0.3s ease, opacity 0.3s ease;
}

.modal-fade-enter-from,
.modal-fade-leave-to {
  opacity: 0;
}

.modal-fade-enter-from .custom-modal,
.modal-fade-leave-to .custom-modal {
  transform: scale(0.9) translateY(-20px);
  opacity: 0;
}

/* 遮罩层 */
.custom-modal-overlay {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(0, 0, 0, 0.7);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
}

/* 弹框主体 */
.custom-modal {
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
  border: 1px solid rgba(139, 92, 246, 0.4);
  border-radius: 16px;
  box-shadow: 0 25px 50px -12px rgba(0, 0, 0, 0.6), 0 0 40px rgba(139, 92, 246, 0.2);
  max-height: 85vh;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.processing-modal {
  width: 680px;
  max-width: 90vw;
}

/* 弹框头部 */
.custom-modal-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 20px 24px;
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(168, 85, 247, 0.08) 100%);
  border-bottom: 1px solid rgba(139, 92, 246, 0.3);
}

.custom-modal-title {
  margin: 0;
  font-size: 18px;
  font-weight: 600;
  color: #f8fafc;
}

.custom-modal-close {
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
  background: rgba(255, 255, 255, 0.05);
  border: 1px solid rgba(255, 255, 255, 0.1);
  border-radius: 8px;
  color: #94a3b8;
  cursor: pointer;
  transition: all 0.2s;
}

.custom-modal-close:hover {
  background: rgba(139, 92, 246, 0.2);
  border-color: rgba(139, 92, 246, 0.4);
  color: #8b5cf6;
}

/* 弹框内容 */
.custom-modal-body {
  flex: 1;
  padding: 24px;
  overflow-y: auto;
  color: #e2e8f0;
}

/* 弹框底部 */
.custom-modal-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 24px;
  background: rgba(15, 23, 42, 0.6);
  border-top: 1px solid rgba(139, 92, 246, 0.25);
}

/* 弹框内部区块 */
.modal-section {
  margin-bottom: 20px;
}

.modal-section:last-child {
  margin-bottom: 0;
}

.modal-section-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 16px;
}

.modal-section-title {
  margin: 0 0 16px 0;
  font-size: 14px;
  font-weight: 600;
  color: #f1f5f9;
}

.modal-section-header .modal-section-title {
  margin-bottom: 0;
}

.modal-divider {
  height: 1px;
  background: linear-gradient(90deg, transparent, rgba(139, 92, 246, 0.3), transparent);
  margin: 20px 0;
}

/* 预设按钮组 */
.preset-buttons {
  display: flex;
  gap: 8px;
  margin-bottom: 12px;
}

.preset-btn {
  flex: 1;
  padding: 10px 16px;
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(139, 92, 246, 0.3);
  border-radius: 8px;
  color: #94a3b8;
  font-size: 13px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.preset-btn:hover {
  background: rgba(139, 92, 246, 0.1);
  border-color: rgba(139, 92, 246, 0.5);
  color: #c4b5fd;
}

.preset-btn.active {
  background: linear-gradient(135deg, #8b5cf6, #7c3aed);
  border-color: #8b5cf6;
  color: white;
}

.modal-hint {
  margin: 0;
  padding: 12px;
  background: rgba(15, 23, 42, 0.4);
  border-left: 3px solid #8b5cf6;
  border-radius: 0 6px 6px 0;
  font-size: 12px;
  color: #94a3b8;
  line-height: 1.5;
}

/* 表单网格 */
.modal-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 16px;
}

.modal-field {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.modal-field.full-width {
  grid-column: span 2;
}

.modal-field.highlight-field {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), rgba(168, 85, 247, 0.08));
  padding: 12px;
  border-radius: 8px;
  border: 1px solid rgba(139, 92, 246, 0.3);
}

.switch-with-desc {
  display: flex;
  align-items: center;
  gap: 12px;
}

.switch-desc {
  font-size: 12px;
  color: #8b5cf6;
  font-weight: 500;
}

.modal-label {
  font-size: 12px;
  color: #cbd5e1;
  display: flex;
  align-items: center;
  gap: 6px;
}

.modal-tip {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 16px;
  height: 16px;
  background: rgba(139, 92, 246, 0.2);
  border-radius: 50%;
  font-size: 10px;
  color: #8b5cf6;
  cursor: help;
}

.modal-input {
  width: 100%;
  padding: 8px 12px;
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(139, 92, 246, 0.25);
  border-radius: 6px;
  color: #e2e8f0;
  font-size: 13px;
  outline: none;
  transition: all 0.2s;
}

.modal-input:hover {
  border-color: rgba(139, 92, 246, 0.5);
}

.modal-input:focus {
  border-color: #8b5cf6;
  box-shadow: 0 0 0 3px rgba(139, 92, 246, 0.15);
}

/* 自定义开关 */
.custom-switch {
  position: relative;
  display: inline-block;
  width: 40px;
  height: 22px;
}

.custom-switch input {
  opacity: 0;
  width: 0;
  height: 0;
}

.switch-slider {
  position: absolute;
  cursor: pointer;
  top: 0;
  left: 0;
  right: 0;
  bottom: 0;
  background: rgba(71, 85, 105, 0.6);
  border: 1px solid rgba(100, 116, 139, 0.3);
  border-radius: 22px;
  transition: all 0.3s;
}

.switch-slider::before {
  content: '';
  position: absolute;
  height: 16px;
  width: 16px;
  left: 2px;
  bottom: 2px;
  background: white;
  border-radius: 50%;
  transition: all 0.3s;
}

.custom-switch input:checked + .switch-slider {
  background: linear-gradient(135deg, #8b5cf6, #a855f7);
  border-color: #8b5cf6;
}

.custom-switch input:checked + .switch-slider::before {
  transform: translateX(18px);
}

/* 进度条 */
.modal-progress {
  margin-top: 20px;
  padding: 16px;
  background: rgba(15, 23, 42, 0.4);
  border-radius: 8px;
  border: 1px solid rgba(139, 92, 246, 0.15);
}

.progress-bar {
  height: 8px;
  background: rgba(30, 41, 59, 0.6);
  border-radius: 4px;
  overflow: hidden;
}

.progress-fill {
  height: 100%;
  background: linear-gradient(90deg, #8b5cf6, #a855f7);
  border-radius: 4px;
  transition: width 0.3s ease;
}

.progress-text {
  text-align: center;
  margin: 8px 0 0 0;
  font-size: 12px;
  color: #94a3b8;
}

/* 结果显示 */
.modal-result {
  margin-top: 20px;
}

.result-alert {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  padding: 16px;
  border-radius: 8px;
  margin-bottom: 16px;
}

.result-success {
  background: rgba(16, 185, 129, 0.1);
  border: 1px solid rgba(16, 185, 129, 0.3);
}

.result-error {
  background: rgba(239, 68, 68, 0.1);
  border: 1px solid rgba(239, 68, 68, 0.3);
}

.result-icon {
  width: 24px;
  height: 24px;
  display: flex;
  align-items: center;
  justify-content: center;
  border-radius: 50%;
  font-size: 14px;
  font-weight: bold;
}

.result-success .result-icon {
  background: rgba(16, 185, 129, 0.2);
  color: #10b981;
}

.result-error .result-icon {
  background: rgba(239, 68, 68, 0.2);
  color: #ef4444;
}

.result-content strong {
  display: block;
  color: #f1f5f9;
  margin-bottom: 4px;
}

.result-content p {
  margin: 0;
  font-size: 13px;
  color: #94a3b8;
}

.quality-report {
  background: rgba(15, 23, 42, 0.3);
  border-radius: 8px;
  padding: 16px;
  border: 1px solid rgba(139, 92, 246, 0.1);
}

.quality-report h5 {
  margin: 0 0 12px 0;
  font-size: 13px;
  color: #f1f5f9;
}

.report-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
}

.report-item {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  padding: 10px;
  background: rgba(30, 41, 59, 0.5);
  border-radius: 6px;
}

.report-label {
  font-size: 11px;
  color: #94a3b8;
}

.report-value {
  font-size: 16px;
  font-weight: 600;
  color: #8b5cf6;
}

/* 弹框按钮 */
.modal-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 10px 20px;
  border-radius: 8px;
  font-size: 14px;
  font-weight: 500;
  cursor: pointer;
  transition: all 0.2s;
}

.modal-btn-default {
  background: rgba(30, 41, 59, 0.6);
  border: 1px solid rgba(139, 92, 246, 0.3);
  color: #cbd5e1;
}

.modal-btn-default:hover {
  background: rgba(139, 92, 246, 0.1);
  border-color: rgba(139, 92, 246, 0.5);
  color: #f1f5f9;
}

.modal-btn-primary {
  background: linear-gradient(135deg, #8b5cf6, #7c3aed);
  border: 1px solid #8b5cf6;
  color: white;
}

.modal-btn-primary:hover:not(:disabled) {
  background: linear-gradient(135deg, #a78bfa, #8b5cf6);
  border-color: #a78bfa;
}

.modal-btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

.btn-loading {
  width: 14px;
  height: 14px;
  border: 2px solid rgba(255, 255, 255, 0.3);
  border-top-color: white;
  border-radius: 50%;
  animation: spin 1s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}
</style>
