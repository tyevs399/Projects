(() => {
  const carousel = document.querySelector('[data-slider]');
  if (!carousel) return;

  const slides = [...carousel.querySelectorAll('[data-slide]')];
  const dots = [...carousel.querySelectorAll('[data-dot]')];
  const progress = carousel.querySelector('[data-progress]');
  const count = carousel.querySelector('[data-slide-count]');
  const label = carousel.querySelector('[data-slide-label]');
  const toggle = carousel.querySelector('[data-toggle]');
  const duration = 6500;
  const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
  const labels = ['DEFENSIVE SECURITY', 'ESP32 LAB BUILDS', 'ACCOUNT PROTECTION'];
  let activeIndex = 0;
  let timer;
  let userPaused = reducedMotion.matches;
  let pointerInside = false;
  let focusInside = false;

  function updatePauseControl() {
    const paused = userPaused || reducedMotion.matches;
    toggle.textContent = paused ? '▶' : 'Ⅱ';
    toggle.setAttribute('aria-label', paused ? 'Start automatic slide rotation' : 'Pause automatic slide rotation');
    carousel.classList.toggle('is-paused', paused || pointerInside || focusInside);
  }

  function scheduleRotation() {
    window.clearTimeout(timer);
    progress.classList.remove('is-running');
    if (userPaused || reducedMotion.matches || pointerInside || focusInside || document.hidden) {
      updatePauseControl();
      return;
    }
    void progress.offsetWidth;
    progress.classList.add('is-running');
    updatePauseControl();
    timer = window.setTimeout(() => showSlide(activeIndex + 1), duration);
  }

  function showSlide(index) {
    activeIndex = (index + slides.length) % slides.length;
    slides.forEach((slide, slideIndex) => {
      const active = slideIndex === activeIndex;
      slide.classList.toggle('is-active', active);
      slide.setAttribute('aria-hidden', String(!active));
      slide.setAttribute('aria-label', `${slideIndex + 1} of ${slides.length}`);
      slide.inert = !active;
    });
    dots.forEach((dot, dotIndex) => dot.setAttribute('aria-current', String(dotIndex === activeIndex)));
    count.textContent = `${String(activeIndex + 1).padStart(2, '0')} / ${String(slides.length).padStart(2, '0')}`;
    label.textContent = labels[activeIndex];
    scheduleRotation();
  }

  carousel.querySelector('[data-previous]').addEventListener('click', () => showSlide(activeIndex - 1));
  carousel.querySelector('[data-next]').addEventListener('click', () => showSlide(activeIndex + 1));
  dots.forEach((dot) => dot.addEventListener('click', () => showSlide(Number(dot.dataset.dot))));
  toggle.addEventListener('click', () => {
    userPaused = !userPaused;
    scheduleRotation();
  });
  carousel.addEventListener('pointerenter', () => { pointerInside = true; scheduleRotation(); });
  carousel.addEventListener('pointerleave', () => { pointerInside = false; scheduleRotation(); });
  carousel.addEventListener('focusin', () => { focusInside = true; scheduleRotation(); });
  carousel.addEventListener('focusout', (event) => {
    if (!carousel.contains(event.relatedTarget)) {
      focusInside = false;
      scheduleRotation();
    }
  });
  carousel.addEventListener('keydown', (event) => {
    if (event.key === 'ArrowLeft') showSlide(activeIndex - 1);
    if (event.key === 'ArrowRight') showSlide(activeIndex + 1);
  });
  document.addEventListener('visibilitychange', scheduleRotation);
  reducedMotion.addEventListener?.('change', (event) => {
    if (event.matches) userPaused = true;
    scheduleRotation();
  });
  scheduleRotation();
})();