
(function () {
  const locale = document.documentElement.lang || navigator.language || 'en-US';
  const DEFAULT_ABS_AFTER_DAYS = 30;

  const absFmt = new Intl.DateTimeFormat(locale, {
    weekday: 'long', month: 'short', day: '2-digit', year: 'numeric',
    hour: '2-digit', minute: '2-digit', hour12: false
  });
  const tipFmt = new Intl.DateTimeFormat(locale, {
    dateStyle: 'full', timeStyle: 'short', hour12: false
  });

  function parseISO(iso) {
    if (!iso) return NaN;
    iso = String(iso).trim();
    let d = new Date(iso);
    if (!isNaN(d)) return d;
    // Safari fix: +03:00 -> +0300
    if (/\+\d{2}:\d{2}$/.test(iso)) d = new Date(iso.replace(/(\+\d{2}):(\d{2})$/, '$1$2'));
    return d;
  }

  function renderTimes(root = document) {
    root.querySelectorAll('.convert-time-hours, .convert-time-ago, .js-publish-time').forEach(el => {
      const d = parseISO(el.getAttribute('data-time'));
      if (isNaN(d)) return;

      const diffMs = Date.now() - d.getTime();
      const sec = Math.floor(diffMs / 1000);
      const min = Math.floor(sec / 60);
      const hrs = Math.floor(min / 60);
      const days = Math.floor(hrs / 24);

      const absAfterDays = Number(el.getAttribute('data-abs-after-days') ?? DEFAULT_ABS_AFTER_DAYS);
      const prefix = el.getAttribute('data-prefix') ?? (el.classList.contains('js-publish-time') ? 'Published: ' : '');

      let text;
      if (el.classList.contains('js-publish-time') || days >= absAfterDays) {
        text = prefix + absFmt.format(d);
      } else if (sec < 60) {
        text = 'Just now';
      } else if (min < 60) {
        text = `${min} Minute${min === 1 ? '' : 's'} ago`;
      } else if (hrs < 24) {
        text = `${hrs} Hour${hrs === 1 ? '' : 's'} ago`;
      } else {
        text = `${days} Day${days === 1 ? '' : 's'} ago`;
      }

      el.textContent = text;
      el.title = tipFmt.format(d);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', () => renderTimes());
  } else {
    renderTimes();
  }
  document.addEventListener('htmx:afterSwap', e => renderTimes(e.target));
  document.addEventListener('htmx:afterSettle', e => renderTimes(e.target));
  window.renderTimes = renderTimes;
})();



// 3) Quick cheat-sheet
// Add class name
// Relative then absolute (default 30d): .convert-time-hours

// Always Thursday, Apr 10, 2025, 20:50 absolute: .js-publish-time (+ optional data-prefix="Published: ")

// Always relative: .convert-time-hours + data-abs-after-days="10"