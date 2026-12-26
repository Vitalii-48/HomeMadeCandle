document.addEventListener('DOMContentLoaded', () => {

  const config        = document.getElementById('cart-config').dataset;
  const updateBaseUrl = config.updateUrl.replace('/0', '/');
  const removeBaseUrl = config.removeUrl.replace('/0', '/');

  document.querySelectorAll('[data-action="qty-update"]').forEach(el => {
    el.addEventListener('change', async (e) => {
      const index = e.target.dataset.index;
      const qty   = parseInt(e.target.value);
      if (qty < 1) { e.target.value = 1; return; }

      await fetch(updateBaseUrl + index, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ quantity: qty })
      });
      location.reload();
    });
  });

  document.querySelectorAll('[data-action="remove"]').forEach(el => {
    el.addEventListener('click', async (e) => {
      const index = e.currentTarget.dataset.index;
      await fetch(removeBaseUrl + index, { method: 'POST' });
      location.reload();
    });
  });

});
