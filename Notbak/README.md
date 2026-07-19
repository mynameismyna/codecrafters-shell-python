# Notbak — iOS Not Defteri

Yerel notlarını tutan sade bir **SwiftUI** uygulaması.

## Teknik özet

| Kavram | Ne işe yarar |
| --- | --- |
| **SwiftUI** | Bildirimsel (declarative) arayüz katmanı; ekranı state’e göre çizer. |
| **SwiftData** | Cihazda kalıcı depolama; notlar uygulama kapanınca silinmez. |
| **NavigationStack** | Liste → düzenleyici geçişlerini yönetir. |
| **@Query** | SwiftData’dan notları otomatik çeker ve sıralar. |

## Gereksinimler

- macOS + Xcode 15+
- iOS 17.0+ (simülatör veya cihaz)

## Çalıştırma

1. `Notbak/Notbak.xcodeproj` dosyasını Xcode ile aç.
2. Üstten bir iPhone simülatörü seç.
3. **Signing & Capabilities** içinde kendi Apple Team’ini seç (cihazda çalıştıracaksan).
4. ▶ Run.

## Özellikler

- Not oluşturma, düzenleme, silme
- Arama
- Sabitleme (pin)
- Renk etiketi
- Boş notların otomatik temizlenmesi
- Türkçe arayüz

## Klasör yapısı

```
Notbak/
├── Notbak.xcodeproj
└── Notbak/
    ├── NotbakApp.swift      # uygulama giriş noktası
    ├── Models/Note.swift    # SwiftData modeli
    ├── Theme/AppTheme.swift # renk ve tipografi
    └── Views/               # liste, satır, boş durum, düzenleyici
```
