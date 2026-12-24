/* CampusShare - tarayıcı tarafındaki metinlerin İngilizce karşılıkları.
   Dil, <html lang="..."> değerinden okunur; çevirisi olmayan metin Türkçe kalır. */
(() => {
  const EN = {
    // app.js
    "Bu kategori için fiyat ekip kontrolüne gönderilir.": "Prices in this category are sent to the team for review.",
    "Bu kategoride izin verilen pilot fiyat aralığı {min}–{max} TL.": "The allowed pilot price range in this category is {min}–{max} TL.",
    "En fazla 5 fotoğraf ekleyebilirsin.": "You can add up to 5 photos.",
    "Her fotoğraf en fazla 4 MB olabilir.": "Each photo can be up to 4 MB.",
    "Seçilen ürün fotoğrafı {n}": "Selected item photo {n}",
    "Fotoğrafı kaldır": "Remove photo",
    "En az bir paylaşım seçeneği belirleyin.": "Choose at least one sharing option.",
    "{title} fotoğrafını büyüt": "Enlarge photo: {title}",

    // auth.js
    "Bu e-posta adresiyle daha önce kayıt olunmuş.": "An account with this email address already exists.",
    "E-posta adresi veya şifre hatalı.": "Incorrect email address or password.",
    "Geçerli bir AGÜ e-posta adresi gir.": "Enter a valid AGÜ email address.",
    "Daha güçlü bir şifre belirle.": "Choose a stronger password.",
    "Çok fazla deneme yapıldı. Biraz sonra tekrar dene.": "Too many attempts. Try again in a little while.",
    "İşlem tamamlanamadı. Lütfen tekrar dene.": "Something went wrong. Please try again.",
    "Kayıt için @agu.edu.tr uzantılı e-posta adresi kullanmalısın.": "You need an @agu.edu.tr email address to sign up.",
    "Yalnızca @agu.edu.tr hesabıyla giriş yapabilirsin.": "You can only log in with an @agu.edu.tr account.",

    // favorites.js
    "İlan": "Listing",
    "Fiyat yok": "No price",
    "Kampüs ilanı": "Campus listing",
    "Kaldır": "Remove",
    "{title} ilanını favorilere ekle": "Add {title} to favorites",
    "{title} ilanını favorilerden çıkar": "Remove {title} from favorites",
    "Ödünç": "Borrow",
    "Takas": "Swap",
    "Ücretsiz": "Free",
    "Satış": "For sale",

    // integrateIntoPage.js
    "Durum notunun kesinleşmesi için fotoğraf ekleyin.": "Add a photo to finalize the condition grade.",
    "Marka alanını doldurun.": "Fill in the brand field.",
    "Yayınlamak için satıcı beyan onayını işaretleyin.": "Tick the seller declaration to publish.",
    "Güvenlik incelemesi nedeniyle ilan beklemede kaydedilecek.": "The listing will be saved on hold for a safety review.",
    "Güvenlik ihlali / kontaminasyon şüphesi nedeniyle ilan reddedilecek.": "The listing will be rejected because of a safety violation or suspected contamination.",
    "D notlu ürünler doğrudan yayınlanmaz, inceleme için bekletilir.": "Items graded D are not published directly; they are held for review.",
    "İlan yayınlanmaya hazır.": "The listing is ready to publish.",
    "İtiraz açıklaması (zorunlu)": "Reason for the dispute (required)",
    "Teslim sonrası not (isteğe bağlı)": "Note after handover (optional)"
  };

  const lang = document.documentElement.lang === "en" ? "en" : "tr";

  function t(message, values = {}) {
    const text = lang === "en" ? EN[message] || message : message;
    return text.replace(/\{(\w+)\}/g, (match, key) => (key in values ? String(values[key]) : match));
  }

  window.CampusI18n = { lang, locale: lang === "en" ? "en-US" : "tr-TR", t };
})();
