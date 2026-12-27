(() => {
  if (!['findcarsusa.com', 'www.findcarsusa.com'].includes(location.hostname)) return;
  const id = 'G-0WN35XBHG0';
  const key = 'fc-analytics-choice';
  let choice;
  try { choice = localStorage.getItem(key); } catch {}
  let started = false;
  function start() {
    if (started) return;
    started = true;
    window.dataLayer = window.dataLayer || [];
    function gtag() { window.dataLayer.push(arguments); }
    gtag('consent', 'default', {
      analytics_storage: 'granted', ad_storage: 'denied',
      ad_user_data: 'denied', ad_personalization: 'denied'
    });
    gtag('js', new Date());
    gtag('config', id, {
      page_location: location.origin + location.pathname,
      page_referrer: document.referrer ? new URL(document.referrer).origin : '',
      allow_google_signals: false, allow_ad_personalization_signals: false
    });
    const tag = document.createElement('script');
    tag.async = true;
    tag.src = 'https://www.googletagmanager.com/gtag/js?id=' + id;
    document.head.append(tag);
  }
  const box = document.createElement('aside');
  box.setAttribute('aria-label', 'Analytics cookies');
  box.style.cssText = 'position:fixed;bottom:14px;left:14px;width:min(410px, 100vw - 28px);box-sizing:border-box;padding:16px;background:#102640;color:white;border-radius:14px;box-shadow:0 4px 24px #0003;z-index:2147483646;font:15px/1.45 system-ui';
  box.innerHTML = 'May we use Google Analytics cookies to measure visits and improve this site? <a style="color:white;text-decoration:underline" href="privacy.html#analytics">Privacy choices</a><div style="display:flex;gap:10px;margin-top:12px"></div>';
  for (const label of ['Allow', 'Decline']) {
    const button = document.createElement('button');
    button.textContent = label;
    button.style.cssText = 'flex:1;background:white;color:#102640;padding:12px;border:0;border-radius:8px;cursor:pointer;font:600 15px system-ui';
    button.onclick = () => {
      try { localStorage.setItem(key, label); } catch {}
      box.remove();
      if (label === 'Allow') start();
      else {
        window['ga-disable-' + id] = true;
        for (const item of document.cookie.split('; ')) {
          const name = item.split('=')[0];
          if (/^_ga($|_)/.test(name)) document.cookie = name + '=; Max-Age=0; Path=/; Domain=findcarsusa.com';
        }
        if (started) location.reload();
      }
    };
    box.lastElementChild.append(button);
  }
  const show = () => document.body.append(box);
  document.querySelector('[data-cookie-choice]')?.addEventListener('click', show);
  if (choice === 'Allow') start();
  else if (choice !== 'Decline') show();
})();
