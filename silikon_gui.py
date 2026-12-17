#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
silikon_gui.py - Silicon Lottery icin pencere (CustomTkinter) arayuzu.

Olcum, kayit ve gonderim mantigi silikon_piyango.py icinde kalir; bu dosya yalnizca
  - sor() sorularini pencere formundan / pencere diyaloglarindan cevaplar,
  - print() ciktisini yakalayip ilerlemeye ve ayrinti kutusuna aktarir,
  - sonuc_ekrani() verisini yakalayip isi haritasi olarak cizer.
Konsol surumu icin: --console
"""
import csv
import glob
import io
import math
import os
import queue
import re
import subprocess
import sys
import threading
import time

import customtkinter as ctk

# Ana program modulu: paketlenmis exe'de ana betik 'import silikon_piyango' ile alinamaz,
# bu yuzden calistir_gui(modul) / baglan(modul) ile disaridan verilir.
sp = None


def baglan(modul):
    global sp
    sp = modul
    try:
        for dl, sozluk in modul.M.items():
            _RECHECK_RE[dl] = re.compile("^" + re.escape(sozluk["p_recheck"]).replace(r"\{k\}", r"(\d+)"))
    except Exception:
        pass


# Soru ve geri bildirim icin iletisim adresi (sol menude ve Hakkinda sayfasinda gosterilir)
ILETISIM_EPOSTA = "silikonlottery@gmail.com"

# ----------------------------------------------------------------------
# Pencere metinleri (arayuz Unicode kullanabilir)
# ----------------------------------------------------------------------
G = {
    "tr": {
        "title": "Silicon Lottery",
        "tagline": "İşlemci çekirdek kalitesi",
        "nav": ["Hazırlık", "Ölçüm", "Sonuç"],
        "about": "Hakkında",
        "lang": "Dil",
        "settings": "Ayarlar",
        "set_lang_desc": "Programın dili. Ölçüm sırasında değiştirilemez.",
        "set_motion": "Animasyonlar",
        "set_motion_desc": "Geçişler, kartların belirmesi ve canlı efektler. Kapatırsanız arayüz hareketsiz olur.",
        "page_prep": "Hazırlık",
        "page_prep_sub": "Yalnızca okur, hiçbir ayarı değiştirmez. Ölçüm yaklaşık birkaç dakika sürer.",
        "sys_title": "Sisteminiz",
        "sys_loading": "Bilgiler okunuyor…",
        "cpu": "İşlemci",
        "board": "Anakart",
        "ram": "Bellek (RAM)",
        "cores": "Çekirdek",
        "cores_val": "{n} fiziksel / {l} mantıksal",
        "src_title": "Ölçüm kaynakları",
        "src_sdk": "AMD Ryzen Master SDK",
        "src_hw": "HWiNFO (Paylaşılan Bellek)",
        "src_admin": "Yönetici izni",
        "ok": "hazır",
        "missing": "bulunamadı",
        "no": "yok",
        "pre_title": "Ölçüm öncesi kontrol",
        "pre_clean": "Ölçümü bozabilecek bilinen bir program açık görünmüyor.",
        "pre_found": "Bunlar açık; ölçümden önce kapatmanız önerilir:",
        "pre_games": "Oyunları da kapatın. Ölçüm sırasında bilgisayara dokunmayın.",
        "pre_load_high": "Bilgisayar şu an meşgul görünüyor ({yuk}). Oyun, tarayıcı, video veya indirme gibi uygulamaları kapatın; aksi halde ölçüm uzar ve sonuç güvenilmez olabilir.",
        "pre_load_ok": "Arka plan yükü düşük ({yuk}).",
        "load_cpu": "işlemci %{v}",
        "load_gpu": "ekran kartı %{v}",
        "wait_start": "Bilgisayar meşgul ({yuk}); boşa düşmesi bekleniyor (en çok {sn} sn)...",
        "wait_prog": "Hâlâ bekleniyor ({yuk}); en çok {sn} sn kaldı...",
        "wait_ok": "Bilgisayar boşta, ölçüme geçiliyor.",
        "wait_timeout": "Bilgisayar boşa düşmedi; yine de ölçüme geçiliyor (sonuçta uyarı çıkabilir).",
        "run_warn": "Ölçüm bazı çekirdeklerde dalgalandı, bu yüzden yeniden ölçülüyor. Arka planda yük olabilir: oyun, tarayıcı, video veya indirme gibi uygulamaları kapatın.",
        "spread_card_t": "Çekirdekler arası fark (yayılım)",
        "spread_card_cap": "en iyi ile en zayıf çekirdeğin voltajı arasındaki fark",
        "spread_end_best": "en iyi: Çekirdek {k} · {v:.3f} V",
        "spread_end_weak": "en zayıf: Çekirdek {k} · {v:.3f} V",
        "spread_weak": "Çekirdek {k} diğerlerinden belirgin biçimde ayrılıyor (zayıf tarafta). Geri kalan çekirdekler birbirinden en fazla {mv} mV farklı.",
        "spread_best": "Çekirdek {k} diğerlerinden belirgin biçimde ayrılıyor (iyi tarafta). Geri kalan çekirdekler birbirinden en fazla {mv} mV farklı.",
        "spread_plain": "Çekirdekler bu aralığa dağılmış durumda; tek bir çekirdek öne ya da geriye belirgin biçimde ayrılmıyor.",
        "spread_how": "Nasıl okunur: noktalar çizgi üzerinde voltaja göre dizilir, solda düşük voltaj (daha iyi), sağda yüksek voltaj (daha zayıf). Noktalar birbirine yakınsa çekirdekleriniz benzer, uzaksa aralarındaki fark büyüktür.",
        "pct_card_t": "Topluluğa göre yüzdelik dilimin",
        "pct_card_cap": "Aynı model ve aynı Curve Optimizer ayarındaki {n} çipin %{p}'inden daha düşük voltajla çalışıyor ({g}).",
        "pct_card_how": "Karşılaştırma ortalama voltaj üzerinden yapılır: aynı işte daha düşük voltaj daha iyi çip demektir. Frekans ve ölçüme başladığın sıcaklık farkı için düzeltme yapılır. Bu bir overclock sınırı değildir.",
        "pct_axis_weak": "Daha yüksek voltaj (zayıf)",
        "pct_axis_good": "Daha düşük voltaj (iyi)",
        "pct_you": "Sen: %{p}",
        "pct_card_wait": "Grubunda (aynı model ve CO ayarı) şu an {n} çip var. Yüzdelik, {e} farklı çip olunca burada görünür.",
        "spread_card_n": "Karşılaştırma için henüz yeterli çip yok; bu değer yalnızca çekirdeklerinin birbirine göre durumunu gösterir. Yeterli topluluk verisi toplandığında modeline göre gerçek yüzdelik dilimin burada görünecek.",
        "spread_card_low": "Ölçüm güvenilirliği düşük olduğu için değer gösterilmiyor.",
        "pre_score_t": "Çip şans puanı (ön tahmin)",
        "pre_score_n": "Bu puan yalnızca senin ölçümünden hesaplanan kaba bir tahmindir; başka işlemcilerle karşılaştırma değildir. Yeterli topluluk verisi toplandığında burada modeline göre gerçek yüzdelik dilimin görünecek.",
        "pre_score_low": "Ölçüm güvenilirliği düşük olduğu için puan gösterilmiyor.",
        "res_recheck": "Bu ölçüm bazı çekirdeklerde yeniden ölçüm gerektirdi. Arka planda yük (oyun, tarayıcı, video) olabilir; en güvenilir sonuç için bunları kapatıp ölçümü tekrarlayın.",
        "pre_scan": "Yeniden tara",
        "pre_scanning": "Taranıyor…",
        "pre_load_wait": "Arka plan yükü ölçülüyor (yaklaşık 3 sn)…",
        "pre_hw_ok": "HWiNFO ölçüm kaynağı olarak kullanılacaksa açık kalmalı.",
        "pre_hw_closed": "HWiNFO bu bilgisayarda kurulu ama açık değil. Ölçüm kaynağı olarak kullanacaksanız açın ('Sensors-only' kutusunu işaretleyip Run'a basın), Sensors penceresinin altındaki Ayarlar (dişli) düğmesine basın, açılan pencerede 'Ana ayarlar' düğmesine basın, 'Paylaşılan Bellek Desteği' kutusunu işaretleyip Tamam'a basın ve Sensors penceresini açık bırakın.",
        "pre_hw_nosm": "HWiNFO açık ama Paylaşılan Bellek verisi okunamıyor: Sensors penceresinin altındaki Ayarlar (dişli) düğmesine basın, açılan pencerede 'Ana ayarlar' düğmesine basın, 'Paylaşılan Bellek Desteği' kutusunu işaretleyip Tamam'a basın ve Sensors penceresini açık bırakın.",
        "pre_hw_smoff": "(HWiNFO ayar dosyasında Paylaşılan Bellek Desteği kapalı görünüyor.)",
        "adv": "Gelişmiş (isteğe bağlı)",
        "adv_hide": "Gelişmiş ayarları gizle",
        "nick": "Takma ad: sonuç listesinde sizi bu isimle tanıyacağız. Gerçek adınızı YAZMAYIN.",
        "ph_nick": "örnek: ryzenci34",
        "opt_head": "Ölçüm koşulları",
        "opt_sub": "Takma ad, PBO ve ölçüm kaynağı isteğe bağlıdır. Curve Optimizer (CO) sorusunda ise bir seçim yapmanız gerekir: CO voltajı doğrudan değiştirdiği için ölçümünüzü doğru grupla karşılaştırabilmemiz buna bağlıdır.",
        "co": "Curve Optimizer (CO): BIOS'ta CO ayarı yaptınız mı? En kesin ölçüm için CO'nun kapalı (0) olması önerilir. Kapatmak istemiyorsanız değerini girin.",
        "co_opts": ["Hayır, hiç ayar yapmadım (CO kapalı)", "Evet, CO kullanıyorum (değerini gireceğim)", "Bilmiyorum"],
        "co_all": "Tüm çekirdeklere aynı değeri girdiyseniz buraya yazın.",
        "co_unknown": "Emin değilseniz en temiz yol: BIOS'ta \"Load Optimized Defaults\" (varsayılanları yükle) yapıp öyle ölçmek. Bu, CO ve PBO ayarlarını sıfırlar; sonra yukarıda \"Hayır, hiç ayar yapmadım\" seçeneğini seçebilirsiniz. Dikkat: RAM'in XMP/EXPO profili de kapanır, ölçümden sonra tekrar açın. Menü adı anakarta göre değişebilir.\nYine de \"Bilmiyorum\" derseniz ölçüm yapılır ve çekirdek sıralamanızı görürsünüz; ama sonucunuz \"CO durumu bilinmiyor\" olarak ayrı tutulur ve diğer çiplerle karşılaştırmaya katılmaz.",
        "co_choose": "Lütfen Curve Optimizer (CO) sorusunda bir seçim yapın.",
        "co_need": "CO kullanıyorum dediniz: lütfen tüm çekirdekler için tek bir değer ya da her çekirdek için ayrı değer girin.",
        "ph_co": "örnek: -20",
        "co_core": "Her çekirdek için ayrı CO değeri girdiyseniz aşağıya yazın (örnek: -15, -20, -10). Ya hepsini doldurun ya da hepsini boş bırakın.",
        "co_core_txt": "Çekirdek başına CO değerleri (çekirdek 0'dan, virgüllü: -15,-20,-15,-10,-20,-20)",
        "co_partial": "Çekirdek başına CO için ya tüm kutuları doldurun ya da hepsini boş bırakın.",
        "pbo": "PBO durumu (bilmiyorsanız Auto)",
        "backend": "Ölçüm kaynağı (bilmiyorsanız Otomatik)",
        "backend_auto": "Otomatik",
        "backend_sdk": "AMD SDK",
        "backend_hw": "HWiNFO",
        "pbo_vals": ["Auto", "Açık", "Kapalı", "Bilmiyorum"],
        "start": "Ölçümü başlat",
        "start_hint": "Başlamadan önce Curve Optimizer (CO) sorusunu yanıtlayın.",
        "co_short": "Curve Optimizer (CO): BIOS'ta CO ayarı yaptınız mı?",
        "co_why": "En kesin ölçüm için CO'nun kapalı (0) olması önerilir. CO voltajı doğrudan değiştirdiği için ölçümünüzü doğru grupla karşılaştırabilmemiz bu cevaba bağlıdır. Kapatmak istemiyorsanız değerini girin.",
        "opt_short": "Takma ad, PBO ve ölçüm kaynağı isteğe bağlıdır. CO sorusunu yanıtlamanız gerekir.",
        "more": "Ayrıntı",
        "less": "Gizle",
        "page_run": "Ölçüm",
        "running": "Lütfen bilgisayara dokunmayın ve pencereyi kapatmayın",
        "touch_warn_t": "ℹ  Ölçüm başladı, birkaç dakika sürer: bilgisayara dokunmayın",
        "temp_t": "İşlemci sıcaklığı",
        "touch_warn_b": "Fareyi ve klavyeyi kullanmayın, başka program açmayın, pencereyi kapatmayın. Ölçüm sırasında yapılan işlemler sonucu bozabilir ve yeniden ölçüm gerektirebilir.",
        "elapsed": "Geçen süre",
        "remaining": "Tahmini kalan",
        "finish_at": " · bitiş {t}",
        "almost_done": "Bitmek üzere",
        "recheck_hint": " · + yeniden ölçüm",
        "now": "Şu an",
        "tile_wait": "bekliyor",
        "tile_now": "ölçülüyor",
        "tile_done": "tamam",
        "tile_r1": "1. tur tamam",
        "share_warn": "⚠ Paylaşmazsanız topluluğa göre yüzdelik diliminiz gösterilmez.",
        "verdict_lo": "Ortalama bir çip görünüyor: voltajlar yüksek tarafta.",
        "verdict_mid": "İyi bir çip görünüyor: voltajlar makul, biraz ayar payı var.",
        "verdict_hi": "🍀 Düşük voltajlı, güçlü çekirdekler var, şanslı olabilirsin!",
        "tile_round": "{r}. tur",
        "now_core": "Çekirdek {k} ölçülüyor  ·  {r}. tur",
        "now_recheck": "Çekirdek {k} yeniden ölçülüyor",
        "ph_idle": "Boşta referans ölçümü",
        "ph_finish": "Sonuçlar hesaplanıyor",
        "ph_ref_s": "Referans",
        "ph_cores_s": "Çekirdekler",
        "ph_res_s": "Sonuç",
        "touch_hint": "Ölçüm sırasında bilgisayara dokunmayın.",
        "core_word": "Çekirdek",
        "details": "Ayrıntıları göster",
        "details_hide": "Ayrıntıları gizle",
        "close": "Kapat",
        "again": "Yeniden ölç",
        "no_close": "Ölçüm sürerken pencere kapatılamaz. Bitmesini bekleyin.",
        "stop_btn": "Ölçümü durdur",
        "stop_confirm": "Ölçüm durdurulsun mu? Şimdiye kadarki ölçüm kaydedilmez ve gönderilmez.",
        "stop_close_confirm": "Ölçüm sürüyor. Ölçümü durdurup programı kapatmak ister misiniz? Şimdiye kadarki ölçüm kaydedilmez ve gönderilmez.",
        "stop_yes": "Evet, durdur",
        "stop_no": "Devam et",
        "stopping": "Durduruluyor...",
        "page_res": "Sonuç",
        "spread": "Yayılım",
        "noise": "Gürültü",
        "source": "Kaynak",
        "src_sdk_short": "AMD SDK",
        "src_hw_short": "HWiNFO",
        "best_label": "En iyi",
        "worst_label": "En zayıf",
        "dlg_install_ok": "Kurulum tamam",
        "dlg_cancel": "Vazgeç",
        "dlg_ready": "Hazır",
        "dlg_send": "Gönder",
        "dlg_nosend": "Gönderme",
        "dlg_consent_title": "Sonucu göndermek ister misiniz?",
        "dlg_setup_title": "Kurulum gerekli",
        "dlg_open_page": "Sayfayı aç",
        "alt": ("Alternatif (daha az hassas): HWiNFO kuruluysa onu açın; Sensors penceresinin altındaki Ayarlar (dişli) > 'Ana ayarlar' > "
                "'Paylaşılan Bellek Desteği'ni işaretleyin, Sensors penceresi açık kalsın; sonra bu pencerede 'Ölçüm kaynağı' olarak HWiNFO'yu seçin."),
        "error": "Beklenmeyen hata",
        "done": "Bitti. Sonuç dosyaları programın yanındaki 'kayitlar' klasöründe (ya da Masaüstü'nde).",
        "about_head": "Silicon Lottery hakkında",
        "about_txt": ("Bir işlemcinin (AMD Ryzen; Intel desteği deneysel) çekirdeklerini tek tek yükleyip her birinin istediği voltajı ölçer. "
                      "Aynı modelin farklı çipleri arasında 'silikon piyangosu'nda ne kadar şanslı olduğunuzu görmeyi amaçlar.\n\n"
                      "• Yalnızca okur; hiçbir ayarı değiştirmez, donanıma zarar vermez.\n"
                      "• Sonucu göndermek tamamen isteğe bağlıdır; adınız, seri numaranız ve bilgisayar adınız hiçbir zaman gönderilmez.\n"
                      "• Puanlar yalnızca bu işlemcinin çekirdeklerini birbiriyle kıyaslar; gerçek overclock/undervolt payıyla ilişkisi henüz doğrulanmadı.\n\n"
                      "Soru ve geri bildirim için: " + ILETISIM_EPOSTA),
        "about_sdk": "AMD SDK sayfasını aç",
        "contact": "Soru ve geri bildirim:",
        "contact_copied": "Adres kopyalandı",
        "share_switch": "Sonucu anonim paylaş",
        "share_notice": ("Ölçümü başlatarak sonucun anonim olarak paylaşılmasını kabul etmiş olursunuz: işlemci/anakart/BIOS adı, "
                         "CO ve PBO cevabınız, takma adınız, çekirdek voltajları ve bu kurulumun rastgele kimliği gönderilir. Adınız, seri numaranız, kullanıcı adınız "
                         "ve bilgisayar adınız GÖNDERİLMEZ. Paylaşmak istemezseniz anahtarı kapatın."),
        "share_details": "Ayrıntılar",
        "share_details_title": "Paylaşılan veriler",
        "share_off": "Paylaşım kapalı: sonuç yalnızca bu bilgisayarda kalır.",
        "share_on": "Sonuç anonim olarak paylaşılacak.",
        "cores_val_intel": "{n} P-çekirdek ölçülecek / {l} mantıksal",
        "intel_badge": "Intel (deneysel)",
        "lap_badge": "Dizüstü bilgisayar algılandı: sonuçlar masaüstü işlemcilerle karşılaştırılamaz. Ölçüm sırasında fişi takılı tutun.",
        "intel_ayar": "BIOS güç ayarı (örnek: Intel Default Settings / ASUS Performance / bilmiyorum)",
        "intel_sp": "ASUS BIOS'ta 'Silicon Prediction' (SP) değerleri varsa yazın (P, E, toplam)",
        "chart_title": "Voltaj karşılaştırması",
        "hero_ok": "Ölçüme hazırsınız",
        "hero_wait": "Sistem inceleniyor…",
        "hero_none": "Ölçüm kaynağı bulunamadı; başlatınca kurulum adımları gösterilecek",
        "hero_sub": "Çekirdekler sırayla yüklenir; bu sırada bilgisayarı kullanmayın.",
        "r_title": "SONUCUNUZ",
        "r_nodata": "Yeterli veri toplanamadı; sonuç güvenilir değil.",
        "r_rel_high": "Güvenilirlik: YÜKSEK – çekirdekler arası fark ölçüm gürültüsünden belirgin biçimde büyük.",
        "r_rel_med": "Güvenilirlik: ORTA – fark küçük; en iyi ve en zayıf çekirdekleri ayırt edebildik, ortadakiler birbirine çok yakın.",
        "r_rel_low": "Güvenilirlik: DÜŞÜK – fark ölçüm gürültüsüne çok yakın; sıralamaya güvenmeyin.",
        "r_source_hw": "Ölçüm kaynağı: HWiNFO (AMD SDK'dan daha gürültülü; ince farklar güvenilir değildir).",
        "r_hw_low_hint": "Daha kesin sonuç için AMD Ryzen Master Monitoring SDK'yı kurup programı yeniden çalıştırın.",
        "r_win_ok": "Windows'un kendi çekirdek sıralaması da bununla uyumlu.",
        "r_win_part": "Windows'un kendi çekirdek sıralaması kısmen uyumlu.",
        "r_quality_t": "Ölçüm kalitesi",
        "r_recheck_done": "Bazı çekirdekler arka plan etkisi şüphesiyle ölçüm sırasında otomatik olarak yeniden ölçüldü.",
        "r_idle_warn1": "UYARI: Ölçüm başında sistem tam boştaki gibi görünmüyordu (tepe voltaj {v:.2f} V).",
        "r_idle_warn2": "Arka planda çalışan bir program sonucu bozmuş olabilir; mümkünse tekrar deneyin.",
        "r_intel_note": "NOT (Intel, deneysel): Puanlar yalnızca bu işlemcinin P-çekirdeklerini birbiriyle kıyaslar; E-çekirdekler ölçülmedi.",
        "r_intel_1314": "13. ve 14. nesil işlemcilerde Intel'in 0x12B mikrokod güncellemesini içeren BIOS'u kurduğunuzdan emin olun.",
    },
    "en": {
        "title": "Silicon Lottery",
        "tagline": "Per-core CPU quality",
        "nav": ["Prepare", "Measure", "Result"],
        "about": "About",
        "lang": "Language",
        "settings": "Settings",
        "set_lang_desc": "Program language. It cannot be changed while measuring.",
        "set_motion": "Animations",
        "set_motion_desc": "Transitions, cards appearing and live effects. Turn off for a static interface.",
        "page_prep": "Prepare",
        "page_prep_sub": "Read-only: no setting is changed. The measurement takes a few minutes.",
        "sys_title": "Your system",
        "sys_loading": "Reading information…",
        "cpu": "Processor",
        "board": "Motherboard",
        "ram": "Memory (RAM)",
        "cores": "Cores",
        "cores_val": "{n} physical / {l} logical",
        "src_title": "Measurement sources",
        "src_sdk": "AMD Ryzen Master SDK",
        "src_hw": "HWiNFO (Shared Memory)",
        "src_admin": "Administrator rights",
        "ok": "ready",
        "missing": "not found",
        "no": "no",
        "pre_title": "Pre-measurement check",
        "pre_clean": "No known program that could disturb the measurement seems to be open.",
        "pre_found": "These are open; closing them before the measurement is recommended:",
        "pre_games": "Close games too. Do not touch the computer during the measurement.",
        "pre_load_high": "The computer looks busy right now ({yuk}). Close apps such as games, browsers, video or downloads; otherwise the measurement takes longer and the result may be unreliable.",
        "pre_load_ok": "Background load is low ({yuk}).",
        "load_cpu": "CPU {v}%",
        "load_gpu": "GPU {v}%",
        "wait_start": "The computer is busy ({yuk}); waiting for idle (up to {sn} s)...",
        "wait_prog": "Still waiting ({yuk}), up to {sn} s left...",
        "wait_ok": "The computer is idle, starting the measurement.",
        "wait_timeout": "The computer did not go idle; starting anyway (the result may carry a warning).",
        "run_warn": "The measurement fluctuated on some cores, so they are being re-tested. There may be background load: close apps such as games, browsers, video or downloads.",
        "spread_card_t": "Difference between cores (spread)",
        "spread_card_cap": "voltage difference between your best and your weakest core",
        "spread_end_best": "best: Core {k} · {v:.3f} V",
        "spread_end_weak": "weakest: Core {k} · {v:.3f} V",
        "spread_weak": "Core {k} stands clearly apart from the others (on the weak side). The remaining cores differ from each other by at most {mv} mV.",
        "spread_best": "Core {k} stands clearly apart from the others (on the good side). The remaining cores differ from each other by at most {mv} mV.",
        "spread_plain": "The cores are spread across this range; no single core stands clearly apart.",
        "spread_how": "How to read it: the dots are placed on the line by voltage, low voltage (better) on the left and high voltage (weaker) on the right. Dots close together mean similar cores, dots far apart mean a big difference.",
        "pct_card_t": "Your percentile in the community",
        "pct_card_cap": "Your chip runs at lower voltage than {p}% of the {n} chips with the same model and the same Curve Optimizer setting ({g}).",
        "pct_card_how": "The comparison uses average voltage: lower voltage for the same work means a better chip. It is corrected for clock speed and for the temperature you started at. This is not an overclocking limit.",
        "pct_axis_weak": "Higher voltage (weaker)",
        "pct_axis_good": "Lower voltage (better)",
        "pct_you": "You: {p}%",
        "pct_card_wait": "Your group (same model and CO setting) has {n} chips so far. The percentile appears here once there are {e} different chips.",
        "spread_card_n": "There are not enough chips yet to compare against; this value only shows how your cores compare with each other. Once enough community data is collected, your real percentile within your model will appear here.",
        "spread_card_low": "Not shown because the measurement reliability is low.",
        "pre_score_t": "Chip luck score (preliminary)",
        "pre_score_n": "This score is a rough estimate computed only from your own measurement; it is not a comparison with other processors. Once enough community data is collected, your real percentile within your model will appear here.",
        "pre_score_low": "Not shown because the measurement reliability is low.",
        "res_recheck": "This measurement needed re-testing on some cores. There may be background load (games, browser, video); for the most reliable result close them and repeat the measurement.",
        "pre_scan": "Scan again",
        "pre_scanning": "Scanning…",
        "pre_load_wait": "Measuring background load (about 3 s)…",
        "pre_hw_ok": "HWiNFO must stay open if it will be used as the measurement source.",
        "pre_hw_closed": "HWiNFO is installed on this computer but not running. If you want to use it as the measurement source, open it ('Sensors-only' > Run), press the Settings (gear) button at the bottom of the Sensors window, press 'Main settings' in the window that opens, tick 'Shared Memory Support', press OK and keep the Sensors window open.",
        "pre_hw_nosm": "HWiNFO is running but its Shared Memory data cannot be read: press the Settings (gear) button at the bottom of the Sensors window, press 'Main settings' in the window that opens, tick 'Shared Memory Support', press OK and keep the Sensors window open.",
        "pre_hw_smoff": "(HWiNFO's settings file shows Shared Memory Support is off.)",
        "adv": "Advanced (optional)",
        "adv_hide": "Hide advanced settings",
        "nick": "Nickname: this is how your result is listed. Do NOT use your real name.",
        "ph_nick": "e.g. ryzenfan34",
        "opt_head": "Measurement conditions",
        "opt_sub": "Nickname, PBO and measurement source are optional. The Curve Optimizer (CO) question needs an answer: CO changes the voltage directly, so comparing your measurement with the right group depends on it.",
        "co": "Curve Optimizer (CO): did you set CO in BIOS? For the most reliable measurement, CO should be off (0). If you prefer to keep it on, enter its value.",
        "co_opts": ["No, I never changed it (CO is off)", "Yes, I use CO (I will enter the value)", "I don't know"],
        "co_all": "If you entered the same value for all cores, write it here.",
        "co_unknown": "If you are not sure, the cleanest way is to choose \"Load Optimized Defaults\" in BIOS and measure after that. It resets the CO and PBO settings; you can then pick \"No, I never changed it\" above. Note: this also turns off your RAM's XMP/EXPO profile, so enable it again after the measurement. The menu name differs between motherboards.\nIf you still pick \"I don't know\", the measurement runs and you see your core ranking, but your result is kept as \"CO status unknown\" and is not included in comparisons with other chips.",
        "co_choose": "Please choose an answer for the Curve Optimizer (CO) question.",
        "co_need": "You said you use CO: please enter either one value for all cores or a separate value for each core.",
        "ph_co": "e.g. -20",
        "co_core": "If you entered a separate CO value per core, write them below (e.g. -15, -20, -10). Fill in all of them or leave them all empty.",
        "co_core_txt": "Per-core CO values (from core 0, comma-separated: -15,-20,-15,-10,-20,-20)",
        "co_partial": "For per-core CO, either fill in every box or leave them all empty.",
        "pbo": "PBO setting (Auto if you do not know)",
        "backend": "Measurement source (Automatic if you do not know)",
        "backend_auto": "Automatic",
        "backend_sdk": "AMD SDK",
        "backend_hw": "HWiNFO",
        "pbo_vals": ["Auto", "On", "Off", "Don't know"],
        "start": "Start measurement",
        "start_hint": "Answer the Curve Optimizer (CO) question before you start.",
        "co_short": "Curve Optimizer (CO): did you set CO in BIOS?",
        "co_why": "For the most reliable measurement, CO should be off (0). CO changes the voltage directly, so comparing your measurement with the right group depends on this answer. If you prefer to keep it on, enter its value.",
        "opt_short": "Nickname, PBO and measurement source are optional. The CO question needs an answer.",
        "more": "Details",
        "less": "Hide",
        "page_run": "Measurement",
        "running": "Please do not touch the computer or close this window",
        "touch_warn_t": "ℹ  Measurement started, it takes a few minutes: do not touch the computer",
        "temp_t": "CPU temperature",
        "touch_warn_b": "Do not use the mouse or keyboard, do not open other programs and do not close this window. Anything you do during the measurement can skew the result and may force a re-measurement.",
        "elapsed": "Elapsed",
        "remaining": "Estimated remaining",
        "finish_at": " · ends {t}",
        "almost_done": "Almost done",
        "recheck_hint": " · + re-measurement",
        "now": "Now",
        "tile_wait": "waiting",
        "tile_now": "measuring",
        "tile_done": "done",
        "tile_r1": "round 1 done",
        "share_warn": "⚠ If you do not share, your percentile within the community is not shown.",
        "verdict_lo": "Looks like an average chip: voltages are on the high side.",
        "verdict_mid": "Looks like a good chip: reasonable voltages and some tuning headroom.",
        "verdict_hi": "🍀 Low-voltage, strong cores, you may be lucky!",
        "tile_round": "round {r}",
        "now_core": "Testing core {k}  ·  round {r}",
        "now_recheck": "Re-testing core {k}",
        "ph_idle": "Idle reference measurement",
        "ph_finish": "Calculating results",
        "ph_ref_s": "Reference",
        "ph_cores_s": "Cores",
        "ph_res_s": "Result",
        "touch_hint": "Do not touch the computer while measuring.",
        "core_word": "Core",
        "details": "Show details",
        "details_hide": "Hide details",
        "close": "Close",
        "again": "Measure again",
        "no_close": "The window cannot be closed during the measurement. Please wait until it finishes.",
        "stop_btn": "Stop measurement",
        "stop_confirm": "Stop the measurement? What was measured so far will not be saved or sent.",
        "stop_close_confirm": "A measurement is running. Stop it and close the program? What was measured so far will not be saved or sent.",
        "stop_yes": "Yes, stop",
        "stop_no": "Keep going",
        "stopping": "Stopping...",
        "page_res": "Result",
        "spread": "Spread",
        "noise": "Noise",
        "source": "Source",
        "src_sdk_short": "AMD SDK",
        "src_hw_short": "HWiNFO",
        "best_label": "Best",
        "worst_label": "Weakest",
        "dlg_install_ok": "Installation finished",
        "dlg_cancel": "Cancel",
        "dlg_ready": "Ready",
        "dlg_send": "Send",
        "dlg_nosend": "Don't send",
        "dlg_consent_title": "Send the result?",
        "dlg_setup_title": "Setup needed",
        "dlg_open_page": "Open page",
        "alt": ("Alternative (less precise): if HWiNFO is installed, open it, press Settings (gear) at the bottom of the Sensors window > 'Main settings' > tick "
                "'Shared Memory Support' and keep the Sensors window open; then pick HWiNFO as the 'Measurement source' in this window."),
        "error": "Unexpected error",
        "done": "Done. Result files are in the 'kayitlar' folder next to the program (or on the Desktop).",
        "about_head": "About Silicon Lottery",
        "about_txt": ("It loads each core of a processor (AMD Ryzen; Intel support is experimental) in turn and measures the voltage each one asks for. "
                      "The goal is to see how lucky your chip is in the 'silicon lottery' compared with other chips of the same model.\n\n"
                      "• Read-only: it changes no setting and cannot damage hardware.\n"
                      "• Sending the result is entirely optional; your name, serial numbers and computer name are never sent.\n"
                      "• Ratings only compare the cores of THIS processor with each other; the link to real overclock/undervolt headroom is not verified yet.\n\n"
                      "Questions and feedback: " + ILETISIM_EPOSTA),
        "about_sdk": "Open the AMD SDK page",
        "contact": "Questions & feedback:",
        "contact_copied": "Address copied",
        "share_switch": "Share result anonymously",
        "share_notice": ("By starting the measurement you agree to the result being shared anonymously: processor/motherboard/BIOS name, "
                         "your CO and PBO answers, your nickname, the core voltages and a random ID of this installation are sent. Your name, serial numbers, user name "
                         "and computer name are NOT sent. Switch it off if you do not want to share."),
        "share_details": "Details",
        "share_details_title": "Data that is shared",
        "share_off": "Sharing is off: the result stays on this computer only.",
        "share_on": "The result will be shared anonymously.",
        "cores_val_intel": "{n} P-cores to measure / {l} logical",
        "intel_badge": "Intel (experimental)",
        "lap_badge": "Laptop detected: results cannot be compared with desktop processors. Keep the charger plugged in during the measurement.",
        "intel_ayar": "BIOS power setting (e.g. Intel Default Settings / ASUS Performance / don't know)",
        "intel_sp": "If your ASUS BIOS shows 'Silicon Prediction' (SP), enter the values (P, E, total)",
        "chart_title": "Voltage comparison",
        "hero_ok": "Ready to measure",
        "hero_wait": "Inspecting your system…",
        "hero_none": "No measurement source found; setup steps will be shown when you start",
        "hero_sub": "Cores are loaded one by one; please do not use the computer meanwhile.",
        "r_title": "YOUR RESULT",
        "r_nodata": "Not enough data was collected; the result is not reliable.",
        "r_rel_high": "Reliability: HIGH – the difference between cores is clearly larger than the measurement noise.",
        "r_rel_med": "Reliability: MEDIUM – small differences; the best and weakest cores are identifiable, the middle ones are very close.",
        "r_rel_low": "Reliability: LOW – the differences are close to the measurement noise; do not trust the ranking.",
        "r_source_hw": "Measured with: HWiNFO (noisier than the AMD SDK; small differences are not reliable).",
        "r_hw_low_hint": "For a more precise result, install the AMD Ryzen Master Monitoring SDK and run the program again.",
        "r_win_ok": "Windows' own core ranking agrees with this result.",
        "r_win_part": "Windows' own core ranking partly agrees with this result.",
        "r_quality_t": "Measurement quality",
        "r_recheck_done": "Some cores were re-measured automatically during the run because background interference was suspected.",
        "r_idle_warn1": "WARNING: The system did not look fully idle at the start (peak voltage {v:.2f} V).",
        "r_idle_warn2": "A background program may have disturbed the result; repeat the test if you can.",
        "r_intel_note": "NOTE (Intel, experimental): Ratings only compare the P-cores of THIS processor with each other; E-cores were not measured.",
        "r_intel_1314": "On 13th/14th gen processors, make sure you installed a BIOS that includes Intel's 0x12B microcode update.",
    },
}

# ----------------------------------------------------------------------
# Tasarim sistemi: renk, yazi boyutu, kose yaricapi, yatay bosluk, kart stili.
# Arayuzde ham sayi/renk yerine bu adlar kullanilir; gorunumu tek yerden ayarlamak icin.
# ----------------------------------------------------------------------
# durum renkleri
RENK_IYI = "#2e9e5b"
RENK_YARIM = "#1f6f8b"       # 1. tur bitmis (2. tur bekliyor)
RENK_ORTA = "#d4a017"
RENK_KOTU = "#c0392b"
RENK_VURGU = "#3b82f6"
VURGU_ACIK = "#7db3ff"
KOTU_UZERI = "#b91c1c"       # RENK_KOTU dugmesinin ustune gelince
DURDUR_UZERI = "#a93226"     # Durdur dugmesinin ustune gelince
# yuzeyler
KART = ("gray90", "gray17")
KART_KOYU = "#2b2b2b"
SOLUK = ("gray35", "gray65")
BEYAZ = "#ffffff"
# karsilama kutusu (hero) ve olcum bilgi seridi
HERO_ZEMIN = "#1d2a44"
HERO_METIN = "#9db4d8"
HERO_IYI = "#5fd68a"
HERO_UYARI = "#f0b84a"
BILGI_NABIZ = "#1e4a8a"      # bilgi seridi kenarligi (animasyon aciksa RENK_VURGU ile nabiz atar)
# koyu tuval (Canvas) cizimleri: metin ve cizgi renkleri
CV_METIN = "#f3f4f6"
CV_METIN2 = "#d1d5db"
CV_SOLUK = "#9ca3af"
CV_CIZGI = "#3f444b"
METIN_PARLAK = "#e5e7eb"     # tamamlanmis/yari adim metni
# yazi boyutlari (rol adlariyla)
F_NOT = 11              # kucuk etiket (sure, cip basligi)
F_KUCUK = 12            # durum hapi, kutu alt yazisi
F_ETIKET = 13           # kalin kucuk etiket
F_GOVDE = 14            # kalin govde
F_KART_BASLIK = 15      # kart basligi, cip degeri
F_BUYUK_DUGME = 17      # ana dugme
F_BOLUM = 18            # bolum / pencere basligi
F_VURGU_SAYI = 19       # hero durumu, isi haritasi voltaji
F_VURGU = 20            # uygulama adi, uyari basligi
F_BUYUK = 22            # su anki cekirdek, sure sayaci
F_SAYFA = 26            # sayfa basligi
F_RAKAM = 30            # buyuk sayi (yayilim)
F_RAKAM_XL = 34         # olcum kutusu numarasi
# kose yaricaplari
R_XS = 8                # kenar cubugu ogesi
R_S = 10                # kucuk kutu, cip
R_M = 12                # orta kutu, hap
R_L = 14                # kart
R_XL = 16               # hero
# yatay bosluk olcegi
SP_S = 10
SP_M = 12
SP_L = 16
SP_XL = 20
# tek kart stili
KART_STIL = dict(corner_radius=R_L, fg_color=KART)
PROGRESS_RE = re.compile(r"^\[(\d+)/(\d+)\]")
CEKIRDEK_RE = re.compile(r"^\[\d+/\d+\]\D*?(\d+)")
_RECHECK_RE = {}      # dil -> yeniden olcum satiri deseni (baglan() icinde kurulur)

# Olcumu bozabilecek bilinen programlar (islem adi -> gorunen ad)
BILINEN_PROGRAMLAR = {
    "chrome.exe": "Chrome", "msedge.exe": "Edge", "firefox.exe": "Firefox", "opera.exe": "Opera", "brave.exe": "Brave",
    "discord.exe": "Discord", "steam.exe": "Steam", "epicgameslauncher.exe": "Epic Games", "battle.net.exe": "Battle.net",
    "eadesktop.exe": "EA app", "obs64.exe": "OBS", "spotify.exe": "Spotify",
    "ryzenmaster.exe": "Ryzen Master", "afterburner.exe": "MSI Afterburner",
    "librehardwaremonitor.exe": "LibreHardwareMonitor", "hwinfo64.exe": "HWiNFO", "hwinfo32.exe": "HWiNFO",
    "cpuz.exe": "CPU-Z", "cpu-z.exe": "CPU-Z", "occt.exe": "OCCT", "corecycler.exe": "CoreCycler",
}


# Bunlar arka planda/tepside calisip pencere acmadan da durabilir (kapatilsa bile islem kalir):
# uyari yalnizca ekranda gorunen penceresi varsa verilir. Araclar ise islem varsa sayilir.
UYGULAMA_ISLEMLERI = {"chrome.exe", "msedge.exe", "firefox.exe", "opera.exe", "brave.exe", "discord.exe", "steam.exe",
                      "epicgameslauncher.exe", "battle.net.exe", "eadesktop.exe", "obs64.exe", "spotify.exe"}


def _islem_listesi():
    """[(islem_adi_kucuk, pid)] (Windows disinda bos)."""
    if os.name != "nt":
        return []
    try:
        cikti = subprocess.run(["tasklist", "/FO", "CSV", "/NH"], capture_output=True, timeout=15,
                               creationflags=0x08000000).stdout.decode("cp1254", "replace")
    except Exception:
        return []
    out = []
    for satir in cikti.splitlines():
        parca = satir.strip().strip('"').split('","')
        if len(parca) >= 2:
            try:
                out.append((parca[0].lower(), int(parca[1])))
            except ValueError:
                pass
    return out


def _pencereli_pidler():
    """Ekranda gorunen, basligi olan ust duzey pencerelerin islem numaralari (gizli/'cloaked' olanlar haric)."""
    pidler = set()
    if os.name != "nt":
        return pidler
    try:
        import ctypes
        from ctypes import wintypes
        u32 = ctypes.windll.user32
        try:
            dwm = ctypes.windll.dwmapi
        except Exception:
            dwm = None
        WNDENUMPROC = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

        def cb(hwnd, _):
            try:
                if u32.IsWindowVisible(hwnd) and u32.GetWindowTextLengthW(hwnd) > 0:
                    if dwm is not None:
                        kapali = wintypes.DWORD(0)
                        if dwm.DwmGetWindowAttribute(hwnd, 14, ctypes.byref(kapali), ctypes.sizeof(kapali)) == 0 and kapali.value:
                            return True
                    pid = wintypes.DWORD(0)
                    u32.GetWindowThreadProcessId(hwnd, ctypes.byref(pid))
                    pidler.add(pid.value)
            except Exception:
                pass
            return True

        u32.EnumWindows(WNDENUMPROC(cb), 0)
    except Exception:
        pass
    return pidler


YUK_ESIK_CPU = 20.0     # bosta islemci yuku bunun ustundeyse uyar (kaba esik)
YUK_ESIK_GPU = 25.0
BEKLE_ESIK_CPU = 10.0   # olcumden once bu degerin altina inene kadar beklenir (kaba esik; GPU icin YUK_ESIK_GPU)
BEKLE_ZAMAN_ASIMI = 120.0   # saniye; dolarsa uyarip olcume gecilir
BEKLE_ARDISIK = 2       # ust uste kac dusuk yuk okumasi (her biri ~3 sn) 'bosta' sayilir
BEKLE_YAZI_ARALIGI = 15.0   # bekleme sirasinda en sik bu kadar saniyede bir satir yazilir


def _cpu_zamanlari():
    """(bosta, cekirdek, kullanici) sistem zamanlari (Windows); okunamazsa None."""
    if os.name != "nt":
        return None
    import ctypes
    from ctypes import wintypes

    class FT(ctypes.Structure):
        _fields_ = [("lo", wintypes.DWORD), ("hi", wintypes.DWORD)]
    a, b, c = FT(), FT(), FT()
    if not ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(a), ctypes.byref(b), ctypes.byref(c)):
        return None
    return tuple((x.hi << 32) | x.lo for x in (a, b, c))


def _gpu_yuku():
    """NVIDIA ekran kartlarinda nvidia-smi ile GPU yuku (%); okunamazsa None."""
    try:
        kw = {"creationflags": 0x08000000} if os.name == "nt" else {}
        r = subprocess.run(["nvidia-smi", "--query-gpu=utilization.gpu", "--format=csv,noheader,nounits"],
                           capture_output=True, text=True, timeout=5, stdin=subprocess.DEVNULL, **kw)
        if r.returncode != 0:
            return None
        v = [float(x) for x in r.stdout.split() if x.replace(".", "", 1).isdigit()]
        return max(v) if v else None
    except Exception:
        return None


def sistem_yuku(zamanlar=None, bekle=None, aralik=1.0, tekrar=3, gpu=None):
    """Bosta sistem yuku: {'cpu': %, 'gpu': %}; okunamayan deger None. Hicbir durumda hata firlatmaz."""
    zamanlar = zamanlar or _cpu_zamanlari
    bekle = bekle or time.sleep
    gpu = _gpu_yuku if gpu is None else gpu
    sonuc = {"cpu": None, "gpu": None}
    try:
        onceki = zamanlar()
        ornekler = []
        if onceki:
            for _ in range(tekrar):
                bekle(aralik)
                simdi = zamanlar()
                if not simdi:
                    break
                bosta = simdi[0] - onceki[0]
                toplam = (simdi[1] - onceki[1]) + (simdi[2] - onceki[2])   # cekirdek zamani bostayi da icerir
                if toplam > 0:
                    ornekler.append(max(0.0, min(100.0, 100.0 * (1.0 - bosta / float(toplam)))))
                onceki = simdi
        if ornekler:
            sonuc["cpu"] = sorted(ornekler)[len(ornekler) // 2]
    except Exception:
        pass
    try:
        sonuc["gpu"] = gpu()
    except Exception:
        pass
    return sonuc


def yuk_yuksek_mi(yuk):
    if not yuk:
        return False
    return ((yuk.get("cpu") is not None and yuk["cpu"] >= YUK_ESIK_CPU)
            or (yuk.get("gpu") is not None and yuk["gpu"] >= YUK_ESIK_GPU))


def bosta_degil_mi(yuk):
    """Olcumden once beklemeyi gerektirecek kadar yuk var mi? (okunamayan deger yuksek sayilmaz)"""
    if not yuk:
        return False
    return ((yuk.get("cpu") is not None and yuk["cpu"] >= BEKLE_ESIK_CPU)
            or (yuk.get("gpu") is not None and yuk["gpu"] >= YUK_ESIK_GPU))


def calisan_programlar():
    """Olcumu bozabilecek acik programlarin gorunen adlari. Tarayici/oyun istemcisi gibi uygulamalar
    yalnizca penceresi aciksa, olcum/izleme araclari islemi varsa sayilir."""
    islemler = _islem_listesi()
    if not islemler:
        return []
    pencereli = None
    adlar = set()
    for ad, pid in islemler:
        gorunen = BILINEN_PROGRAMLAR.get(ad)
        if not gorunen:
            continue
        if ad in UYGULAMA_ISLEMLERI:
            if pencereli is None:
                pencereli = _pencereli_pidler()
            if pid not in pencereli:
                continue
        adlar.add(gorunen)
    return sorted(adlar)


def kaynak_path(ad):
    taban = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(taban, ad)


def isi_rengi(t):
    """0 (en iyi) .. 1 (en zayif): yesil -> sari -> kirmizi."""
    a, b, c = (46, 158, 91), (212, 160, 23), (192, 57, 43)
    if t <= 0.5:
        x, y, f = a, b, t / 0.5
    else:
        x, y, f = b, c, (t - 0.5) / 0.5
    return "#%02x%02x%02x" % tuple(int(round(x[i] + (y[i] - x[i]) * f)) for i in range(3))




def karistir(a, b, f):
    """Iki '#rrggbb' rengi arasinda f (0..1) orraninda gecis."""
    f = max(0.0, min(1.0, f))
    pa = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    pb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(int(round(pa[i] + (pb[i] - pa[i]) * f)) for i in range(3))


def yavas_bitir(t):
    """Ease-out cubic."""
    return 1.0 - (1.0 - max(0.0, min(1.0, t))) ** 3


class Yakalayici(io.TextIOBase):
    """sys.stdout yerine gecer; tam satirlari kuyruga koyar."""

    def __init__(self, kuyruk):
        super().__init__()
        self.kuyruk = kuyruk
        self.buf = ""

    def writable(self):
        return True

    def write(self, s):
        self.buf += s
        while "\n" in self.buf:
            satir, self.buf = self.buf.split("\n", 1)
            self.kuyruk.put(("satir", satir.rstrip("\r")))
        return len(s)

    def flush(self):
        pass


def _lojistik(x, merkez, olcek):
    return 1.0 / (1.0 + math.exp(-(x - merkez) / olcek))


def on_puan(sonuc):
    """Kaba 'on tahmin' puani (10-95) ya da None. Yalniz kendi olcumunden; topluluk verisi gelince yerini yuzdelik dilim alir.
    AMD: (1) ortalama voltaj seviyesi (dusuk = iyi; frekansa gore duzeltilmis), (2) en iyi cekirdegin voltaji,
    (3) cekirdekler arasi fark (daha cok ayar payi). Esikler kaba tahmindir, dogrulanmadi.
    Intel: VID anlami farkli oldugu icin yalniz fark kullanilir. Belirleyici (rastgelelik yok)."""
    try:
        if sp.guvenilirlik(sonuc) == "low":
            return None
        y = sonuc.get("voltaj_yayilimi_mV")
        if y is None:
            return None
        y = float(y)
        fark = _lojistik(y, 70.0, 35.0)
        cek = [c for c in sonuc.get("cekirdekler", []) if c.get("peakv") is not None]
        if sonuc.get("intel") or len(cek) < 2:
            v = 0.15 + 0.70 * fark
        else:
            duz = []
            for c in cek:
                f = c.get("eff")
                v = float(c["peakv"])
                if f:
                    v -= 0.00025 * (float(f) - 4700.0)          # ~0.25 V/GHz: frekans farkini duzelt
                duz.append(v)
            seviye = min(1.0, max(0.0, (1.42 - sum(duz) / len(duz)) / 0.18))
            en_iyi = min(1.0, max(0.0, (1.42 - min(duz)) / 0.18))
            v = 0.45 * seviye + 0.35 * en_iyi + 0.20 * fark
        return int(round(10.0 + 85.0 * min(1.0, max(0.0, v))))
    except Exception:
        return None


def ram_metni(r):
    """Ornek: '32 GB DDR4 (2 modül) · 3600'. Hiz Windows'un ham degeridir."""
    parca = ["%d GB" % r.get("gb", 0)]
    if r.get("tur"):
        parca.append(r["tur"])
    metin = " ".join(parca)
    if r.get("moduller"):
        metin += " (%d)" % r["moduller"]
    hiz = r.get("hiz_ayarli") or r.get("hiz_nominal")
    if hiz:
        metin += " · %d" % hiz
    return metin


def puanlar(cekirdekler):
    """(k, peakv, puan 1..5, ortancadan mV farki, t 0..1) listesi, iyiden zayifa."""
    cek = [c for c in cekirdekler if c.get("peakv") is not None]
    if len(cek) < 2:
        return []
    vs = [c["peakv"] for c in cek]
    med, vmin, vmax = sp.ortanca(vs), min(vs), max(vs)
    out = []
    for c in sorted(cek, key=lambda c: c["peakv"]):
        t = 0.0 if vmax == vmin else (c["peakv"] - vmin) / (vmax - vmin)
        puan = 5 if vmax == vmin else 5 - int(round(4.0 * t))
        out.append((c["k"], c["peakv"], puan, int(round((c["peakv"] - med) * 1000.0)), t))
    return out


GRAD_A, GRAD_B = (59, 130, 246), (34, 211, 238)


def _mix3(a, b, f):
    f = max(0.0, min(1.0, f))
    return tuple(int(round(a[i] + (b[i] - a[i]) * f)) for i in range(3))


class Halka(ctk.CTkFrame):
    """Dairesel ilerleme gostergesi (Pillow ile 3x cizilip kucultulur: puruzsuz kenar, gradyan yay,
    yuvarlak uclar, parlama). Ilerleme yumusak akar."""

    def __init__(self, master, boy=200, kalinlik=16):
        super().__init__(master, fg_color="transparent")
        import tkinter as tk
        self.boy, self.kal = boy, kalinlik
        self.hedef, self.simdi, self._son = 0.0, 0.0, -1.0
        self.alt = ""
        self.cv = tk.Canvas(self, width=boy, height=boy, highlightthickness=0, bg=KART_KOYU)
        self.cv.pack()
        self._foto = None
        self._resim = self.cv.create_image(boy // 2, boy // 2)
        self._yuzde = self.cv.create_text(boy // 2, boy // 2 - 8, fill=CV_METIN, font=("Segoe UI", max(18, boy // 7), "bold"))
        self._altyazi = self.cv.create_text(boy // 2, boy // 2 + boy // 6, fill=CV_SOLUK, font=("Segoe UI", 10))
        self._cizim(0.0)
        self.after(33, self._dongu)

    def set(self, oran, metin=None):
        self.hedef = max(0.0, min(1.0, oran))

    def alt_yaz(self, metin):
        self.alt = metin
        try:
            self.cv.itemconfigure(self._altyazi, text=metin)
        except Exception:
            pass

    def _dongu(self):
        try:
            if not self.winfo_exists():
                return
            self.simdi += (self.hedef - self.simdi) * 0.25
            if abs(self.hedef - self.simdi) < 0.0004:
                self.simdi = self.hedef
            nabiz = int(time.time() * 6) % 12          # uc parlamasi icin (yaklasik 2 Hz)
            if abs(self.simdi - self._son) > 0.0003 or nabiz != getattr(self, "_nabiz_son", -1):
                self._nabiz_son = nabiz
                self._cizim(nabiz)
        except Exception:
            pass
        self.after(90, self._dongu)

    def _cizim(self, nabiz):
        from PIL import Image, ImageDraw, ImageFilter, ImageTk
        f = self.simdi
        self._son = f
        ss = 2
        n = self.boy * ss
        pad = (self.kal // 2 + 10) * ss
        kutu = [pad, pad, n - pad, n - pad]
        w = self.kal * ss
        im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        d.arc(kutu, 0, 360, fill=(58, 63, 71, 255), width=w)             # iz
        cx = cy = n / 2.0
        r = (n - 2 * pad) / 2.0 - w / 2.0 + w / 2.0
        uc = None
        if f > 0.002:
            toplam = f * 360.0
            dilim = max(2, int(toplam / 4.0))
            for i in range(dilim):
                a0 = -90 + i * toplam / dilim
                a1 = -90 + (i + 1) * toplam / dilim + 0.9
                d.arc(kutu, a0, a1, fill=_mix3(GRAD_A, GRAD_B, (i + 1.0) / dilim) + (255,), width=w)
            for ang, renk in ((-90.0, GRAD_A), (-90.0 + toplam, _mix3(GRAD_A, GRAD_B, 1.0))):
                rr = (n - 2 * pad) / 2.0 - w / 2.0
                x = cx + rr * math.cos(math.radians(ang))
                y = cy + rr * math.sin(math.radians(ang))
                d.ellipse([x - w / 2.0, y - w / 2.0, x + w / 2.0, y + w / 2.0], fill=renk + (255,))
                uc = (x, y)
        im = im.resize((self.boy, self.boy), Image.LANCZOS)
        if uc is not None and f < 0.999:
            g = Image.new("RGBA", (self.boy, self.boy), (0, 0, 0, 0))
            gx, gy = uc[0] / ss, uc[1] / ss
            kuvvet = 110 + int(60 * abs(math.sin(nabiz / 12.0 * math.pi)))
            ImageDraw.Draw(g).ellipse([gx - self.kal * 0.9, gy - self.kal * 0.9, gx + self.kal * 0.9, gy + self.kal * 0.9],
                                      fill=GRAD_B + (kuvvet,))
            g = g.filter(ImageFilter.GaussianBlur(self.kal * 0.55))
            im = Image.alpha_composite(g, im)
        self._foto = ImageTk.PhotoImage(im)
        self.cv.itemconfigure(self._resim, image=self._foto)
        self.cv.itemconfigure(self._yuzde, text="%d%%" % int(round(f * 100)))


def aralik_ozeti(rows):
    """rows: (k, v, ...) listesi. Cekirdeklerin voltaj dagilimini kendi verisinden tarif eder (kalite yargisi degil):
    ('weak', k, mV)  en zayif cekirdek digerlerinden belirgin ayrilir (aradaki bosluk toplam farkin yarisi ya da fazlasi),
    ('best', k, mV)  en iyi cekirdek digerlerinden belirgin ayrilir, ('plain', None, None) aksi halde.
    mV = geri kalan cekirdeklerin kendi aralarindaki en buyuk fark."""
    vs = sorted(rows, key=lambda r: r[1])
    if len(vs) < 3:
        return ("plain", None, None)
    fark = vs[-1][1] - vs[0][1]
    if fark <= 0:
        return ("plain", None, None)
    if vs[-1][1] - vs[-2][1] >= 0.5 * fark:
        return ("weak", vs[-1][0], int(round((vs[-2][1] - vs[0][1]) * 1000.0)))
    if vs[1][1] - vs[0][1] >= 0.5 * fark:
        return ("best", vs[0][0], int(round((vs[-1][1] - vs[1][1]) * 1000.0)))
    return ("plain", None, None)


class AralikCizgisi(ctk.CTkFrame):
    """Cekirdekleri voltaj ekseni uzerinde noktalarla gosterir (solda en iyi = dusuk voltaj). Birbirine cok yakin
    noktalar ust uste binmesin diye kademelenir. Renkler isi haritasiyla aynidir."""
    R = 11

    def __init__(self, master, rows, sol_metin, sag_metin):
        super().__init__(master, fg_color="transparent")
        import tkinter as tk
        self.rows = sorted(rows, key=lambda r: r[1])       # (k, v, puan, fark, t), dusuk voltaj (iyi) solda
        self.sol_metin, self.sag_metin = sol_metin, sag_metin
        self.cv = tk.Canvas(self, height=70, highlightthickness=0, bg=KART_KOYU)
        self.cv.pack(fill="x")
        self.cv.bind("<Configure>", lambda e: self._ciz())

    def _kademeler(self, xs):
        """Her nokta icin en dusuk bos kademe (0 = eksen ustu)."""
        gerek = 2 * self.R + 3
        kademeler, dolu = [], []
        for x in xs:
            k = 0
            while any(abs(x - ox) < gerek for ox in (dolu[k] if k < len(dolu) else [])):
                k += 1
            while len(dolu) <= k:
                dolu.append([])
            dolu[k].append(x)
            kademeler.append(k)
        return kademeler

    def _ciz(self):
        c = self.cv
        c.delete("all")
        w = max(c.winfo_width(), 300)
        pad = self.R + 14
        vs = [r[1] for r in self.rows]
        lo, hi = min(vs), max(vs)
        xs = [w / 2.0 if hi == lo else pad + (v - lo) / (hi - lo) * (w - 2 * pad) for v in vs]
        kad = self._kademeler(xs)
        satir = 2 * self.R + 4
        m = max(kad) + 1
        eksen = 8 + self.R + (m - 1) * satir
        h = eksen + self.R + 26
        if int(c.cget("height")) != h:
            c.configure(height=h)
        c.create_line(pad - self.R, eksen, w - pad + self.R, eksen, fill=CV_CIZGI, width=2)
        for (k, v, _, fark, t), x, kd in zip(self.rows, xs, kad):
            y = eksen - kd * satir
            if kd:
                c.create_line(x, y, x, eksen, fill=CV_CIZGI)
            c.create_oval(x - self.R, y - self.R, x + self.R, y + self.R, fill=isi_rengi(t), outline="")
            c.create_text(x, y, text=str(k), fill="white", font=("Segoe UI", 9, "bold"))
        c.create_text(pad - self.R, eksen + self.R + 14, text=self.sol_metin, anchor="w", fill=CV_METIN2, font=("Segoe UI", 10))
        c.create_text(w - pad + self.R, eksen + self.R + 14, text=self.sag_metin, anchor="e", fill=CV_METIN2, font=("Segoe UI", 10))


class DagilimGrafigi(ctk.CTkFrame):
    """Topluluk dagilimi: sutun grafigi (solda zayif = yuksek voltaj, sagda iyi = dusuk voltaj), altinda renk seridi ve
    kullanicinin sutununu gosteren ok. sutunlar: sutun basina cip sayisi, benim: kullanicinin sutun indisi."""

    def __init__(self, master, sutunlar, benim, sol_metin, sag_metin, sen_metin):
        super().__init__(master, fg_color="transparent")
        import tkinter as tk
        self.sutunlar, self.benim = list(sutunlar), int(benim)
        self.sol_metin, self.sag_metin, self.sen_metin = sol_metin, sag_metin, sen_metin
        self.cv = tk.Canvas(self, height=172, highlightthickness=0, bg=KART_KOYU)
        self.cv.pack(fill="x")
        self.cv.bind("<Configure>", lambda e: self._ciz())

    def _ciz(self):
        c = self.cv
        c.delete("all")
        w = max(c.winfo_width(), 300)
        pad, ust, taban = 10, 10, 104
        n = len(self.sutunlar)
        en = (w - 2 * pad) / float(n)
        tepe = max(max(self.sutunlar), 1)
        for i, say in enumerate(self.sutunlar):
            h = (say / float(tepe)) * (taban - ust)
            x0 = pad + i * en + 1
            if say:
                c.create_rectangle(x0, taban - h, x0 + en - 2, taban, fill=RENK_IYI if i == self.benim else CV_CIZGI, outline="")
        gen = w - 2 * pad
        for bas, son, renk in ((0.0, 0.28, RENK_KOTU), (0.28, 0.5, RENK_ORTA), (0.5, 1.0, RENK_IYI)):
            c.create_rectangle(pad + bas * gen, taban, pad + son * gen, taban + 3, fill=renk, outline="")
        ax = pad + self.benim * en + en / 2.0
        c.create_polygon(ax, taban + 6, ax - 6, taban + 16, ax + 6, taban + 16, fill=CV_METIN2, outline="")
        c.create_text(ax, taban + 30, text=self.sen_metin, fill="white", font=("Segoe UI", 10, "bold"))
        c.create_text(pad, taban + 56, text=self.sol_metin, anchor="w", fill=CV_METIN2, font=("Segoe UI", 10))
        c.create_text(w - pad, taban + 56, text=self.sag_metin, anchor="e", fill=CV_METIN2, font=("Segoe UI", 10))


def gd(dil, anahtar):
    """GUI metni: istenen dilde yoksa Ingilizce'ye duser (yeni dil eklerken eksik anahtar programi bozmaz)."""
    return G.get(dil, G["en"]).get(anahtar) or G["en"][anahtar]


ISI_ARALIK_MS = 2000       # canli sicaklik okuma sikligi
ISI_BEKLEME_SN = 24        # bu sure boyunca hic okuma gelmezse (HWiNFO kaynagi vb.) sicaklik kutusu gizlenir


def sicaklik_oku(klasor):
    """AMD SDK gunlugunun (RMSDK_Parameter_log_<etiket>_*.csv) son tam satirindan paket sicakligini okur.
    Dosya salt okunur acilir (olcumu etkilemez). (sicaklik_C, htc_siniri_C | None) ya da okunamazsa None dondurur.
    Son 15 saniyedir yazilmayan gunluk eskidir; None."""
    try:
        etiket = getattr(getattr(sp, "core", None), "LOG_TAG", "silikon")
        dosyalar = glob.glob(os.path.join(klasor, "RMSDK_Parameter_log_%s_*.csv" % etiket))
        if not dosyalar:
            return None
        yol = max(dosyalar, key=os.path.getmtime)
        if time.time() - os.path.getmtime(yol) > 15:
            return None
        with open(yol, "rb") as f:
            bas = f.read(8192).decode("utf-8", "replace")
            boyut = f.seek(0, 2)
            f.seek(max(0, boyut - 8192))
            son = f.read().decode("utf-8", "replace")
        satirlar = bas.splitlines()
        hi = next((i for i, l in enumerate(satirlar) if l.startswith("Date")), None)
        if hi is None:
            return None
        baslik = [h.strip() for h in next(csv.reader([satirlar[hi]]))]
        ti = baslik.index("Current Temperature (Celsius)")
        li = baslik.index("cHTC Limit (Celsius)") if "cHTC Limit (Celsius)" in baslik else None
        for l in reversed(son.splitlines()):
            if not l.strip() or l.startswith("Date"):
                continue
            h = [c.strip() for c in next(csv.reader([l]))]
            if len(h) < len(baslik) - 1:
                continue            # yarim yazilmis ya da ortadan kesilmis satir
            try:
                isi = float(h[ti])
            except ValueError:
                continue
            if not (0.0 < isi < 150.0):
                continue
            limit = None
            if li is not None:
                try:
                    limit = float(h[li])
                except ValueError:
                    limit = None
            return isi, limit
    except Exception:
        return None
    return None


class SureTahmin(object):
    """Kalan sure tahmini. Motorun sure plani bilinir (referans + 2 tur x cekirdek x (yuk + dinlenme));
    plan her adim basinda gercek hizla duzeltilir ve yumusatilir, boylece sayac sicramaz.
    Referans (p_idle) hic gorulmediyse (ornegin HWiNFO akisi) eski oran yontemine duser."""
    HIZ_ALT, HIZ_UST = 0.9, 1.6        # plana gore gercek hiz katsayisi sinirlari
    HIZ_EN_AZ_PLAN_SN = 30             # bu kadar planlanmis sure gecmeden hiz katsayisi hesaplanmaz

    def __init__(self, n, bosta_sn, adim_sn, logger_sn=None):
        """logger_sn: AMD gunlukcusunun yuk planindan once baslama payi (motordaki LOGGER_STARTUP). Verilirse motorun
        gunlukcuyu kapatmasini bekledigi sabit sure de bitise katilir (son adimdan ~36-42 sn sonra)."""
        self.n, self.bosta_sn, self.adim_sn = n, bosta_sn, adim_sn
        self.logger_sn = logger_sn
        self.t0 = None                 # referans olcumunun basladigi an
        self.bitis = None              # tahmini bitis ani
        self.mod = "plan"              # plan | oran
        self.i = 0

    def toplam(self):
        """Referans satirindan sona planlanan sure (gunluk kapanisi biliniyorsa onu da icerir)."""
        t = self.bosta_sn + self.n * self.adim_sn
        if self.logger_sn is not None:
            t = max(t, math.ceil((self.logger_sn + t + 10) / 60.0) * 60 - self.logger_sn)
        return t

    def baslat(self, t):
        """Motorun 'Bosta referans olcumu' satiri geldi."""
        if self.t0 is None:
            self.t0 = t
            self.bitis = t + self.bosta_sn + self.n * self.adim_sn

    def adim(self, i, t, n=None):
        """i. adim basladi (ilerleme satiri)."""
        if n:
            self.n = n
        self.i = i
        if self.t0 is None:
            self.mod = "oran"
            return
        planli = self.bosta_sn + (i - 1) * self.adim_sn
        f = 1.0
        if planli >= self.HIZ_EN_AZ_PLAN_SN:
            f = min(self.HIZ_UST, max(self.HIZ_ALT, (t - self.t0) / float(planli)))
        yeni = t + (self.n - i + 1) * self.adim_sn * f
        self.bitis = yeni if (i <= 1 or self.bitis is None) else self.bitis + 0.5 * (yeni - self.bitis)

    def logger_kapanis(self):
        """Motor gunlukcuyu ceil((plan+10)/60) dakika calistirir ve kapanisini bekler; gunluk, referans satirindan
        logger_sn kadar once baslamistir. Gercek saate bagli sabit bir andir (hiz katsayisindan etkilenmez)."""
        if self.logger_sn is None or self.t0 is None:
            return None
        plan = self.logger_sn + self.bosta_sn + self.n * self.adim_sn
        return self.t0 - self.logger_sn + math.ceil((plan + 10) / 60.0) * 60

    def _son(self):
        lk = self.logger_kapanis()
        return self.bitis if lk is None else max(self.bitis, lk)

    def bitis_ani(self):
        return self._son() if (self.mod == "plan" and self.t0 is not None) else None

    def kalan(self, simdi, t_ref):
        """Kalan saniye (>= 0) ya da bilinmiyorsa None. t_ref: eski yontem icin olcum ekraninin acilis ani."""
        if self.mod == "oran":
            if self.i >= 2 and self.n:
                return (simdi - t_ref) / float(self.i - 1) * (self.n - self.i + 1)
            return None
        if self.t0 is None:
            return float(self.toplam()) if self.n else None      # referans henuz baslamadi: plan suresi
        return max(0.0, self._son() - simdi)


class Cubuk(ctk.CTkFrame):
    """Cekirdek voltajlarini yuvarlak uclu, gradyanli yatay cubuklarla gosterir (Pillow, puruzsuz);
    acilista cubuklar buyuyerek cizilir."""

    def __init__(self, master, rows, kelime):
        super().__init__(master, fg_color="transparent")
        import tkinter as tk
        self.rows = sorted(rows, key=lambda r: r[0])   # (k, v, puan, fark, t)
        self.kelime = kelime
        self.f = 0.0
        self.sat = 34
        self._foto = None
        self.cv = tk.Canvas(self, height=self.sat * len(self.rows) + 10, highlightthickness=0, bg=KART_KOYU)
        self.cv.pack(fill="x", padx=SP_M, pady=(2, 10))
        self.cv.bind("<Configure>", lambda e: self._ciz())
        self.after(350, self._buyu)

    def _buyu(self):
        try:
            if not self.winfo_exists():
                return
            self.f = min(1.0, self.f + 0.045)
            self._ciz()
        except Exception:
            return
        if self.f < 1.0:
            self.after(25, self._buyu)

    @staticmethod
    def _hex(renk):
        return tuple(int(renk[i:i + 2], 16) for i in (1, 3, 5))

    def _ciz(self):
        from PIL import Image, ImageDraw, ImageTk
        c = self.cv
        c.delete("all")
        w = max(c.winfo_width(), 300)
        vs = [r[1] for r in self.rows]
        lo, hi = min(vs) - 0.03, max(vs) + 0.012
        sol, sag = 96, 84
        genis = max(40, w - sol - sag)
        e = yavas_bitir(self.f)
        ss = 3
        H = self.sat * len(self.rows) + 10
        im = Image.new("RGBA", (genis * ss, H * ss), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        bh = 18
        for i, (k, v, _, fark, t) in enumerate(self.rows):
            y = 7 + i * self.sat
            c.create_text(8, y + bh // 2 + 2, text="%s %d" % (self.kelime, k), anchor="w", fill=CV_METIN2, font=("Segoe UI", 10))
            d.rounded_rectangle([0, y * ss, genis * ss, (y + bh) * ss], radius=bh * ss / 2, fill=(51, 55, 61, 255))
            uz = max(bh, int(genis * (v - lo) / (hi - lo) * e))
            renk = self._hex(isi_rengi(t))
            kat = Image.new("RGBA", (uz * ss, bh * ss), (0, 0, 0, 0))
            kd = ImageDraw.Draw(kat)
            for x in range(0, uz * ss, 2):
                kd.line([(x, 0), (x, bh * ss)], fill=_mix3(tuple(int(q * 0.62) for q in renk), renk, x / float(max(1, uz * ss))) + (255,), width=2)
            ust = Image.new("RGBA", kat.size, (0, 0, 0, 0))
            ImageDraw.Draw(ust).rounded_rectangle([bh * ss * 0.25, 2 * ss, max(bh * ss * 0.25 + 1, uz * ss - bh * ss * 0.25), 7 * ss],
                                                  radius=3 * ss, fill=(255, 255, 255, 46))
            kat = Image.alpha_composite(kat, ust)
            maske = Image.new("L", (uz * ss, bh * ss), 0)
            ImageDraw.Draw(maske).rounded_rectangle([0, 0, uz * ss, bh * ss], radius=bh * ss / 2, fill=255)
            im.paste(kat, (0, y * ss), maske)
            c.create_text(sol + genis + 12, y + bh // 2 + 2, text="%.3f V" % v, anchor="w", fill=CV_METIN,
                          font=("Segoe UI", 10, "bold"))
        self._foto = ImageTk.PhotoImage(im.resize((genis, H), Image.LANCZOS))
        c.create_image(sol, 0, image=self._foto, anchor="nw")


class Uygulama(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.dil = sp.dil_tahmin() if sp.dil_tahmin() in G else "en"
        self.kuyruk = queue.Queue()
        self.calisiyor = False
        self.form = {}
        self.sistem = None            # arka planda okunan sistem bilgisi
        self.programlar = None        # acik bilinen programlar (None = henuz taranmadi)
        self.yuk = None               # bosta sistem yuku {'cpu','gpu'} (None = henuz olculmedi)
        self.yeniden_olcum = False    # son olcumde supheli cekirdekler yeniden olculdu mu
        self.gelismis_acik = True
        self.sonuc_verisi = None
        self.son_hata = None
        self.sayfa = "form"
        self.satirlar = []
        self.adim = 0
        self.hareket = False          # Ayarlar > Animasyonlar (varsayilan kapali: daha akici)
        self.dil_secici = None        # yalnizca Ayarlar sayfasinda vardir
        self.title(G[self.dil]["title"])
        self._pencere_boyutu()
        self.protocol("WM_DELETE_WINDOW", self._kapatilmak_istendi)
        try:
            self.iconbitmap(kaynak_path("silikon.ico"))
        except Exception:
            pass
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.alt_cubuk = None         # yalniz Hazirlik sayfasinda: sabit "Olcumu baslat" cubugu
        self.l_alt = None
        self.alt_hata_goster = False  # baslat'a basilip form eksik bulundu mu (ipucu kirmiziya doner)
        self.yan = None
        self.cerceve = None
        self._yan_kur()
        self._boyut_tutamaci_kur()
        self.after(100, self._kuyruk_isle)
        self._arka_plan_tara(sistem=True, programlar=True)
        self.form_goster()
        self.after(30, self._ortala)

    # ------------------------------------------------------------------
    def g(self, anahtar):
        return gd(self.dil, anahtar)

    def _logo(self, boy):
        """silikon.ico'dan CTkImage (yoksa None)."""
        try:
            from PIL import Image
            if not hasattr(self, "_logo_kare"):
                self._logo_kare = {}
            if boy not in self._logo_kare:
                # ico'daki en uygun kare: ekran olcegine gore >= 2x boy; kucuk karede ayrinti sadelestirilmis
                ico = Image.open(kaynak_path("silikon.ico"))
                try:
                    olcek = float(self._get_window_scaling())
                except Exception:
                    olcek = 1.0
                hedef = boy * max(1.0, olcek) * 2
                boylar = sorted(w for (w, _h) in ico.info.get("sizes", {(256, 256)}))
                sec = next((b for b in boylar if b >= hedef), boylar[-1])
                ico.size = (sec, sec)
                ico.load()
                self._logo_kare[boy] = ico.convert("RGBA")
            im = self._logo_kare[boy]
            return ctk.CTkImage(light_image=im, dark_image=im, size=(boy, boy))
        except Exception:
            return None

    def _pencere_boyutu(self):
        """Ekrana sigan boyut: kucuk ekranda pencere ekran disina tasmaz."""
        try:
            olcek = self._get_window_scaling()
        except Exception:
            olcek = 1.0
        ew = int(self.winfo_screenwidth() / olcek) - 60
        eh = int(self.winfo_screenheight() / olcek) - 100
        w, h = max(700, min(1200, ew)), max(520, min(860, eh))
        self.geometry("%dx%d" % (w, h))
        self.minsize(min(940, w), min(640, h))
        self._hedef_boyut = (int(w * olcek), int(h * olcek))     # piksel: _ortala bunu kullanir (olculen boyut acilista yanlis)

    def _boyut_tutamaci_kur(self):
        """Sag alt kosede gorunur boyutlandirma tutamaci: kosede uc capraz cizgi (karakter degil, cizim)."""
        import tkinter as tk
        self.tutamac = tk.Canvas(self, width=24, height=24, highlightthickness=0, bd=0, bg=self._tut_zemin(),
                                 cursor=("size_nw_se" if os.name == "nt" else "bottom_right_corner"))
        self.tutamac.place(relx=1.0, rely=1.0, anchor="se", x=0, y=0)
        self.tk.call("raise", self.tutamac._w)
        self._tut_baslangic = None
        self._tut_ciz(False)
        self.tutamac.bind("<ButtonPress-1>", self._tut_bas)
        self.tutamac.bind("<B1-Motion>", self._tut_surukle)
        self.tutamac.bind("<Enter>", lambda _e: self._tut_ciz(True))
        self.tutamac.bind("<Leave>", lambda _e: self._tut_ciz(False))

    def _tut_zemin(self):
        """Tutamacin arka plani: ana pencere rengi (acik/koyu temaya gore)."""
        try:
            return self._apply_appearance_mode(self.cget("fg_color"))
        except Exception:
            return self._apply_appearance_mode(("gray92", "gray14"))

    def _tut_ciz(self, vurgu):
        c = self.tutamac
        c.delete("all")
        try:
            c.configure(bg=self._tut_zemin())
        except Exception:
            pass
        renk = self._apply_appearance_mode(RENK_VURGU if vurgu else ("gray45", "gray65"))
        for k in (6, 12, 18):                     # sag alt koseye dogru uzayan uc capraz cizgi
            c.create_line(23, 23 - k, 23 - k, 23, fill=renk, width=2, capstyle="round")

    def _tut_bas(self, e):
        self._tut_baslangic = (e.x_root, e.y_root, self.winfo_width(), self.winfo_height())

    def _tut_surukle(self, e):
        """Fare hareketiyle pencereyi buyutur/kucultur (minsize'a saygi duyar); konum sabit kalir."""
        if not self._tut_baslangic:
            return
        x0, y0, w0, h0 = self._tut_baslangic
        olcek = 1.0
        try:
            olcek = self._get_window_scaling()
        except Exception:
            pass
        mw, mh = getattr(self, "_min_width", None) or 700, getattr(self, "_min_height", None) or 520
        w = max(int(mw), int(w0 / olcek + (e.x_root - x0) / olcek))
        h = max(int(mh), int(h0 / olcek + (e.y_root - y0) / olcek))
        self.geometry("%dx%d" % (w, h))

    def _ortala(self):
        """Pencereyi ekranin ortasina alir (ilk acilista)."""
        try:
            import tkinter
            self.update_idletasks()
            w, h = getattr(self, "_hedef_boyut", None) or (self.winfo_width(), self.winfo_height())
            sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
            x = max(0, (sw - w) // 2)
            y = max(0, min((sh - h) // 2 - 20, sh - h - 90))     # alt: gorev cubugunun ustunde kalsin
            tkinter.Tk.geometry(self, "+%d+%d" % (x, y))
        except Exception:
            pass

    def _gecis(self):
        """Sayfa degisiminde yumusak belirme + sagdan kayma."""
        if not self.hareket:
            return
        def a(v):
            try:
                self.attributes("-alpha", v)
            except Exception:
                pass
        for i, v in enumerate((0.88, 0.93, 0.97, 1.0)):
            self.after(i * 35, lambda v=v: a(v))
        self._kay(self.cerceve, 0)

    def _kay(self, cerceve, adim, toplam=8):
        """Icerik alani sagdan yerine yumusakca kayar."""
        try:
            if cerceve is not self.cerceve or not cerceve.winfo_exists():
                return
            e = yavas_bitir(adim / float(toplam))
            cerceve._parent_frame.grid_configure(padx=(8 + int(56 * (1.0 - e)), 12))   # dis cerceve; ic cerceveye grid uygulanirsa kaydirma bozulur
        except Exception:
            return
        if adim < toplam:
            self.after(22, lambda: self._kay(cerceve, adim + 1, toplam))

    def _sirayla(self, cerceve):
        """Kartlar yukaridan asagiya sirayla belirir (olcum sayfasi haric)."""
        if not self.hareket or self.sayfa == "olcum":
            return
        try:
            cocuklar = [c for c in cerceve.winfo_children() if c.winfo_manager() == "pack"]
            bilgi = [c.pack_info() for c in cocuklar]
        except Exception:
            return
        if len(cocuklar) < 2:
            return
        for c in cocuklar[:10]:
            c.pack_forget()
        for i, c in enumerate(cocuklar):
            if i >= 10:
                # kalanlar hemen ayni sirada geri konur
                c.pack(**{k: v for k, v in bilgi[i].items() if k != "in"})
        def koy(i):
            try:
                if cerceve is not self.cerceve or not cerceve.winfo_exists() or not cocuklar[i].winfo_exists():
                    return
            except Exception:
                return
            self._yerlestir(cerceve, cocuklar, bilgi, i)
        for i in range(min(10, len(cocuklar))):
            self.after(40 + i * 55, lambda i=i: koy(i))

    def _yerlestir(self, cerceve, cocuklar, bilgi, i):
        """i. cocugu, kendinden sonraki (zaten gorunen) ilk kardesin onune koyar -> sira bozulmaz."""
        try:
            sonraki = None
            for j in range(i + 1, len(cocuklar)):
                if cocuklar[j].winfo_manager() == "pack":
                    sonraki = cocuklar[j]
                    break
            kw = {k: v for k, v in bilgi[i].items() if k != "in"}
            if sonraki is not None:
                kw["before"] = sonraki
            cocuklar[i].pack(**kw)
        except Exception:
            pass

    def _uzerine_gel(self, widget, normal, vurgu, aktif=lambda: True):
        """Fare uzerine gelince yumusak renk gecisi."""
        def gir(_e):
            if self.hareket and aktif():
                self._renk_anim(widget, normal, vurgu, 0, 5)
        def cik(_e):
            if self.hareket and aktif():
                self._renk_anim(widget, vurgu, normal, 0, 5)
        widget.bind("<Enter>", gir, add="+")
        widget.bind("<Leave>", cik, add="+")

    def _renk_anim(self, widget, c1, c2, adim=0, toplam=10):
        try:
            if not widget.winfo_exists():
                return
            widget.configure(fg_color=karistir(c1, c2, adim / float(toplam)))
        except Exception:
            return
        if adim < toplam:
            self.after(28, lambda: self._renk_anim(widget, c1, c2, adim + 1, toplam))

    def _nabiz(self):
        """Olculen cekirdek kutusu yumusakca nabiz atar."""
        if not self.calisiyor:
            return
        try:
            k = self.aktif_kutu
            if k is not None and k in self.kutular:
                f = (math.sin(time.time() * 4.2) + 1.0) / 2.0
                self.kutular[k][0].configure(fg_color=karistir(RENK_VURGU, VURGU_ACIK, f * 0.55))
        except Exception:
            pass
        self.after(50, self._nabiz)

    # ------------------------------------------------------------------
    # Sol menu
    # ------------------------------------------------------------------
    def _yan_kur(self):
        if self.yan is not None:
            self.yan.destroy()
        self.yan = ctk.CTkFrame(self, width=210, corner_radius=0, fg_color=("gray85", "gray13"))
        self.yan.grid(row=0, column=0, rowspan=2, sticky="nsw")
        self.yan.grid_propagate(False)
        ust = ctk.CTkFrame(self.yan, fg_color="transparent")
        ust.pack(anchor="w", padx=SP_L, pady=(22, 0))
        im = self._logo(40)
        if im is not None:
            ctk.CTkLabel(ust, text="", image=im).pack(side="left", padx=(0, 10))
        ctk.CTkLabel(ust, text=self.g("title"), font=ctk.CTkFont(size=F_VURGU, weight="bold")).pack(side="left")
        ctk.CTkLabel(self.yan, text=self.g("tagline"), text_color=SOLUK).pack(anchor="w", padx=SP_XL, pady=(0, 22))
        self.nav = []
        for i, ad in enumerate(self.g("nav")):
            etiket = ctk.CTkLabel(self.yan, text="  %d   %s" % (i + 1, ad), anchor="w", height=38, corner_radius=R_XS,
                                  font=ctk.CTkFont(size=F_GOVDE, weight="bold"))
            etiket.pack(fill="x", padx=SP_M, pady=3)
            etiket.bind("<Button-1>", lambda _e, i=i: self._nav_tikla(i))
            self.nav.append(etiket)
        self.hakkinda_dugme = ctk.CTkButton(self.yan, text="ⓘ  " + self.g("about"), anchor="w", height=34, fg_color="transparent",
                                            hover_color=("gray75", "gray25"), text_color=("gray10", "gray90"),
                                            command=self.hakkinda_goster)
        self.hakkinda_dugme.pack(side="bottom", fill="x", padx=SP_M, pady=(0, 16))
        self.ayar_dugme = ctk.CTkButton(self.yan, text="⚙  " + self.g("settings"), anchor="w", height=34, fg_color="transparent",
                                        hover_color=("gray75", "gray25"), text_color=("gray10", "gray90"),
                                        command=self.ayarlar_goster)
        self.ayar_dugme.pack(side="bottom", fill="x", padx=SP_M, pady=(0, 2))
        self._iletisim_kur()
        self._nav_guncelle()

    def _iletisim_kur(self):
        """Sol menunun altinda her zaman gorunen iletisim adresi; tiklayinca panoya kopyalar."""
        kutu = ctk.CTkFrame(self.yan, fg_color="transparent")
        kutu.pack(side="bottom", fill="x", padx=SP_L, pady=(0, 10))
        ctk.CTkLabel(kutu, text=self.g("contact"), text_color=SOLUK, anchor="w",
                     font=ctk.CTkFont(size=F_ETIKET)).pack(anchor="w")
        adres = ctk.CTkLabel(kutu, text=ILETISIM_EPOSTA, anchor="w", cursor="hand2", wraplength=180,
                             font=ctk.CTkFont(size=F_ETIKET, weight="bold"))
        adres.pack(anchor="w")

        def kopyala(_e=None):
            try:
                self.clipboard_clear()
                self.clipboard_append(ILETISIM_EPOSTA)
                adres.configure(text=self.g("contact_copied"))
                self.after(1500, lambda: adres.configure(text=ILETISIM_EPOSTA))
            except Exception:
                pass
        adres.bind("<Button-1>", kopyala)

    def _nav_tikla(self, i):
        """Sol menu: Hazirlik her zaman, Sonuc yalniz sonuc varsa; olcum surerken hicbiri."""
        if self.calisiyor:
            return
        if i == 0 and self.sayfa != "form":
            self.form_goster()
        elif i == 2 and self.sonuc_verisi and self.sayfa != "sonuc":
            self._sonuc_ekrani(*self.sonuc_verisi, self.satirlar)

    def _nav_guncelle(self):
        adlar = self.g("nav")
        for i, e in enumerate(self.nav):
            # adim gostergesi: tamamlanan ✓, siradaki ●, bekleyen numara
            isaret = "✓" if i < self.adim else ("●" if i == self.adim else str(i + 1))
            metin = "  %s   %s" % (isaret, adlar[i])
            if i == self.adim:
                e.configure(text=metin, fg_color=RENK_VURGU, text_color="white")
            else:
                e.configure(text=metin, fg_color="transparent",
                            text_color=SOLUK if i > self.adim else ("gray10", "gray90"))

    def _temizle(self, adim=None):
        if adim is not None:
            self.adim = adim
            self._nav_guncelle()
        if self.alt_cubuk is not None:
            self.alt_cubuk.destroy()
            self.alt_cubuk, self.l_alt = None, None
        if self.cerceve is not None:
            self.cerceve.destroy()
        self.cerceve = ctk.CTkScrollableFrame(self, fg_color="transparent")
        self.cerceve.grid(row=0, column=1, sticky="nsew", padx=(8, 12), pady=10)
        self.title(self.g("title"))
        self._gecis()
        self.after(5, lambda c=self.cerceve: self._sirayla(c))

    def _baslik(self, metin, alt=None):
        ctk.CTkLabel(self.cerceve, text=metin, font=ctk.CTkFont(size=F_SAYFA, weight="bold")).pack(anchor="w", padx=SP_S, pady=(8, 0))
        if alt:
            ctk.CTkLabel(self.cerceve, text=alt, text_color=SOLUK, wraplength=720, justify="left").pack(anchor="w", padx=SP_S, pady=(0, 10))

    def _kart(self, baslik=None):
        k = ctk.CTkFrame(self.cerceve, **KART_STIL)
        k.pack(fill="x", padx=SP_S, pady=7)
        if baslik:
            ctk.CTkLabel(k, text=baslik, font=ctk.CTkFont(size=F_KART_BASLIK, weight="bold")).pack(anchor="w", padx=SP_L, pady=(12, 4))
        return k

    def _kapatilmak_istendi(self):
        if self.calisiyor:
            if getattr(self, "durduruluyor", False):
                self.kapat_sonra = True
                return
            self._durdur_sor(self.g("stop_close_confirm"), kapat=True)
            return
        self.destroy()

    def _ikon_ver(self, pen):
        """Acilir pencerelere uygulamanin simgesini koyar (CTkToplevel ~200 ms sonra kendi simgesini koyar, o yuzden gec)."""
        def koy():
            try:
                if pen.winfo_exists():
                    pen.iconbitmap(kaynak_path("silikon.ico"))
            except Exception:
                pass
        pen.after(300, koy)

    def _durdur_sor(self, metin, kapat=False):
        """Durdurma onayi (bloklamaz)."""
        if getattr(self, "durdur_pen", None) is not None:
            try:
                if self.durdur_pen.winfo_exists():
                    self.durdur_pen.lift()
                    return
            except Exception:
                pass
        pen = ctk.CTkToplevel(self)
        self._ikon_ver(pen)
        self.durdur_pen = pen
        pen.title(self.g("title"))
        pen.geometry("440x170")
        ctk.CTkLabel(pen, text=metin, wraplength=400, justify="left").pack(padx=SP_XL, pady=(20, 10))
        alt = ctk.CTkFrame(pen, fg_color="transparent")
        alt.pack(pady=8)
        ctk.CTkButton(alt, text=self.g("stop_yes"), fg_color=RENK_KOTU, hover_color=KOTU_UZERI,
                      command=lambda: (pen.destroy(), self._durdur_et(kapat))).pack(side="left", padx=6)
        ctk.CTkButton(alt, text=self.g("stop_no"), fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=pen.destroy).pack(side="left", padx=6)
        pen.after(100, pen.lift)

    def _durdur_et(self, kapat=False):
        """Calisan olcumu durdurur (yuk sureci ve AMD gunlugu sonlandirilir); sonuc kaydedilmez/gonderilmez."""
        if not self.calisiyor or getattr(self, "durduruluyor", False):
            if kapat:
                self.kapat_sonra = True
            return
        self.durduruluyor = True
        if kapat:
            self.kapat_sonra = True
        sp.core.DURDUR.set()
        try:
            self.dugme_durdur.configure(state="disabled", text=self.g("stopping"))
            self.l_simdi.configure(text=self.g("stopping"))
        except Exception:
            pass

    def _mesaj(self, metin):
        """Kisa bilgi penceresi (bloklamaz)."""
        pen = ctk.CTkToplevel(self)
        self._ikon_ver(pen)
        pen.title(self.g("title"))
        pen.geometry("420x150")
        ctk.CTkLabel(pen, text=metin, wraplength=380, justify="left").pack(padx=SP_XL, pady=(20, 10))
        ctk.CTkButton(pen, text="OK", command=pen.destroy).pack(pady=8)
        pen.after(100, pen.lift)

    # ------------------------------------------------------------------
    # Arka plan taramalari (sistem bilgisi, acik programlar)
    # ------------------------------------------------------------------
    def _arka_plan_tara(self, sistem=False, programlar=False):
        if sistem:
            def s():
                bilgi = {"cpu": "?", "board": "", "n": 0, "l": os.cpu_count() or 0,
                         "sdk": False, "hw": False, "admin": False, "intel": False,
                         "hw_kurulu": False, "hw_sm": None}
                try:
                    info = sp.core.get_system_info()
                    bilgi["cpu"] = info.get("cpu", "?")
                    bilgi["board"] = info.get("board", "")
                except Exception:
                    pass
                try:
                    bilgi["n"] = sp.core.get_physical_cores() or 0
                except Exception:
                    pass
                try:
                    bilgi["laptop"] = bool(sp.core.get_laptop_info())
                except Exception:
                    pass
                try:
                    bilgi["ram"] = sp.core.get_ram_info()
                except Exception:
                    pass
                try:
                    bilgi["intel"] = bool(sp.intel_mi(bilgi["cpu"]))
                    if bilgi["intel"]:
                        plan = sp.hw.intel_plan(sp.core.read_cpu_topology())
                        if plan:
                            bilgi["n"] = len(plan)
                except Exception:
                    pass
                try:
                    bilgi["sdk"] = os.path.isfile(sp.core.DEFAULT_EXE)
                except Exception:
                    pass
                try:
                    bilgi["hw"] = bool(sp.hw.hazir_mi())
                except Exception:
                    pass
                try:
                    d = sp.hwinfo_durumu()
                    bilgi["hw_kurulu"], bilgi["hw_sm"] = bool(d.get("kurulu")), d.get("sm")
                except Exception:
                    pass
                try:
                    bilgi["admin"] = bool(sp.core.is_admin())
                except Exception:
                    pass
                self.kuyruk.put(("sistem", bilgi))
            threading.Thread(target=s, daemon=True).start()
        if programlar:
            self.programlar = None
            self.yuk = None

            def tara_ve_yuk():
                self.kuyruk.put(("tara", calisan_programlar()))
                self.kuyruk.put(("yuk", sistem_yuku()))
            threading.Thread(target=tara_ve_yuk, daemon=True).start()

    # ------------------------------------------------------------------
    # 1) Hazirlik
    # ------------------------------------------------------------------
    def form_goster(self):
        self.sayfa = "form"
        self._temizle(0)
        self._baslik(self.g("page_prep"), self.g("page_prep_sub"))
        self._hero_karti()
        self._sistem_karti()
        self._kontrol_karti()
        self._gelismis_kismi()
        self._paylasim_karti()
        self._alt_cubuk_kur()

    def _alt_cubuk_kur(self):
        """Sayfa uzasa da hep gorunen alt cubuk: solda eksik/uyari ipucu, sagda 'Olcumu baslat'."""
        self.alt_hata_goster = False
        self.alt_cubuk = ctk.CTkFrame(self, **KART_STIL)
        self.alt_cubuk.grid(row=1, column=1, sticky="ew", padx=(8, 12), pady=(0, 10))
        ctk.CTkButton(self.alt_cubuk, text=self.g("start"), width=260, height=48,
                      font=ctk.CTkFont(size=F_BUYUK_DUGME, weight="bold"), command=self.baslat
                      ).pack(side="right", padx=(SP_M, SP_M), pady=SP_M)
        self.l_alt = ctk.CTkLabel(self.alt_cubuk, text="", anchor="w", justify="left", wraplength=560, text_color=SOLUK,
                                  font=ctk.CTkFont(size=F_ETIKET))
        self.l_alt.pack(side="left", fill="x", expand=True, padx=(SP_L, 0))
        self._alt_durum()

    def _alt_durum(self):
        """Alt cubuktaki ipucunu forma gore gunceller: form tamamsa bos; eksikse ne yapilacagini soyler
        (baslat'a basilip eksik bulunduysa kirmizi)."""
        if self.sayfa != "form" or self.l_alt is None:
            return
        try:
            if self._formu_oku(sessiz=True):
                self.alt_hata_goster = False
                self.l_alt.configure(text="", text_color=SOLUK)
                return
            anahtar = "start_hint" if self._form_hata == "co_choose" else self._form_hata
            self.l_alt.configure(text=self.g(anahtar), text_color=RENK_KOTU if self.alt_hata_goster else SOLUK)
        except Exception:
            pass

    def _kaydir_goster(self, w):
        """Kaydirilabilir alanda w'nin gorunmesini saglar (en iyi cabayla; olmazsa sessizce gecer)."""
        try:
            self.cerceve.update_idletasks()
            tuval = self.cerceve._parent_canvas
            toplam = float(tuval.bbox("all")[3])
            y = w.winfo_rooty() - self.cerceve.winfo_rooty()
            tuval.yview_moveto(max(0.0, (y - 60) / toplam))
        except Exception:
            pass

    def _paylasim_karti(self):
        k = self._kart()
        ust = ctk.CTkFrame(k, fg_color="transparent")
        ust.pack(fill="x", padx=SP_L, pady=(12, 0))
        self.sw_paylas = ctk.CTkSwitch(ust, text=self.g("share_switch"), font=ctk.CTkFont(size=F_GOVDE, weight="bold"),
                                       command=self._paylasim_uyari_guncelle)
        if self.form.get("paylas", True):
            self.sw_paylas.select()
        self.sw_paylas.pack(side="left")
        ctk.CTkButton(ust, text=self.g("share_details"), width=100, height=26, fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self._paylasim_ayrintisi).pack(side="right")
        ctk.CTkLabel(k, text=self.g("share_notice"), text_color=SOLUK, wraplength=700, justify="left", anchor="w"
                     ).pack(anchor="w", padx=SP_L, pady=(6, 4))
        self.lbl_paylas_uyari = ctk.CTkLabel(k, text=self.g("share_warn"), text_color=RENK_ORTA, wraplength=700,
                                             justify="left", anchor="w",
                                             font=ctk.CTkFont(size=F_ETIKET, weight="bold"))
        self._paylasim_uyari_guncelle()

    def _paylasim_uyari_guncelle(self):
        # Uyarı yalnızca anahtar KAPALIYKEN görünür.
        lbl = getattr(self, "lbl_paylas_uyari", None)
        if lbl is None:
            return
        if self.sw_paylas.get():
            lbl.pack_forget()
        else:
            lbl.pack(anchor="w", padx=SP_L, pady=(0, 12))

    def _paylasim_ayrintisi(self):
        eski = sp.DIL
        sp.DIL = self.dil if self.dil in sp.M else eski
        try:
            metin = "\n".join([sp.t("c_intro"), sp.t("c_sends"), sp.t("c_not"), sp.t("c_ip"), sp.t("c_use")])
        finally:
            sp.DIL = eski
        pen = ctk.CTkToplevel(self)
        self._ikon_ver(pen)
        pen.title(self.g("share_details_title"))
        pen.geometry("640x340")
        pen.transient(self)
        kutu = ctk.CTkTextbox(pen, wrap="word")
        kutu.pack(fill="both", expand=True, padx=SP_XL, pady=(20, 8))
        kutu.insert("1.0", metin)
        kutu.configure(state="disabled")
        ctk.CTkButton(pen, text="OK", command=pen.destroy).pack(pady=(0, 16))
        pen.after(100, pen.lift)

    def _hero_karti(self):
        k = ctk.CTkFrame(self.cerceve, corner_radius=R_XL, fg_color=HERO_ZEMIN)
        k.pack(fill="x", padx=SP_S, pady=(2, 8))
        im = self._logo(64)
        if im is not None:
            ctk.CTkLabel(k, text="", image=im).pack(side="left", padx=(18, 14), pady=16)
        sag = ctk.CTkFrame(k, fg_color="transparent")
        sag.pack(side="left", pady=12)
        self.hero_durum = ctk.CTkLabel(sag, text=self.g("hero_wait"), anchor="w", font=ctk.CTkFont(size=F_VURGU_SAYI, weight="bold"))
        self.hero_durum.pack(anchor="w")
        ctk.CTkLabel(sag, text=self.g("hero_sub"), anchor="w", text_color=HERO_METIN, wraplength=620, justify="left").pack(anchor="w")
        self._hero_guncelle()

    def _hero_guncelle(self):
        s = self.sistem
        if s is None:
            return
        try:
            if s["sdk"] or s["hw"]:
                self.hero_durum.configure(text="✓ " + self.g("hero_ok"), text_color=HERO_IYI)
            else:
                self.hero_durum.configure(text="⚠ " + self.g("hero_none"), text_color=HERO_UYARI, wraplength=620)
        except Exception:
            pass

    def _satir_deger(self, kart, etiket, deger, renk=None):
        r = ctk.CTkFrame(kart, fg_color="transparent")
        r.pack(fill="x", padx=SP_L, pady=1)
        ctk.CTkLabel(r, text=etiket, width=150, anchor="w", text_color=SOLUK).pack(side="left")
        l = ctk.CTkLabel(r, text=deger, anchor="w", text_color=renk or ("gray10", "gray95"))
        l.pack(side="left")
        return l

    def _rozet(self, kart, etiket, tamam, metin_ok=None, metin_yok=None):
        r = ctk.CTkFrame(kart, fg_color="transparent")
        r.pack(fill="x", padx=SP_L, pady=2)
        ctk.CTkLabel(r, text=etiket, width=210, anchor="w").pack(side="left")
        ctk.CTkLabel(r, text=("✓ " + (metin_ok or self.g("ok"))) if tamam else ("✗ " + (metin_yok or self.g("missing"))),
                     text_color=RENK_IYI if tamam else RENK_KOTU, anchor="w").pack(side="left")

    def _rozet_sutun(self, sira, j, etiket, tamam, metin_ok=None, metin_yok=None):
        """Kaynak durumu: ad ustte, durum altta (uc kaynak yan yana)."""
        h = ctk.CTkFrame(sira, fg_color="transparent")
        h.grid(row=0, column=j, sticky="w", padx=(0, 12))
        ctk.CTkLabel(h, text=etiket, anchor="w").pack(anchor="w")
        ctk.CTkLabel(h, text=("✓ " + (metin_ok or self.g("ok"))) if tamam else ("✗ " + (metin_yok or self.g("missing"))),
                     text_color=RENK_IYI if tamam else RENK_KOTU, anchor="w").pack(anchor="w")

    def _sistem_karti(self):
        self.sistem_kart = self._kart(self.g("sys_title"))
        self._sistem_ciz()

    def _sistem_ciz(self):
        kart = self.sistem_kart
        for w in list(kart.winfo_children())[1:]:
            w.destroy()
        s = self.sistem
        if s is None:
            ctk.CTkLabel(kart, text=self.g("sys_loading"), text_color=SOLUK).pack(anchor="w", padx=SP_L, pady=(0, 12))
            return
        self._satir_deger(kart, self.g("cpu"), s["cpu"])
        if s.get("board"):
            self._satir_deger(kart, self.g("board"), s["board"])
        if s.get("ram"):
            self._satir_deger(kart, self.g("ram"), ram_metni(s["ram"]))
        if s.get("n"):
            self._satir_deger(kart, self.g("cores"),
                              self.g("cores_val_intel" if s.get("intel") else "cores_val").format(n=s["n"], l=s["l"]))
        if s.get("intel"):
            self._satir_deger(kart, "", "⚠ " + self.g("intel_badge"), RENK_ORTA)
        if s.get("laptop"):
            ctk.CTkLabel(kart, text="⚠ " + self.g("lap_badge"), text_color=RENK_ORTA, wraplength=700,
                         justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(4, 0))
        ctk.CTkLabel(kart, text=self.g("src_title"), text_color=SOLUK).pack(anchor="w", padx=SP_L, pady=(8, 0))
        sira = ctk.CTkFrame(kart, fg_color="transparent")
        sira.pack(fill="x", padx=SP_L, pady=(2, 0))
        for j, (ad, tamam, yok) in enumerate(((self.g("src_sdk"), s["sdk"], None), (self.g("src_hw"), s["hw"], None),
                                              (self.g("src_admin"), s["admin"], self.g("no")))):
            sira.grid_columnconfigure(j, weight=1, uniform="kaynak")
            self._rozet_sutun(sira, j, ad, tamam, metin_yok=yok)
        ctk.CTkFrame(kart, height=8, fg_color="transparent").pack()

    def _kontrol_karti(self):
        self.kontrol_kart = self._kart(self.g("pre_title"))
        self._kontrol_ciz()

    def _kontrol_ciz(self):
        kart = self.kontrol_kart
        for w in list(kart.winfo_children())[1:]:
            w.destroy()
        if self.programlar is None:
            ctk.CTkLabel(kart, text="⏳ " + self.g("pre_scanning"), text_color=RENK_ORTA,
                         font=ctk.CTkFont(size=F_GOVDE, weight="bold")).pack(anchor="w", padx=SP_L, pady=(2, 8))
        else:
            kapatilacak = [p for p in self.programlar if p != "HWiNFO"]
            hw_acik = "HWiNFO" in self.programlar
            yuk_var = yuk_yuksek_mi(self.yuk)
            if not kapatilacak and not yuk_var:
                ctk.CTkLabel(kart, text="✓ " + self.g("pre_clean"), text_color=RENK_IYI, wraplength=700,
                             justify="left").pack(anchor="w", padx=SP_L, pady=(0, 4))
            elif not kapatilacak:
                pass
            else:
                ctk.CTkLabel(kart, text="⚠ " + self.g("pre_found"), text_color=RENK_ORTA, wraplength=700,
                             justify="left").pack(anchor="w", padx=SP_L)
                ctk.CTkLabel(kart, text=",  ".join(kapatilacak), font=ctk.CTkFont(size=F_GOVDE, weight="bold"),
                             wraplength=700, justify="left").pack(anchor="w", padx=30, pady=(2, 4))
            if self.yuk and (self.yuk.get("cpu") is not None or self.yuk.get("gpu") is not None):
                parca = []
                if self.yuk.get("cpu") is not None:
                    parca.append(self.g("load_cpu").format(v="%d" % round(self.yuk["cpu"])))
                if self.yuk.get("gpu") is not None:
                    parca.append(self.g("load_gpu").format(v="%d" % round(self.yuk["gpu"])))
                metin = self.g("pre_load_high" if yuk_var else "pre_load_ok").format(yuk=", ".join(parca))
                ctk.CTkLabel(kart, text=("⚠ " if yuk_var else "✓ ") + metin, text_color=RENK_ORTA if yuk_var else RENK_IYI,
                             wraplength=700, justify="left").pack(anchor="w", padx=SP_L, pady=(0, 4))
            if self.yuk is None:
                ctk.CTkLabel(kart, text="⏳ " + self.g("pre_load_wait"), text_color=RENK_ORTA, wraplength=700,
                             justify="left", font=ctk.CTkFont(size=F_GOVDE, weight="bold")).pack(anchor="w", padx=SP_L, pady=(2, 6))
            s = self.sistem or {}
            if hw_acik and not s.get("hw") and self.sistem is not None:
                ctk.CTkLabel(kart, text="⚠ " + self.g("pre_hw_nosm") + (" " + self.g("pre_hw_smoff") if s.get("hw_sm") is False else ""),
                             text_color=RENK_ORTA, wraplength=700, justify="left").pack(anchor="w", padx=SP_L, pady=(0, 2))
            elif hw_acik:
                ctk.CTkLabel(kart, text="ⓘ " + self.g("pre_hw_ok"), text_color=SOLUK, wraplength=700,
                             justify="left").pack(anchor="w", padx=SP_L, pady=(0, 2))
            elif s.get("hw_kurulu"):
                ctk.CTkLabel(kart, text="⚠ " + self.g("pre_hw_closed") + (" " + self.g("pre_hw_smoff") if s.get("hw_sm") is False else ""),
                             text_color=RENK_ORTA, wraplength=700, justify="left").pack(anchor="w", padx=SP_L, pady=(0, 2))
        ctk.CTkLabel(kart, text=self.g("pre_games"), text_color=SOLUK, wraplength=700, justify="left").pack(anchor="w", padx=SP_L, pady=(0, 6))
        bekliyor = self.programlar is None or self.yuk is None
        ctk.CTkButton(kart, text=self.g("pre_scanning") if bekliyor else self.g("pre_scan"), width=130, height=28,
                      fg_color="transparent", border_width=1, text_color=("gray10", "gray90"),
                      state="disabled" if bekliyor else "normal", command=self._yeniden_tara).pack(anchor="w", padx=SP_L, pady=(0, 12))

    def _yeniden_tara(self):
        self._arka_plan_tara(programlar=True)
        self._kontrol_ciz()

    def _gelismis_kismi(self):
        """Isteğe bagli bilgiler: ana ekranda her zaman acik, ne istendigi aciklamali."""
        ctk.CTkLabel(self.cerceve, text=self.g("opt_head"), font=ctk.CTkFont(size=F_BOLUM, weight="bold")
                     ).pack(anchor="w", padx=SP_M, pady=(14, 0))
        ctk.CTkLabel(self.cerceve, text=self.g("opt_short"), text_color=SOLUK, wraplength=700, justify="left", anchor="w"
                     ).pack(anchor="w", padx=SP_M, pady=(2, 0))
        self.gelismis_kart = ctk.CTkFrame(self.cerceve, **KART_STIL)
        self._gelismis_icerik()
        self.gelismis_kart.pack(fill="x", padx=SP_S, pady=7)

    def _alan(self, ust, etiket, deger, ipucu=""):
        ctk.CTkLabel(ust, text=etiket, anchor="w", wraplength=680, justify="left").pack(anchor="w", padx=SP_L, pady=(10, 2))
        e = ctk.CTkEntry(ust, placeholder_text=ipucu)
        e.pack(fill="x", padx=SP_L)
        if deger:
            e.insert(0, deger)
        return e

    def _gelismis_icerik(self):
        k = self.gelismis_kart
        intel = bool((self.sistem or {}).get("intel"))
        self.e_nick = self._alan(k, self.g("nick"), self.form.get("nick", ""), self.g("ph_nick"))
        self.e_intel_ayar = self.e_sp = None
        self.e_co_cekirdek = []
        self.e_co_core = None
        self.e_co = None
        if intel:
            self.e_intel_ayar = self._alan(k, self.g("intel_ayar"), self.form.get("intel_ayar", ""))
            self.e_sp = self._alan(k, self.g("intel_sp"), self.form.get("sp", ""))
        else:
            self._co_bolumu(k)
        satir2 = ctk.CTkFrame(k, fg_color="transparent")
        satir2.pack(fill="x", padx=SP_L, pady=(14, 14))
        self.m_pbo = ctk.CTkOptionMenu(satir2, values=self.g("pbo_vals"), width=140)
        self.m_pbo.set(self.g("pbo_vals")[self.form.get("pbo_i", 0)])
        if not intel:
            ctk.CTkLabel(satir2, text=self.g("pbo")).pack(side="left", padx=(0, 10))
            self.m_pbo.pack(side="left")
        ctk.CTkLabel(satir2, text=self.g("backend")).pack(side="left", padx=(24 if not intel else 0, 10))
        self.m_backend = ctk.CTkOptionMenu(
            satir2, values=[self.g("backend_auto"), self.g("backend_sdk"), self.g("backend_hw")], width=140)
        self.m_backend.set([self.g("backend_auto"), self.g("backend_sdk"), self.g("backend_hw")][self.form.get("backend_i", 0)])
        self.m_backend.pack(side="left")

    def _co_bolumu(self, k):
        """CO sorusu: uc secenek (kapali / evet + deger / bilmiyorum). Secim zorunlu; deger yalnizca 'evet' icin sorulur."""
        self.co_soru = ctk.CTkFrame(k, fg_color="transparent")
        self.co_soru.pack(fill="x", padx=SP_L, pady=(10, 4))
        ctk.CTkLabel(self.co_soru, text=self.g("co_short"), anchor="w", justify="left").pack(side="left")
        self.co_nedeni = ctk.CTkLabel(k, text=self.g("co_why"), text_color=SOLUK, anchor="w", justify="left", wraplength=680)
        self.co_ayrinti_dugme = ctk.CTkButton(self.co_soru, text=self.g("more"), width=84, height=26, fg_color="transparent",
                                              border_width=1, text_color=("gray10", "gray90"), command=self._co_nedeni_degistir)
        self.co_ayrinti_dugme.pack(side="left", padx=(14, 0))
        self.v_co = ctk.IntVar(value=self.form.get("co_mod", -1))
        for i, ad in enumerate(self.g("co_opts")):
            ctk.CTkRadioButton(k, text=ad, variable=self.v_co, value=i, command=self._co_goster
                               ).pack(anchor="w", padx=24, pady=3)
        self.co_kap = ctk.CTkFrame(k, fg_color="transparent", height=0)   # height=0: alt alan gizliyken 200 px bos blok kalmasin
        self.co_kap.pack(fill="x")
        # 'Evet': tek deger ve/veya cekirdek basina degerler
        self.co_evet = ctk.CTkFrame(self.co_kap, fg_color="transparent")
        self.e_co = self._alan(self.co_evet, self.g("co_all"), self.form.get("co_txt", ""), self.g("ph_co"))
        self.e_co.bind("<KeyRelease>", lambda _e: self._alt_durum())
        n = (self.sistem or {}).get("n") or 0
        if n:
            ctk.CTkLabel(self.co_evet, text=self.g("co_core"), anchor="w", wraplength=680, justify="left"
                         ).pack(anchor="w", padx=SP_L, pady=(10, 2))
            satir = ctk.CTkFrame(self.co_evet, fg_color="transparent")
            satir.pack(anchor="w", padx=SP_L)
            eski = self.form.get("co_vals", [])
            for i in range(n):
                kolon = ctk.CTkFrame(satir, fg_color="transparent")
                kolon.pack(side="left", padx=(0, 8))
                ctk.CTkLabel(kolon, text="C%d" % i, text_color=SOLUK).pack()
                e = ctk.CTkEntry(kolon, width=54, justify="center")
                e.pack()
                if i < len(eski) and eski[i]:
                    e.insert(0, eski[i])
                e.bind("<KeyRelease>", lambda _e: self._alt_durum())
                self.e_co_cekirdek.append(e)
        else:
            self.e_co_core = self._alan(self.co_evet, self.g("co_core_txt"), self.form.get("co_core_ham", ""))
        # 'Bilmiyorum': BIOS varsayilanina alma onerisi
        self.co_bilmiyor = ctk.CTkFrame(self.co_kap, fg_color="transparent")
        ctk.CTkLabel(self.co_bilmiyor, text=self.g("co_unknown"), text_color=RENK_ORTA, wraplength=680,
                     justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(6, 4))
        self._co_goster()

    def _co_nedeni_degistir(self):
        """'Ayrinti' dugmesi: CO sorusunun neden sorulduguna dair aciklamayi acar/kapatir."""
        if self.co_nedeni.winfo_manager():
            self.co_nedeni.pack_forget()
            self.co_ayrinti_dugme.configure(text=self.g("more"))
        else:
            self.co_nedeni.pack(anchor="w", padx=SP_L, pady=(0, 6), after=self.co_soru)
            self.co_ayrinti_dugme.configure(text=self.g("less"))

    def _co_goster(self):
        """Secime gore ilgili alt alani gosterir (deger kutulari / BIOS varsayilan uyarisi)."""
        mod = self.v_co.get()
        self.co_evet.pack_forget()
        self.co_bilmiyor.pack_forget()
        if mod == 1:
            self.co_evet.pack(fill="x")
        elif mod == 2:
            self.co_bilmiyor.pack(fill="x")
        self._alt_durum()

    def _formu_oku(self, sessiz=False):
        """Form degerlerini self.form'a alir. CO sorusu eksik/gecersizse False dondurur (self._form_hata = metin anahtari)."""
        pbo_i = self.g("pbo_vals").index(self.m_pbo.get()) if self.m_pbo.get() in self.g("pbo_vals") else 0
        be = self.m_backend.get()
        be_i = [self.g("backend_auto"), self.g("backend_sdk"), self.g("backend_hw")].index(be)
        if self.e_co_cekirdek:
            vals = [e.get().strip() for e in self.e_co_cekirdek]
            dolu = [v for v in vals if v]
            co_core = ",".join(vals) if len(dolu) == len(vals) else ""
            tam = (len(dolu) == 0 or len(dolu) == len(vals))
        else:
            vals = []
            co_core = self.e_co_core.get().strip() if self.e_co_core is not None else ""
            tam = True
        co_txt = self.e_co.get().strip() if self.e_co is not None else ""
        co_core_ham = co_core            # formu yeniden kurarken geri yuklemek icin (secime bagli degil)
        self._form_hata = None
        co_mod = self.v_co.get() if self.e_co is not None else -1
        if self.e_co is None:                      # Intel: CO sorusu yok
            co = ""
        elif co_mod == 0:                          # hic ayar yapmadim -> CO kapali
            co, co_core = "0", ""
        elif co_mod == 2:                          # bilmiyorum -> karsilastirma disi
            co, co_core = "bilmiyorum", ""
        elif co_mod == 1:                          # kullaniyorum -> deger sart
            co = co_txt if re.search(r"\d", co_txt) else ""
            if not co and co_core:
                co = "per-core"
            if not tam:
                self._form_hata = "co_partial"
            elif not co:
                self._form_hata = "co_need"
        else:                                      # secim yapilmadi
            co, co_core = "", ""
            self._form_hata = "co_choose"
        self.form = {
            "paylas": bool(self.sw_paylas.get()) if getattr(self, "sw_paylas", None) is not None else self.form.get("paylas", True),
            "nick": self.e_nick.get().strip(),
            "co": co, "co_txt": co_txt, "co_mod": co_mod,
            "intel_ayar": self.e_intel_ayar.get().strip() if self.e_intel_ayar is not None else self.form.get("intel_ayar", ""),
            "sp": self.e_sp.get().strip() if self.e_sp is not None else self.form.get("sp", ""),
            "co_core": co_core, "co_core_ham": co_core_ham, "co_vals": vals,
            "pbo_i": pbo_i, "backend_i": be_i,
            # program icinde "Auto / On / Off / bilmiyorum" Ingilizce-Turkce karisik kabul edilir; sabit deger yaz
            "pbo": ["Auto", "On", "Off", ""][pbo_i],
            "backend": [None, "sdk", "hwinfo"][be_i],
        }
        return self._form_hata is None

    def _dil_degisti(self, secim):
        if self.calisiyor:
            # olcum surerken dil degismez; secici eski haline doner
            try:
                self.dil_secici.set("Türkçe" if self.dil == "tr" else "English")
            except Exception:
                pass
            return
        sayfa = self.sayfa
        if sayfa == "form":
            try:
                self._formu_oku(sessiz=True)
            except Exception:
                pass
        self.dil = "tr" if secim == "Türkçe" else "en"
        self._yan_kur()
        if sayfa == "sonuc" and self.sonuc_verisi:
            sonuc, uyarilar, bosta, _ = self.sonuc_verisi
            self.sonuc_verisi = (sonuc, uyarilar, bosta, self.dil)
            self._sonuc_ekrani(sonuc, uyarilar, bosta, self.dil, self.satirlar)
        elif sayfa == "metin":
            self._metin_ekrani(self.son_hata)
        elif sayfa == "hakkinda":
            self.hakkinda_goster()
        elif sayfa == "ayarlar":
            self.ayarlar_goster()
        else:
            self.form_goster()

    def ayarlar_goster(self):
        if self.calisiyor:
            return
        if self.sayfa == "form":
            try:
                self._formu_oku(sessiz=True)
            except Exception:
                pass
        self.sayfa = "ayarlar"
        self._temizle(-1)
        self._nav_guncelle()
        self._baslik(self.g("settings"))
        k = self._kart(self.g("lang"))
        ctk.CTkLabel(k, text=self.g("set_lang_desc"), text_color=SOLUK, wraplength=700, justify="left", anchor="w"
                     ).pack(anchor="w", padx=SP_L)
        self.dil_secici = ctk.CTkSegmentedButton(k, values=["Türkçe", "English"], command=self._dil_degisti)
        self.dil_secici.set("Türkçe" if self.dil == "tr" else "English")
        self.dil_secici.pack(anchor="w", padx=SP_L, pady=(8, 14))
        k2 = self._kart(self.g("set_motion"))
        ctk.CTkLabel(k2, text=self.g("set_motion_desc"), text_color=SOLUK, wraplength=700, justify="left", anchor="w"
                     ).pack(anchor="w", padx=SP_L)
        self.sw_hareket = ctk.CTkSwitch(k2, text=self.g("set_motion"), command=self._hareket_degisti)
        if self.hareket:
            self.sw_hareket.select()
        self.sw_hareket.pack(anchor="w", padx=SP_L, pady=(8, 14))
        ctk.CTkButton(self.cerceve, text=self.g("nav")[0], width=140, command=self.form_goster).pack(anchor="w", padx=SP_S, pady=(8, 0))

    def _hareket_degisti(self):
        self.hareket = bool(self.sw_hareket.get())

    def hakkinda_goster(self):
        if self.calisiyor:
            return
        self.sayfa = "hakkinda"
        self._temizle(-1)
        self._nav_guncelle()
        self._baslik(self.g("about_head"))
        k = self._kart()
        ctk.CTkLabel(k, text=self.g("about_txt"), wraplength=700, justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=14)
        ctk.CTkLabel(self.cerceve, text="v%s beta" % sp.PROGRAM_SURUMU, text_color=SOLUK).pack(anchor="w", padx=SP_M)
        ctk.CTkButton(self.cerceve, text=self.g("about_sdk"), fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=lambda: sp.webbrowser.open(sp.AMD_SDK_SAYFASI)
                      ).pack(anchor="w", padx=SP_S, pady=10)
        ctk.CTkButton(self.cerceve, text=self.g("nav")[0], width=140,
                      command=self.form_goster).pack(anchor="w", padx=SP_S)

    # ------------------------------------------------------------------
    # 2) Olcum
    # ------------------------------------------------------------------
    def baslat(self):
        if not self._formu_oku():
            self.alt_hata_goster = True
            self._alt_durum()
            self._kaydir_goster(getattr(self, "co_soru", None) or self.cerceve)
            return
        self.satirlar = []
        self.sonuc_verisi = None
        self.durduruluyor = False
        self.kapat_sonra = False
        sp.core.DURDUR.clear()
        self.calisiyor = True
        try:
            self.dil_secici.configure(state="disabled")
        except Exception:
            pass
        n = (self.sistem or {}).get("n") or 0
        self._olcum_ekrani(n)
        argv = ["x", "--lang", self.dil]
        if self.form.get("backend"):
            argv += ["--backend", self.form["backend"]]
        sys.argv = argv
        threading.Thread(target=self._is_parcacigi, daemon=True).start()

    def _uyari_nabiz(self, cerceve, adim=0):
        """Uyari seridinin kenarligi (yalniz animasyon aciksa) yavasca yanip soner; olcum ekrani kapaninca durur."""
        try:
            if not cerceve.winfo_exists() or self.sayfa != "olcum":
                return
            if self.hareket:
                cerceve.configure(border_color=(RENK_VURGU, BILGI_NABIZ)[adim % 2])
        except Exception:
            return
        self.after(700, lambda: self._uyari_nabiz(cerceve, adim + 1))

    def _olcum_ekrani(self, n):
        self.sayfa = "olcum"
        self._temizle(1)
        self._baslik(self.g("page_run"))
        # dikkat cekici uyari seridi ("running" alt basligi yerine; animasyon aciksa kenarlik hafifce yanip soner)
        uyari = ctk.CTkFrame(self.cerceve, corner_radius=R_L, fg_color=HERO_ZEMIN, border_width=2, border_color=RENK_VURGU)
        uyari.pack(fill="x", padx=SP_S, pady=(4, 8))
        ctk.CTkLabel(uyari, text=self.g("touch_warn_t"), text_color=VURGU_ACIK, anchor="w",
                     font=ctk.CTkFont(size=F_VURGU, weight="bold")).pack(anchor="w", padx=SP_L, pady=(12, 2))
        ctk.CTkLabel(uyari, text=self.g("touch_warn_b"), text_color="white", anchor="w", wraplength=700,
                     justify="left").pack(anchor="w", padx=SP_L, pady=(0, 12))
        self._uyari_nabiz(uyari)
        ust = self._kart()
        icerik = ctk.CTkFrame(ust, fg_color="transparent")
        icerik.pack(fill="x", padx=SP_L, pady=14)
        self.halka = Halka(icerik)
        self.halka.pack(side="left", padx=(0, 28))
        sag = ctk.CTkFrame(icerik, fg_color="transparent")
        sag.pack(side="left", fill="both", expand=True)
        # fazlar: Referans > Cekirdekler > Sonuc
        fz = ctk.CTkFrame(sag, fg_color="transparent")
        fz.pack(anchor="w")
        self.fazlar = []
        for ad in (self.g("ph_ref_s"), self.g("ph_cores_s"), self.g("ph_res_s")):
            e = ctk.CTkLabel(fz, text="  " + ad + "  ", corner_radius=R_M, height=26, fg_color=KART_KOYU,
                             text_color=SOLUK, font=ctk.CTkFont(size=F_KUCUK, weight="bold"))
            e.pack(side="left", padx=(0, 6))
            self.fazlar.append(e)
        self._faz(0)           # olcum Referans asamasiyla baslar
        self.l_simdi = ctk.CTkLabel(sag, text="", anchor="w", font=ctk.CTkFont(size=F_BUYUK, weight="bold"))
        self.l_simdi.pack(anchor="w", pady=(14, 0))
        sure = ctk.CTkFrame(sag, fg_color="transparent")
        sure.pack(anchor="w", pady=(12, 0))
        kutu1 = ctk.CTkFrame(sure, corner_radius=R_S, fg_color=KART_KOYU)
        kutu1.pack(side="left", padx=(0, 10))
        self.l_gecen_b = ctk.CTkLabel(kutu1, text=self.g("elapsed"), text_color=SOLUK, font=ctk.CTkFont(size=F_NOT))
        self.l_gecen_b.pack(anchor="w", padx=14, pady=(8, 0))
        self.l_gecen = ctk.CTkLabel(kutu1, text="0:00", anchor="w", font=ctk.CTkFont(family="Consolas", size=F_BUYUK, weight="bold"))
        self.l_gecen.pack(anchor="w", padx=14, pady=(0, 8))
        kutu2 = ctk.CTkFrame(sure, corner_radius=R_S, fg_color=KART_KOYU)
        kutu2.pack(side="left")
        self.l_kalan_b = ctk.CTkLabel(kutu2, text=self.g("remaining"), text_color=SOLUK, font=ctk.CTkFont(size=F_NOT))
        self.l_kalan_b.pack(anchor="w", padx=14, pady=(8, 0))
        self.l_kalan = ctk.CTkLabel(kutu2, text="–", anchor="w", font=ctk.CTkFont(family="Consolas", size=F_BUYUK, weight="bold"))
        self.l_kalan.pack(anchor="w", padx=14, pady=(0, 8))
        # canli islemci sicakligi (yalniz AMD SDK gunlugu varsa gorunur)
        self.kutu_isi = ctk.CTkFrame(sure, corner_radius=R_S, fg_color=KART_KOYU)
        self.kutu_isi.pack(side="left", padx=(10, 0))
        ctk.CTkLabel(self.kutu_isi, text=self.g("temp_t"), text_color=SOLUK, font=ctk.CTkFont(size=F_NOT)).pack(anchor="w", padx=14, pady=(8, 0))
        self.l_isi = ctk.CTkLabel(self.kutu_isi, text="–", anchor="w", font=ctk.CTkFont(family="Consolas", size=F_BUYUK, weight="bold"))
        self.l_isi.pack(anchor="w", padx=14, pady=(0, 8))
        self.isi_renk = self.l_isi.cget("text_color")
        self.isi_gorulen = False
        self.isi_no = getattr(self, "isi_no", 0) + 1
        self._isi_dongu(self.isi_no)
        self.l_durum = ctk.CTkLabel(sag, text="", anchor="w", text_color=SOLUK, wraplength=480, justify="left")
        self.l_durum.pack(anchor="w", pady=(12, 0))
        self.yeniden_olcum = False
        self.l_uyari = ctk.CTkLabel(sag, text="⚠ " + self.g("run_warn"), anchor="w", text_color=RENK_ORTA, wraplength=480, justify="left")
        self.uyari_gorunur = False
        self.dugme_durdur = ctk.CTkButton(sag, text=self.g("stop_btn"), width=160, height=32, fg_color=RENK_KOTU,
                                          hover_color=DURDUR_UZERI, border_width=0, text_color="white",
                                          font=ctk.CTkFont(size=F_ETIKET, weight="bold"),
                                          command=lambda: self._durdur_sor(self.g("stop_confirm")))
        self.dugme_durdur.pack(anchor="w", pady=(12, 0))
        self.durum_temiz = False
        self.kalan_gizli = False
        self.tahmin = SureTahmin(2 * n, getattr(sp.core, "IDLE_SECONDS", 15),
                                 getattr(sp.core, "LOAD_SECONDS", 20) + getattr(sp.core, "REST_SECONDS", 5),
                                 getattr(sp.core, "LOGGER_STARTUP", 3)) if n else None
        # cekirdek kutulari
        self.kutular = {}
        self.kutu_ust = {}
        self.sayac = {}
        self.aktif_kutu = None
        self.toplam_kutu = n
        if n:
            izgara = ctk.CTkFrame(self.cerceve, fg_color="transparent")
            izgara.pack(fill="x", padx=SP_S, pady=6)
            kolon = 3 if n <= 6 else (4 if n <= 12 else 6)
            for i in range(n):
                f = ctk.CTkFrame(izgara, height=118, **KART_STIL)
                f.grid(row=i // kolon, column=i % kolon, padx=5, pady=5, sticky="nsew")
                izgara.grid_columnconfigure(i % kolon, weight=1, uniform="kutu")
                f.grid_propagate(False)
                ust_l = ctk.CTkLabel(f, text=self.g("core_word"), text_color=SOLUK, font=ctk.CTkFont(size=F_KUCUK))
                ust_l.pack(pady=(12, 0))
                self.kutu_ust[i] = ust_l
                l1 = ctk.CTkLabel(f, text=str(i), font=ctk.CTkFont(size=F_RAKAM_XL, weight="bold"))
                l1.pack()
                l2 = ctk.CTkLabel(f, text="○ ○  " + self.g("tile_wait"), text_color=SOLUK, font=ctk.CTkFont(size=F_KUCUK))
                l2.pack(pady=(0, 8))
                self.kutular[i] = (f, l1, l2)
                self.sayac[i] = 0
        self.ayrinti_acik = False
        self.ayrinti_dugme = ctk.CTkButton(self.cerceve, text=self.g("details"), width=160, fg_color="transparent",
                                           border_width=1, text_color=("gray10", "gray90"), command=self._ayrinti_degistir)
        self.ayrinti_dugme.pack(anchor="w", padx=SP_S, pady=(14, 6))
        self.ayrinti_kutu = ctk.CTkTextbox(self.cerceve, height=240)
        self.ayrinti_kutu.configure(state="disabled")
        self.belirli = False
        self.t_basla = time.time()
        self.aktif_adim = 0
        self.adim_toplam = 0
        self._sure_guncelle()
        self._nabiz()

    def _sure_guncelle(self):
        """Gecen / kalan sure yazilari (saniyede bir)."""
        if not self.calisiyor or not hasattr(self, "l_gecen"):
            return
        try:
            gecen = time.time() - self.t_basla
            self.l_gecen.configure(text=self._sure_metni(gecen))
            self._kalan_yaz()
        except Exception:
            pass
        self.after(1000, self._sure_guncelle)

    def _simdi(self):
        return time.time()

    def _kalan_yaz(self):
        """'Tahmini kalan' kutusunu gunceller: geri sayim, referans basladiktan sonra tahmini bitis saati."""
        if getattr(self, "kalan_gizli", False) or getattr(self, "tahmin", None) is None:
            return
        simdi = self._simdi()
        k = self.tahmin.kalan(simdi, self.t_basla)
        if k is None:
            self.l_kalan.configure(text="–")
            self.l_kalan_b.configure(text=self.g("remaining"))
            return
        baslik = self.g("remaining")
        bitis = self.tahmin.bitis_ani()
        if bitis is not None:
            # bitis dakikasi YUKARI yuvarlanir: "17:48" deyip 17:48:50'de bitmesin
            baslik += self.g("finish_at").format(t=time.strftime("%H:%M", time.localtime(math.ceil(bitis / 60.0) * 60)))
        self.l_kalan_b.configure(text=baslik)
        self.l_kalan.configure(text=("~" + self._sure_metni(math.ceil(k))) if k > 0 else self.g("almost_done"))

    @staticmethod
    def _sure_metni(sn):
        sn = int(max(0, sn))
        return "%d:%02d" % (sn // 60, sn % 60)

    def _ayrinti_degistir(self):
        self.ayrinti_acik = not self.ayrinti_acik
        if self.ayrinti_acik:
            self.ayrinti_kutu.pack(fill="both", expand=True, padx=SP_S)
            self.ayrinti_dugme.configure(text=self.g("details_hide"))
        else:
            self.ayrinti_kutu.pack_forget()
            self.ayrinti_dugme.configure(text=self.g("details"))

    def _ayrinti_ekle(self, satir):
        try:
            self.ayrinti_kutu.configure(state="normal")
            self.ayrinti_kutu.insert("end", satir + "\n")
            self.ayrinti_kutu.see("end")
            self.ayrinti_kutu.configure(state="disabled")
        except Exception:
            pass

    # --- is parcacigi: programin kendi calistir() akisini surer
    def _is_parcacigi(self):
        eski_sor, eski_sonuc, eski_out = sp.sor, sp.sonuc_ekrani, sys.stdout
        sp.sor = self._cevapla
        orijinal_sonuc = sp.sonuc_ekrani

        def sonuc_yakala(sonuc, uyarilar, bosta_tepe):
            self.kuyruk.put(("sonuc", sonuc, list(uyarilar), bosta_tepe, sp.DIL))
            orijinal_sonuc(sonuc, uyarilar, bosta_tepe)

        sp.sonuc_ekrani = sonuc_yakala
        sys.stdout = Yakalayici(self.kuyruk)
        sp.BOSTA_BEKLE = self._bosta_bekle
        hata = None
        try:
            sp.calistir()
        except sp.core.Durduruldu:
            hata = "__durduruldu__"
        except BaseException as e:   # noqa - pencere takilmasin
            hata = repr(e)
        finally:
            try:
                sys.stdout.flush()
            except Exception:
                pass
            sp.sor, sp.sonuc_ekrani, sys.stdout = eski_sor, eski_sonuc, eski_out
            sp.BOSTA_BEKLE = None
            self.kuyruk.put(("bitti", hata))

    def _bosta_bekle(self, zaman_asimi=None):
        """Olcume baslamadan once bilgisayarin bosa dusmesini bekler (is parcacigindan cagrilir). Yuk
        BEKLE_ARDISIK okuma boyunca dusuk kalinca ya da zaman asiminda doner; durdurulursa Durduruldu firlatir."""
        zaman_asimi = BEKLE_ZAMAN_ASIMI if zaman_asimi is None else zaman_asimi
        basla = time.time()
        dusuk, son_yazi = 0, None
        while True:
            if sp.core.DURDUR.is_set():
                raise sp.core.Durduruldu()
            yuk = sistem_yuku()
            if sp.core.DURDUR.is_set():
                raise sp.core.Durduruldu()
            dusuk = 0 if bosta_degil_mi(yuk) else dusuk + 1
            if dusuk >= BEKLE_ARDISIK:
                if son_yazi is not None:        # yalniz gercekten beklendiyse bildir
                    print(self.g("wait_ok"))
                return
            kalan = zaman_asimi - (time.time() - basla)
            if kalan <= 0:
                print(self.g("wait_timeout"))
                return
            if bosta_degil_mi(yuk) and (son_yazi is None or time.time() - son_yazi >= BEKLE_YAZI_ARALIGI):
                parca = []
                if yuk.get("cpu") is not None:
                    parca.append(self.g("load_cpu").format(v="%d" % round(yuk["cpu"])))
                if yuk.get("gpu") is not None:
                    parca.append(self.g("load_gpu").format(v="%d" % round(yuk["gpu"])))
                print(self.g("wait_start" if son_yazi is None else "wait_prog").format(
                    yuk=", ".join(parca), sn=int(kalan)))
                son_yazi = time.time()

    def _cevapla(self, metin, varsayilan=""):
        """sp.sor() yerine: sorulari formdan ya da diyalogdan cevaplar (is parcacigindan cagrilir)."""
        f = self.form
        if metin == sp.t("q_nick"):
            return f.get("nick") or varsayilan
        if metin == sp.t("q_co"):
            return f.get("co") or varsayilan
        if metin == sp.t("q_co_core"):
            return f.get("co_core") or varsayilan
        if metin == sp.t("q_pbo"):
            return f.get("pbo") or varsayilan
        if metin == sp.t("q_intel_ayar"):
            return f.get("intel_ayar") or varsayilan
        if metin == sp.t("q_sp"):
            return f.get("sp") or varsayilan
        if metin == sp.t("ready"):
            return ""
        if metin == sp.t("sdk_enter"):
            govde = "\n\n".join([sp.t("sdk_missing"), sp.t("sdk_steps"), self.g("alt")])
            return self._diyalog_sor({"tip": "kurulum", "baslik": self.g("dlg_setup_title"), "metin": govde,
                                      "tamam": self.g("dlg_install_ok"), "iptal": self.g("dlg_cancel"),
                                      "sayfa": sp.AMD_SDK_SAYFASI}, "", "q")
        if metin == sp.t("hw_enter"):
            govde = "\n\n".join([sp.t("hw_missing"), sp.t("hw_steps")])
            return self._diyalog_sor({"tip": "kurulum", "baslik": self.g("dlg_setup_title"), "metin": govde,
                                      "tamam": self.g("dlg_ready"), "iptal": self.g("dlg_cancel")}, "", "q")
        if metin == sp.t("c_prompt"):
            # Rizayi kullanici, Hazirlik sayfasindaki bilgilendirme + anahtar ile verir/vermez; ek soru cikmaz
            return "e" if f.get("paylas", True) else "h"
        return varsayilan

    def _diyalog_sor(self, spec, tamam_degeri, iptal_degeri):
        olay = threading.Event()
        sonuc = {"v": iptal_degeri}
        self.kuyruk.put(("diyalog", spec, olay, sonuc, tamam_degeri, iptal_degeri))
        olay.wait()
        return sonuc["v"]

    # --- ana is parcacigi: kuyrugu isler
    def _kuyruk_isle(self):
        try:
            while True:
                oge = self.kuyruk.get_nowait()
                tip = oge[0]
                if tip == "satir":
                    self._satir(oge[1])
                elif tip == "sonuc":
                    self.sonuc_verisi = oge[1:]
                elif tip == "diyalog":
                    self._diyalog_goster(*oge[1:])
                elif tip == "sistem":
                    self.sistem = oge[1]
                    self._sistem_guncellendi()
                elif tip == "tara":
                    self.programlar = oge[1]
                    if getattr(self, "kontrol_kart", None) is not None and self.adim == 0:
                        try:
                            self._kontrol_ciz()
                        except Exception:
                            pass
                elif tip == "yuk":
                    self.yuk = oge[1]
                    if getattr(self, "kontrol_kart", None) is not None and self.adim == 0 and not self.calisiyor:
                        try:
                            self._kontrol_ciz()
                        except Exception:
                            pass
                elif tip == "bitti":
                    self._bitti(oge[1])
        except queue.Empty:
            pass
        self.after(100, self._kuyruk_isle)

    def _sistem_guncellendi(self):
        if self.adim != 0 or self.calisiyor:
            return
        try:
            self._sistem_ciz()
            self._hero_guncelle()
            if getattr(self, "kontrol_kart", None) is not None:
                self._kontrol_ciz()
            # cekirdek sayisi ogrenildiyse gelismis kismi yeniden kur (CO kutulari)
            self._formu_oku(sessiz=True)
            for w in self.gelismis_kart.winfo_children():
                w.destroy()
            self._gelismis_icerik()
        except Exception:
            pass

    def _satir(self, satir):
        self.satirlar.append(satir)
        if not hasattr(self, "ayrinti_kutu"):
            return
        try:
            # konsol surumunun "Kisa sorular (Enter'a basin)" basligi pencerede yanlis: sorular formdan otomatik cevaplaniyor
            if any(satir == s.get("q_head") for s in sp.M.values()):
                return
        except Exception:
            pass
        self._ayrinti_ekle(satir)
        try:
            m = PROGRESS_RE.match(satir)
            if m:
                i, n = int(m.group(1)), int(m.group(2))
                self.aktif_adim, self.adim_toplam = i, n
                if getattr(self, "tahmin", None) is not None:
                    self.tahmin.adim(i, self._simdi(), n)
                    self._kalan_yaz()
                self._durum_temizle()
                self.halka.set((i - 1) / float(n))
                self.halka.alt_yaz("%d / %d" % (i, n))
                self.belirli = True
                self._faz(1)
                km = CEKIRDEK_RE.match(satir)
                if km:
                    k = int(km.group(1))
                    self._kutu_ilerle(k)
                    r_ = max(1, self.sayac.get(k, 1))
                    self.l_simdi.configure(text=self.g("now_core").format(k=k, r=r_))
                else:
                    self.l_simdi.configure(text=satir.split("] ", 1)[-1].rstrip("."))
                return
            for dl in sp.M:
                if satir == sp.M[dl]["p_idle"]:
                    self._durum_temizle()
                    self._faz(0)
                    if getattr(self, "tahmin", None) is not None:
                        self.tahmin.baslat(self._simdi())
                        self._kalan_yaz()
                    self.l_simdi.configure(text=self.g("ph_idle"))
                    return
                if satir == sp.M[dl]["p_finish"]:
                    try:
                        if not getattr(self, "durduruluyor", False):
                            self.dugme_durdur.configure(state="disabled")
                    except Exception:
                        pass
                    self._faz(2)
                    self.halka.set(0.99)          # %100 yalniz sonuc ekrani gelince (yeniden olcumler sonra olabilir)
                    self._kutu_kapat(self.aktif_kutu)
                    self.aktif_kutu = None
                    th = getattr(self, "tahmin", None)
                    if th is None or th.logger_kapanis() is None:
                        self._kalan_gizle()      # gunluk kapanisi bilinmiyorsa (HWiNFO akisi) sayac anlamsiz
                    self._hesap_basla()
                    return
                rm = _RECHECK_RE[dl].match(satir)
                if rm:
                    self._faz(1)
                    self.hesap_anim = False
                    self.yeniden_metin = self.g("now_recheck").format(k=rm.group(1))
                    self.yeniden_adim = 0
                    self.l_simdi.configure(text="🔁  " + self.yeniden_metin)
                    if not getattr(self, "hesap_dongu_var", False):
                        self.hesap_dongu_var = True
                        self._hesap_dongu()
                    self._kalan_gizle(yeniden=True)
                    self.yeniden_olcum = True
                    if not self.uyari_gorunur:
                        self.l_uyari.pack(anchor="w", pady=(8, 0))
                        self.uyari_gorunur = True
                    return
            if satir.strip() and not satir.startswith(("=", " ")) and len(satir) < 110 \
                    and not any(satir == m.get("dont_touch") for m in sp.M.values()):     # bilgi seridi zaten soyluyor
                self.l_durum.configure(text=satir)
        except Exception:
            pass

    def _isi_dongu(self, no, adim=0):
        """Olcum ekraninda islemci sicakligini AMD gunlugunden periyodik okur (ekran degisince/yeniden kurulunca durur)."""
        try:
            if no != self.isi_no or self.sayfa != "olcum" or not self.kutu_isi.winfo_exists():
                return
            klasor = getattr(sp, "GUNLUK_KLASORU", None)
            okuma = sicaklik_oku(klasor) if klasor else None
            if okuma is not None:
                isi, limit = okuma
                renk = self.isi_renk
                if limit:
                    renk = RENK_KOTU if isi >= limit - 3 else (RENK_ORTA if isi >= limit - 10 else self.isi_renk)
                self.l_isi.configure(text="%d °C" % round(isi), text_color=renk)
                if not self.isi_gorulen:
                    self.isi_gorulen = True
                    self.kutu_isi.pack(side="left", padx=(10, 0))
            else:
                self.l_isi.configure(text="–", text_color=self.isi_renk)
                if not self.isi_gorulen and adim * ISI_ARALIK_MS >= ISI_BEKLEME_SN * 1000:
                    self.kutu_isi.pack_forget()      # sicaklik kaynagi yok: bos kutu gostermeyelim
        except Exception:
            return
        self.after(ISI_ARALIK_MS, lambda: self._isi_dongu(no, adim + 1))

    def _hesap_basla(self):
        """'Sonuclar hesaplaniyor' asamasinda dolu bir bekleme gostergesi (donen simge + noktalar; hafif metin guncellemesi)."""
        self.hesap_anim = True
        self.hesap_adim = 0
        self.yeniden_metin = None
        if not getattr(self, "hesap_dongu_var", False):
            self.hesap_dongu_var = True
            self._hesap_dongu()

    def _hesap_dongu(self):
        try:
            if not self.winfo_exists() or not self.calisiyor:
                self.hesap_dongu_var = False
                return
            if getattr(self, "hesap_anim", False):
                n = self.hesap_adim
                self.hesap_adim += 1
                self.l_simdi.configure(text="%s  %s%s" % ("◐◓◑◒"[n % 4], self.g("ph_finish"), "." * (n % 4)))
            elif getattr(self, "yeniden_metin", None):
                if self.l_simdi.cget("text").endswith(self.yeniden_metin) or self.yeniden_metin in self.l_simdi.cget("text"):
                    n = self.yeniden_adim
                    self.yeniden_adim += 1
                    self.l_simdi.configure(text="%s  %s%s" % ("◐◓◑◒"[n % 4], self.yeniden_metin, "." * (n % 4)))
                else:
                    self.yeniden_metin = None
        except Exception:
            self.hesap_dongu_var = False
            return
        self.after(400, self._hesap_dongu)

    def _durum_temizle(self):
        """Motorun ilk satiri ('Olcum baslatiliyor...') ilk adimdan sonra ekranda kalmasin."""
        if getattr(self, "durum_temiz", True):
            return
        self.durum_temiz = True
        try:
            self.l_durum.configure(text="")
        except Exception:
            pass

    def _faz(self, i):
        """Ust kartta aktif asamayi (Referans / Cekirdekler / Sonuc) vurgular."""
        try:
            for j, e in enumerate(self.fazlar):
                e.configure(fg_color=RENK_VURGU if j == i else KART_KOYU,
                            text_color="white" if j == i else ((CV_METIN2) if j < i else SOLUK))
        except Exception:
            pass

    @staticmethod
    def _noktalar(r):
        return "●" * min(r, 2) + "○" * max(0, 2 - r)

    def _kalan_gizle(self, yeniden=False):
        """Olcum bitti / yeniden olcum: kalan sure tahmini anlamsiz, '-' gosterilir
        (yeniden olcumde basliga '+ yeniden olcum' ipucu eklenir)."""
        self.kalan_gizli = True
        try:
            self.l_kalan.configure(text="–")
            self.l_kalan_b.configure(text=self.g("remaining") + (self.g("recheck_hint") if yeniden else ""))
        except Exception:
            pass

    def _kutu_kapat(self, j):
        """j. cekirdek kutusunu 'yapildi' (2 tur tamamsa) ya da 'bekliyor' durumuna getirir."""
        if j is None or j not in self.kutular:
            return
        f, l1, l2 = self.kutular[j]
        r = self.sayac.get(j, 0)
        tamam = r >= 2
        yarim = r == 1
        self._renk_anim(f, RENK_VURGU, RENK_IYI if tamam else (RENK_YARIM if yarim else KART_KOYU))
        try:
            self.kutu_ust[j].configure(text_color=METIN_PARLAK if (tamam or yarim) else SOLUK)
        except Exception:
            pass
        l2.configure(text="%s  %s" % (self._noktalar(r), self.g("tile_done") if tamam else
                                      (self.g("tile_r1") if yarim else self.g("tile_wait"))),
                     text_color="white" if (tamam or yarim) else SOLUK)
        l1.configure(text_color="white" if (tamam or yarim) else ("gray10", "gray90"))

    def _kutu_ilerle(self, k):
        """k. cekirdek olculmeye basladi: eskisini 'yapildi'/'bekliyor' yap, yenisini isaretle."""
        j = self.aktif_kutu
        if j is not None and j != k:
            self._kutu_kapat(j)
        if k in self.kutular:
            self.sayac[k] = self.sayac.get(k, 0) + 1
            f, l1, l2 = self.kutular[k]
            self.aktif_kutu = k
            f.configure(fg_color=RENK_VURGU)
            l1.configure(text_color="white")
            try:
                self.kutu_ust[k].configure(text_color=METIN_PARLAK)
            except Exception:
                pass
            l2.configure(text="%s  %s" % (self._noktalar(self.sayac[k] - 1), self.g("tile_now")), text_color="white")

    # Diyalog gosterimi ayri metotta: testlerde degistirilebilir
    def _diyalog_goster(self, spec, olay, sonuc, tamam_degeri, iptal_degeri):
        pen = ctk.CTkToplevel(self)
        self._ikon_ver(pen)
        pen.title(spec["baslik"])
        pen.geometry("640x460")
        pen.transient(self)
        ctk.CTkLabel(pen, text=spec["baslik"], font=ctk.CTkFont(size=F_BOLUM, weight="bold")).pack(anchor="w", padx=SP_XL, pady=(16, 6))
        kutu = ctk.CTkTextbox(pen, wrap="word")
        kutu.pack(fill="both", expand=True, padx=SP_XL, pady=6)
        kutu.insert("1.0", spec["metin"])
        kutu.configure(state="disabled")
        dugmeler = ctk.CTkFrame(pen, fg_color="transparent")
        dugmeler.pack(fill="x", padx=SP_XL, pady=(6, 16))

        def bitir(deger):
            sonuc["v"] = deger
            olay.set()
            pen.destroy()

        ctk.CTkButton(dugmeler, text=spec["tamam"], command=lambda: bitir(tamam_degeri)).pack(side="right", padx=(8, 0))
        ctk.CTkButton(dugmeler, text=spec["iptal"], fg_color="gray40", hover_color="gray30",
                      command=lambda: bitir(iptal_degeri)).pack(side="right")
        if spec.get("sayfa"):
            ctk.CTkButton(dugmeler, text=self.g("dlg_open_page"), fg_color="transparent", border_width=1,
                          text_color=("gray10", "gray90"),
                          command=lambda: sp.webbrowser.open(spec["sayfa"])).pack(side="left")
        pen.protocol("WM_DELETE_WINDOW", lambda: bitir(iptal_degeri))
        pen.after(100, pen.lift)
        pen.after(150, pen.grab_set)

    # ------------------------------------------------------------------
    # 3) Sonuc
    # ------------------------------------------------------------------
    def _bitti(self, hata):
        self.calisiyor = False
        self.hesap_anim = False
        try:
            self.dil_secici.configure(state="normal")
        except Exception:
            pass
        if getattr(self, "kapat_sonra", False):
            self.destroy()
            return
        if hata == "__durduruldu__":
            self.sonuc_verisi = None
            self.durduruluyor = False
            self.form_goster()
            return
        if self.sonuc_verisi and not hata:
            self._sonuc_ekrani(*self.sonuc_verisi, self.satirlar)
        else:
            self._metin_ekrani(hata)

    def _metin_ekrani(self, hata):
        """Sonuc tablosu yoksa (destek yok, vazgecildi, hata) tum metni gosterir."""
        self.sayfa = "metin"
        self.son_hata = hata
        self._temizle(2)
        self._baslik(self.g("page_res"))
        if hata:
            ctk.CTkLabel(self.cerceve, text="%s: %s" % (self.g("error"), hata), text_color=RENK_KOTU,
                         wraplength=720, justify="left").pack(anchor="w", padx=SP_S, pady=(6, 8))
        kutu = ctk.CTkTextbox(self.cerceve, wrap="word", height=380)
        kutu.pack(fill="x", padx=SP_S)
        kutu.insert("1.0", "\n".join(s for s in self.satirlar if s.strip()))
        kutu.configure(state="disabled")
        self._alt_dugmeler()

    def _alt_dugmeler(self):
        alt = ctk.CTkFrame(self.cerceve, fg_color="transparent")
        alt.pack(fill="x", padx=SP_S, pady=(14, 8))
        ctk.CTkButton(alt, text=self.g("close"), command=self.destroy).pack(side="right")
        ctk.CTkButton(alt, text=self.g("again"), fg_color="transparent", border_width=1,
                      text_color=("gray10", "gray90"), command=self.form_goster).pack(side="right", padx=8)

    def _sonuc_ekrani(self, sonuc, uyarilar, bosta_tepe, dil, satirlar):
        self.sayfa = "sonuc"
        self._temizle(2)
        eski_dil = sp.DIL
        sp.DIL = dil if dil in sp.M else eski_dil
        try:
            self._baslik(gd(dil, "r_title"))
            rows = puanlar(sonuc.get("cekirdekler", []))
            if not rows:
                ctk.CTkLabel(self.cerceve, text=gd(dil, "r_nodata"), text_color=RENK_KOTU).pack(anchor="w", padx=SP_S, pady=10)
            else:
                # isi haritasi: cekirdek k kutusu, renk = voltaj sirasi
                n = len(rows)
                izgara = ctk.CTkFrame(self.cerceve, fg_color="transparent")
                izgara.pack(fill="x", padx=SP_S, pady=6)
                kolon = (n + 1) // 2
                bykp = {k: (v, fark, t) for (k, v, _, fark, t) in rows}
                for i, k in enumerate(sorted(bykp)):
                    v, fark, t = bykp[k]
                    f = ctk.CTkFrame(izgara, corner_radius=R_M, fg_color=KART_KOYU, height=104)
                    f.grid(row=i // kolon, column=i % kolon, padx=5, pady=5, sticky="nsew")
                    izgara.grid_columnconfigure(i % kolon, weight=1, uniform="kutu")
                    ctk.CTkLabel(f, text="%s %d" % (gd(dil, "core_word"), k), text_color="white",
                                 font=ctk.CTkFont(size=F_GOVDE, weight="bold")).pack(pady=(14, 0))
                    lv = ctk.CTkLabel(f, text="", text_color="white", font=ctk.CTkFont(size=F_VURGU_SAYI, weight="bold"))
                    lv.pack()
                    ctk.CTkLabel(f, text="%+d mV" % fark, text_color="white").pack()
                    dalga = (i % kolon) + (i // kolon)       # kosegen dalga
                    self.after(120 + dalga * 120, lambda f=f, lv=lv, v=v, r=isi_rengi(t): self._kutu_ac(f, lv, v, r))
                # voltaj cubuklari
                ck = self._kart(self.g("chart_title"))
                Cubuk(ck, rows, gd(dil, "core_word")).pack(fill="x")
                # ozet cipleri
                sirali = [k for (k, _, _, _, _) in rows]
                g = sp.guvenilirlik(sonuc)
                cipler = ctk.CTkFrame(self.cerceve, fg_color="transparent")
                cipler.pack(fill="x", padx=SP_S, pady=(4, 0))
                self._cip(cipler, self.g("best_label"), sp.liste_metni(sirali[:2]), RENK_IYI)
                self._cip(cipler, self.g("worst_label"), str(sirali[-1]), RENK_KOTU)
                if sonuc.get("voltaj_gurultu_mV") is not None:
                    self._cip(cipler, self.g("noise"), "%.0f mV" % sonuc["voltaj_gurultu_mV"], None)
                self._cip(cipler, self.g("source"),
                          self.g("src_hw_short") if sonuc.get("olcum_kaynagi") == "hwinfo" else self.g("src_sdk_short"), None)
                # yayilim karti: yeterli topluluk verisi yokken yalniz kendi cekirdekleri arasi fark
                # (eski on_puan hesabi duruyor ama gosterilmiyor; gercek yuzdelik gelince yerini o alir)
                yz = getattr(sp, "SON_YUZDELIK", None)
                if yz:
                    yk = self._kart(self.g("pct_card_t"))
                    if yz.get("yuzde") is not None:
                        ctk.CTkLabel(yk, text="%%%d" % int(round(yz["yuzde"])), font=ctk.CTkFont(size=F_RAKAM, weight="bold"),
                                     text_color=RENK_IYI).pack(anchor="w", padx=SP_L)
                        ctk.CTkLabel(yk, text=self.g("pct_card_cap").format(p=int(round(yz["yuzde"])), n=yz["n"], g=yz.get("grup", "")),
                                     text_color=SOLUK, wraplength=700, justify="left", anchor="w").pack(anchor="w", padx=SP_L)
                        dg = yz.get("dagilim")
                        if dg:
                            DagilimGrafigi(yk, dg["sutun"], dg["benim"], self.g("pct_axis_weak"), self.g("pct_axis_good"),
                                           self.g("pct_you").format(p=int(round(yz["yuzde"])))).pack(fill="x", padx=SP_L, pady=(8, 2))
                        ctk.CTkLabel(yk, text=self.g("pct_card_how"), text_color=SOLUK, wraplength=700, justify="left",
                                     anchor="w").pack(anchor="w", padx=SP_L, pady=(4, 12))
                    else:
                        ctk.CTkLabel(yk, text=self.g("pct_card_wait").format(n=yz["n"], e=yz["esik"]), text_color=SOLUK,
                                     wraplength=700, justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(0, 12))
                pk = self._kart(self.g("spread_card_t"))
                yay = sonuc.get("voltaj_yayilimi_mV")
                if g == "low" or yay is None:
                    ctk.CTkLabel(pk, text=self.g("spread_card_low"), text_color=SOLUK, wraplength=700,
                                 justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(0, 12))
                else:
                    ctk.CTkLabel(pk, text="%.0f mV" % float(yay), font=ctk.CTkFont(size=F_RAKAM, weight="bold")).pack(anchor="w", padx=SP_L)
                    ctk.CTkLabel(pk, text=self.g("spread_card_cap"), text_color=SOLUK, wraplength=700,
                                 justify="left", anchor="w").pack(anchor="w", padx=SP_L)
                    iyi, zayif = rows[0], rows[-1]
                    AralikCizgisi(pk, rows, self.g("spread_end_best").format(k=iyi[0], v=iyi[1]),
                                  self.g("spread_end_weak").format(k=zayif[0], v=zayif[1])).pack(fill="x", padx=SP_L, pady=(10, 2))
                    tur, kk, mv = aralik_ozeti(rows)
                    ctk.CTkLabel(pk, text=self.g("spread_" + tur).format(k=kk, mv=mv), wraplength=700, justify="left",
                                 anchor="w", font=ctk.CTkFont(size=F_GOVDE, weight="bold")).pack(anchor="w", padx=SP_L, pady=(6, 2))
                    ctk.CTkLabel(pk, text=self.g("spread_how"), text_color=SOLUK, wraplength=700,
                                 justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(2, 2))
                    if not yz:      # yuzdelik karti (deger ya da bekleme durumu) zaten gosteriliyorsa "yeterli cip yok" notu gereksiz
                        ctk.CTkLabel(pk, text=self.g("spread_card_n"), text_color=SOLUK, wraplength=700,
                                     justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(2, 12))
                # metin satirlari (en iyi / en zayif cumleleri testlerde de aranir)
                # tek "Olcum kalitesi" notu: guvenilirlik cumlesi + (varsa) bosta uyarisi + (varsa) yeniden olcum bilgisi
                renk = {"high": RENK_IYI, "med": RENK_ORTA, "low": RENK_KOTU}[g]
                bosta_uyari = "bosta_referans_yuksek" in uyarilar and bosta_tepe is not None
                kalite = ctk.CTkFrame(self.cerceve, **KART_STIL)
                kalite.pack(fill="x", padx=SP_M, pady=(8, 0))
                ctk.CTkLabel(kalite, text=gd(dil, "r_quality_t"), anchor="w", font=ctk.CTkFont(size=F_ETIKET, weight="bold")
                             ).pack(anchor="w", padx=SP_L, pady=(10, 2))
                ctk.CTkLabel(kalite, text=gd(dil, "r_rel_" + g), text_color=renk, wraplength=680, justify="left", anchor="w"
                             ).pack(anchor="w", padx=SP_L, pady=(0, 4))
                if bosta_uyari:
                    ctk.CTkLabel(kalite, text="⚠ " + gd(dil, "r_idle_warn1").format(v=bosta_tepe) + "\n" + gd(dil, "r_idle_warn2"),
                                 text_color=RENK_ORTA, wraplength=680, justify="left", anchor="w").pack(anchor="w", padx=SP_L, pady=(0, 4))
                if self.yeniden_olcum:
                    # bosta temizse "arka plani kapatip tekrarlayin" denmez: yeniden olcum zaten yapildi
                    ctk.CTkLabel(kalite, text=gd(dil, "r_recheck_done"), text_color=SOLUK, wraplength=680, justify="left",
                                 anchor="w").pack(anchor="w", padx=SP_L, pady=(0, 4))
                ctk.CTkFrame(kalite, height=6, fg_color="transparent").pack()
                if sonuc.get("olcum_kaynagi") == "hwinfo":
                    ctk.CTkLabel(self.cerceve, text=gd(dil, "r_source_hw"), wraplength=720, justify="left",
                                 text_color=SOLUK).pack(anchor="w", padx=SP_M)
                    if g == "low":
                        ctk.CTkLabel(self.cerceve, text=gd(dil, "r_hw_low_hint"), wraplength=720, justify="left").pack(anchor="w", padx=SP_M)
                rho = sonuc.get("windows_uyum_rho")
                if rho is not None and rho >= 0.9:
                    ctk.CTkLabel(self.cerceve, text=gd(dil, "r_win_ok"), anchor="w").pack(anchor="w", padx=SP_M)
                elif rho is not None and rho >= 0.6:
                    ctk.CTkLabel(self.cerceve, text=gd(dil, "r_win_part"), anchor="w").pack(anchor="w", padx=SP_M)
                if sonuc.get("intel"):
                    ctk.CTkLabel(self.cerceve, text=gd(dil, "r_intel_note"), wraplength=720, justify="left",
                                 text_color=RENK_ORTA).pack(anchor="w", padx=SP_M, pady=(4, 0))
                    if sonuc.get("intel_1314"):
                        ctk.CTkLabel(self.cerceve, text=gd(dil, "r_intel_1314"), wraplength=720, justify="left",
                                     text_color=RENK_ORTA).pack(anchor="w", padx=SP_M, pady=(4, 0))
            ctk.CTkLabel(self.cerceve, text=self.g("done"), wraplength=720, justify="left", anchor="w").pack(anchor="w", padx=SP_M, pady=(10, 0))
        finally:
            sp.DIL = eski_dil
        self._alt_dugmeler()

    def _kutu_ac(self, f, lv, v, renk, adim=0, toplam=16):
        """Isi haritasi kutusu griden rengine gecer, voltaj yukari sayar."""
        try:
            if not f.winfo_exists():
                return
            if not self.hareket:
                adim = toplam
            e = yavas_bitir(adim / float(toplam))
            f.configure(fg_color=karistir(KART_KOYU, renk, e))
            lv.configure(text="%.3f V" % (v - 0.08 * (1.0 - e)) if adim < toplam else "%.3f V" % v)
        except Exception:
            return
        if adim < toplam:
            self.after(28, lambda: self._kutu_ac(f, lv, v, renk, adim + 1, toplam))
        else:
            f._hazir = True
            self._uzerine_gel(f, renk, karistir(renk, BEYAZ, 0.22))

    def _cip(self, ust, etiket, deger, renk):
        c = ctk.CTkFrame(ust, corner_radius=R_S, fg_color=KART)
        c.pack(side="left", padx=(0, 8), pady=2)
        ctk.CTkLabel(c, text=etiket, text_color=SOLUK, font=ctk.CTkFont(size=F_NOT)).pack(anchor="w", padx=SP_M, pady=(6, 0))
        ctk.CTkLabel(c, text=deger, text_color=renk or ("gray10", "gray95"), font=ctk.CTkFont(size=F_KART_BASLIK, weight="bold")
                     ).pack(anchor="w", padx=SP_M, pady=(0, 6))


def calistir_gui(modul=None):
    """Pencereyi acar. modul: silikon_piyango modulu (verilmezse import edilir).
    Yonetici degilse once yonetici olarak yeniden baslatir (Windows)."""
    if modul is None:
        import silikon_piyango as modul
    baglan(modul)
    if os.name == "nt":
        try:    # gorev cubugunda kendi ikonu/grubu
            import ctypes
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SiliconLottery.App")
        except Exception:
            pass
        if not modul.core.is_admin():
            if modul.yonetici_olarak_yeniden_baslat():
                os._exit(0)
    app = Uygulama()
    app.mainloop()


if __name__ == "__main__":
    calistir_gui()
