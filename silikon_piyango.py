#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
silikon_piyango.py - Silicon Lottery (Windows)
Ryzen per-core quality check for everyone: one .exe, English + Turkish.

What it does:
  1) Restarts itself as administrator if needed (Windows asks for permission).
  2) Checks that the AMD Ryzen Master Monitoring SDK is installed; if not, opens AMD's
     official page and explains the steps. We do NOT redistribute the SDK; each user
     installs it and accepts AMD's licence themselves.
  3) Measures core by core (same method as ryzen_cekirdek_deney.py).
  4) Shows a simple result; if the user agrees, sends an anonymous summary.
     Recipients in upload_url.txt (one per line) are tried in order:
       - Discord webhook  (https://discord.com/api/webhooks/...)
       - Google Apps Script web app (https://script.google.com/macros/s/.../exec)
  5) If the AMD SDK cannot measure the CPU, that is reported too (with consent).

Safety: read-only + normal single-core load. No setting is changed.
Build the .exe with build_exe.bat (run once on Windows).
Options: --lang en|tr   --ayrintili (show the detailed Turkish engineering output)
         --backend sdk|hwinfo (default: AMD SDK if installed, else HWiNFO if its Shared Memory is on)
         --console (text mode instead of the window; needs no customtkinter)
"""
import ctypes
import json
import os
import re
import shutil
import sys
import urllib.error
import urllib.request
import uuid
import webbrowser
from datetime import datetime, timedelta

import ryzen_cekirdek_deney as core
import ryzen_hwinfo_sm_deney as hw

PROGRAM_SURUMU = "0.4"
UPLOAD_URL = ""   # bos birakilirsa upload_url.txt dosyasina bakilir; o da yoksa yukleme kapali
ILETISIM = ""     # veri silme talepleri icin iletisim (e-posta/Discord). Bos degilse rıza ekraninda gosterilir
AMD_SDK_SAYFASI = "https://docs.amd.com/v/u/en-US/71923_AMD_RyzenMaster_Monitoring_SDK_3.1.1.5478"
TESTLI_MODELLER = ("5600X", "5700X3D")   # bu modellerde yontem denendi (7600X ilk veri, deneysel)
BOSTA_TEPE_UYARI_V = 0.9                 # bosta referans tepe voltaji bunun ustundeyse uyar (tahmini esik)
BOSTA_BEKLE = None                       # kanca: pencere (GUI) olcumden once bilgisayarin bosa dusmesini beklemek icin atar
GUNLUK_KLASORU = None                    # olcum sirasinda AMD gunlugunun yazildigi klasor (pencere canli sicakligi buradan okur)
UPLOAD_ZAMAN_ASIMI = 15                  # her alici icin saniye
DIL = "en"


# ----------------------------------------------------------------------
# Diller (konsol kod sayfasi sorun cikarmasin diye yalnizca ASCII)
# ----------------------------------------------------------------------
M = {
    "tr": {
        "banner1": " SILIKON PIYANGO v{v}  -  Islemci cekirdek kalitesi olcumu",
        "banner2": " Sadece okuma yapar; hicbir ayari degistirmez, donanima zarar vermez.",
        "only_windows": "Bu program Windows icin yazildi.",
        "need_admin": "Yonetici izni gerekiyor, izin penceresi acilacak...",
        "admin_failed": "HATA: Yonetici olarak baslatilamadi. Programa sag tik > 'Yonetici olarak calistir' deyin.",
        "cpu": "Islemci: {cpu}",
        "not_ryzen": "Bu program AMD Ryzen (ve deneysel olarak Intel) islemciler icin. Islemciniz taninamadi.",
        "experimental": "NOT: Bu model henuz yeterince test edilmedi, sonuc DENEYSELDIR.",
        "old_ryzen": "NOT: AMD'nin SDK'si Ryzen 1000/2000 serisini desteklemiyor olabilir. Yine de deniyoruz.",
        "intel_exp": "NOT: Intel destegi DENEYSELDIR. Olcum HWiNFO ile yapilir ve yalnizca P-cekirdekleri kapsar.",
        "laptop_warn": "UYARI: Dizustu bilgisayar algilandi. Uretici guc ve voltaj sinirlarini kendisi belirler; sonuclar masaustu islemcilerle karsilastirilamaz. Olcum sirasinda fisi takili tutun.",
        "intel_no_topo": "Cekirdek yapisi (P/E) okunamadi; tum cekirdekler P sayilarak devam ediliyor.",
        "q_intel_ayar": "BIOS guc ayari (ornek: Intel Default Settings / ASUS Performance / bilmiyorum): ",
        "q_sp": "ASUS BIOS'ta 'Silicon Prediction' (SP) degerleri varsa yazin (P, E, toplam); yoksa bos birakin: ",
        "res_intel_note": "NOT (Intel, deneysel): Puanlar yalnizca bu islemcinin P-cekirdeklerini birbiriyle kiyaslar; E-cekirdekler olculmedi.",
        "intel_1314": "13./14. nesil islemcilerde Intel'in 0x12B mikrokod guncellemesini iceren BIOS'u kurdugunuzdan emin olun.",
        "temp1": "UYARI: Program gecici bir klasorden calisiyor (ZIP icinden acilmis olabilir).",
        "temp2": "       Sonuclar Masaustu\\SiliconLottery_sonuclar klasorune kaydedilecek.",
        "temp3": "       Bir dahaki sefere .exe'yi ZIP'ten cikarip Masaustune kopyalayin.",
        "sdk_missing": "AMD Ryzen Master Monitoring SDK kurulu degil (ya da farkli bir yere kurulmus).",
        "sdk_steps": ("Kurulum (bir kez, yaklasik 3 dakika):\n"
                      "  1) Acilan AMD sayfasindan SDK'yi indirin.\n"
                      "  2) Indirilen dosyaya SAG TIK > 'Yonetici olarak calistir'.\n"
                      "     ('Access Denied' hatasi alirsaniz yonetici olarak calistirmadiniz demektir.)\n"
                      "  3) AMD'nin lisansini okuyup kabul edin ve kurulumu bitirin.\n"
                      "  (Kurulum yeniden baslatma isterse bilgisayari yeniden baslatip bu programi tekrar acin.)"),
        "sdk_open_failed": "  Sayfa acilamadi, tarayicidan su adrese gidin: {url}",
        "sdk_enter": "Kurulum bitince Enter'a basin (vazgecmek icin q yazip Enter): ",
        "sdk_giveup": "SDK olmadan olcum yapilamaz. Kurulumdan sonra programi tekrar acin.",
        "sdk_alt": ("Alternatif (daha az hassas): HWiNFO kurulu ise onu acin; Sensors penceresinin altindaki Ayarlar > 'Ana ayarlar' >\n"
                    "'Paylasilan Bellek Destegi'ni isaretleyin, Sensors penceresi acik kalsin ve bu programi '--backend hwinfo' ile calistirin."),
        "hw_use": "AMD SDK bulunamadi; HWiNFO (Paylasilan Bellek acik) calisiyor, olcum onunla yapilacak (AMD SDK'dan daha az hassas).",
        "hw_missing": "HWiNFO'ya baglanilamadi.",
        "hw_steps": ("  1) HWiNFO'yu yonetici olarak acin: baslangic penceresinde 'Sensors-only' kutusunu isaretleyip Run'a basin.\n"
                     "  2) Acilan Sensors penceresinin altindaki Ayarlar (disli simgeli) dugmesine basin; 'Sensor Ayarlari' penceresi acilir.\n"
                     "  3) Bu pencerenin altindaki 'Ana ayarlar' dugmesine basin.\n"
                     "  4) 'Genel / Kullanici Arayuzu' sekmesinde 'Paylasilan Bellek Destegi [12 SAAT LIMITI]' kutusunu isaretleyip Tamam'a basin\n"
                     "     (ucretsiz surumde 12 saat sonra kapanir; gerekirse yeniden isaretleyin). Sensor Ayarlari penceresinde de Tamam'a basin.\n"
                     "  5) Sensors penceresi acik kalsin (kapatmayin; kucultebilirsiniz).\n"
                     "  6) Yoklama suresini 1000 ms veya daha kucuk yapin (Sensor Ayarlari > Genel > Yoklama Suresi > Kuresel)."),
        "hw_enter": "Hazir olunca Enter'a basin (vazgecmek icin q yazip Enter): ",
        "hw_giveup": "HWiNFO olmadan bu yontemle olcum yapilamaz. Hazir olunca programi tekrar acin.",
        "hw_nosensor": "HWiNFO'da CPU voltaj/VID sensorleri bulunamadi; bu yontemle olcum yapilamaz.",
        "close_programs_hw": "Baslamadan once: oyun, tarayici, Discord, Ryzen Master gibi programlari kapatin (HWiNFO acik kalsin).",
        "res_source_hw": "Olcum kaynagi: HWiNFO (AMD SDK'dan daha gurultulu; ince farklar guvenilir degildir).",
        "hw_low_hint": "Daha kesin sonuc icin AMD Ryzen Master Monitoring SDK'yi kurup programi yeniden calistirin.",
        "duration": "Olcum yaklasik {m:.0f} dakika surecek.",
        "close_programs": "Baslamadan once: oyun, tarayici, Discord, Ryzen Master, HWiNFO gibi programlari kapatin.",
        "dont_touch": "Olcum sirasinda bilgisayara dokunmayin.",
        "q_head": "Kisa sorular (bilmiyorsaniz Enter'a basin):",
        "q_nick": "  Takma adiniz (istege bagli; GERCEK ADINIZI YAZMAYIN): ",
        "q_co": "  BIOS'ta Curve Optimizer ayari var mi? (ornek: hepsi -20 / kapali): ",
        "q_co_core": "  Cekirdek basina CO degerleri, cekirdek 0'dan baslayarak, virgullu (ornek: -15,-20,-15,-10,-20,-20; bilmiyorsaniz Enter): ",
        "q_pbo": "  PBO durumu (Acik / Kapali / Auto): ",
        "ready": "Hazirsaniz Enter'a basin, olcum baslayacak...",
        "p_start": "Olcum baslatiliyor...",
        "p_idle": "Bosta referans olcumu... bilgisayara dokunmayin.",
        "p_core": "[{i}/{n}] Cekirdek {k} olculuyor...",
        "p_recheck": "Cekirdek {k} yeniden olculuyor (guvenilirlik icin)...",
        "p_finish": "Olcum bitti, sonuclar hesaplaniyor...",
        "us1": "AMD'nin olcum programi baslar baslamaz kapandi.",
        "us2": "Yonetici izni var; bu islemci AMD SDK tarafindan desteklenmiyor olabilir",
        "us3": "(ozellikle eski Ryzen 1000/2000 serisi) ya da AMD surucusu yuklenemedi.",
        "us4": "Olcum alinamadi. Bu bilgi bizim icin de degerli, isterseniz gonderebilirsiniz.",
        "res_title": "SONUCUNUZ",
        "res_head": " Cekirdek  Puan     Voltaj     Ortancaya gore",
        "res_legend": " [#####] = en iyi ... [#....] = en zayif (yalnizca bu islemcinin kendi cekirdekleri arasinda)",
        "res_nodata": "Yeterli veri toplanamadi; sonuc guvenilir degil.",
        "res_best": "En iyi cekirdekler: {best}",
        "res_worst": "En zayif cekirdek: {worst}",
        "rel_high": "Guvenilirlik: YUKSEK - cekirdekler arasi fark olcum gurultusunden belirgin buyuk.",
        "rel_med": "Guvenilirlik: ORTA - fark kucuk; en iyi/en zayif cekirdekleri ayirt edebildik, ortadakiler birbirine cok yakin.",
        "rel_low": "Guvenilirlik: DUSUK - fark olcum gurultusune cok yakin; siralamaya guvenmeyin.",
        "res_win_ok": "Windows'un kendi cekirdek siralamasi da bununla uyumlu.",
        "res_win_part": "Windows'un kendi cekirdek siralamasi kismen uyumlu.",
        "res_note": "Not: Bu puanlar baska islemcilerle degil, yalnizca bu islemcinin cekirdeklerini birbiriyle kiyaslar.",
        "idle_warn1": "UYARI: Olcum basinda sistem tam bostaki gibi gorunmuyor (tepe voltaj {v:.2f} V).",
        "idle_warn2": "       Arka planda calisan bir program sonucu bozmus olabilir; mumkunse tekrar deneyin.",
        "c_saved": "Sonuc dosyasi kaydedildi: {p}",
        "c_save_fail": "Sonuc dosyasi yazilamadi: {e}",
        "c_intro": "Sonucu gelistirme icin bize gonderebilirsiniz (isteginize bagli). Gonderilecekler:",
        "c_sends": ("  - islemci, anakart ve BIOS adi, RAM miktari/turu/hizi, Curve Optimizer ve PBO cevabiniz, takma adiniz,\n"
                    "  - cekirdek basina voltaj/frekans olcumleri, Windows cekirdek sinifi, program surumu,\n"
                    "  - rastgele bir gonderim kodu ve bu kurulumun rastgele kimligi (ayni bilgisayardan gelen olcumleri\n"
                    "    birbirine baglar; sonuc klasorundeki kurulum_id.txt dosyasini silerseniz yenilenir)."),
        "c_not": "  ISIM, SERI NUMARASI, KULLANICI ADI ve BILGISAYAR ADI GONDERILMEZ.",
        "c_ip": "  (Baglanti sirasinda internet adresiniz teknik olarak karsi sunucuya gorunur.)",
        "c_use": "  Veriler yalnizca cekirdek kalitesi arastirmasi icin kullanilir; toplu istatistik olarak paylasilabilir.",
        "c_prompt": "Gonderilsin mi? (E/H): ",
        "c_sending": "Gonderiliyor...",
        "c_sent": "Gonderildi. Gonderim kodunuz: {id}",
        "c_pct": "Topluluk yuzdeligi: {g} grubundaki {n} cipin %{p}'inden daha dusuk voltajla calisiyorsunuz.",
        "c_pct_wait": "Grubunuzda su an {n} cip var; yuzdelik {e} farkli cip olunca gosterilir.",
        "c_fail": "Hicbir aliciya gonderilemedi (internet ya da erisim engeli olabilir).",
        "c_not_sent": "Gonderilmedi.",
        "c_manual": "Isterseniz su dosyayi bize kendiniz yollayin: {p}",
        "c_delete": "Verinizin silinmesini isterseniz su gonderim kodunu bize bildirin: {id}  (iletisim: {c})",
        "err_ok": "Gonderildi.",
        "err_bad_reply": "Alici beklenen yaniti vermedi.",
        "err_http": "Sunucu hatasi (kod {d}).",
        "err_conn": "Baglanti kurulamadi: {d}",
        "unexpected": "BEKLENMEYEN HATA: {e}",
        "exit": "Cikmak icin Enter'a basin...",
        "lang_prompt": "Language / Dil  [1] English  [2] Turkce  (Enter = {d}): ",
    },
    "en": {
        "banner1": " SILICON LOTTERY v{v}  -  per-core CPU quality check",
        "banner2": " Read-only: it changes no settings and cannot harm your hardware.",
        "only_windows": "This program is for Windows only.",
        "need_admin": "Administrator permission is needed; a Windows prompt will appear...",
        "admin_failed": "ERROR: Could not restart as administrator. Right-click the program > 'Run as administrator'.",
        "cpu": "Processor: {cpu}",
        "not_ryzen": "This program works with AMD Ryzen (and, experimentally, Intel) processors. Your processor was not recognised.",
        "experimental": "NOTE: This model has not been tested enough yet, so the result is EXPERIMENTAL.",
        "old_ryzen": "NOTE: AMD's SDK may not support the Ryzen 1000/2000 series. We will try anyway.",
        "intel_exp": "NOTE: Intel support is EXPERIMENTAL. The measurement uses HWiNFO and covers P-cores only.",
        "laptop_warn": "WARNING: A laptop was detected. The manufacturer sets power and voltage limits, so results cannot be compared with desktop processors. Keep the charger plugged in during the measurement.",
        "intel_no_topo": "Could not read the core layout (P/E); continuing with all cores treated as P-cores.",
        "q_intel_ayar": "BIOS power setting (e.g. Intel Default Settings / ASUS Performance / don't know): ",
        "q_sp": "If your ASUS BIOS shows 'Silicon Prediction' (SP), enter the values (P, E, total); otherwise leave empty: ",
        "res_intel_note": "NOTE (Intel, experimental): Ratings only compare the P-cores of THIS processor with each other; E-cores were not measured.",
        "intel_1314": "On 13th/14th gen processors, make sure you installed a BIOS that includes Intel's 0x12B microcode update.",
        "temp1": "WARNING: The program is running from a temporary folder (probably straight from a ZIP).",
        "temp2": "         Results will be saved to Desktop\\SiliconLottery_sonuclar.",
        "temp3": "         Next time, extract the .exe from the ZIP and copy it to your Desktop first.",
        "sdk_missing": "The AMD Ryzen Master Monitoring SDK is not installed (or is in a different folder).",
        "sdk_steps": ("Install it once (about 3 minutes):\n"
                      "  1) Download the SDK from the AMD page that is opening.\n"
                      "  2) Right-click the downloaded file > 'Run as administrator'.\n"
                      "     (An 'Access Denied' error means it was not started as administrator.)\n"
                      "  3) Read and accept AMD's licence, then finish the installation.\n"
                      "  (If it asks for a restart, restart the PC and open this program again.)"),
        "sdk_open_failed": "  The page could not be opened; please go to: {url}",
        "sdk_enter": "Press Enter when the installation is finished (type q + Enter to quit): ",
        "sdk_giveup": "The measurement is not possible without the SDK. Open this program again after installing it.",
        "sdk_alt": ("Alternative (less precise): if HWiNFO is installed, open it, press Settings (gear) at the bottom of the Sensors window > 'Main settings' >\n"
                    "tick 'Shared Memory Support', keep the Sensors window open and run this program with '--backend hwinfo'."),
        "hw_use": "The AMD SDK was not found; HWiNFO (Shared Memory enabled) is running, so it will be used (less precise than the AMD SDK).",
        "hw_missing": "Could not connect to HWiNFO.",
        "hw_steps": ("  1) Start HWiNFO as administrator: in the start window tick 'Sensors-only' and press Run.\n"
                     "  2) Press the Settings (gear icon) button at the bottom of the Sensors window; the 'Sensor Settings' window opens.\n"
                     "  3) Press the 'Main settings' button at the bottom of that window.\n"
                     "  4) On the 'General / User Interface' tab tick 'Shared Memory Support [12 HOUR LIMIT]' and press OK\n"
                     "     (the free version switches it off after 12 hours; tick it again if needed). Press OK in the Sensor Settings window too.\n"
                     "  5) Keep the Sensors window open (do not close it; you may minimize it).\n"
                     "  6) Set the polling period to 1000 ms or lower (Sensor Settings > General > Polling Period > Global)."),
        "hw_enter": "Press Enter when ready (type q + Enter to quit): ",
        "hw_giveup": "This method cannot measure without HWiNFO. Open this program again when it is ready.",
        "hw_nosensor": "No CPU voltage/VID sensors were found in HWiNFO; this method cannot measure.",
        "close_programs_hw": "Before you start: close games, browsers, Discord, Ryzen Master and similar programs (keep HWiNFO open).",
        "res_source_hw": "Measured with: HWiNFO (noisier than the AMD SDK; small differences are not reliable).",
        "hw_low_hint": "For a more precise result, install the AMD Ryzen Master Monitoring SDK and run the program again.",
        "duration": "The measurement takes about {m:.0f} minutes.",
        "close_programs": "Before you start: close games, browsers, Discord, Ryzen Master, HWiNFO and similar programs.",
        "dont_touch": "Do not touch the computer during the measurement.",
        "q_head": "Quick questions (press Enter if you don't know):",
        "q_nick": "  Nickname (optional; DO NOT USE YOUR REAL NAME): ",
        "q_co": "  Is a Curve Optimizer value set in BIOS? (e.g. all -20 / off): ",
        "q_co_core": "  Per-core CO values, starting at core 0, comma-separated (e.g. -15,-20,-15,-10,-20,-20; press Enter if unknown): ",
        "q_pbo": "  PBO setting (On / Off / Auto): ",
        "ready": "Press Enter when you are ready; the measurement will start...",
        "p_start": "Starting the measurement...",
        "p_idle": "Idle reference measurement... do not touch the computer.",
        "p_core": "[{i}/{n}] Testing core {k}...",
        "p_recheck": "Re-testing core {k} (for reliability)...",
        "p_finish": "Measurement finished, calculating results...",
        "us1": "AMD's measurement program closed immediately.",
        "us2": "You are running as administrator, so this processor may not be supported by the AMD SDK",
        "us3": "(especially older Ryzen 1000/2000 series), or the AMD driver could not be loaded.",
        "us4": "No measurement was possible. This information is useful to us too; you may send it.",
        "res_title": "YOUR RESULT",
        "res_head": " Core      Rating   Voltage    vs. median",
        "res_legend": " [#####] = best ... [#....] = weakest (only among the cores of this processor)",
        "res_nodata": "Not enough data was collected; the result is not reliable.",
        "res_best": "Best cores: {best}",
        "res_worst": "Weakest core: {worst}",
        "rel_high": "Reliability: HIGH - the difference between cores is clearly larger than the measurement noise.",
        "rel_med": "Reliability: MEDIUM - small differences; the best and weakest cores are identifiable, the middle ones are very close.",
        "rel_low": "Reliability: LOW - the differences are close to the measurement noise; do not trust the ranking.",
        "res_win_ok": "Windows' own core ranking agrees with this result.",
        "res_win_part": "Windows' own core ranking partly agrees with this result.",
        "res_note": "Note: ratings compare the cores of THIS processor with each other, not with other processors.",
        "idle_warn1": "WARNING: The system did not look fully idle at the start (peak voltage {v:.2f} V).",
        "idle_warn2": "         A background program may have disturbed the result; repeat the test if you can.",
        "c_saved": "Result file saved: {p}",
        "c_save_fail": "Could not write the result file: {e}",
        "c_intro": "You can send the result to help our research (entirely optional). What is sent:",
        "c_sends": ("  - processor, motherboard and BIOS name, RAM size/type/speed, your Curve Optimizer and PBO answers, your nickname,\n"
                    "  - per-core voltage/frequency measurements, Windows core class, program version,\n"
                    "  - a random submission ID and a random ID of this installation (it links measurements from the same\n"
                    "    computer; it is renewed if you delete kurulum_id.txt in the results folder)."),
        "c_not": "  Your NAME, SERIAL NUMBERS, USER NAME and COMPUTER NAME are NOT sent.",
        "c_ip": "  (While connecting, your internet address is technically visible to the receiving server.)",
        "c_use": "  The data is used only to study core quality; aggregated statistics may be published.",
        "c_prompt": "Send it? (Y/N): ",
        "c_sending": "Sending...",
        "c_sent": "Sent. Your submission ID: {id}",
        "c_pct": "Community percentile: your chip runs at lower voltage than {p}% of the {n} chips in {g}.",
        "c_pct_wait": "Your group has {n} chips so far; the percentile appears once there are {e} different chips.",
        "c_fail": "Could not send to any recipient (no internet or access is blocked).",
        "c_not_sent": "Not sent.",
        "c_manual": "If you like, send this file to us yourself: {p}",
        "c_delete": "To have your data deleted, tell us this submission ID: {id}  (contact: {c})",
        "err_ok": "Sent.",
        "err_bad_reply": "The receiver did not give the expected reply.",
        "err_http": "Server error (code {d}).",
        "err_conn": "Could not connect: {d}",
        "unexpected": "UNEXPECTED ERROR: {e}",
        "exit": "Press Enter to exit...",
        "lang_prompt": "Language / Dil  [1] English  [2] Turkce  (Enter = {d}): ",
    },
}


def t(anahtar, **a):
    s = M.get(DIL, M["en"]).get(anahtar) or M["en"][anahtar]
    return s.format(**a) if a else s


def hwinfo_durumu():
    """HWiNFO bu bilgisayarda kurulu mu? -> {'kurulu': bool, 'yol': str|None, 'sm': True/False/None}
    sm = 'Paylasilan Bellek Destegi' ayari (HWiNFO .INI dosyasindan; okunamazsa None)."""
    out = {"kurulu": False, "yol": None, "sm": None}
    try:
        adaylar = []
        for ev in (os.environ.get("ProgramFiles"), os.environ.get("ProgramFiles(x86)"), r"C:\Program Files", r"C:\Program Files (x86)"):
            if ev:
                for ad in ("HWiNFO64", "HWiNFO32", "HWiNFO"):
                    for exe in ("HWiNFO64.exe", "HWiNFO32.exe"):
                        adaylar.append(os.path.join(ev, ad, exe))
        try:
            import winreg
            for kok in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
                for anahtar in (r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall",
                                r"SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall"):
                    try:
                        with winreg.OpenKey(kok, anahtar) as k:
                            for i in range(winreg.QueryInfoKey(k)[0]):
                                try:
                                    with winreg.OpenKey(k, winreg.EnumKey(k, i)) as alt:
                                        ad = winreg.QueryValueEx(alt, "DisplayName")[0]
                                        if "hwinfo" in str(ad).lower():
                                            try:
                                                yer = winreg.QueryValueEx(alt, "InstallLocation")[0]
                                            except OSError:
                                                yer = ""
                                            if yer:
                                                for exe in ("HWiNFO64.exe", "HWiNFO32.exe"):
                                                    adaylar.insert(0, os.path.join(yer, exe))
                                            else:
                                                out["kurulu"] = True
                                except OSError:
                                    pass
                    except OSError:
                        pass
        except ImportError:
            pass
        for yol in adaylar:
            if os.path.isfile(yol):
                out["kurulu"], out["yol"] = True, yol
                break
        if out["yol"]:
            klasor = os.path.dirname(out["yol"])
            for ini in ("HWiNFO64.INI", "HWiNFO32.INI"):
                f = os.path.join(klasor, ini)
                if os.path.isfile(f):
                    try:
                        for satir in open(f, encoding="utf-8", errors="ignore"):
                            m = re.match(r"\s*SensorsSM\s*=\s*(\d)", satir, re.I)
                            if m:
                                out["sm"] = m.group(1) == "1"
                    except OSError:
                        pass
                    break
    except Exception:
        pass
    return out


def dil_tahmin():
    """Windows arayuz dili Turkce ise 'tr', degilse 'en'."""
    try:
        lid = ctypes.windll.kernel32.GetUserDefaultUILanguage()
        return "tr" if (lid & 0x3FF) == 0x1F else "en"
    except Exception:
        return "en"


def arguman_degeri(ad):
    if ad in sys.argv:
        i = sys.argv.index(ad)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return None


# ----------------------------------------------------------------------
# Yardimcilar
# ----------------------------------------------------------------------
def temel_klasor():
    """.exe ise exe'nin yanindaki klasor, degilse script klasoru."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def masaustu_yolu():
    """Gercek Masaustu klasoru (OneDrive yonlendirmesi dahil)."""
    try:
        tampon = ctypes.create_unicode_buffer(260)
        if ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, tampon) == 0 and tampon.value:
            return tampon.value
    except Exception:
        pass
    for p in (os.path.join(os.path.expanduser("~"), "Desktop"), os.path.expanduser("~")):
        if os.path.isdir(p):
            return p
    return temel_klasor()


def gecici_klasorde_mi(yol):
    """Program ZIP/tarayici icinden (gecici klasorden) mi calisiyor?"""
    y = os.path.abspath(yol).lower()
    for ad in ("TEMP", "TMP"):
        tmp = os.environ.get(ad, "")
        if tmp and y.startswith(os.path.abspath(tmp).lower()):
            return True
    return "\\appdata\\local\\temp" in y or "scoped_dir" in y


def intel_mi(cpu):
    return "intel" in (cpu or "").lower()


def intel_ailesi(cpu):
    """'gen13', 'gen14', 'ultra_2xx' gibi kaba aile etiketi (taninamazsa None)."""
    m = re.search(r"Ultra\s+[3579]\s+(\d)\d{2}", cpu or "")
    if m:
        return "ultra_%sxx" % m.group(1)
    m = re.search(r"i[3579]-(\d{1,2})\d{3}", cpu or "")
    if m:
        return "gen%s" % m.group(1)
    return None


def intel_1314_mu(cpu):
    return intel_ailesi(cpu) in ("gen13", "gen14")


def mikrokod_ham():
    """Windows kayit defterindeki 'Update Revision' (ham onaltilik). Okunamazsa None. Yorumlama sonra,
    gercek verilerle yapilacak (hangi baytlar mikrokod surumu oldugu dogrulanmadi)."""
    if os.name != "nt":
        return None
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            v, _ = winreg.QueryValueEx(k, "Update Revision")
        return v.hex() if isinstance(v, (bytes, bytearray)) else str(v)
    except Exception:
        return None


def sp_sayilari(metin):
    """Serbest metindeki sayilar (ASUS SP degerleri): '118 105 112' -> [118.0, 105.0, 112.0]."""
    return [float(x) for x in re.findall(r"\d+(?:[.,]\d+)?", (metin or "").replace(",", "."))][:6]


def eski_ryzen_mi(cpu):
    """Ryzen 1000/2000 serisi (SDK'nin desteklemeyebilecegi) gibi gorunuyor mu?"""
    return re.search(r"Ryzen\s+\d\s+(?:PRO\s+)?[12]\d{3}", cpu or "") is not None


def gecerli_adres(a):
    a = a.strip().lower()
    return a.startswith("https://") or a.startswith("http://127.0.0.1") or a.startswith("http://localhost")


def yukleme_adresleri():
    """UPLOAD_URL (virgulle ayrilmis) ya da upload_url.txt (her satir bir adres) -> sirali liste."""
    ham = []
    if UPLOAD_URL.strip():
        ham = UPLOAD_URL.split(",")
    else:
        adaylar = [os.path.join(temel_klasor(), "upload_url.txt")]
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            adaylar.append(os.path.join(meipass, "upload_url.txt"))
        for p in adaylar:
            try:
                with open(p, encoding="utf-8") as f:
                    ham = f.read().splitlines()
                break
            except OSError:
                continue
    adresler = []
    for a in ham:
        a = a.strip()
        if a and gecerli_adres(a) and a not in adresler:
            adresler.append(a)
    return adresler


def co_kapali_mi(metin):
    """Curve Optimizer cevabi 'yok/bilmiyorum' anlaminda mi? (o zaman kernel basi soru sorulmaz)"""
    m = (metin or "").strip().lower()
    return m in ("", "0", "off", "kapali", "kapalı", "yok", "hayir", "hayır", "no",
                 "bilmiyorum", "i dont know", "i don't know", "unknown", "?", "auto")


def co_degerleri_coz(metin, n):
    """'-15,-20,-15,-10,-20,-20' -> [-15,...] ; sayi adedi n degilse veya aralik disiysa None."""
    sayilar = re.findall(r"[+-]?\d+", metin or "")
    if len(sayilar) != n:
        return None
    degerler = [int(s) for s in sayilar]
    if any(v < -60 or v > 60 for v in degerler):
        return None
    return degerler


def sor(metin, varsayilan=""):
    try:
        cevap = input(metin).strip()
    except EOFError:
        cevap = ""
    return cevap if cevap else varsayilan


def yonetici_olarak_yeniden_baslat():
    """Windows izin penceresi acar; basarili baslatildiysa True."""
    try:
        exe = sys.executable
        if getattr(sys, "frozen", False):
            argumanlar = sys.argv[1:]
        else:
            argumanlar = [os.path.abspath(__file__)] + sys.argv[1:]
        params = " ".join('"%s"' % a for a in argumanlar)
        rc = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
        return rc > 32
    except Exception:
        return False


def sdk_hazirla(exe_yolu):
    """SDK yoksa kullaniciyi yonlendirir. Hazirsa True."""
    for _ in range(3):
        if os.path.isfile(exe_yolu):
            return True
        print()
        print(t("sdk_missing"))
        print(t("sdk_steps"))
        print(t("sdk_alt"))
        try:
            webbrowser.open(AMD_SDK_SAYFASI)
        except Exception:
            print(t("sdk_open_failed", url=AMD_SDK_SAYFASI))
        cevap = sor(t("sdk_enter"))
        if cevap.lower() == "q":
            return False
    return os.path.isfile(exe_yolu)


# ----------------------------------------------------------------------
# Sonuc ekrani
# ----------------------------------------------------------------------
def guvenilirlik(sonuc):
    """'high' / 'med' / 'low' (esikler kaba tahmindir)."""
    yayilim = sonuc.get("voltaj_yayilimi_mV")
    oran = sonuc.get("voltaj_orani")
    if sonuc.get("intel"):
        # Intel: kendi cekirdeginin VID'i; esikler tahmindir (dogrulanmadi)
        if yayilim is None or oran is None or oran < 3 or yayilim < 15:
            return "low"
        return "high" if (yayilim >= 50 and oran >= 4) else "med"
    if sonuc.get("olcum_kaynagi") == "hwinfo":
        # HWiNFO'nun tur arasi gurultusu ~20 mV (SDK ~3 mV): daha siki esikler (kaba tahmin)
        if yayilim is None or oran is None or oran < 3 or yayilim < 40:
            return "low"
        return "high" if (yayilim >= 100 and oran >= 4) else "med"
    if yayilim is None or oran is None or oran < 3 or yayilim < 5:
        return "low"
    if yayilim < 25:
        return "med"
    return "high"


def ortanca(liste):
    s = sorted(liste)
    n = len(s)
    return s[n // 2] if n % 2 else (s[n // 2 - 1] + s[n // 2]) / 2.0


def liste_metni(ks):
    return ", ".join(str(k) for k in ks)


def sonuc_ekrani(sonuc, uyarilar, bosta_tepe):
    cek = [c for c in sonuc.get("cekirdekler", []) if c.get("peakv") is not None]
    print()
    print("=" * 70)
    print(" " + t("res_title"))
    print("=" * 70)
    if len(cek) < 2:
        print(t("res_nodata"))
        return
    vs = [c["peakv"] for c in cek]
    med, vmin, vmax = ortanca(vs), min(vs), max(vs)
    print(t("res_head"))
    for c in sorted(cek, key=lambda c: c["peakv"]):
        puan = 5 if vmax == vmin else 5 - int(round(4.0 * (c["peakv"] - vmin) / (vmax - vmin)))
        cubuk = "#" * puan + "." * (5 - puan)
        fark_mv = int(round((c["peakv"] - med) * 1000.0))
        print(" %-9s [%s]   %.3f V   %+4d mV" % (c["k"], cubuk, c["peakv"], fark_mv))
    print(t("res_legend"))
    sirali = [c["k"] for c in sorted(cek, key=lambda c: c["peakv"])]
    print()
    print(t("res_best", best=liste_metni(sirali[:2])))
    print(t("res_worst", worst=sirali[-1]))
    if sonuc.get("olcum_kaynagi") == "hwinfo":
        print(t("res_source_hw"))
    print(t("rel_" + guvenilirlik(sonuc)))
    if sonuc.get("olcum_kaynagi") == "hwinfo" and guvenilirlik(sonuc) == "low":
        print(t("hw_low_hint"))
    rho = sonuc.get("windows_uyum_rho")
    if rho is not None:
        if rho >= 0.9:
            print(t("res_win_ok"))
        elif rho >= 0.6:
            print(t("res_win_part"))
    if "bosta_referans_yuksek" in uyarilar and bosta_tepe is not None:
        print()
        print(t("idle_warn1", v=bosta_tepe))
        print(t("idle_warn2"))
    print()
    print(t("res_note"))
    if sonuc.get("intel"):
        print(t("res_intel_note"))
        if sonuc.get("intel_1314"):
            print(t("intel_1314"))


# ----------------------------------------------------------------------
# Cekirdek modulunun (Turkce, ayrintili) ciktisini sadelestiren filtre
# ----------------------------------------------------------------------
class Ilerleme(object):
    """Cekirdek modulunun yazdiklarini yakalar; yalnizca ilerleme satirlarini secili dilde gosterir.
    Tam (ayrintili) metin text() ile alinir ve dosyaya kaydedilir."""
    RE_TUR = re.compile(r"^Tur (\d+): cekirdek (\d+) ")
    RE_YENIDEN = re.compile(r"^Yeniden olcum: cekirdek (\d+) ")

    def __init__(self, stream, toplam, ayrintili=False):
        self.stream = stream
        self.toplam = toplam
        self.ayrintili = ayrintili
        self.parts = []
        self.buf = ""
        self.sayac = 0

    def write(self, s):
        self.parts.append(s)
        if self.ayrintili:
            self.stream.write(s)
            return
        self.buf += s
        while "\n" in self.buf:
            satir, self.buf = self.buf.split("\n", 1)
            self._satir(satir.rstrip("\r"))

    def _yaz(self, metin):
        self.stream.write(metin + "\n")
        self.stream.flush()

    def _satir(self, satir):
        m = self.RE_TUR.match(satir)
        if m:
            self.sayac += 1
            self._yaz(t("p_core", i=self.sayac, n=self.toplam, k=m.group(2)))
            return
        m = self.RE_YENIDEN.match(satir)
        if m:
            self._yaz(t("p_recheck", k=m.group(1)))
        elif satir.startswith("AMD gunluk programi baslatiliyor"):
            self._yaz(t("p_start"))
        elif satir.startswith("Bosta referans olcumu"):
            self._yaz(t("p_idle"))
        elif satir.startswith("Yuk bitti"):
            self._yaz(t("p_finish"))

    def flush(self):
        self.stream.flush()

    def text(self):
        return "".join(self.parts)


# ----------------------------------------------------------------------
# Gonderim
# ----------------------------------------------------------------------
def multipart_govde(alanlar, dosya_adi, dosya_bayt):
    sinir = "----silikonpiyango" + uuid.uuid4().hex
    parcalar = []
    for ad, deger in alanlar.items():
        parcalar.append(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                         % (sinir, ad, deger)).encode("utf-8"))
    parcalar.append(("--%s\r\nContent-Disposition: form-data; name=\"files[0]\"; filename=\"%s\"\r\n"
                     "Content-Type: application/json\r\n\r\n" % (sinir, dosya_adi)).encode("utf-8"))
    parcalar.append(dosya_bayt)
    parcalar.append(("\r\n--%s--\r\n" % sinir).encode("utf-8"))
    return sinir, b"".join(parcalar)


def discord_adresi_mi(adres):
    return "/api/webhooks/" in adres.lower()


def alici_etiketi(adres):
    a = adres.lower()
    if discord_adresi_mi(a):
        return "Discord"
    if "script.google.com" in a or "script.googleusercontent.com" in a:
        return "Google"
    return "Server"


def hata_metni(kod, ayrinti=""):
    return t("err_" + kod, d=ayrinti)


def yukle_discord(adres, yuk, ozet_metni):
    """Discord webhook bicimi: ozet metin + json dosyasi. (ok, kod, ayrinti) dondurur."""
    dosya_bayt = json.dumps(yuk, ensure_ascii=False, indent=1, default=str).encode("utf-8")
    alanlar = {"payload_json": json.dumps({"content": ozet_metni[:1900]}, ensure_ascii=False)}
    sinir, govde = multipart_govde(alanlar, "sonuc.json", dosya_bayt)
    istek = urllib.request.Request(
        adres, data=govde, method="POST",
        headers={"Content-Type": "multipart/form-data; boundary=" + sinir,
                 "User-Agent": "SilikonPiyango/" + PROGRAM_SURUMU})
    try:
        with urllib.request.urlopen(istek, timeout=UPLOAD_ZAMAN_ASIMI) as yanit:
            kod = yanit.getcode()
        if 200 <= kod < 300:
            return True, "ok", ""
        return False, "http", kod
    except urllib.error.HTTPError as e:
        return False, "http", e.code
    except (urllib.error.URLError, OSError) as e:
        return False, "conn", e


SON_YUZDELIK = None   # son basarili gonderimde alicinin dondurdugu {n, esik, yuzde, grup}; yoksa None


def _yuzdelik_oku(cevap):
    """Alici yanitindaki 'yuzdelik' bolumunu SON_YUZDELIK'e koyar (yoksa/bozuksa None). Gonderimin basarisini etkilemez."""
    global SON_YUZDELIK
    SON_YUZDELIK = None
    try:
        y = json.loads(cevap).get("yuzdelik")
        if isinstance(y, dict) and y.get("uygun") and isinstance(y.get("n"), int) and isinstance(y.get("esik"), int):
            if y.get("yuzde") is not None and not isinstance(y.get("yuzde"), (int, float)):
                return
            d = y.get("dagilim")
            if d is not None:
                s, b = (d.get("sutun"), d.get("benim")) if isinstance(d, dict) else (None, None)
                gecerli = (isinstance(s, list) and 1 <= len(s) <= 40 and isinstance(b, int) and 0 <= b < len(s)
                           and all(isinstance(x, int) and not isinstance(x, bool) and x >= 0 for x in s))
                if not gecerli:
                    y = dict(y)
                    y.pop("dagilim", None)       # bozuk dagilim: yuzdelik yine gosterilir, grafik cizilmez
            SON_YUZDELIK = y
    except Exception:
        SON_YUZDELIK = None


def yukle_json(adres, yuk):
    """Google Apps Script bicimi: duz JSON govde; yanitta {"ok":true} beklenir."""
    govde = json.dumps(yuk, ensure_ascii=False, default=str).encode("utf-8")
    istek = urllib.request.Request(
        adres, data=govde, method="POST",
        headers={"Content-Type": "text/plain; charset=utf-8",
                 "User-Agent": "SilikonPiyango/" + PROGRAM_SURUMU})
    try:
        with urllib.request.urlopen(istek, timeout=UPLOAD_ZAMAN_ASIMI) as yanit:
            kod = yanit.getcode()
            cevap = yanit.read(4000).decode("utf-8", "replace")
        if 200 <= kod < 300 and '"ok":true' in cevap.replace(" ", ""):
            _yuzdelik_oku(cevap)
            return True, "ok", ""
        if 200 <= kod < 300:
            return False, "bad_reply", ""
        return False, "http", kod
    except urllib.error.HTTPError as e:
        return False, "http", e.code
    except (urllib.error.URLError, OSError) as e:
        return False, "conn", e


def yukle(adres, yuk, ozet_metni):
    if discord_adresi_mi(adres):
        return yukle_discord(adres, yuk, ozet_metni)
    return yukle_json(adres, yuk)


def yukle_hepsi(adresler, yuk, ozet_metni):
    """Alicilari sirayla dener; ilk basarida durur. (True/False, son mesaj) dondurur."""
    son = ""
    for adres in adresler:
        etiket = alici_etiketi(adres)
        ok, kod, ayrinti = yukle(adres, yuk, ozet_metni)
        son = "%s: %s" % (etiket, hata_metni(kod, ayrinti))
        if ok:
            return True, son
        print("  " + son)
    return False, son


def ozet_satiri(sysinfo, sonuc, takma_ad, kaynak="sdk"):
    """Discord kanalinda gorecegimiz tek satirlik ozet (bizim icin, Turkce)."""
    if not sonuc:
        return "%s | %s | OLCUM ALINAMADI (%s) | v%s" % (
            takma_ad or "adsiz", sysinfo.get("cpu", "?"), kaynak.upper(), PROGRAM_SURUMU)
    if sonuc.get("olcum_kaynagi") == "hwinfo":
        kaynak = "hwinfo"
    ks = sorted([c for c in sonuc.get("cekirdekler", []) if c.get("peakv") is not None],
                key=lambda c: c["peakv"])
    en_iyi = ", ".join("c%d %.3fV" % (c["k"], c["peakv"]) for c in ks[:2])
    return ("%s | %s%s | en iyi: %s | yayilim %s mV | oran %s | v%s"
            % (takma_ad or "adsiz", sysinfo.get("cpu", "?"), " [HWiNFO]" if kaynak == "hwinfo" else "", en_iyi or "-",
               "-" if sonuc.get("voltaj_yayilimi_mV") is None else "%.0f" % sonuc["voltaj_yayilimi_mV"],
               "-" if sonuc.get("voltaj_orani") is None else "%.1f" % sonuc["voltaj_orani"],
               PROGRAM_SURUMU))


def masaustune_kopyala(json_yolu):
    """Sonuc dosyasinin bir kopyasini Masaustune koyar; yolu dondurur (olmazsa None)."""
    try:
        hedef = os.path.join(masaustu_yolu(), "SiliconLottery_" + os.path.basename(json_yolu))
        if os.path.abspath(hedef) != os.path.abspath(json_yolu):
            shutil.copy2(json_yolu, hedef)
        return hedef
    except Exception:
        return None


KURULUM_ID_DOSYASI = "kurulum_id.txt"


def kurulum_id_al(klasor):
    """Bu kurulumun rastgele kimligi (32 haneli on alti tabanli). Klasordeki kurulum_id.txt'ten okunur; yoksa ya da
    bozuksa uretilip yazilir. Dosya silinirse yeni kimlik olusur. Yazilamiyorsa '' doner (kimlik gonderilmez);
    hicbir durumda hata firlatmaz."""
    yol = os.path.join(klasor, KURULUM_ID_DOSYASI)
    try:
        with open(yol, "r", encoding="utf-8") as f:
            kid = f.read().strip().lower()
        if re.fullmatch(r"[0-9a-f]{32}", kid):
            return kid
    except (OSError, ValueError):
        pass
    try:
        kid = uuid.uuid4().hex
        os.makedirs(klasor, exist_ok=True)
        with open(yol, "w", encoding="utf-8") as f:
            f.write(kid + "\n")
        return kid
    except OSError:
        return ""


def kurulum_id_ekle(yuk, klasor):
    """Yuke 'kurulum_id' anahtarini ekler (kimlik alinamadiysa eklemez). Ayni yuku dondurur."""
    kid = kurulum_id_al(klasor)
    if kid:
        yuk["kurulum_id"] = kid
    return yuk


def kaydet_ve_gonder(yuk, logs_dir, ozet_metni):
    """Sonucu yerel kaydeder; onayla gonderir; basarisizlikta Masaustune kopya birakir."""
    global SON_YUZDELIK
    SON_YUZDELIK = None
    damga = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
    json_yolu = os.path.join(logs_dir, "sonuc_%s.json" % damga)
    try:
        os.makedirs(logs_dir, exist_ok=True)
        with open(json_yolu, "w", encoding="utf-8") as f:
            json.dump(yuk, f, ensure_ascii=False, indent=2, default=str)
        print(t("c_saved", p=json_yolu))
    except OSError as e:
        print(t("c_save_fail", e=e))
        json_yolu = None

    adresler = yukleme_adresleri()
    print()
    gonderildi = False
    if adresler:
        print(t("c_intro"))
        print(t("c_sends"))
        print(t("c_not"))
        print(t("c_ip"))
        print(t("c_use"))
        cevap = sor(t("c_prompt"), "h").lower()
        if cevap in ("e", "evet", "y", "yes"):
            print(t("c_sending"))
            ok, mesaj = yukle_hepsi(adresler, yuk, ozet_metni)
            gonderildi = ok
            if ok:
                print(t("c_sent", id=yuk.get("gonderim_id", "")))
                y = SON_YUZDELIK
                if y:
                    if y.get("yuzde") is not None:
                        print(t("c_pct", p=int(round(y["yuzde"])), n=y["n"], g=y.get("grup", "")))
                    else:
                        print(t("c_pct_wait", n=y["n"], e=y["esik"]))
                if ILETISIM:
                    print(t("c_delete", id=yuk.get("gonderim_id", ""), c=ILETISIM))
            else:
                print(t("c_fail"))
        else:
            print(t("c_not_sent"))
    if not gonderildi and json_yolu:
        kopya = masaustune_kopyala(json_yolu)
        print(t("c_manual", p=kopya or json_yolu))


# ----------------------------------------------------------------------
# HWiNFO ile olcum (AMD SDK yoksa ya da --backend hwinfo verilirse)
# ----------------------------------------------------------------------
def hwinfo_hazirla():
    """HWiNFO paylasilan bellegi hazir degilse kullaniciyi yonlendirir. Hazirsa True."""
    for _ in range(3):
        if hw.hazir_mi():
            return True
        print()
        print(t("hw_missing"))
        print(t("hw_steps"))
        if sor(t("hw_enter")).lower() == "q":
            return False
    return hw.hazir_mi()


def hwinfo_akisi(sysinfo, takma_ad, meta, n_phys, smt, logs_dir, intel=None):
    """Olcumu HWiNFO ile yapar, sonucu SDK ile ayni bicimde gosterir/kaydeder/gonderir."""
    try:
        sched = {} if intel else core.read_sched_classes()   # Intel'de SchedulingClass anlamli degil
    except Exception:
        sched = {}
    plan = intel["plan"] if intel else None

    def ilerleme(tip, sira, toplam, k):
        print(t("p_idle") if tip == "bosta" else t("p_core", i=sira, n=toplam, k=k))
        sys.stdout.flush()

    ornekler, olcumler, bosta, hatalar, son_hata = hw.olc(
        hw.windows_belleginden_oku, hw.yuk_calistir, n_phys, smt, ilerleme, plan)
    print(t("p_finish"))
    sonuc = hw.sonuc_olustur(hw.analiz(ornekler, olcumler, n_phys, bosta, None), n_phys, sched)
    if sonuc and intel:
        sonuc["intel"] = True
        sonuc["intel_1314"] = intel_1314_mu(sysinfo.get("cpu", ""))
        for c in sonuc["cekirdekler"]:
            c["tur"] = plan[c["k"]]["tur"]

    yuk = {
        "surum": 1, "program_surumu": PROGRAM_SURUMU, "olcum_kaynagi": "hwinfo",
        "gonderim_id": uuid.uuid4().hex,
        "tarih": datetime.now().isoformat(timespec="seconds"),
        "takma_ad": takma_ad,
        "sistem": sysinfo, "kosullar": meta,
        "fiziksel_cekirdek": n_phys, "smt": smt,
        "windows_cppc_sinifi": {str(k): v for k, v in (sched or {}).items()},
        "durum": "tamam" if sonuc else "hwinfo_olcum_yetersiz",
        "bosta_tepe_voltaj_V": None,   # HWiNFO'daki bosta TFN degeri SDK PeakV ile ayni anlamda degil
        "uyarilar": [] if sonuc else ["hwinfo_olcum_yetersiz"],
        "sonuc": sonuc,
        "hwinfo_okuma_hatasi": {"sayi": hatalar, "son": son_hata} if hatalar else None,
    }
    kurulum_id_ekle(yuk, logs_dir)
    if intel:
        etiketler = []
        try:   # HWiNFO'daki VID etiketleri (etiket adlari tahminimizi dogrulamak icin; kisisel bilgi icermez)
            etiketler = sorted({r["etiket"] for r in hw.bellek_coz(hw.windows_belleginden_oku())["okumalar"]
                                if r["tip"] == 2 and "vid" in r["etiket"].lower()})[:80]
        except Exception:
            pass
        yuk["intel"] = {
            "deneysel": True, "aile": intel_ailesi(sysinfo.get("cpu", "")),
            "p_cekirdek_olculen": n_phys, "e_cekirdek_olculen": 0,
            "topoloji_okundu": intel["topoloji_okundu"],
            "asus_sp_metin": intel["sp_metin"], "asus_sp_sayilar": sp_sayilari(intel["sp_metin"]),
            "hwinfo_vid_etiketleri": etiketler,
        }
    sonuc_ekrani(sonuc or {}, [], None)
    print()
    kaydet_ve_gonder(yuk, logs_dir, ozet_satiri(sysinfo, sonuc, takma_ad, "hwinfo"))


# ----------------------------------------------------------------------
# Uyku engeli
# ----------------------------------------------------------------------
ES_CONTINUOUS = 0x80000000
ES_SYSTEM_REQUIRED = 0x00000001
ES_DISPLAY_REQUIRED = 0x00000002


def uyku_engelle(ac=True, windll=None):
    """Olcum sirasinda bilgisayarin uykuya girmesini ve ekran koruyucunun/ekran kapanmasinin baslamasini engeller
    (yalniz Windows). SetThreadExecutionState'i cagiran is parcacigina baglidir; geri almak icin ayni parcacikta
    uyku_engelle(False) cagrilmalidir. Hicbir durumda hata firlatmaz; cagri yapildiysa True dondurur."""
    try:
        if windll is None:
            if os.name != "nt":
                return False
            windll = ctypes.windll
        bayrak = (ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED) if ac else ES_CONTINUOUS
        windll.kernel32.SetThreadExecutionState(ctypes.c_uint(bayrak))
        return True
    except Exception:
        return False


# ----------------------------------------------------------------------
# Ana akis
# ----------------------------------------------------------------------
def calistir():
    """Olcum akisi; calisirken uykuyu engeller, cikista (hata/durdurma dahil) geri alir."""
    uyku_engelle(True)
    try:
        return _calistir_ic()
    finally:
        uyku_engelle(False)


def _calistir_ic():
    global DIL, GUNLUK_KLASORU
    exe_yolu = core.DEFAULT_EXE
    DIL = arguman_degeri("--lang") if arguman_degeri("--lang") in M else dil_tahmin()
    ayrintili = "--ayrintili" in sys.argv
    if os.name != "nt":
        print(t("only_windows"))
        return
    if not core.is_admin():
        print(t("need_admin"))
        if yonetici_olarak_yeniden_baslat():
            os._exit(0)  # yeni (yonetici) pencere devam edecek
        print(t("admin_failed"))
        return

    if arguman_degeri("--lang") not in M:
        secim = sor(t("lang_prompt", d="English" if DIL == "en" else "Turkce"))
        if secim == "1":
            DIL = "en"
        elif secim == "2":
            DIL = "tr"

    print("=" * 70)
    print(t("banner1", v=PROGRAM_SURUMU))
    print(t("banner2"))
    print("=" * 70)

    sysinfo = core.get_system_info()
    sysinfo["ram"] = core.get_ram_info()
    cpu = sysinfo.get("cpu", "bilmiyorum")
    print(t("cpu", cpu=cpu))
    intel = intel_mi(cpu)
    if not intel and "Ryzen" not in cpu:
        print(t("not_ryzen"))
        return
    if core.get_laptop_info():
        print(t("laptop_warn"))
    if intel:
        print(t("intel_exp"))
        sysinfo["mikrokod_ham"] = mikrokod_ham()
    elif not any(m in cpu for m in TESTLI_MODELLER):
        print(t("experimental"))
    if not intel and eski_ryzen_mi(cpu):
        print(t("old_ryzen"))

    # Sonuclarin yazilacagi yer: gecici klasorden (ZIP icinden) calisiyorsa Masaustu
    if gecici_klasorde_mi(temel_klasor()):
        logs_dir = os.path.join(masaustu_yolu(), "SiliconLottery_sonuclar")
        print()
        print(t("temp1"))
        print(t("temp2"))
        print(t("temp3"))
    else:
        logs_dir = os.path.join(temel_klasor(), "kayitlar")
    GUNLUK_KLASORU = logs_dir

    # Olcum kaynagi: --backend sdk|hwinfo ile secilir; verilmezse SDK kuruluysa SDK, degilse
    # HWiNFO hazirsa HWiNFO, o da yoksa SDK kurulum yonlendirmesi
    backend = arguman_degeri("--backend")
    if intel:
        backend = "hwinfo"      # AMD SDK Intel'de yok
    if backend not in ("sdk", "hwinfo"):
        backend = "sdk" if os.path.isfile(exe_yolu) else ("hwinfo" if hw.hazir_mi() else "sdk")
        if backend == "hwinfo":
            print()
            print(t("hw_use"))
    if backend == "hwinfo":
        if not hwinfo_hazirla():
            print(t("hw_giveup"))
            return
    elif not sdk_hazirla(exe_yolu):
        print(t("sdk_giveup"))
        return

    logical = os.cpu_count() or 0
    n_phys = core.get_physical_cores()
    if not n_phys:
        n_phys = logical // 2 if logical >= 2 else logical
    smt = logical >= 2 * n_phys
    intel_bilgi = None
    if intel:
        topo = core.read_cpu_topology()
        plan = hw.intel_plan(topo)
        if not plan:
            print(t("intel_no_topo"))
            plan = [{"tur": "P", "pn": k, "idx": (k * 2 if smt else k)} for k in range(n_phys)]
        n_phys = len(plan)      # yalnizca P-cekirdekler olculur
        intel_bilgi = {"plan": plan, "topoloji_okundu": bool(topo), "sp_metin": ""}
    if backend == "hwinfo":
        sure = (hw.IDLE_SECONDS + 2 * n_phys * (hw.LOAD_SECONDS + hw.REST_SECONDS)) / 60.0
    else:
        sure = (core.LOGGER_STARTUP + core.IDLE_SECONDS
                + 2 * n_phys * (core.LOAD_SECONDS + core.REST_SECONDS)) / 60.0 + 1
    print()
    print(t("duration", m=sure))
    print(t("close_programs_hw" if backend == "hwinfo" else "close_programs"))
    print(t("dont_touch"))
    print()
    print(t("q_head"))
    takma_ad = sor(t("q_nick"))
    if intel:
        co_cevap, co_ham = "", ""
        meta = {"intel_guc_ayari": sor(t("q_intel_ayar"), "bilmiyorum"), "sogutucu": "bilmiyorum", "not": ""}
        intel_bilgi["sp_metin"] = sor(t("q_sp"))
    else:
        co_cevap = sor(t("q_co"), "bilmiyorum")
        co_ham = "" if co_kapali_mi(co_cevap) else sor(t("q_co_core"))
        meta = {
            "curve_optimizer": co_cevap,
            "pbo": sor(t("q_pbo"), "bilmiyorum"),
            "sogutucu": "bilmiyorum",
            "not": "",
        }
    if co_ham:
        meta["co_cekirdek_metin"] = co_ham
        meta["co_cekirdek"] = co_degerleri_coz(co_ham, n_phys)
    sor(t("ready"))
    if BOSTA_BEKLE is not None:
        BOSTA_BEKLE()      # pencere: bilgisayar bosa dusene kadar bekler (zaman asimli); durdurulursa Durduruldu firlatir

    if backend == "hwinfo":
        hwinfo_akisi(sysinfo, takma_ad, meta, n_phys, smt, logs_dir, intel_bilgi)
        return

    filtre = Ilerleme(sys.stdout, 2 * n_phys, ayrintili)
    sys.stdout = filtre
    destek_yok = None
    sched = {}
    try:
        sched = core.read_sched_classes()
        try:
            log_path, meas, idle = core.run_experiment(exe_yolu, logs_dir, n_phys, smt)
        except RuntimeError as e:
            if "hemen kapandi" in str(e):
                destek_yok = str(e)
            else:
                raise
        if destek_yok is None:
            header, rows = core.parse_log(log_path)

            def measure_more(plan, round_no):
                path, new_meas = core.run_retry(exe_yolu, logs_dir, plan, smt, round_no)
                _, new_rows = core.parse_log(path)
                return new_rows, new_meas

            rows, meas = core.refine_measurements(rows, header, meas, measure_more)
            sonuc = core.report(meas, rows, header, idle, sched)
    finally:
        sys.stdout = filtre.stream
        # tam (Turkce, ayrintili) cikti bizim icin dosyaya kaydedilir
        try:
            os.makedirs(logs_dir, exist_ok=True)
            with open(os.path.join(logs_dir, "ayrinti_%s.txt" % datetime.now().strftime("%Y-%m-%d-%H-%M-%S")),
                      "w", encoding="utf-8") as f:
                f.write(filtre.text())
        except OSError:
            pass

    temel_yuk = {
        "surum": 1, "program_surumu": PROGRAM_SURUMU, "olcum_kaynagi": "sdk",
        "gonderim_id": uuid.uuid4().hex,
        "tarih": datetime.now().isoformat(timespec="seconds"),
        "takma_ad": takma_ad,
        "sistem": sysinfo, "kosullar": meta,
        "fiziksel_cekirdek": n_phys, "smt": smt,
        "windows_cppc_sinifi": {str(k): v for k, v in (sched or {}).items()},
    }
    kurulum_id_ekle(temel_yuk, logs_dir)

    # AMD olcum programi baslar baslamaz kapandi: buyuk ihtimalle islemci desteklenmiyor
    if destek_yok is not None:
        print()
        print(t("us1"))
        print(t("us2"))
        print(t("us3"))
        print(t("us4"))
        print()
        yuk = dict(temel_yuk)
        yuk.update({"durum": "sdk_olcum_alinamadi", "hata": destek_yok,
                    "bosta_tepe_voltaj_V": None, "uyarilar": ["sdk_olcum_alinamadi"],
                    "sonuc": None})
        kaydet_ve_gonder(yuk, logs_dir, ozet_satiri(sysinfo, None, takma_ad))
        return

    # Bosta referans kontrolu (arka plan etkisi)
    uyarilar = []
    bosta_tepe = None
    try:
        cols = core.find_core_cols(header)
        base = core.analyze_window(rows, cols, idle[0] + timedelta(seconds=3), idle[1])
        bosta_tepe = base["peakv"] if base else None
    except Exception:
        pass
    if bosta_tepe is not None and bosta_tepe > BOSTA_TEPE_UYARI_V:
        uyarilar.append("bosta_referans_yuksek")

    sonuc_ekrani(sonuc, uyarilar, bosta_tepe)

    yuk = dict(temel_yuk)
    yuk.update({"durum": "tamam", "bosta_tepe_voltaj_V": bosta_tepe,
                "uyarilar": uyarilar, "sonuc": sonuc})
    print()
    kaydet_ve_gonder(yuk, logs_dir, ozet_satiri(sysinfo, sonuc, takma_ad))


def main():
    # .exe icinde yuk sureci ayni exe ile '--worker' argumaniyla baslatilir (core bunu boyle cagirir)
    if "--worker" in sys.argv:
        i = sys.argv.index("--worker")
        core.worker(int(sys.argv[i + 1]), float(sys.argv[i + 2]))
        return
    # pencere (windowed) exe'de konsol yok: sys.stdout/stderr None olabilir
    for ad in ("stdout", "stderr"):
        if getattr(sys, ad) is None:
            setattr(sys, ad, open(os.devnull, "w"))
    if "--console" not in sys.argv:
        try:
            import silikon_gui
            silikon_gui.calistir_gui(sys.modules[__name__])
            return
        except SystemExit:
            raise
        except Exception as e:   # customtkinter/tkinter yok ya da pencere acilamadi
            hata = "%s: %s" % (type(e).__name__, e)
            if sys.stdin is None:   # pencereli exe: konsol yok, hatayi mesaj kutusunda goster
                try:
                    ctypes.windll.user32.MessageBoxW(
                        0, "The window could not start / Pencere acilamadi:\n\n" + hata, "Silicon Lottery", 0x10)
                except Exception:
                    pass
                return
            print("Window could not start, using text mode: " + hata)
    try:
        calistir()
    except Exception as e:  # kullanici hatayi bize iletebilsin
        print()
        print(t("unexpected", e=repr(e)))
    finally:
        try:
            input("\n" + t("exit"))
        except (EOFError, RuntimeError):   # RuntimeError: pencereli exe'de stdin yok
            pass


if __name__ == "__main__":
    main()
