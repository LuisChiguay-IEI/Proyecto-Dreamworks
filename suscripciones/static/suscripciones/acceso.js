/* Login y registro: ayudas en vivo mientras se escribe. */
(function () {
  function $(id) { return document.getElementById(id); }
  function ayuda(id, texto, estado) {
    var p = document.querySelector('.ayuda-vivo[data-para="' + id + '"]');
    var campo = $(id);
    if (!p || !campo) return;
    p.textContent = texto || '';
    p.className = 'ayuda-vivo' + (estado ? ' ' + estado : '');
    campo.classList.toggle('campo-ok', estado === 'ok');
    campo.classList.toggle('campo-mal', estado === 'mal');
  }

  // Mostrar u ocultar contraseña
  document.querySelectorAll('.ver-clave').forEach(function (b) {
    b.addEventListener('click', function () {
      var input = $(b.dataset.ver);
      var ver = input.type === 'password';
      input.type = ver ? 'text' : 'password';
      b.setAttribute('aria-pressed', ver);
      b.setAttribute('aria-label', ver ? 'Ocultar contraseña' : 'Mostrar contraseña');
    });
  });

  // Correo
  var correo = $('id_correo');
  if (correo) correo.addEventListener('blur', function () {
    if (!correo.value) return ayuda('id_correo');
    var ok = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(correo.value);
    ayuda('id_correo', ok ? 'Correo válido' : 'Revisa el correo, por ejemplo nombre@gmail.com', ok ? 'ok' : 'mal');
  });

  // RUT: formato automático y dígito verificador
  var rut = $('id_rut');
  function dv(cuerpo) {
    var suma = 0, mult = 2;
    for (var i = cuerpo.length - 1; i >= 0; i--) { suma += Number(cuerpo[i]) * mult; mult = mult === 7 ? 2 : mult + 1; }
    var r = 11 - (suma % 11);
    return r === 11 ? '0' : r === 10 ? 'K' : String(r);
  }
  if (rut) rut.addEventListener('input', function () {
    var limpio = rut.value.replace(/[^0-9kK]/g, '').toUpperCase();
    if (limpio.length < 2) { ayuda('id_rut'); return; }
    var cuerpo = limpio.slice(0, -1).replace(/K/g, ''), d = limpio.slice(-1);
    rut.value = cuerpo.replace(/\B(?=(\d{3})+(?!\d))/g, '.') + '-' + d;
    if (cuerpo.length < 7) return ayuda('id_rut', 'Sigue escribiendo tu RUT…');
    var ok = dv(cuerpo) === d;
    ayuda('id_rut', ok ? 'RUT válido' : 'El dígito verificador no coincide', ok ? 'ok' : 'mal');
  });

  // Contraseña: largo y coincidencia
  var c1 = $('id_password'), c2 = $('id_password_2'), barra = document.querySelector('.fuerza span');
  function revisarClaves() {
    if (!c2) return;
    var v = c1.value, nivel = 0;
    if (v.length >= 8) nivel++;
    if (/[A-Z]/.test(v) && /[a-z]/.test(v)) nivel++;
    if (/\d/.test(v)) nivel++;
    if (/[^A-Za-z0-9]/.test(v) || v.length >= 12) nivel++;
    if (barra) { barra.style.width = (v ? nivel * 25 : 0) + '%'; barra.dataset.nivel = nivel; }
    if (!v) ayuda('id_password');
    else if (v.length < 8) ayuda('id_password', 'Faltan ' + (8 - v.length) + ' caracteres (mínimo 8)', 'mal');
    else ayuda('id_password', nivel >= 3 ? 'Contraseña segura' : 'Sirve. Suma números o mayúsculas para hacerla más segura', 'ok');
    if (!c2.value) ayuda('id_password_2');
    else ayuda('id_password_2', c1.value === c2.value ? 'Las contraseñas coinciden' : 'Las contraseñas no coinciden',
               c1.value === c2.value ? 'ok' : 'mal');
  }
  if (c1 && c2) { c1.addEventListener('input', revisarClaves); c2.addEventListener('input', revisarClaves); }
})();
