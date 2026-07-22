<script setup></script>

<template>
  <footer class="app-footer">
    <div class="footer-inner">
      <div class="footer-brand">
        <div class="brand-icon">
          <span class="material-symbols-outlined filled">bolt</span>
        </div>
        <div>
          <div class="brand-text">InterviewPilot</div>
          <div class="brand-sub">AI 驱动的数字面试官</div>
        </div>
      </div>
      <div class="footer-cols">
        <div class="footer-col">
          <h4>产品</h4>
          <router-link to="/">首页</router-link>
          <router-link to="/pricing">价格</router-link>
          <router-link to="/interview/config">开始面试</router-link>
        </div>
        <div class="footer-col">
          <h4>资源</h4>
          <a href="#">使用文档</a>
          <a href="#">常见问题</a>
          <a href="#">更新日志</a>
        </div>
        <div class="footer-col">
          <h4>关于</h4>
          <a href="#">团队介绍</a>
          <a href="#">联系我们</a>
          <a href="#">隐私协议</a>
        </div>
      </div>
    </div>
    <div class="footer-bottom">
      <span>© 2026 InterviewPilot · 让每一次面试都成为通往 offer 的阶梯</span>
    </div>
  </footer>
</template>

<style scoped>
.app-footer {
  background: var(--bg-deep);
  border-top: 1px solid var(--border);
  padding: 56px 24px 24px;
}
.footer-inner {
  max-width: 1200px;
  margin: 0 auto;
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 48px;
}
.footer-brand {
  display: flex;
  align-items: flex-start;
  gap: 12px;
}
.brand-icon {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: var(--gradient-primary);
  display: flex;
  align-items: center;
  justify-content: center;
  color: #fff;
}
.brand-text {
  font-size: 18px;
  font-weight: 700;
  color: var(--text-primary);
}
.brand-sub {
  font-size: 13px;
  color: var(--text-muted);
  margin-top: 4px;
}
.footer-cols {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 32px;
}
.footer-col h4 {
  font-size: 13px;
  font-weight: 700;
  color: var(--text-primary);
  margin-bottom: 14px;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}
.footer-col a {
  display: block;
  color: var(--text-secondary);
  text-decoration: none;
  font-size: 14px;
  padding: 4px 0;
  transition: var(--transition);
}
.footer-col a:hover {
  color: var(--primary-light);
}
.footer-bottom {
  max-width: 1200px;
  margin: 40px auto 0;
  padding-top: 24px;
  border-top: 1px solid var(--border);
  text-align: center;
  font-size: 13px;
  color: var(--text-muted);
}
@media (max-width: 768px) {
  .footer-inner {
    grid-template-columns: 1fr;
    gap: 32px;
  }
  .footer-cols {
    grid-template-columns: repeat(3, 1fr);
    gap: 20px;
  }
}
</style>
