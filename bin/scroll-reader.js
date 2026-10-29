// Display one chapter and replace it on deliberate scrolling at either edge.
(() => {
  const content = document.querySelector('.scroll-content');
  const links = Array.from(document.querySelectorAll('.drawer-item'));
  if (!content || !links.length) return;
  const chapters = links.map(link => ({
    id: link.hash.slice(1), page: link.getAttribute('href').split('#')[0]
  }));
  const pages = new Map();
  const initialPage = location.pathname.split('/').pop() || 'index.html';
  pages.set(initialPage, document.cloneNode(true));
  let active = -1;
  let busy = false;
  let armedAt = 0;
  let touchY = null;
  const status = document.createElement('div');
  status.className = 'chapter-loading';
  status.setAttribute('role', 'status');
  status.setAttribute('aria-live', 'polite');
  status.hidden = true;
  document.body.appendChild(status);

  async function getPage(page) {
    if (pages.has(page)) return pages.get(page);
    const controller = new AbortController();
    const timeout = setTimeout(() => controller.abort(), 12000);
    try {
      const response = await fetch(page, { signal: controller.signal });
      if (!response.ok) throw new Error('Chapter unavailable');
      const parsed = new DOMParser().parseFromString(await response.text(), 'text/html');
      pages.set(page, parsed);
      return parsed;
    } finally {
      clearTimeout(timeout);
    }
  }

  function savePosition() {
    if (active < 0) return;
    try {
      localStorage.setItem('biobee_chapter_scroll_' + chapters[active].id, String(window.scrollY));
    } catch (error) { /* Storage may be unavailable. */ }
  }

  async function showChapter(index, direction = 0, restore = false) {
    if (busy || index < 0 || index >= chapters.length) return;
    busy = true;
    savePosition();
    const chapter = chapters[index];
    status.classList.toggle('at-top', direction < 0);
    status.replaceChildren();
    const spinner = document.createElement('span');
    spinner.className = 'loading-spinner';
    spinner.setAttribute('aria-hidden', 'true');
    status.append(spinner, document.createTextNode('Loading chapter…'));
    status.hidden = false;
    content.setAttribute('aria-busy', 'true');
    try {
      // Allow the loading indicator to paint before replacing cached content.
      await new Promise(resolve => setTimeout(resolve, 180));
      const source = await getPage(chapter.page);
      const next = source.getElementById(chapter.id);
      if (!next) throw new Error('Chapter unavailable');
      if (chObserver) chObserver.disconnect();
      content.querySelectorAll('.chapter, .page-nav-bar, .story-end-badge').forEach(node => node.remove());
      const resume = document.getElementById('resumeBar');
      if (resume) resume.remove();
      content.appendChild(next.cloneNode(true));
      if (track) {
        track.replaceChildren(...Array.from(source.querySelectorAll('.carousel-slide'))
          .filter(slide => slide.dataset.ch === chapter.id).map(slide => slide.cloneNode(true)));
        currentIndex = 0;
        currentChId = null;
        refreshSlides();
        goToSlide(0, false);
      }
      active = index;
      history.replaceState(null, '', chapter.page + '#' + chapter.id);
      saveChapter(chapter.id, chapter.page);
      updateActiveDrawerItem(chapter.id);
      let y = 0;
      if (restore) {
        try { y = Number(localStorage.getItem('biobee_chapter_scroll_' + chapter.id)) || 0; }
        catch (error) { /* Start at the chapter opening if storage is unavailable. */ }
      } else if (direction < 0) {
        y = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
      }
      window.scrollTo({ top: Math.max(0, y), behavior: 'instant' });
      // Double check scroll height after DOM reflow for backward chapter transitions
      if (!restore && direction < 0) {
        requestAnimationFrame(() => {
          const finalY = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
          window.scrollTo({ top: finalY, behavior: 'instant' });
        });
      }
      if (index === chapters.length - 1) {
        const end = document.createElement('div');
        end.className = 'story-end-badge';
        end.textContent = '✦ The End ✦';
        content.appendChild(end);
      }
      status.hidden = true;
    } catch (error) {
      status.textContent = 'Could not load chapter. Scroll again to retry.';
    } finally {
      content.removeAttribute('aria-busy');
      armedAt = Date.now() + 700;
      edgeResistance = { top: 0, bottom: 0, lastCheck: 0 };
      busy = false;
    }
  }

  function triggerEdgeHaptic() {
    try {
      if (typeof navigator !== 'undefined' && 'vibrate' in navigator) {
        navigator.vibrate([40, 60, 40]);
      }
    } catch (e) {}
  }

  let edgeResistance = { top: 0, bottom: 0, lastCheck: 0 };
  const EDGE_DELAY_MS = 450;
  const EDGE_PIXEL_THRESHOLD = 90;

  function advance(delta) {
    if (busy || Date.now() < armedAt || !delta) return;
    if (document.getElementById('sideDrawer')?.classList.contains('open')) return;

    const bottom = Math.max(0, document.documentElement.scrollHeight - window.innerHeight);
    const now = Date.now();
    const isAtBottom = window.scrollY >= bottom - 4;
    const isAtTop = window.scrollY <= 4;

    if (now - edgeResistance.lastCheck > 800) {
      edgeResistance.top = 0;
      edgeResistance.bottom = 0;
      edgeResistance.startTime = 0;
    }
    edgeResistance.lastCheck = now;

    // Moving forward to next chapter at bottom
    if (delta > 0 && isAtBottom) {
      if (active >= chapters.length - 1) return;
      if (!edgeResistance.startTime || edgeResistance.bottom === 0) {
        edgeResistance.startTime = now;
        edgeResistance.bottom = 0;
        triggerEdgeHaptic();
      }
      edgeResistance.bottom += Math.abs(delta);
      const elapsed = now - edgeResistance.startTime;
      if (elapsed >= EDGE_DELAY_MS || edgeResistance.bottom >= EDGE_PIXEL_THRESHOLD) {
        edgeResistance.bottom = 0;
        edgeResistance.startTime = 0;
        showChapter(active + 1, 1);
      }
      return;
    }

    // Moving backward to previous chapter at top
    if (delta < 0 && isAtTop) {
      if (active <= 0) return;
      if (!edgeResistance.startTime || edgeResistance.top === 0) {
        edgeResistance.startTime = now;
        edgeResistance.top = 0;
        triggerEdgeHaptic();
      }
      edgeResistance.top += Math.abs(delta);
      const elapsed = now - edgeResistance.startTime;
      if (elapsed >= EDGE_DELAY_MS || edgeResistance.top >= EDGE_PIXEL_THRESHOLD) {
        edgeResistance.top = 0;
        edgeResistance.startTime = 0;
        showChapter(active - 1, -1);
      }
      return;
    }

    // Reset resistance if scrolling within normal body
    if (!isAtTop && !isAtBottom) {
      edgeResistance.top = 0;
      edgeResistance.bottom = 0;
      edgeResistance.startTime = 0;
    }
  }

  window.navigateToChapter = (event, id) => {
    if (event) { event.preventDefault(); event.stopPropagation(); }
    toggleDrawer(false);
    showChapter(chapters.findIndex(chapter => chapter.id === id));
  };
  window.addEventListener('wheel', event => {
    if (!event.target.closest?.('.carousel-viewport, .side-drawer')) advance(event.deltaY);
  }, { passive: true });
  window.addEventListener('touchstart', event => {
    touchY = event.touches.length === 1 && !event.target.closest?.('.carousel-viewport, .side-drawer')
      ? event.touches[0].clientY : null;
  }, { passive: true });
  window.addEventListener('touchmove', event => {
    if (touchY === null || event.touches.length !== 1) return;
    const y = event.touches[0].clientY;
    if (Math.abs(touchY - y) > 12) { advance(touchY - y); touchY = y; }
  }, { passive: true });
  window.addEventListener('keydown', event => {
    if (event.target.closest?.('input, textarea, select, [contenteditable]')) return;
    if (['ArrowDown', 'PageDown', ' '].includes(event.key)) advance(event.shiftKey ? -1 : 1);
    if (['ArrowUp', 'PageUp'].includes(event.key)) advance(-1);
  });
  let lastY = window.scrollY;
  window.addEventListener('scroll', () => {
    const delta = window.scrollY - lastY;
    lastY = window.scrollY;
    advance(delta);
    if (!busy) savePosition();
  }, { passive: true });
  window.addEventListener('pagehide', savePosition);
  window.addEventListener('popstate', () => showChapter(chapters.findIndex(ch => '#' + ch.id === location.hash)));

  // Wait for the original reader's position restoration before taking over.
  setTimeout(() => {
    let id = location.hash.slice(1);
    let restore = false;
    if (!id) {
      try {
        if (localStorage.getItem('biobee_last_page') === initialPage) {
          id = localStorage.getItem('biobee_last_chapter');
          restore = true;
        }
      } catch (error) { /* Use the first chapter on this page. */ }
    }
    const index = chapters.findIndex(ch => ch.id === id);
    showChapter(index >= 0 ? index : chapters.findIndex(ch => ch.page === initialPage), 0, restore);
  }, 250);
})();
