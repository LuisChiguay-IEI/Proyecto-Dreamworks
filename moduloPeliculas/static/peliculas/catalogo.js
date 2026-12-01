(() => {
  const carousel = document.getElementById('carousel');
  if (!carousel) return;
  document.querySelectorAll('[data-carousel]').forEach(button => {
    button.addEventListener('click', () => {
      const card = carousel.querySelector('.movie');
      const distance = card ? card.getBoundingClientRect().width + 18 : 320;
      const reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
      carousel.scrollBy({left: button.dataset.carousel === 'next' ? distance : -distance, behavior: reduce ? 'auto' : 'smooth'});
    });
  });
})();

// Búsqueda y géneros al instante, sin recargar la página.
(() => {
  const carrusel = document.getElementById('carousel');
  const buscador = document.getElementById('busqueda');
  if (!carrusel || !buscador) return;
  const url = new URL(window.location);
  // Si la página ya vino filtrada desde el servidor, los enlaces siguen funcionando normal.
  if (url.searchParams.get('q') || url.searchParams.get('genero')) return;
  const tarjetas = [...carrusel.querySelectorAll('.movie')];
  const vacio = document.getElementById('sin-resultados');
  const generos = [...document.querySelectorAll('.genre[data-genero]')];
  let genero = '';
  const normalizar = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();

  function filtrar() {
    const q = normalizar(buscador.value.trim());
    let visibles = 0;
    tarjetas.forEach(t => {
      const ok = (!q || normalizar(t.dataset.titulo).includes(q)) && (!genero || t.dataset.genero === genero);
      t.hidden = !ok;
      if (ok) visibles++;
    });
    if (vacio) vacio.hidden = visibles > 0;
    carrusel.scrollTo({left: 0});
  }
  buscador.addEventListener('input', filtrar);
  buscador.form.addEventListener('submit', e => { e.preventDefault(); filtrar(); });
  generos.forEach(a => a.addEventListener('click', e => {
    e.preventDefault();
    genero = a.dataset.genero;
    generos.forEach(g => { g.classList.toggle('selected', g === a); g.toggleAttribute('aria-current', g === a); });
    filtrar();
  }));
})();
