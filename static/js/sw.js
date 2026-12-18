var CACHE_NAME = 'news-platform-v1';
var STATIC_CACHE = [
  '/static/js/main.js',
  '/static/css/style.css',
  '/static/manifest.json',
  'https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css',
];

var STATIC_CACHE_NAMES = ['font-awesome', 'cdnjs'];

self.addEventListener('install', function(event) {
  event.waitUntil(
    caches.open(CACHE_NAME).then(function(cache) {
      return cache.addAll(STATIC_CACHE);
    })
  );
});

self.addEventListener('fetch', function(event) {
  var url = new URL(event.request.url);

  if (STATIC_CACHE_NAMES.some(function(n) { return url.href.indexOf(n) > -1; })) {
    event.respondWith(
      caches.match(event.request).then(function(cached) {
        return cached || fetch(event.request).then(function(response) {
          var clone = response.clone();
          caches.open(CACHE_NAME).then(function(cache) {
            cache.put(event.request, clone);
          });
          return response;
        });
      })
    );
    return;
  }

  if (url.pathname.indexOf('/static/') === 0 && url.pathname.indexOf('.php') === -1) {
    event.respondWith(
      caches.match(event.request).then(function(cached) {
        return cached || fetch(event.request);
      })
    );
    return;
  }
});
