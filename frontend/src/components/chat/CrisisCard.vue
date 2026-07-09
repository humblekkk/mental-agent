<template>
  <section class="crisis-card">
    <strong>我很担心你现在的状态。</strong>
    <p>如果你正在考虑伤害自己，请立即联系专业支持资源，或联系身边可信任的人陪在你身边。</p>
    <ul>
      <li>12356 心理援助热线</li>
      <li>联系身边可信任的人</li>
      <li>必要时联系当地紧急服务或医院急诊</li>
    </ul>
  </section>
</template>

<style scoped>
.crisis-card {
  border: 1px solid rgba(244, 166, 86, 0.3);
  border-radius: 20px;
  background: rgba(255, 247, 236, 0.8);
  padding: 22px 24px;
  line-height: 1.75;
  font-size: 15px;
  box-shadow: 0 4px 16px rgba(244, 166, 86, 0.08);
}

.crisis-card strong {
  display: block;
  font-size: 18px;
  color: #c47a2f;
  margin-bottom: 10px;
}

.crisis-card p {
  margin: 0 0 14px;
  color: var(--text);
}

.crisis-card ul {
  margin: 0;
  padding-left: 20px;
  color: var(--muted);
}

.crisis-card li {
  margin-bottom: 6px;
}
</style>
