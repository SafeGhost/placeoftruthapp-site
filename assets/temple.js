(() => {
  const find = s => document.querySelector(s);
  // Use the existing localized badges as the single source of both store URLs.
  const appleMobile = /iPhone|iPad/i.test(navigator.userAgent) ||
    (/Macintosh/i.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
  find('.install').href = find(appleMobile ? '.hero .as' : '.hero .gp').href;
  const menu = find('.lang');
  document.addEventListener('click', e => {
    if (!menu.contains(e.target)) menu.open = false;
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && menu.open) {
      menu.open = false;
      menu.querySelector('summary').focus();
    }
  });

  const film = find('#film video'), dialog = find('#viewer');
  if (film) {
    const cover = find('.cover'), panel = find('.film-tools'), toggle = find('.play-state');
    const motion = matchMedia('(prefers-reduced-motion: reduce)');
    const connection = navigator.connection;
    const canAuto = () => !motion.matches && !connection?.saveData;
    let visible = false, blocked = false, manualPause = false, sequence = 0;

    function updateButton() {
      toggle.classList.toggle('paused', film.paused);
      toggle.setAttribute('aria-label', film.paused ? toggle.dataset.resume : toggle.dataset.pause);
    }
    function poster() {
      film.controls = false;
      panel.hidden = true;
      cover.hidden = false;
    }
    function stopPreview() {
      ++sequence;
      film.pause();
      film.muted = true;
      film.controls = false;
      if (blocked || !canAuto()) poster();
      else if (film.src) {
        panel.hidden = false;
        updateButton();
      }
    }
    function play(audible) {
      const ticket = ++sequence;
      if (!film.src) film.src = film.dataset.src;
      film.muted = !audible;
      if (audible) {
        manualPause = false;
        film.currentTime = 0;
      }
      film.controls = audible;
      cover.hidden = true;
      panel.hidden = audible;
      film.play().then(() => {
        if (sequence !== ticket) return;
        updateButton();
        if (audible) film.focus({preventScroll:true});
      }).catch(() => {
        if (sequence !== ticket) return;
        blocked = true;
        poster();
      });
    }
    function sync() {
      if (!visible || document.hidden || dialog.open) {
        stopPreview();
      } else if (!canAuto() || blocked) {
        stopPreview();
      } else if (!manualPause && film.paused) {
        play(false);
      }
    }
    function watch(event) {
      if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      if (event.currentTarget.matches('.play-link')) {
        film.scrollIntoView({block:'center',behavior:'instant'});
        visible = true;
      }
      play(true);
    }
    cover.addEventListener('click', watch);
    find('.play-link').addEventListener('click', watch);
    find('.sound').addEventListener('click', watch);
    toggle.addEventListener('click', () => {
      if (film.paused) {
        manualPause = false;
        play(false);
      } else {
        manualPause = true;
        ++sequence;
        film.pause();
      }
      updateButton();
    });
    film.addEventListener('error', () => { blocked = true; poster(); });
    film.addEventListener('pause', updateButton);
    film.addEventListener('playing', updateButton);
    film.addEventListener('volumechange', () => {
      if (film.muted && film.controls && !cover.hidden) {
        film.controls = false;
        panel.hidden = false;
        updateButton();
      }
    });
    const observer = new IntersectionObserver(([entry]) => {
      const now = entry.isIntersecting && entry.intersectionRatio > 0;
      if (now === visible) return;
      visible = now;
      sync();
    }, {threshold:[0,0.001]});
    if (canAuto()) cover.hidden = true;
    observer.observe(find('#film'));
    document.addEventListener('visibilitychange', sync);
    dialog.addEventListener('close', sync);
    window.addEventListener('pagehide',stopPreview);
    window.addEventListener('pageshow',event=>{if(event.persisted)sync();});
    function preferences() {
      if (!canAuto()) stopPreview();
      else sync();
    }
    motion.addEventListener?.('change',preferences);
    connection?.addEventListener?.('change',preferences);
  }

  const all = [...document.querySelectorAll('.rite')];
  let current = 0, lastTouch;
  function show(n) {
    current = n;
    const diary = n === 8, container = diary ? find('.diary') : all[n-1];
    const image = container.querySelector('img').cloneNode(false);
    image.removeAttribute('loading');
    image.sizes = '390px';
    dialog.querySelector('.plate').replaceChildren(image);
    dialog.querySelector('.index').textContent = diary ? '' : n + ' / ' + all.length;
    dialog.querySelector('.back').hidden = dialog.querySelector('.forward').hidden = diary;
    const title = diary ? container.dataset.title : container.querySelector('h3 button').lastChild.textContent;
    dialog.querySelector('h2').textContent = title;
    dialog.querySelector('.reading p').textContent = diary ? '' : container.querySelector('.detail').textContent;
    if (!dialog.open) {
      dialog.showModal();
      if (film) film.pause();
    }
    dialog.scrollTop = 0;
  }
  function turn(by) { if (current !== 8) show((current-1+by+all.length)%all.length+1); }
  document.querySelectorAll('[data-view]').forEach(el => {
    el.setAttribute('aria-haspopup','dialog');
    el.addEventListener('click',()=>show(Number(el.dataset.view)));
  });
  dialog.querySelector('.close').addEventListener('click',()=>dialog.close());
  dialog.querySelector('.back').addEventListener('click',()=>turn(-1));
  dialog.querySelector('.forward').addEventListener('click',()=>turn(1));
  dialog.addEventListener('click',e=>{if(e.target===dialog)dialog.close()});
  dialog.addEventListener('keydown', e=>{
    if(e.key==='ArrowLeft')turn(-1);
    if(e.key==='ArrowRight')turn(1);
  });
  dialog.addEventListener('touchstart',e=>{lastTouch=e.touches.length===1?e.touches[0]:null},{passive:true});
  dialog.addEventListener('touchend',e=>{
    if(!lastTouch || e.touches.length)return;
    const dx=e.changedTouches[0].clientX-lastTouch.clientX,dy=e.changedTouches[0].clientY-lastTouch.clientY;
    if(Math.abs(dx)>55 && Math.abs(dy)<Math.abs(dx)*.6)turn(dx<0?1:-1);
    lastTouch=null;
  },{passive:true});
  if(typeof dialog.showModal==='function')document.documentElement.classList.add('enhanced');
  const cfg = JSON.parse(find('#i18n').textContent);
  const canvas = find('#amulet3d');
  const hint = find('.hint');
  let selected = 'udjat', render = null;
  function preview() {
    canvas.classList.remove('ready');
    hint.hidden = true;
    canvas.dataset.model = selected;
  }
  function choose(key) {
    selected = key;
    preview();
    find('#amuletNote').textContent = cfg.notes[key];
    tabs.forEach(tab => tab.setAttribute('aria-selected', String(tab.dataset.model === key)));
    if (render) render(key).catch(preview);
  }
  canvas.addEventListener('webglcontextlost', () => { render = null; preview(); });
  const load = new IntersectionObserver(async entries => {
    if (!entries.some(x => x.isIntersecting)) return;
    load.disconnect();
    if (!window.WebGL2RenderingContext || !canvas.getContext('webgl2',{alpha:true,antialias:true,powerPreference:'low-power'})) return;
    try {
      const module = await import('/assets/temple-3d.js?v=' + cfg.v);
      render = module.mount(canvas);
      await render(selected);
    } catch { preview(); }
  }, {rootMargin:'320px'});
  load.observe(canvas);
  const tabs=[...document.querySelectorAll('.tabs button')];
  tabs.forEach((b,i)=>{
    b.addEventListener('click',()=>choose(b.dataset.model));
    b.addEventListener('keydown',e=>{
      if(!['ArrowLeft','ArrowRight'].includes(e.key))return;
      const next=tabs[(i+(e.key==='ArrowLeft'?-1:1)+tabs.length)%tabs.length];
      next.focus();next.click();
    });
  });
})();
