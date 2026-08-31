<template>
  <footer class="site-footer">
    <div class="footer-inner">
      <div class="footer-brand">
        <div class="footer-logo-row">
          <span class="material-symbols-outlined filled" style="color: var(--primary); font-size: 24px;">eco</span>
          <span class="footer-logo">InterviewPilot</span>
        </div>
        <p class="footer-desc">精准面试准备。为现代工程师打造的高端、护眼技术面试训练平台。</p>
      </div>
      <div class="footer-links">
        <div>
          <h4>产品</h4>
          <a href="#">功能特性</a>
          <a href="#">价格方案</a>
          <a href="#">企业版</a>
          <a href="#">更新日志</a>
        </div>
        <div>
          <h4>公司</h4>
          <a href="#">关于我们</a>
          <a href="#">加入我们</a>
          <a href="#">客户支持</a>
          <a href="#">联系我们</a>
        </div>
        <div>
          <h4>法律</h4>
          <a href="#">隐私政策</a>
          <a href="#">服务条款</a>
          <a href="#">Cookie 政策</a>
        </div>
      </div>
    </div>
    <div class="footer-bottom">
      <p>&copy; 2024 InterviewPilot. 精准备考，胜券在握。</p>
    </div>
  </footer>
</template>

<script setup>
</script>

<style scoped>
.site-footer {
  background: var(--bg-sidebar);
  border-top: 1px solid var(--border);
  padding: 40px 24px 24px;
}

.footer-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  flex-wrap: wrap;
  gap: 32px;
}

.footer-brand {
  display: flex;
  flex-direction: column;
  gap: 8px;
  min-width: 200px;
}

.footer-logo-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.footer-logo {
  font-size: 18px;
  font-weight: 700;
  color: var(--primary);
}

.footer-desc {
  font-size: 13px;
  color: var(--text-secondary);
  line-height: 1.5;
}

.footer-links {
  display: flex;
  gap: 48px;
  flex-wrap: wrap;
}

.footer-links h4 {
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  color: var(--text-secondary);
  margin-bottom: 12px;
}

.footer-links a {
  display: block;
  font-size: 13px;
  color: var(--text-secondary);
  text-decoration: none;
  transition: color 0.2s;
  margin-bottom: 8px;
}

.footer-links a:hover {
  color: var(--primary);
}

.footer-bottom {
  max-width: 1200px;
  margin: 32px auto 0;
  padding-top: 24px;
  border-top: 1px solid var(--border);
  text-align: center;
}

.footer-bottom p {
  font-size: 12px;
  color: var(--text-muted);
}

@media (max-width: 768px) {
  .site-footer {
    padding: 24px 16px 16px;
  }
  .footer-inner {
    flex-direction: column;
    align-items: center;
    text-align: center;
  }
  .footer-links {
    justify-content: center;
    gap: 24px;
  }
}
</style>
