// static/js/shop/checkout.js
// JS для сторінки оформлення замовлення (templates/shop/checkout.html)
// URL для API передаються через data-атрибути #api-urls у шаблоні

document.addEventListener('DOMContentLoaded', () => {

  // Зчитуємо всі API URL з одного прихованого div у шаблоні
  const apiUrls = document.getElementById('api-urls').dataset;

  // ─────────────────────────────────────────────
  // СПОСІБ ЗВ'ЯЗКУ: показуємо лише потрібні поля
  // ─────────────────────────────────────────────
  const method    = document.getElementById('contact-method');
  const phoneInput = document.getElementById('phone');
  const codeInput = document.getElementById('code-input');
  const submitBtn = document.getElementById('submit-btn');
  const tgButton  = document.getElementById('tg-verify-btn');
  const tgLink    = document.getElementById('tg-link');
  let timer = null;

  const show = (id, visible) => document.getElementById(id).classList.toggle('d-none', !visible);
  const usesBot = () => method.value === 'telegram' && method.dataset.telegram === 'bot';

  // Скидаємо попереднє підтвердження
  function reset() {
    clearInterval(timer);
    submitBtn.disabled = true;
    tgButton.disabled = false;
    tgButton.textContent = "Зв'язатися через Telegram";
    codeInput.value = '';
    ['code-section', 'verified-msg', 'error-msg', 'tg-link'].forEach(id => show(id, false));
  }

  method.addEventListener('change', () => {
    reset();
    phoneInput.value = '';
    const bot = usesBot();
    show('telegram-section', bot);
    show('phone-section', !bot);
    show('send-code-btn', !bot);
    phoneInput.readOnly = false;
    phoneInput.placeholder = '+380XXXXXXXXX';
    document.getElementById('phone-label').textContent =
      method.value === 'viber' ? 'Номер, на якому є Viber' : 'Телефон';
  });
  phoneInput.addEventListener('input', reset);

  async function post(url, body) {
    const res = await fetch(url, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body)
    });
    return res.json();
  }

  // ДЕМО-КОД
  document.getElementById('send-code-btn').addEventListener('click', async () => {
    const data = await post(apiUrls.sendUrl, { phone: phoneInput.value.trim() });
    if (data.ok) {
      show('code-section', true);
      const hint = `Демо-версія: SMS не надсилається, введіть код ${data.demo_code}`;
      document.getElementById('demo-hint').textContent = hint;
      alert(hint);
      codeInput.focus();
    } else {
      alert(data.error || 'Помилка при відправці коду');
    }
  });

  document.getElementById('verify-btn').addEventListener('click', async () => {
    const data = await post(apiUrls.checkUrl, {
      phone: phoneInput.value.trim(), code: codeInput.value.trim()
    });
    show('verified-msg', data.ok);
    show('error-msg', !data.ok);
    document.getElementById('error-msg').textContent = data.error || 'Невірний код';
    submitBtn.disabled = !data.ok;
  });

  // TELEGRAM: чекаємо, поки клієнт поділиться контактом у боті
  tgButton.addEventListener('click', async () => {
    tgButton.disabled = true;
    const { url } = await post('/verify/telegram/start', {});
    tgLink.href = url;
    show('tg-link', true);

    let attempts = 0;
    timer = setInterval(async () => {
      const data = await (await fetch('/verify/telegram/status')).json();
      if (!usesBot() || (!data.verified && ++attempts < 200)) return;
      clearInterval(timer);
      show('tg-link', false);
      tgButton.disabled = data.verified;
      if (data.verified) {
        phoneInput.value = data.phone;
        phoneInput.readOnly = true;
        show('phone-section', true);
        submitBtn.disabled = false;
        tgButton.textContent = '✅ Номер підтверджено';
      }
    }, 3000);
  });

  // Перевірка до відправки, щоб не втратити заповнену форму
  document.getElementById('submit-btn').form.addEventListener('submit', e => {
    const isNp = document.querySelector('input[name="delivery_type"]:checked').value === 'nova_poshta';
    if (isNp && (!document.getElementById('np-city-name').value
              || !document.getElementById('np-warehouse').value)) {
      e.preventDefault();
      alert('Оберіть місто зі списку та відділення');
    }
  });

  // ─────────────────────────────────────────────
  // ПЕРЕМИКАННЯ СПОСОБУ ДОСТАВКИ
  // Показуємо/ховаємо поля Нової Пошти залежно від вибору
  // ─────────────────────────────────────────────
  document.querySelectorAll('input[name="delivery_type"]').forEach(radio => {
    radio.addEventListener('change', () => {
      document.getElementById('np-section').style.display =
        radio.value === 'nova_poshta' ? 'block' : 'none';
    });
  });

  // ─────────────────────────────────────────────
  // ПОШУК МІСТ НОВОЇ ПОШТИ (з debounce 300ms)
  // Мінімум 2 символи для запиту
  // ─────────────────────────────────────────────
  let cityTimeout;
  document.getElementById('np-city-input').addEventListener('input', function () {
    clearTimeout(cityTimeout);
    // Текст міста змінили — старий вибір більше не дійсний
    document.getElementById('np-city-name').value = '';
    const warehouseSelect = document.getElementById('np-warehouse');
    warehouseSelect.innerHTML = '<option value="">Спочатку оберіть місто</option>';
    warehouseSelect.disabled = true;
    const warehouseSearch = document.getElementById('np-warehouse-search');
    warehouseSearch.value = '';
    warehouseSearch.disabled = true;
    const q = this.value.trim();

    if (q.length < 2) {
      document.getElementById('city-suggestions').style.display = 'none';
      return;
    }

    cityTimeout = setTimeout(async () => {
      const res    = await fetch(`${apiUrls.citiesUrl}?q=${encodeURIComponent(q)}`);
      const cities = await res.json();
      const box    = document.getElementById('city-suggestions');
      box.innerHTML = '';

      if (cities.length === 0) { box.style.display = 'none'; return; }

      cities.forEach(city => {
        const item       = document.createElement('a');
        item.className   = 'list-group-item list-group-item-action';
        item.textContent = city.name;
        item.href        = '#';
        item.addEventListener('click', e => {
          e.preventDefault();
          // Заповнюємо видиме поле і приховані inputs для форми
          document.getElementById('np-city-input').value = city.name;
          document.getElementById('np-city-ref').value   = city.ref;
          document.getElementById('np-city-name').value  = city.name;
          box.style.display = 'none';
          loadWarehouses(city.ref);
        });
        box.appendChild(item);
      });
      box.style.display = 'block';
    }, 300);
  });

  // ─────────────────────────────────────────────
  // ЗАВАНТАЖЕННЯ ВІДДІЛЕНЬ ПІСЛЯ ВИБОРУ МІСТА
  // ─────────────────────────────────────────────
  async function loadWarehouses(cityRef) {
    const res        = await fetch(`${apiUrls.warehousesUrl}?city_ref=${cityRef}`);
    const warehouses = await res.json();
    const select     = document.getElementById('np-warehouse');
    select.disabled  = false;

    const search = document.getElementById('np-warehouse-search');
    search.disabled = false;
    search.value = '';
    search.oninput = () => showWarehouses(warehouses, search.value);
    showWarehouses(warehouses, '');
  }

  // Список з групами «Відділення» і «Поштомати», відфільтрований пошуком
  function showWarehouses(warehouses, query) {
    const select = document.getElementById('np-warehouse');
    const text   = query.trim().toLowerCase();
    const found  = warehouses.filter(w => w.name.toLowerCase().includes(text));
    select.replaceChildren(new Option(found.length ? 'Оберіть пункт видачі' : 'Нічого не знайдено', ''));

    const groups = {
      'Відділення': found.filter(w => !w.name.startsWith('Поштомат')),
      'Поштомати':  found.filter(w => w.name.startsWith('Поштомат')),
    };
    Object.entries(groups).forEach(([label, items]) => {
      if (!items.length) return;
      const group = document.createElement('optgroup');
      group.label = label;
      // у замовленні потрібна назва, а не код
      items.forEach(w => group.appendChild(new Option(w.name, w.name)));
      select.appendChild(group);
    });
  }

});