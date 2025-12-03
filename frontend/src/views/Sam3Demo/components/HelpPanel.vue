<template>
  <el-drawer
    :model-value="visible"
    @update:model-value="$emit('update:visible', $event)"
    title="帮助与使用指南"
    direction="rtl"
    size="380px"
    :with-header="true"
    class="help-drawer"
  >
    <!-- SAM 3 特性介绍 -->
    <div class="help-section highlight">
      <h3>🚀 SAM 3 功能</h3>
      <div class="feature-cards">
        <div class="feature-card">
          <div class="feature-icon">📝</div>
          <div class="feature-content">
            <strong>文本语义分割</strong>
            <p>直接理解自然语言描述，识别指定目标</p>
          </div>
        </div>
        <div class="feature-card">
          <div class="feature-icon">🗺️</div>
          <div class="feature-content">
            <strong>GeoTIFF 支持</strong>
            <p>读取遥感影像坐标，输出矢量 GeoJSON</p>
          </div>
        </div>
        <div class="feature-card">
          <div class="feature-icon">🎯</div>
          <div class="feature-content">
            <strong>多类别识别</strong>
            <p>同时识别多种目标，分类显示结果</p>
          </div>
        </div>
        <div class="feature-card">
          <div class="feature-icon">🌍</div>
          <div class="feature-content">
            <strong>多语言支持</strong>
            <p>支持中英文等多种语言描述</p>
          </div>
        </div>
      </div>
    </div>

    <el-divider />

    <!-- 使用技巧 -->
    <div class="help-section">
      <h3>💡 使用技巧</h3>
      <ul class="tips-list">
        <li><strong>文本分割:</strong> 使用简洁明确的描述，如 "建筑物" 或 "道路"</li>
        <li><strong>多类别:</strong> 可同时选择多个类别，用逗号分隔</li>
        <li><strong>GeoTIFF:</strong> 上传 TIF 遥感影像，结果可导出为 GeoJSON</li>
        <li><strong>交互模式:</strong> 点击添加前景点，右键添加背景点</li>
        <li><strong>框选模式:</strong> 按住鼠标拖动绘制选择框</li>
      </ul>
    </div>

    <el-divider />

    <!-- 快捷键说明 -->
    <div class="help-section">
      <h3>⌨️ 操作说明</h3>
      <div class="shortcuts-list">
        <div class="shortcut-item">
          <span class="shortcut-key">鼠标滚轮</span>
          <span class="shortcut-desc">缩放图像</span>
        </div>
        <div class="shortcut-item">
          <span class="shortcut-key">Alt + 拖动</span>
          <span class="shortcut-desc">平移画布</span>
        </div>
        <div class="shortcut-item">
          <span class="shortcut-key">鼠标中键</span>
          <span class="shortcut-desc">平移画布</span>
        </div>
        <div class="shortcut-item">
          <span class="shortcut-key">左键点击</span>
          <span class="shortcut-desc">添加前景点/绘制框</span>
        </div>
        <div class="shortcut-item">
          <span class="shortcut-key">右键点击</span>
          <span class="shortcut-desc">添加背景点</span>
        </div>
      </div>
    </div>

    <el-divider />

    <!-- 关于 -->
    <div class="help-section about-section">
      <h3>ℹ️ 关于</h3>
      <p class="about-text">
        GIS-AI SAM3 Lite 是基于 Segment Anything Model 3 的智能分割工具，
        专为 GIS 遥感影像分析设计，支持文本语义分割和交互式分割。
      </p>
      <div class="version-info">
        <span>版本: 1.0.0</span>
      </div>
    </div>
  </el-drawer>
</template>

<script setup>
defineProps({
  visible: { type: Boolean, default: false }
})

defineEmits(['update:visible'])
</script>

<!-- 全局样式用于 Drawer（Teleport 到 body） -->
<style>
.help-drawer.el-drawer {
  background: #1e293b !important;
}

.help-drawer .el-drawer__header {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.2), rgba(168, 85, 247, 0.15));
  border-bottom: 1px solid rgba(139, 92, 246, 0.3);
  margin-bottom: 0;
  padding: 16px 20px;
}

.help-drawer .el-drawer__title {
  font-size: 16px;
  font-weight: 600;
  color: #e2e8f0;
}

.help-drawer .el-drawer__close-btn {
  color: #94a3b8;
}

.help-drawer .el-drawer__close-btn:hover {
  color: #e2e8f0;
}

.help-drawer .el-drawer__body {
  background: #1e293b;
  padding: 20px;
}

.help-drawer .el-divider {
  border-color: rgba(139, 92, 246, 0.2);
  margin: 16px 0;
}
</style>

<!-- 组件内部样式 -->
<style scoped>

.help-section {
  margin-bottom: 16px;
}

.help-section h3 {
  font-size: 15px;
  font-weight: 600;
  color: #e2e8f0;
  margin: 0 0 14px;
}

.help-section.highlight {
  background: linear-gradient(135deg, rgba(139, 92, 246, 0.15), rgba(168, 85, 247, 0.1));
  margin: -20px -20px 20px;
  padding: 20px;
  border-bottom: 1px solid rgba(139, 92, 246, 0.2);
}

.feature-cards {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.feature-card {
  display: flex;
  gap: 12px;
  padding: 10px 12px;
  background: rgba(255, 255, 255, 0.04);
  border-radius: 10px;
  transition: background 0.2s ease;
}

.feature-card:hover {
  background: rgba(255, 255, 255, 0.08);
}

.feature-icon {
  font-size: 24px;
  flex-shrink: 0;
}

.feature-content strong {
  display: block;
  font-size: 13px;
  color: #e2e8f0;
  margin-bottom: 4px;
}

.feature-content p {
  font-size: 12px;
  color: #94a3b8;
  margin: 0;
  line-height: 1.5;
}

.tips-list {
  margin: 0;
  padding: 0 0 0 18px;
  font-size: 13px;
  color: #94a3b8;
  line-height: 2;
}

.tips-list strong {
  color: #c4b5fd;
}

.shortcuts-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.shortcut-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: rgba(255, 255, 255, 0.03);
  border-radius: 8px;
}

.shortcut-key {
  font-size: 12px;
  font-family: 'Consolas', 'Monaco', monospace;
  color: #a78bfa;
  background: rgba(139, 92, 246, 0.15);
  padding: 4px 8px;
  border-radius: 4px;
}

.shortcut-desc {
  font-size: 12px;
  color: #94a3b8;
}

.about-section {
  margin-bottom: 0;
}

.about-text {
  font-size: 13px;
  color: #94a3b8;
  line-height: 1.7;
  margin: 0 0 12px;
}

.version-info {
  font-size: 11px;
  color: #64748b;
  text-align: right;
}
</style>
