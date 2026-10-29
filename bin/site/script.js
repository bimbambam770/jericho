let track = document.getElementById('carouselTrack');
let counter = document.getElementById('carouselCounter');
let dotsContainer = document.getElementById('carouselDots');
const header = document.getElementById('carouselHeader');
const viewport = document.getElementById('carouselViewport');
let currentIndex = 0;

function toggleDrawer(forceState) {
  const drawer = document.getElementById('sideDrawer');
  const overlay = document.getElementById('drawerOverlay');
  if (!drawer || !overlay) return;
  const isOpen = forceState !== undefined ? forceState : !drawer.classList.contains('open');
  drawer.classList.toggle('open', isOpen);
  overlay.classList.toggle('open', isOpen);
}

function renderDrawer() {
  const body = document.querySelector('.drawer-body');
  const chapters = window.BIOBEE_CHAPTERS || [];
  if (!body || !chapters.length) return;
  body.textContent = '';
  chapters.forEach((ch, idx) => {
    const item = document.createElement('a');
    item.className = 'drawer-item';
    item.id = 'drawerItem-' + idx;
    item.href = ch.page + '#' + ch.id;
    item.dataset.chapter = ch.id;
    item.dataset.page = ch.page;
    const name = document.createElement('span');
    name.className = 'ch-name';
    name.textContent = ch.title;
    item.appendChild(name);
    body.appendChild(item);
  });
}

function saveChapter(chId, page) {
  try {
    localStorage.setItem('biobee_last_chapter', chId);
    localStorage.setItem('biobee_last_page', page);
  } catch(e) {}
}

function scrollToChapter(chId) {
  const target = document.getElementById(chId);
  if (!target) return false;
  const hdr = document.getElementById('carouselHeader');
  const headerOffset = (hdr && hdr.style.display !== 'none') ? hdr.offsetHeight : 0;
  const targetPosition = target.getBoundingClientRect().top + window.pageYOffset - headerOffset - 16;
  window.scrollTo({ top: Math.max(0, targetPosition), behavior: 'smooth' });
  return true;
}

function navigateToChapter(event, chId, page) {
  if (event) {
    event.preventDefault();
    event.stopPropagation();
  }
  saveChapter(chId, page);
  toggleDrawer(false);
  const target = document.getElementById(chId);
  if (target) {
    history.replaceState(null, '', '#' + chId);
    scrollToChapter(chId);
    return;
  }
  window.location.href = page + (chId ? '#' + chId : '');
}

function toggleImages() {
  const hdr = document.getElementById('carouselHeader');
  const btn = document.getElementById('toggleImagesBtn');
  if (!hdr) return;
  const willShow = (hdr.style.display === 'none');
  hdr.style.display = willShow ? 'flex' : 'none';
  if (btn) btn.classList.toggle('off', !willShow);
  try {
    localStorage.setItem('biobee_show_images', willShow ? 'true' : 'false');
  } catch(e) {}
}

function getPageForChapter(chId) {
  const num = chId.replace('ch', '');
  const item = document.getElementById('drawerItem-' + num);
  if (item) {
    const href = item.getAttribute('href') || '';
    return href.split('#')[0];
  }
  return '';
}

function updateActiveDrawerItem(chId) {
  document.querySelectorAll('.drawer-item').forEach(item => {
    const href = item.getAttribute('href') || '';
    const isActive = href.endsWith('#' + chId) || href === '#' + chId;
    item.classList.toggle('active', isActive);
  });
}

// Track chapters as user scrolls for drawer highlighting and carousel slide syncing
let currentChId = null;

function syncCarouselToChapter(chId) {
  if (!chId || chId === currentChId) return;
  currentChId = chId;
  const targetIdx = allSlides.findIndex(s => s.dataset.ch === chId);
  if (targetIdx !== -1 && targetIdx !== currentIndex) {
    goToSlide(targetIdx, true);
  }
}

let chObserver = null;
if ('IntersectionObserver' in window) {
  chObserver = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const chId = entry.target.id;
        updateActiveDrawerItem(chId);
        syncCarouselToChapter(chId);
        try {
          localStorage.setItem('biobee_last_chapter', chId);
          const chPage = getPageForChapter(chId);
          if (chPage) localStorage.setItem('biobee_last_page', chPage);
        } catch(e) {}
      }
    });
  }, { rootMargin: '-10% 0px -70% 0px', threshold: 0 });

  document.querySelectorAll('.chapter').forEach(el => chObserver.observe(el));
}

// Continuously track and save exact scroll position per page
let scrollSaveTimer = null;
function recordScrollPosition() {
  try {
    const curPage = window.location.pathname.split('/').pop() || 'index.html';
    const y = window.pageYOffset || document.documentElement.scrollTop || 0;
    if (y > 20) {
      localStorage.setItem('biobee_scroll_' + curPage, y.toString());
      localStorage.setItem('biobee_last_page', curPage);
    }
  } catch(e) {}
}

window.addEventListener('scroll', () => {
  clearTimeout(scrollSaveTimer);
  scrollSaveTimer = setTimeout(recordScrollPosition, 120);
}, { passive: true });

window.addEventListener('beforeunload', recordScrollPosition);
window.addEventListener('pagehide', recordScrollPosition);

let allSlides = track ? Array.from(track.getElementsByClassName('carousel-slide')) : [];
let totalSlides = allSlides.length;

function refreshSlides() {
  if (!track) return;
  allSlides = Array.from(track.getElementsByClassName('carousel-slide'));
  totalSlides = allSlides.length;
  buildDots();
  updateCounter();
}

function loadSlideImage(slideElem) {
  if (!slideElem) return;
  const img = slideElem.querySelector('img');
  if (img && !img.src && img.dataset.src) {
    img.src = img.dataset.src;
    img.loading = 'lazy';
  }
}

function unloadDistantSlides() {
  if (totalSlides <= 3) return;
  const keep = new Set([
    currentIndex,
    (currentIndex + 1) % totalSlides,
    (currentIndex - 1 + totalSlides) % totalSlides
  ]);
  allSlides.forEach((slide, idx) => {
    if (!keep.has(idx)) {
      const img = slide.querySelector('img');
      if (img && img.src) {
        img.removeAttribute('src');
      }
    }
  });
}

function buildDots() {
  if (!dotsContainer) return;
  dotsContainer.innerHTML = '';
  const step = totalSlides > 60 ? 2 : 1;
  for (let i = 0; i < totalSlides; i += step) {
    const dot = document.createElement('div');
    dot.className = 'nav-segment' + (i === currentIndex ? ' active' : '');
    dot.setAttribute('role', 'button');
    dot.setAttribute('aria-label', 'Image ' + (i + 1));
    dot.dataset.slideIndex = i;
    dot.tabIndex = 0;
    dot.onclick = () => goToSlide(i, true);
    dot.onkeydown = (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        goToSlide(i, true);
      }
    };
    dotsContainer.appendChild(dot);
  }
}
buildDots();

function updateCounter() {
  if (!counter) return;
  const num = (currentIndex + 1).toString().padStart(2, '0');
  const tot = totalSlides.toString().padStart(2, '0');
  counter.textContent = num + ' / ' + tot;
}

function updateDots() {
  if (!dotsContainer) return;
  const dots = dotsContainer.children;
  let activeDot = null;
  for (let i = 0; i < dots.length; i++) {
    const dot = dots[i];
    const dotIndex = Number(dot.dataset.slideIndex);
    dot.classList.toggle('active', dotIndex === currentIndex);
    if (dotIndex <= currentIndex) activeDot = dot;
  }
  if (activeDot && dotsContainer) {
    const scrollTarget = activeDot.offsetLeft - (dotsContainer.clientWidth / 2) + (activeDot.clientWidth / 2);
    dotsContainer.scrollTo({ left: Math.max(0, scrollTarget), behavior: 'smooth' });
  }
}

function goToSlide(index, animate) {
  if (totalSlides === 0) return;
  if (index < 0) index = totalSlides - 1;
  if (index >= totalSlides) index = 0;
  const prevIndex = currentIndex;
  currentIndex = index;
  for (let i = 0; i < allSlides.length; i++) {
    allSlides[i].classList.remove('active');
  }
  const activeSlide = allSlides[currentIndex];
  if (activeSlide) {
    activeSlide.classList.add('active');
    loadSlideImage(activeSlide);
  }
  const nextSlide = allSlides[(currentIndex + 1) % totalSlides];
  const prevSlide = allSlides[(currentIndex - 1 + totalSlides) % totalSlides];
  loadSlideImage(nextSlide);
  loadSlideImage(prevSlide);
  unloadDistantSlides();
  updateCounter();
  updateDots();
  if (prevIndex !== currentIndex && prevIndex >= 0) {
    resetZoom(prevIndex);
  }
  resetZoom(currentIndex);
}

// --- Gallery Pinch-to-Zoom & Pan Engine ---
let currentScale = 1;
let currentPanX = 0;
let currentPanY = 0;
let initialPinchDistance = 0;
let initialPinchScale = 1;
let initialPanX = 0;
let initialPanY = 0;
let isPanning = false;
let startTouchX = 0;
let startTouchY = 0;
let lastTapTime = 0;
let isPinchZooming = false;

function getActiveImg() {
  if (!allSlides[currentIndex]) return null;
  return allSlides[currentIndex].querySelector('img');
}

function getTouchDistance(touches) {
  const dx = touches[0].clientX - touches[1].clientX;
  const dy = touches[0].clientY - touches[1].clientY;
  return Math.hypot(dx, dy);
}

function syncTouchAction() {
  if (viewport) viewport.style.touchAction = currentScale > 1.05 ? 'none' : 'pan-y';
}

function applyTransform(animate) {
  syncTouchAction();
  const img = getActiveImg();
  if (!img) return;
  if (animate) {
    img.style.transition = 'transform 0.25s cubic-bezier(0.2, 0, 0.2, 1)';
  } else {
    img.style.transition = 'none';
  }
  if (currentScale <= 1.01) {
    img.style.transform = 'translate(0px, 0px) scale(1)';
  } else {
    img.style.transform = 'translate(' + currentPanX + 'px, ' + currentPanY + 'px) scale(' + currentScale + ')';
  }
}

function clampPan() {
  const vp = viewport || document.getElementById('carouselViewport');
  if (!vp) return;
  const maxPanX = (vp.clientWidth * (currentScale - 1)) / 2;
  const maxPanY = (vp.clientHeight * (currentScale - 1)) / 2;
  currentPanX = Math.max(-maxPanX, Math.min(maxPanX, currentPanX));
  currentPanY = Math.max(-maxPanY, Math.min(maxPanY, currentPanY));
}

function resetZoom(slideIdx) {
  const slide = allSlides[slideIdx];
  if (slide) {
    const img = slide.querySelector('img');
    if (img) {
      img.style.transition = 'transform 0.2s ease-out';
      img.style.transform = 'translate(0px, 0px) scale(1)';
    }
  }
  if (slideIdx === currentIndex) {
    currentScale = 1;
    currentPanX = 0;
    currentPanY = 0;
    isPanning = false;
    isPinchZooming = false;
    syncTouchAction();
  }
}

if (viewport) {
  viewport.addEventListener('touchstart', function(e) {
    if (e.touches.length === 2) {
      e.preventDefault();
      isPinchZooming = true;
      initialPinchDistance = getTouchDistance(e.touches);
      initialPinchScale = currentScale;
      initialPanX = currentPanX;
      initialPanY = currentPanY;
    } else if (e.touches.length === 1) {
      startTouchX = e.touches[0].clientX;
      startTouchY = e.touches[0].clientY;
      if (currentScale > 1.05) {
        e.preventDefault();
        isPanning = true;
        initialPanX = currentPanX;
        initialPanY = currentPanY;
      }
    }
  }, { passive: false });

  viewport.addEventListener('touchmove', function(e) {
    if (e.touches.length === 2 && isPinchZooming) {
      e.preventDefault();
      const dist = getTouchDistance(e.touches);
      if (initialPinchDistance > 0) {
        const factor = dist / initialPinchDistance;
        currentScale = Math.max(1, Math.min(4, initialPinchScale * factor));
        clampPan();
        applyTransform(false);
      }
    } else if (e.touches.length === 1 && isPanning && currentScale > 1.05) {
      e.preventDefault();
      const deltaX = e.touches[0].clientX - startTouchX;
      const deltaY = e.touches[0].clientY - startTouchY;
      currentPanX = initialPanX + deltaX;
      currentPanY = initialPanY + deltaY;
      clampPan();
      applyTransform(false);
    }
  }, { passive: false });

  viewport.addEventListener('touchend', function(e) {
    if (e.touches.length < 2) {
      isPinchZooming = false;
    }
    if (e.touches.length === 0) {
      if (currentScale <= 1.05) {
        currentScale = 1;
        currentPanX = 0;
        currentPanY = 0;
        applyTransform(true);
      } else {
        clampPan();
        applyTransform(true);
      }

      if (!isPanning && currentScale <= 1.05 && e.changedTouches.length === 1) {
        const deltaX = e.changedTouches[0].clientX - startTouchX;
        const deltaY = e.changedTouches[0].clientY - startTouchY;
        if (Math.abs(deltaX) > 40 && Math.abs(deltaX) > Math.abs(deltaY) * 1.5) {
          goToSlide(deltaX < 0 ? currentIndex + 1 : currentIndex - 1, true);
        }
      }

      if (e.changedTouches.length === 1) {
        const now = Date.now();
        if (now - lastTapTime < 300) {
          if (currentScale > 1.05) {
            currentScale = 1;
            currentPanX = 0;
            currentPanY = 0;
          } else {
            currentScale = 2.5;
            currentPanX = 0;
            currentPanY = 0;
          }
          applyTransform(true);
          lastTapTime = 0;
        } else {
          lastTapTime = now;
        }
      }

      isPanning = false;
    }
  }, { passive: false });
}

window.addEventListener('keydown', function(e) {
  if (e.key === 'ArrowLeft') goToSlide(currentIndex + 1, true);
  if (e.key === 'ArrowRight') goToSlide(currentIndex - 1, true);
  if (e.key === 'Escape') toggleDrawer(false);
});

goToSlide(0, false);

renderDrawer();

// Event delegation replaces inline onclick handlers.
document.addEventListener('click', function(e) {
  const item = e.target.closest('.drawer-item');
  if (item) {
    navigateToChapter(e, item.dataset.chapter, item.dataset.page);
    return;
  }
  const control = e.target.closest('[data-action]');
  if (!control) return;
  switch (control.dataset.action) {
    case 'toggle-drawer': toggleDrawer(); break;
    case 'close-drawer': toggleDrawer(false); break;
    case 'toggle-images': toggleImages(); break;
  }
});

// 1. Restore image visibility state
try {
  const savedImg = localStorage.getItem('biobee_show_images');
  if (savedImg === 'false') {
    const hdr = document.getElementById('carouselHeader');
    const btn = document.getElementById('toggleImagesBtn');
    if (hdr) hdr.style.display = 'none';
    if (btn) btn.classList.add('off');
  }
} catch(e) {}

// 2. Restore exact scroll position or display resume link
try {
  const savedPage = localStorage.getItem('biobee_last_page');
  const savedCh = localStorage.getItem('biobee_last_chapter');
  const curPage = window.location.pathname.split('/').pop() || 'index.html';

  if (savedCh) {
    updateActiveDrawerItem(savedCh);
  }

  if (window.location.hash) {
    const targetId = window.location.hash.substring(1);
    setTimeout(() => {
      scrollToChapter(targetId);
    }, 150);
  } else {
    if (!savedPage || savedPage === curPage) {
      const savedScroll = parseInt(localStorage.getItem('biobee_scroll_' + curPage) || '0', 10);
      if (savedScroll > 20) {
        if ('scrollRestoration' in history) {
          history.scrollRestoration = 'manual';
        }
        window.scrollTo(0, savedScroll);
        setTimeout(() => {
          window.scrollTo(0, savedScroll);
        }, 80);
      }
    } else {
      const resumeBox = document.getElementById('resumeBar');
      if (resumeBox) {
        const pageMatch = savedPage.match(/page(\d+)\.html/);
        const pageLabel = pageMatch ? ('עמוד ' + pageMatch[1]) : (savedPage === 'index.html' ? 'עמוד 1' : savedPage);
        resumeBox.innerHTML = '<a class="resume-btn" href="' + savedPage + '"><span>המשך מקריאה אחרונה (' + pageLabel + ')</span> &#8592;</a>';
        resumeBox.style.display = 'block';
      }
    }
  }
} catch(e) {}
