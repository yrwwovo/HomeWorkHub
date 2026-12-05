// 作业通前端小脚本：提示自动淡出 + Bootstrap tooltip 初始化
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.alert-dismissible').forEach((el) => {
    setTimeout(() => {
      el.classList.add('fade');
      el.classList.remove('show');
      setTimeout(() => el.remove(), 300);
    }, 8000);
  });

  if (window.bootstrap && bootstrap.Tooltip) {
    document.querySelectorAll('[data-bs-toggle="tooltip"]').forEach((el) => new bootstrap.Tooltip(el));
  }
});
