document.addEventListener('DOMContentLoaded', function () {
    const alerta = document.getElementById('toast-error');

    if (!alerta) return;

    setTimeout(() => {
        alerta.style.opacity = '0';
        alerta.style.transform = 'translateY(-20px)';
        alerta.style.transition = 'opacity 0.5s ease, transform 0.5s ease';

        setTimeout(() => {
            alerta.remove();
        }, 800);
    }, 7000);
});