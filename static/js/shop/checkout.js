document.addEventListener('DOMContentLoaded', () => {

  const apiUrls = document.getElementById('api-urls').dataset;

  const method    = document.getElementById('contact-method');
  const phoneInput = document.getElementById('phone');
  const codeInput = document.getElementById('code-input');
  const submitBtn = document.getElementById('submit-btn');
  const tgButton  = document.getElementById('tg-verify-btn');
  const tgLink    = document.getElementById('tg-link');
  let timer = null;

  const show = (id, visible) => document.getElementById(id).classList.toggle('d-none', !visible);
  const usesBot = () => method.value === 'telegram' && method.dataset.telegram === 'bot';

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

  document.getElementById('submit-btn').form.addEventListener('submit', e => {
    const isNp = document.querySelector('input[name="delivery_type"]:checked').value === 'nova_poshta';
    if (isNp && (!document.getElementById('np-city-name').value
              || !document.getElementById('np-warehouse').value)) {
      e.preventDefault();
      alert('Оберіть місто та пункт видачі зі списку');
    }
  });

  document.querySelectorAll('input[name="delivery_type"]').forEach(radio => {
    radio.addEventListener('change', () => {
      const isNp = radio.value === 'nova_poshta';
      show('np-section', isNp);
      show('pickup-section', !isNp);
    });
  });

  let cityTimeout;
  document.getElementById('np-city-input').addEventListener('input', function () {
    clearTimeout(cityTimeout);
    document.getElementById('np-city-name').value = '';
    show('np-point-section', false);
    document.getElementById('np-warehouse').value = '';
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
          document.getElementById('np-city-input').value = city.name;
          document.getElementById('np-city-name').value  = city.name;
          box.style.display = 'none';
          loadWarehouses(city.ref);
        });
        box.appendChild(item);
      });
      box.style.display = 'block';
    }, 300);
  });

  const pointSearch = document.getElementById('np-warehouse-search');
  const pointList   = document.getElementById('np-warehouse-list');
  const pointValue  = document.getElementById('np-warehouse');
  let warehouses = [];

  const pointType = () => document.querySelector('input[name="np_point_type"]:checked').value;

  // Clears the chosen point, e.g. after switching between branch and postomat
  function resetPoint() {
    pointValue.value = '';
    pointSearch.value = '';
    pointSearch.placeholder = `${pointType()}: номер або вулиця`;
    show('np-warehouse-list', false);
  }

  function showPoints() {
    const text = pointSearch.value.trim().toLowerCase();
    const isPostomat = pointType() === 'Поштомат';
    const found = warehouses.filter(w =>
      w.name.startsWith('Поштомат') === isPostomat && w.name.toLowerCase().includes(text));

    pointList.replaceChildren(...found.map(w => {
      const item = document.createElement('button');
      item.type = 'button';
      item.className = 'list-group-item list-group-item-action';
      item.textContent = w.name;
      item.addEventListener('click', () => {
        pointValue.value = w.name;
        pointSearch.value = w.name;
        show('np-warehouse-list', false);
      });
      return item;
    }));
    if (!found.length) pointList.textContent = 'Нічого не знайдено';
    show('np-warehouse-list', true);
  }

  async function loadWarehouses(cityRef) {
    const res = await fetch(`${apiUrls.warehousesUrl}?city_ref=${cityRef}`);
    warehouses = await res.json();
    resetPoint();
    show('np-point-section', true);
  }

  pointSearch.addEventListener('focus', () => {
    pointSearch.select();
    if (!pointValue.value) showPoints();
  });
  pointSearch.addEventListener('input', () => {
    pointValue.value = '';
    showPoints();
  });
  pointSearch.addEventListener('click', showPoints);
  document.querySelectorAll('input[name="np_point_type"]').forEach(radio =>
    radio.addEventListener('change', resetPoint));
  document.addEventListener('click', e => {
    if (!document.getElementById('np-point-section').contains(e.target)) {
      show('np-warehouse-list', false);
    }
  });

});
