document.addEventListener('DOMContentLoaded', function() {
  initCarousel();
});

function initCarousel() {
  var container = document.getElementById('carousel');
  if (!container) return;

  var slides = container.querySelectorAll('.carousel-slide');
  var dots = container.querySelectorAll('.dot');
  var prevBtn = container.querySelector('.carousel-prev');
  var nextBtn = container.querySelector('.carousel-next');
  var currentIndex = 0;
  var totalSlides = slides.length;
  var autoTimer = null;
  var isTransitioning = false;

  if (totalSlides <= 1) {
    if (prevBtn) prevBtn.style.display = 'none';
    if (nextBtn) nextBtn.style.display = 'none';
    if (dots.length > 0) dots[0].classList.add('active');
    return;
  }

  function goTo(index) {
    if (isTransitioning) return;
    isTransitioning = true;

    slides[currentIndex].classList.remove('active');
    if (dots[currentIndex]) dots[currentIndex].classList.remove('active');

    currentIndex = index;
    if (currentIndex < 0) currentIndex = totalSlides - 1;
    if (currentIndex >= totalSlides) currentIndex = 0;

    slides[currentIndex].classList.add('active');
    if (dots[currentIndex]) dots[currentIndex].classList.add('active');

    setTimeout(function() {
      isTransitioning = false;
    }, 600);
  }

  function nextSlide() {
    goTo(currentIndex + 1);
  }

  function prevSlide() {
    goTo(currentIndex - 1);
  }

  function startAuto() {
    stopAuto();
    autoTimer = setInterval(nextSlide, 5000);
  }

  function stopAuto() {
    if (autoTimer) {
      clearInterval(autoTimer);
      autoTimer = null;
    }
  }

  if (prevBtn) {
    prevBtn.addEventListener('click', function() {
      prevSlide();
      startAuto();
    });
  }

  if (nextBtn) {
    nextBtn.addEventListener('click', function() {
      nextSlide();
      startAuto();
    });
  }

  dots.forEach(function(dot, i) {
    dot.addEventListener('click', function() {
      goTo(i);
      startAuto();
    });
  });

  container.addEventListener('mouseenter', stopAuto);
  container.addEventListener('mouseleave', startAuto);

  startAuto();
}