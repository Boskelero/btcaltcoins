(function () {
  function copyText(text){
    if (navigator.clipboard && window.isSecureContext){
      return navigator.clipboard.writeText(text);
    }
    const ta = document.createElement('textarea');
    ta.value = text; ta.setAttribute('readonly','');
    ta.style.position='fixed'; ta.style.left='-9999px';
    document.body.appendChild(ta); ta.select();
    const ok = document.execCommand('copy'); document.body.removeChild(ta);
    return ok ? Promise.resolve() : Promise.reject();
  }

  function wireCopy(root=document){
    root.querySelectorAll('.js-copy').forEach(btn=>{
      if (btn.dataset._wired) return;
      btn.dataset._wired = '1';

      btn.addEventListener('click', async ()=>{
        const url = btn.getAttribute('data-copy') || window.location.href;
        const status = document.getElementById('copyStatus');
        const prevTitle = btn.title || 'Copy link';

        try { await copyText(url); }
        catch { prompt('Copy link:', url); }

        // visual + a11y feedback
        btn.classList.add('copied');
        btn.title = 'Copied!';
        if (status) status.textContent = 'Link copied to clipboard.';
        setTimeout(()=>{
          btn.classList.remove('copied');
          btn.title = prevTitle;
          if (status) status.textContent = '';
        }, 1200);
      });
    });
  }

  if (document.readyState === 'loading')
    document.addEventListener('DOMContentLoaded', ()=>wireCopy());
  else wireCopy();

  document.addEventListener('htmx:afterSwap', e=>wireCopy(e.target));
  document.addEventListener('htmx:afterSettle', e=>wireCopy(e.target));
})();
