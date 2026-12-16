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

// 一键复制（催交文案等）：优先 Clipboard API，不可用时退回 execCommand
document.addEventListener('click', async (event) => {
  const button = event.target.closest('[data-copy-target]');
  if (!button) return;
  const source = document.querySelector(button.dataset.copyTarget);
  if (!source) return;
  const text = (source.value || source.textContent || '').trim();
  if (!text) return;

  let copied = false;
  try {
    await navigator.clipboard.writeText(text);
    copied = true;
  } catch (error) {
    copied = false;
  }
  if (!copied) {
    source.focus();
    source.select();
    try {
      copied = document.execCommand('copy');
    } catch (error) {
      copied = false;
    }
  }

  const original = button.innerHTML;
  button.innerHTML = copied
    ? '<i class="bi bi-check2 me-1"></i>已复制'
    : '<i class="bi bi-exclamation-circle me-1"></i>请手动复制';
  button.classList.toggle('btn-outline-success', copied);
  button.classList.toggle('btn-outline-primary', !copied);
  setTimeout(() => {
    button.innerHTML = original;
    button.classList.toggle('btn-outline-success', false);
    button.classList.toggle('btn-outline-primary', true);
  }, 2000);
});
