const loginForm = document.querySelector("form");

loginForm.addEventListener("submit", function (event) {
    event.preventDefault();

    const email = document.querySelector("#email").value.trim();
    const password = document.querySelector("#password").value.trim();

    if (email === "" || password === "") {
        alert("Lütfen e-posta ve şifre alanlarını doldurun.");
        return;
    }

    alert("Bilgiler alındı. Giriş sistemi henüz backend bağlantısı bekliyor.");
});