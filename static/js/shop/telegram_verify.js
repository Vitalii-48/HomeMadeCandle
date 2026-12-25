const tgButton = document.getElementById('tg-verify-btn');

tgButton.addEventListener('click', async () => {
  tgButton.disabled = true;
  const { url } = await (await fetch('/verify/telegram/start', { method: 'POST' })).json();
  const link = document.getElementById('tg-link');
  link.href = url;
  link.classList.remove('d-none');

  // Чекаємо, поки клієнт поділиться контактом у боті (до 10 хвилин)
  let attempts = 0;
  const timer = setInterval(async () => {
    const data = await (await fetch('/verify/telegram/status')).json();
    if (!data.verified && ++attempts < 200) return;
    clearInterval(timer);
    tgButton.disabled = data.verified;
    link.classList.add('d-none');
    if (data.verified) {
      document.getElementById('phone').value = data.phone;
      document.getElementById('submit-btn').disabled = false;
      tgButton.textContent = '✅ Номер підтверджено';
    }
  }, 3000);
});
