// Social bar share article on X, TG, Copy article url. 
(function () {
  function copyText(text) {
    if (navigator.clipboard && window.isSecureContext) {
      return navigator.clipboard.writeText(text);
    }
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly', '');
    ta.style.position = 'fixed'; ta.style.left = '-9999px';
    document.body.appendChild(ta); ta.select();
    const ok = document.execCommand('copy'); document.body.removeChild(ta);
    return ok ? Promise.resolve() : Promise.reject();
  }

  function wireCopy(root = document) {
    root.querySelectorAll('.js-copy').forEach(btn => {
      if (btn.dataset._wired) return;
      btn.dataset._wired = '1';

      btn.addEventListener('click', async () => {
        const url = btn.getAttribute('data-copy') || window.location.href;
        const status = document.getElementById('copyStatus');
        const prevTitle = btn.title || 'Copy link';

        try { await copyText(url); }
        catch { prompt('Copy link:', url); }

        // visual + a11y feedback
        btn.classList.add('copied');
        btn.title = 'Copied!';
        if (status) status.textContent = 'Link copied to clipboard.';
        setTimeout(() => {
          btn.classList.remove('copied');
          btn.title = prevTitle;
          if (status) status.textContent = '';
        }, 1200);
      });
    });
  }

  if (document.readyState === 'loading')
    document.addEventListener('DOMContentLoaded', () => wireCopy());
  else wireCopy();

  document.addEventListener('htmx:afterSwap', e => wireCopy(e.target));
  document.addEventListener('htmx:afterSettle', e => wireCopy(e.target));
})();

// END Social bar share article on X, TG, Copy article url. 

// Zoom in and out on Ckeditor images 
const STORAGE_HOSTS = [

].filter(Boolean);

const LIGHTBOX_SCOPE_SELECTOR = '#article-body, .ck-content, .article-body';

function isStorageImage(src) {
  if (!STORAGE_HOSTS.length) return true;
  try {
    const u = new URL(src, window.location.origin);
    return STORAGE_HOSTS.includes(u.host);
  } catch {
    return false;
  }
}

function markEnlargeableImages(root) {
  // Find images inside CKEditor-rendered content that are NOT already links
  const images = root.querySelectorAll('img');
  images.forEach(img => {
    if (img.dataset.lightboxReady === '1') return;             
    if (img.closest('a')) return;                               
    const src = img.currentSrc || img.getAttribute('src') || '';
    if (!src) return;
    if (!isStorageImage(src)) return; 
    img.dataset.lightboxReady = '1';
    img.addEventListener('click', () => openLightbox(src, img.alt || ''), { passive: true });
  });
}

function openLightbox(src, alt) {
  const box = document.getElementById('img-lightbox');
  const img = document.getElementById('img-lightbox-img');
  img.src = src;
  img.alt = alt || '';
  box.classList.remove('hidden');
  document.documentElement.style.overflow = 'hidden'; 
}

function closeLightbox() {
  const box = document.getElementById('img-lightbox');
  const img = document.getElementById('img-lightbox-img');
  img.src = '';
  box.classList.add('hidden');
  document.documentElement.style.overflow = '';
}

// Close on backdrop click, close button, or Esc
(function wireLightboxShell() {
  const box = document.getElementById('img-lightbox');
  const btn = box.querySelector('.img-lightbox-close');

  box.addEventListener('click', (e) => {
    // click outside the image closes; clicking the image itself does not
    if (e.target === box) closeLightbox();
  });

  btn.addEventListener('click', closeLightbox);

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeLightbox();
  });
})();

document.addEventListener('DOMContentLoaded', () => {
  const scopeRoots = document.querySelectorAll(LIGHTBOX_SCOPE_SELECTOR);
  (scopeRoots.length ? scopeRoots : [document]).forEach(markEnlargeableImages);
});

document.body.addEventListener('htmx:afterSwap', (e) => {
  const root = e.target.matches(LIGHTBOX_SCOPE_SELECTOR) ? e.target : (e.target.querySelector(LIGHTBOX_SCOPE_SELECTOR) || e.target);
  markEnlargeableImages(root);
});
(function wireLightboxShell() {
  const box = document.getElementById('img-lightbox');
  const btn = box.querySelector('.img-lightbox-close');
  const img = document.getElementById('img-lightbox-img');

  box.addEventListener('click', (e) => {
    if (e.target === box) closeLightbox();
  });

  img.addEventListener('click', (e) => {
    e.stopPropagation();
    closeLightbox();
  });

  btn.addEventListener('click', closeLightbox);

  document.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeLightbox();
  });
})();

// END Zoom in and out on Ckeditor images 