import { initializeApp } from "https://www.gstatic.com/firebasejs/10.14.1/firebase-app.js";
import {
  createUserWithEmailAndPassword,
  getAuth,
  signInWithEmailAndPassword,
  updateProfile,
} from "https://www.gstatic.com/firebasejs/10.14.1/firebase-auth.js";

const { t } = window.CampusI18n;
const config = JSON.parse(document.querySelector("#firebase-config").textContent);
const nextUrl = document.querySelector("[data-auth-next]").dataset.authNext;
const message = document.querySelector("[data-auth-message]");
const auth = getAuth(initializeApp(config));

function showMessage(text, type = "error") {
  message.textContent = text;
  message.className = `auth-message ${type}`;
  message.hidden = false;
}

function isAguEmail(email) {
  return email.trim().toLowerCase().endsWith("@agu.edu.tr");
}

function readableError(error) {
  const messages = {
    "auth/email-already-in-use": t("Bu e-posta adresiyle daha önce kayıt olunmuş."),
    "auth/invalid-credential": t("E-posta adresi veya şifre hatalı."),
    "auth/invalid-email": t("Geçerli bir AGÜ e-posta adresi gir."),
    "auth/weak-password": t("Daha güçlü bir şifre belirle."),
    "auth/too-many-requests": t("Çok fazla deneme yapıldı. Biraz sonra tekrar dene."),
  };
  return messages[error.code] || t("İşlem tamamlanamadı. Lütfen tekrar dene.");
}

document.querySelectorAll("[data-auth-tab]").forEach((button) => {
  button.addEventListener("click", () => {
    const selected = button.dataset.authTab;
    document.querySelectorAll("[data-auth-tab]").forEach((tab) => tab.classList.toggle("active", tab === button));
    document.querySelectorAll("[data-auth-form]").forEach((form) => form.classList.toggle("active", form.dataset.authForm === selected));
    message.hidden = true;
  });
});

document.querySelector("[data-auth-form='register']").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const email = form.elements.email.value.trim().toLowerCase();
  if (!isAguEmail(email)) {
    showMessage(t("Kayıt için @agu.edu.tr uzantılı e-posta adresi kullanmalısın."));
    return;
  }

  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    const credential = await createUserWithEmailAndPassword(auth, email, form.elements.password.value);
    await updateProfile(credential.user, { displayName: form.elements.display_name.value.trim() });
    const response = await fetch("/oturum", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: await credential.user.getIdToken(true), next: nextUrl }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    window.location.assign(result.redirect || "/");
  } catch (error) {
    showMessage(readableError(error));
  } finally {
    button.disabled = false;
  }
});

document.querySelector("[data-auth-form='login']").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const email = form.elements.email.value.trim().toLowerCase();
  if (!isAguEmail(email)) {
    showMessage(t("Yalnızca @agu.edu.tr hesabıyla giriş yapabilirsin."));
    return;
  }

  const button = form.querySelector("button[type='submit']");
  button.disabled = true;
  try {
    const credential = await signInWithEmailAndPassword(auth, email, form.elements.password.value);
    const response = await fetch("/oturum", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ id_token: await credential.user.getIdToken(true), next: nextUrl }),
    });
    const result = await response.json();
    if (!response.ok) throw new Error(result.error);
    window.location.assign(result.redirect || "/");
  } catch (error) {
    showMessage(error.message && !error.code ? error.message : readableError(error));
  } finally {
    button.disabled = false;
  }
});
