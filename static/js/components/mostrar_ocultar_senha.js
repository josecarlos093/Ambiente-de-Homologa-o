document.addEventListener('DOMContentLoaded', function () {
    const toggle = document.getElementById('togglePassword');
    const passwordInput = document.getElementById('id_password');
    toggle.addEventListener('click', function () {
        if (passwordInput.type === 'password') {
            passwordInput.type = 'text';
            toggle.textContent = 'visibility_off';
        } else {
            passwordInput.type = 'password';
            toggle.textContent = 'visibility';
        }
    });
});
document.addEventListener("DOMContentLoaded", function() {
    const toast = document.getElementById("toast-error");
    if (toast) {
        setTimeout(() => {
            toast.classList.add("hide");
        }, 4000);
        setTimeout(() => {
            toast.remove();
        }, 4500);
    }
});