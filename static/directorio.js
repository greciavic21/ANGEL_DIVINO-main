// --- (Actualizacion MARGO)
// --- Validaciones JS para los formularios Agregar y Editar Trabajador
// --- Muestra mensajes de error debajo de cada campo en tiempo real y al enviar
// ── Validaciones: Formularios Agregar y Editar Trabajador ────────────────────

document.addEventListener('DOMContentLoaded', function () {

  // ── Helpers ────────────────────────────────────────────────────────────────

  function mostrarError(input, mensaje) {
    limpiarError(input);
    input.classList.add('input-error');
    const span = document.createElement('span');
    span.className = 'field-error';
    span.textContent = mensaje;
    input.parentNode.appendChild(span);
  }

  function limpiarError(input) {
    input.classList.remove('input-error');
    const prevError = input.parentNode.querySelector('.field-error');
    if (prevError) prevError.remove();
  }

  function limpiarTodos(form) {
    form.querySelectorAll('.input-error').forEach(el => el.classList.remove('input-error'));
    form.querySelectorAll('.field-error').forEach(el => el.remove());
  }

  // ── Reglas ────────────────────────────────────────────────────────────────

  const reglas = {
    nombres: function (val) {
      if (!val) return 'El nombre es obligatorio.';
      if (!/^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$/.test(val)) return 'Solo se permiten letras y espacios.';
      if (val.length < 2) return 'Debe tener al menos 2 caracteres.';
      return null;
    },
    apellidos: function (val) {
      if (!val) return 'El apellido es obligatorio.';
      if (!/^[a-zA-ZáéíóúÁÉÍÓÚñÑ\s]+$/.test(val)) return 'Solo se permiten letras y espacios.';
      if (val.length < 2) return 'Debe tener al menos 2 caracteres.';
      return null;
    },
    dni: function (val) {
      if (!val) return 'El DNI es obligatorio.';
      if (!/^\d{8}$/.test(val)) return 'El DNI debe tener exactamente 8 dígitos numéricos.';
      return null;
    },
    email: function (val) {
      if (!val) return null; // opcional
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val)) return 'Ingresa un correo electrónico válido.';
      return null;
    },
    telefono: function (val) {
      if (!val) return null; // opcional
      if (!/^\d{9}$/.test(val)) return 'El teléfono debe tener exactamente 9 dígitos.';
      return null;
    }
  };

  // ── Aplicar validaciones a un formulario ──────────────────────────────────

  function inicializarValidaciones(form, idModal) {
    if (!form) return;

    // Validación en tiempo real (al salir del campo)
    Object.keys(reglas).forEach(function (nombre) {
      const input = form.querySelector('[name="' + nombre + '"]');
      if (!input) return;

      input.addEventListener('blur', function () {
        const error = reglas[nombre](this.value.trim());
        if (error) mostrarError(this, error);
        else limpiarError(this);
      });

      input.addEventListener('input', function () {
        if (this.classList.contains('input-error')) {
          const error = reglas[nombre](this.value.trim());
          if (!error) limpiarError(this);
        }
      });
    });

    // Validación al enviar
    form.addEventListener('submit', function (e) {
      limpiarTodos(form);
      let valido = true;

      Object.keys(reglas).forEach(function (nombre) {
        const input = form.querySelector('[name="' + nombre + '"]');
        if (!input) return;
        const error = reglas[nombre](input.value.trim());
        if (error) {
          mostrarError(input, error);
          valido = false;
        }
      });

      if (!valido) {
        e.preventDefault();
        const primerError = form.querySelector('.input-error');
        if (primerError) primerError.scrollIntoView({ behavior: 'smooth', block: 'center' });
      }
    });

    // Limpiar errores al cerrar el modal
    document.querySelectorAll('[onclick*="' + idModal + '"]').forEach(function (btn) {
      btn.addEventListener('click', function () { limpiarTodos(form); });
    });
  }

  // ── Inicializar ambos formularios ─────────────────────────────────────────

  inicializarValidaciones(document.getElementById('form-agregar'), 'modal-agregar');
  inicializarValidaciones(document.getElementById('form-editar'),  'modal-editar');

});
