#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Ryzen cekirdek deneyi (Asama 1) - SADECE OKUMA + normal tek cekirdek yuku

Amac: "Tek bir cekirdege yuk verince, AMD'nin Ryzen Master Monitoring SDK'sinin
verdigi voltaj/frekans/sicaklik degerleri cekirdekten cekirdege anlamli fark
gosteriyor mu?" sorusunu denemek.

Ne yapar:
  1) AMD'nin kurulu ornek uygulamasini (-L gunluk modu) arka planda baslatir.
     Bu uygulama sadece OKUR; hicbir ayari degistirmez.
  2) 15 sn bosta bekler (referans).
  3) Her fiziksel cekirdege sirayla 20 sn, TEK is parcacikli, hafif bir yuk
     verir (Python dongusu). Once 0'dan sona, sonra sondan basa: 2 tur.
  4) AMD gunlugunu (CSV) okuyup cekirdek basina ozet cikarir ve iki turun
     birbirine ne kadar yakin oldugunu (gurultu) gosterir.
  4b) Bir yuk penceresinde arka plan etkisi supheliyse (baska cekirdek mesgul,
     ortalama voltaj anormal yuksek vb.) sadece o cekirdegi otomatik yeniden
     olcer (en fazla 2 deneme); supheli pencereleri sonuctan dislar ve bunu yazar.
  5) Voltaja gore cekirdek sirasini (medyandan mV farkiyla) cikarir ve
     Windows'un CPPC sirasiyla karsilastirir; basta Curve Optimizer / PBO /
     sogutucu bilgisini sorar ve sonucu kosullarla birlikte kayitlar
     klasorune (txt + json) yazar. Seri numarasi gibi kimlik bilgisi ALINMAZ.

Ne YAPMAZ:
  - Voltaj/saat/PBO/BIOS ayari degistirmez, overclock yapmaz.
  - Stres testi (Prime95 vb.) calistirmaz; yuk tek cekirdekte, normal bir
    Python hesaplama dongusudur.
  - Internete baglanmaz, AMD SDK dosyalarini kopyalamaz/degistirmez.

Gereksinim: Windows, Python 3, AMD Ryzen Master Monitoring SDK kurulu,
YONETICI olarak calistirilmali (AMD ornek uygulamasi bunu sart kosuyor).

Kullanim (yonetici PowerShell):
  python ryzen_cekirdek_deney.py
Sure: yaklasik 6-7 dakika. Bu sirada bilgisayarda baska is yapmayin.
Gunluk dosyasi (CSV) bu scriptin yanindaki 'kayitlar' klasorune yazilir.
"""

import argparse
import csv
import ctypes
import glob
import json
import math
import os
import re
import statistics
import struct
import subprocess
import sys
import threading
import time
from datetime import datetime, timedelta

# Windows'ta alt islemler (powershell, AMD kayit programi, isci) konsol penceresi acmasin
NO_WINDOW = 0x08000000 if os.name == "nt" else 0


# --- Olcumu kullanici durdurabilsin diye (arayuz DURDUR.set() cagirir) ---
DURDUR = threading.Event()


class Durduruldu(BaseException):
    """Kullanici olcumu durdurdu (BaseException: 'except Exception' bloklari yutmasin)."""


def uyu(saniye):
    """time.sleep gibi ama durdurma istenirse hemen Durduruldu firlatir."""
    bitis = time.time() + saniye
    while True:
        if DURDUR.is_set():
            raise Durduruldu()
        kalan = bitis - time.time()
        if kalan <= 0:
            return
        time.sleep(min(0.2, kalan))


def proc_bekle(p, timeout=None):
    """Popen.wait gibi ama durdurma istenirse sureci sonlandirip Durduruldu firlatir.
    timeout dolarsa subprocess.TimeoutExpired."""
    bitis = None if timeout is None else time.time() + timeout
    while True:
        rc = p.poll()
        if rc is not None:
            return rc
        if DURDUR.is_set():
            try:
                p.terminate()
                p.wait(timeout=3)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
            raise Durduruldu()
        if bitis is not None and time.time() >= bitis:
            raise subprocess.TimeoutExpired(p.args, timeout)
        time.sleep(0.2)

DEFAULT_EXE = (
    r"C:\Program Files\AMD\RyzenMasterMonitoringSDK"
    r"\RyzenMasterMonitoringSampleApp\bin-prebuilt"
    r"\AMDRyzenMasterMonitoringSampleApp.exe"
)
IDLE_SECONDS = 15      # referans icin bosta bekleme
LOAD_SECONDS = 20      # her cekirdege yuk suresi
REST_SECONDS = 5       # cekirdekler arasi dinlenme
WARMUP_SKIP = 6        # yuk basladiktan sonra atilan ilk saniyeler
TAIL_SKIP = 1          # yuk bitmeden atilan son saniye
LOGGER_STARTUP = 3     # AMD gunluk programinin acilmasi icin bekleme
LOG_TAG = "silikon"    # CSV dosya adina eklenir
MAX_RETRY_ROUNDS = 2   # supheli pencereler icin en fazla kac kez yeniden olcum yapilsin
REPEAT_LIMIT_MV = 15   # temiz pencereler arasi voltaj farki bundan buyukse bir pencere daha olc


# ----------------------------------------------------------------------
# Yuk uretici (ayri bir surec olarak calisir)
# ----------------------------------------------------------------------
def worker(logical_index, seconds):
    """Kendini tek bir mantiksal islemciye sabitleyip 'seconds' sn hesaplama yapar."""
    k32 = ctypes.windll.kernel32
    k32.GetCurrentProcess.restype = ctypes.c_void_p
    k32.SetProcessAffinityMask.argtypes = [ctypes.c_void_p, ctypes.c_size_t]
    k32.SetProcessAffinityMask.restype = ctypes.c_int
    ok = k32.SetProcessAffinityMask(k32.GetCurrentProcess(), 1 << logical_index)
    if not ok:
        sys.stderr.write("Cekirdege sabitleme basarisiz (islemci %d)\n" % logical_index)
        sys.exit(2)
    end = time.perf_counter() + seconds
    x = 1.0
    while time.perf_counter() < end:
        for _ in range(20000):
            x = x * 1.0000001 + 0.0000001
            if x > 1e6:
                x = 1.0
    sys.exit(0)


# ----------------------------------------------------------------------
# Yardimcilar
# ----------------------------------------------------------------------
def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        return False


def get_physical_cores():
    """Fiziksel cekirdek sayisi (PowerShell/CIM, sadece okuma). Basarisizsa None."""
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "(Get-CimInstance Win32_Processor | Measure-Object "
             "-Property NumberOfCores -Sum).Sum"],
            capture_output=True, text=True, timeout=30, creationflags=NO_WINDOW,
        )
        return int(p.stdout.strip())
    except Exception:
        return None


def parse_cpu_set(raw):
    """SYSTEM_CPU_SET_INFORMATION dizisini ayristirir (sadece okuma)."""
    out = []
    off = 0
    while off + 21 <= len(raw):
        size, typ = struct.unpack_from("<II", raw, off)
        if size < 21:
            break
        if typ == 0:
            (_id, _grp, lpi, core, _llc, _numa, _eff, _flags, sched) = \
                struct.unpack_from("<IHBBBBBBB", raw, off + 8)
            out.append({"LogicalIndex": lpi, "CoreIndex": core, "SchedulingClass": sched, "EfficiencyClass": _eff})
        off += size
    return out


def read_cpu_topology():
    """Windows CPU Sets'ten fiziksel cekirdek listesi (sadece okuma): [{'core','idx','eff'}].
    idx = cekirdegin ilk mantiksal islemcisi, eff = EfficiencyClass (hibrit Intel'de P > E). Okunamazsa []."""
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        fn = k32.GetSystemCpuSetInformation
        fn.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                       ctypes.c_void_p, ctypes.c_ulong]
        fn.restype = ctypes.c_int
        got = ctypes.c_ulong(0)
        proc = k32.GetCurrentProcess()
        fn(None, 0, ctypes.byref(got), proc, 0)
        if got.value == 0:
            return []
        buf = ctypes.create_string_buffer(got.value)
        if not fn(buf, got.value, ctypes.byref(got), proc, 0):
            return []
        return topology_from_cpu_sets(parse_cpu_set(buf.raw[:got.value]))
    except Exception:
        return []


def topology_from_cpu_sets(cpu_set):
    """parse_cpu_set ciktisindan cekirdek listesi (saf fonksiyon, test edilebilir)."""
    cores = {}
    for c in cpu_set:
        e = cores.setdefault(c["CoreIndex"], {"core": c["CoreIndex"], "idx": c["LogicalIndex"],
                                              "eff": c.get("EfficiencyClass", 0)})
        e["idx"] = min(e["idx"], c["LogicalIndex"])
    return [cores[k] for k in sorted(cores)]


def read_sched_classes():
    """Windows'un CPPC tabanli SchedulingClass degeri: {fiziksel cekirdek: sinif}.
    Yuksek = Windows'a gore daha tercih edilen. Okunamazsa bos sozluk (deney yine calisir)."""
    try:
        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.GetCurrentProcess.restype = ctypes.c_void_p
        fn = k32.GetSystemCpuSetInformation
        fn.argtypes = [ctypes.c_void_p, ctypes.c_ulong, ctypes.POINTER(ctypes.c_ulong),
                       ctypes.c_void_p, ctypes.c_ulong]
        fn.restype = ctypes.c_int
        got = ctypes.c_ulong(0)
        proc = k32.GetCurrentProcess()
        fn(None, 0, ctypes.byref(got), proc, 0)
        if got.value == 0:
            return {}
        buf = ctypes.create_string_buffer(got.value)
        if not fn(buf, got.value, ctypes.byref(got), proc, 0):
            return {}
        cpu_set = parse_cpu_set(buf.raw[:got.value])
    except Exception:
        return {}
    order = {ci: n for n, ci in enumerate(sorted(set(c["CoreIndex"] for c in cpu_set)))}
    result = {}
    for c in cpu_set:
        k = order[c["CoreIndex"]]
        result[k] = max(result.get(k, c["SchedulingClass"]), c["SchedulingClass"])
    return result


def get_system_info():
    """Islemci adi, anakart ve BIOS surumu (sadece okuma; seri numarasi ALINMAZ)."""
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "$o=[ordered]@{"
             "cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1 -ExpandProperty Name);"
             "board=(Get-CimInstance Win32_BaseBoard | Select-Object -First 1 | "
             "ForEach-Object { $_.Manufacturer + ' ' + $_.Product });"
             "bios=(Get-CimInstance Win32_BIOS | Select-Object -First 1 -ExpandProperty SMBIOSBIOSVersion)"
             "}; $o | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=40, creationflags=NO_WINDOW)
        info = json.loads(p.stdout.strip())
        return {k: (str(v).strip() if v else "bilmiyorum") for k, v in info.items()}
    except Exception:
        return {"cpu": "bilmiyorum", "board": "bilmiyorum", "bios": "bilmiyorum"}


_RAM_TURLERI = {24: "DDR3", 26: "DDR4", 34: "DDR5", 27: "LPDDR", 28: "LPDDR2", 29: "LPDDR3", 30: "LPDDR4", 35: "LPDDR5"}


def ram_ozeti(kayitlar):
    """Win32_PhysicalMemory kayitlarindan ozet: {'gb','moduller','tur','hiz_ayarli','hiz_nominal'} ya da None.
    Seri no, uretici, parca no ve yuva adi ALINMAZ. Hiz degerleri Windows'un verdigi ham sayilardir (MT/s ya da MHz)."""
    if isinstance(kayitlar, dict):
        kayitlar = [kayitlar]
    if not kayitlar:
        return None
    toplam, n, turler, ayarli, nominal = 0, 0, set(), [], []
    for k in kayitlar:
        try:
            cap = int(k.get("Capacity") or 0)
        except (TypeError, ValueError):
            cap = 0
        if cap <= 0:
            continue
        n += 1
        toplam += cap
        try:
            turler.add(_RAM_TURLERI.get(int(k.get("SMBIOSMemoryType") or 0), "?"))
        except (TypeError, ValueError):
            turler.add("?")
        for ad, liste in (("ConfiguredClockSpeed", ayarli), ("Speed", nominal)):
            try:
                v = int(k.get(ad) or 0)
            except (TypeError, ValueError):
                v = 0
            if v > 0:
                liste.append(v)
    if n == 0:
        return None
    turler.discard("?") if len(turler) > 1 else None
    return {"gb": int(round(toplam / float(1 << 30))), "moduller": n, "tur": "/".join(sorted(turler)),
            "hiz_ayarli": max(ayarli) if ayarli else None, "hiz_nominal": max(nominal) if nominal else None}


_TASINABILIR_KASA = {8, 9, 10, 11, 12, 14, 18, 21, 30, 31, 32}


def laptop_mu(kasa_turleri):
    """SMBIOS kasa turlerinden (Win32_SystemEnclosure.ChassisTypes) tasinabilir mi? Bilinmiyorsa None."""
    if kasa_turleri is None:
        return None
    if not isinstance(kasa_turleri, (list, tuple)):
        kasa_turleri = [kasa_turleri]
    try:
        t = {int(x) for x in kasa_turleri}
    except (TypeError, ValueError):
        return None
    return bool(t & _TASINABILIR_KASA) if t else None


def get_laptop_info():
    """True = dizustu/tasinabilir, False = masaustu, None = okunamadi. Hata firlatmaz. (Yalniz yerelde kullanilir, gonderilmez.)"""
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "(Get-CimInstance Win32_SystemEnclosure | Select-Object -First 1 -ExpandProperty ChassisTypes) | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=40, creationflags=NO_WINDOW)
        return laptop_mu(json.loads(p.stdout.strip()))
    except Exception:
        return None


def get_ram_info():
    """Takili RAM'in ozeti (miktar, tur, hiz). Okunamazsa None; hicbir durumda hata firlatmaz."""
    try:
        p = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command",
             "Get-CimInstance Win32_PhysicalMemory | Select-Object Capacity,Speed,ConfiguredClockSpeed,"
             "SMBIOSMemoryType | ConvertTo-Json -Compress"],
            capture_output=True, text=True, timeout=40, creationflags=NO_WINDOW)
        return ram_ozeti(json.loads(p.stdout.strip()))
    except Exception:
        return None


def ask_metadata():
    """Olcum kosullari (SDK vermedigi icin elle). Bos birakilirsa 'bilmiyorum'."""
    print("Olcum kosullari (Enter'a basarsaniz 'bilmiyorum' yazilir):")
    prompts = [
        ("curve_optimizer", "  Curve Optimizer ayari (ornek: hepsi -21 / kapali): "),
        ("pbo", "  PBO durumu (Acik / Kapali / Auto): "),
        ("sogutucu", "  Islemci sogutucusu (ornek: Noctua NH-D15): "),
        ("not", "  Ek not (istege bagli): "),
    ]
    meta = {}
    for key, text in prompts:
        try:
            ans = input(text).strip()
        except EOFError:
            ans = ""
        meta[key] = ans if ans else ("" if key == "not" else "bilmiyorum")
    return meta


class Tee(object):
    """Ekrana yazileni ayni anda bellekte de tutar (sonuc dosyasina kaydetmek icin)."""
    def __init__(self, stream):
        self.stream = stream
        self.parts = []

    def write(self, s):
        self.stream.write(s)
        self.parts.append(s)

    def flush(self):
        self.stream.flush()

    def text(self):
        return "".join(self.parts)


def avg_ranks(values):
    """Esitlikleri ortalama sira ile ele alan siralama (1 = en kucuk)."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for t in range(i, j + 1):
            ranks[order[t]] = (i + j) / 2.0 + 1.0
        i = j + 1
    return ranks


def spearman(a, b):
    """Sira korelasyonu (-1..1). Hesaplanamazsa None."""
    if len(a) != len(b) or len(a) < 3:
        return None
    ra, rb = avg_ranks(a), avg_ranks(b)
    ma, mb = sum(ra) / len(ra), sum(rb) / len(rb)
    cov = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
    va = sum((x - ma) ** 2 for x in ra)
    vb = sum((y - mb) ** 2 for y in rb)
    if va == 0 or vb == 0:
        return None
    return cov / math.sqrt(va * vb)


def parse_ts(date_s, time_s):
    m = re.match(r"(\d{4})-(\d{2})-(\d{2})$", date_s.strip())
    t = re.match(r"(\d{2}):(\d{2}):(\d{2})(?:\.(\d+))?", time_s.strip())
    if not m or not t:
        return None
    frac = (t.group(4) or "0") + "000000"
    return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3)),
                    int(t.group(1)), int(t.group(2)), int(t.group(3)),
                    int(frac[:6]))


def num(rec, col):
    try:
        return float(rec[col])
    except (KeyError, ValueError, TypeError):
        return None


def med(values):
    values = [v for v in values if v is not None]
    return statistics.median(values) if values else None


def parse_log(path):
    """AMD gunlugunu (CSV) okur. (baslik_listesi, satirlar) dondurur."""
    with open(path, encoding="utf-8", errors="replace", newline="") as f:
        lines = f.read().splitlines()
    hi = next((i for i, l in enumerate(lines) if l.startswith("Date")), None)
    if hi is None:
        raise ValueError("Gunlukte baslik satiri bulunamadi: " + path)
    header = [h.strip() for h in next(csv.reader([lines[hi]]))]
    rows = []
    for line in lines[hi + 1:]:
        if not line.strip():
            continue
        cells = [c.strip() for c in next(csv.reader([line]))]
        if len(cells) < len(header) - 1:
            continue  # yarim kalmis son satir
        rec = dict(zip(header, cells))
        ts = parse_ts(rec.get("Date", ""), rec.get("Time", ""))
        if ts is None:
            continue
        rec["_ts"] = ts
        rows.append(rec)
    return header, rows


def find_core_cols(header):
    def grab(pattern):
        out = {}
        for h in header:
            m = re.fullmatch(pattern, h)
            if m:
                out[int(m.group(1))] = h
        return out
    return {
        "eff": grab(r"Core (\d+) EffectiveFrequency \(MHz\)"),
        "c0": grab(r"Core (\d+) C0 Residency \(%\)"),
        "cur": grab(r"Core (\d+) CurrentFrequency \(MHz\)"),
        "tmp": grab(r"Core (\d+) CurrentTemperature \(C\)"),
    }


COL_PEAKV = "PeakCore(s) Voltage (V)"
COL_AVGV = "Average Core Voltage (V)"
COL_VDDW = "VDDCR(VDD) Power (W)"
COL_PPTW = "PPT Current Value (W)"
COL_PKGT = "Current Temperature (Celsius)"


def analyze_window(rows, cols, t_a, t_b):
    """[t_a, t_b] araligindaki ornekleri ozetler. Yetersiz veri varsa None."""
    sel = [r for r in rows if t_a <= r["_ts"] <= t_b]
    if len(sel) < 3 or not cols["c0"]:
        return None
    c0med = {j: med([num(r, c) for r in sel]) for j, c in cols["c0"].items()}
    valid = {j: v for j, v in c0med.items() if v is not None}
    if not valid:
        return None
    j = max(valid, key=lambda x: valid[x])
    second = max([v for x, v in valid.items() if x != j], default=0.0)
    return {
        "n": len(sel),
        "sdk_core": j,
        "c0": valid[j],
        "c0_second": second,
        "eff": med([num(r, cols["eff"][j]) for r in sel]) if j in cols["eff"] else None,
        "cur": med([num(r, cols["cur"][j]) for r in sel]) if j in cols["cur"] else None,
        "core_temp": med([num(r, cols["tmp"][j]) for r in sel]) if j in cols["tmp"] else None,
        "peakv": med([num(r, COL_PEAKV) for r in sel]),
        "avgv": med([num(r, COL_AVGV) for r in sel]),
        "vdd_w": med([num(r, COL_VDDW) for r in sel]),
        "ppt_w": med([num(r, COL_PPTW) for r in sel]),
        "pkg_temp": med([num(r, COL_PKGT) for r in sel]),
    }


def measure_windows(rows, cols, meas):
    """Her yuk penceresi icin analyze_window ozeti (yetersizse None)."""
    return [analyze_window(rows, cols,
                           m["t0"] + timedelta(seconds=WARMUP_SKIP),
                           m["t1"] - timedelta(seconds=TAIL_SKIP)) for m in meas]


def bad_flags(ws):
    """Her pencere icin: arka plan etkisi supheli mi? (True = supheli).
    Olcutler: yuk altindaki cekirdegin C0'i dusuk, baska bir cekirdek mesgul
    ya da ortalama voltaj diger pencerelerin medyanindan belirgin yuksek."""
    avg_med = med([w["avgv"] for w in ws if w])
    flags = []
    for w in ws:
        if not w:
            flags.append(True)
            continue
        bad = w["c0"] < 90 or w["c0_second"] > 50
        if avg_med and w["avgv"] is not None and w["avgv"] > 1.25 * avg_med:
            bad = True
        flags.append(bad)
    return flags


def plan_retries(meas, ws, flags):
    """Yeniden olculecek cekirdeklerin listesi (tekrarlarla, olcum sirasiyla).
    Her cekirdek icin en az 2 temiz pencere gerekir ve bunlardan en az ikisi
    birbirine REPEAT_LIMIT_MV icinde uymalidir; uymuyorsa bir pencere daha istenir."""
    by_k = {}
    for m, w, bad in zip(meas, ws, flags):
        by_k.setdefault(m["k"], []).append((w, bad))
    need = {}
    for k, items in by_k.items():
        clean = [w for w, bad in items if not bad]
        if len(clean) < 2:
            need[k] = 2 - len(clean)
        else:
            pv = sorted(w["peakv"] for w in clean if w["peakv"] is not None)
            # En az iki pencere birbirine REPEAT_LIMIT_MV icinde uyusmali
            if len(pv) >= 2 and min((b - a) * 1000.0 for a, b in zip(pv, pv[1:])) > REPEAT_LIMIT_MV:
                need[k] = 1
    plan = []
    for rep in range(max(need.values(), default=0)):
        for k in sorted(need):
            if need[k] > rep:
                plan.append(k)
    return plan


def refine_measurements(rows, header, meas, measure_more, max_rounds=None):
    """Supheli/yetersiz pencereleri tespit eder ve sadece o cekirdekleri yeniden olcer.
    measure_more(plan, tur_no) -> (yeni_satirlar, yeni_olcumler). (rows, meas) dondurur."""
    max_rounds = MAX_RETRY_ROUNDS if max_rounds is None else max_rounds
    cols = find_core_cols(header)
    for rnd in range(1, max_rounds + 1):
        ws = measure_windows(rows, cols, meas)
        plan = plan_retries(meas, ws, bad_flags(ws))
        if not plan:
            break
        print("Supheli/yetersiz pencere var; cekirdekler %s yeniden olculuyor (deneme %d/%d)..."
              % (sorted(set(plan)), rnd, max_rounds))
        try:
            new_rows, new_meas = measure_more(plan, 2 + rnd)
        except Exception as e:
            print("UYARI: yeniden olcum yapilamadi (%s); eldeki olcumlerle devam ediliyor." % e)
            break
        rows = sorted(rows + new_rows, key=lambda r: r["_ts"])
        meas = meas + new_meas
    return rows, meas


def fmt(v, spec, dash="-"):
    return dash if v is None else format(v, spec)


def mean(vals):
    vals = [v for v in vals if v is not None]
    return sum(vals) / len(vals) if vals else None


def report(meas, rows, header, idle, sched=None):
    sched = sched or {}
    core_rows = []
    cols = find_core_cols(header)
    print()
    print("=" * 78)
    print("SONUCLAR")
    print("=" * 78)

    # Sistem durumu (karsilastirilabilirlik icin)
    if rows:
        r0 = rows[0]
        print("Mod              :", r0.get("Current OCMode", "?"))
        print("PPT/EDC/TDC limit:", r0.get("PPT Current Limit (W)", "?"), "W /",
              r0.get("EDC(VDD) Current Limit (A)", "?"), "A /",
              r0.get("TDC(VDD) Current Limit (A)", "?"), "A")
    base = analyze_window(rows, cols, idle[0] + timedelta(seconds=3), idle[1])
    if base:
        print("Bosta referans   : peak %s V, ort %s V, paket sicaklik %s C"
              % (fmt(base["peakv"], ".3f"), fmt(base["avgv"], ".3f"),
                 fmt(base["pkg_temp"], ".1f")))
        c0_all = [med([num(r, c) for r in rows
                       if idle[0] + timedelta(seconds=3) <= r["_ts"] <= idle[1]])
                  for c in cols["c0"].values()]
        c0_all = [v for v in c0_all if v is not None]
        if c0_all and mean(c0_all) > 15:
            print("UYARI: Bosta bile cekirdek mesguliyeti yuksek (ort. %%%.0f). "
                  "Arka plan uygulamalarini kapatip tekrar deneyin." % mean(c0_all))
    print()

    all_w = measure_windows(rows, cols, meas)
    flags = bad_flags(all_w)
    per_k = {}
    for m, w, bad in zip(meas, all_w, flags):
        per_k.setdefault(m["k"], []).append((w, bad, m["round"]))
    excluded = []

    print("Her satir: hedef OS cekirdegi icin temiz olcumlerin medyani (normalde iki tur)")
    print("%-5s %-5s %-6s %-9s %-8s %-8s %-7s %-7s | %-9s %-8s"
          % ("OS", "SDK", "C0 %", "EffFreq", "PeakV", "AvgV", "VDD W", "Sic C",
             "tekrar", "tekrar"))
    print("%-5s %-5s %-6s %-9s %-8s %-8s %-7s %-7s | %-9s %-8s"
          % ("cek", "cek", "", "MHz", "V", "V", "", "", "frek MHz", "V mV"))
    eff_means, peak_means, eff_reps, peak_reps = [], [], [], []
    warnings = []
    def spread_of(vals, scale=1.0):
        vals = [v for v in vals if v is not None]
        return (max(vals) - min(vals)) * scale if len(vals) >= 2 else None

    for k in sorted(per_k):
        items = per_k[k]
        clean = [w for w, bad, _ in items if w and not bad]
        ws = clean if clean else [w for w, _, _ in items if w]
        n_out = sum(1 for w, bad, _ in items if bad) if clean else 0
        if n_out:
            excluded.append("Cekirdek %d: %d pencere arka plan etkisi supheli oldugu icin "
                            "disarida birakildi (tur %s)"
                            % (k, n_out, ",".join(str(r) for w, bad, r in items if bad)))
        if not ws:
            print("%-5d veri yok" % k)
            continue
        sdk = sorted(set(w["sdk_core"] for w in ws))
        if len(sdk) > 1 or min(w["c0"] for w in ws) < 90 or max(w["c0_second"] for w in ws) > 50:
            warnings.append("OS cekirdek %d: SDK eslesmesi belirsiz (SDK cekirdekleri %s, C0 %s)"
                            % (k, sdk, [round(w["c0"]) for w in ws]))
        eff = med([w["eff"] for w in ws])
        pk = med([w["peakv"] for w in ws])
        eff_means.append(eff)
        peak_means.append(pk)
        rep_f = spread_of([w["eff"] for w in ws])
        rep_v = spread_of([w["peakv"] for w in ws], 1000.0)
        if rep_f is not None:
            eff_reps.append(rep_f)
        if rep_v is not None:
            peak_reps.append(rep_v)
        core_rows.append({"k": k, "peakv": pk, "eff": eff,
                          "avgv": med([w["avgv"] for w in ws]),
                          "vdd_w": med([w["vdd_w"] for w in ws]),
                          "core_temp": med([w["core_temp"] for w in ws]),
                          "rep_v_mv": rep_v, "rep_f_mhz": rep_f,
                          "pencere": len(ws), "disarida": n_out})
        print("%-5d %-5s %-6s %-9s %-8s %-8s %-7s %-7s | %-9s %-8s"
              % (k, ",".join(str(s) for s in sdk),
                 fmt(med([w["c0"] for w in ws]), ".0f"),
                 fmt(eff, ".0f"), fmt(pk, ".3f"),
                 fmt(med([w["avgv"] for w in ws]), ".3f"),
                 fmt(med([w["vdd_w"] for w in ws]), ".1f"),
                 fmt(med([w["core_temp"] for w in ws]), ".1f"),
                 fmt(rep_f, ".0f"), fmt(rep_v, ".0f")))
    print()
    for line in excluded:
        print("BILGI:", line)
    for w in warnings:
        print("UYARI:", w)

    # Ayirt edicilik: cekirdekler arasi fark, iki tur arasi farktan buyuk mu?
    def verdict(name, vals, reps, unit, scale=1.0):
        vals = [v * scale for v in vals if v is not None]
        if len(vals) < 2 or not reps:
            print("%s: yeterli veri yok" % name)
            return None
        spread = max(vals) - min(vals)
        noise = mean(reps)
        ratio = spread / noise if noise and noise > 0 else float("inf")
        durum = ("cekirdekler arasi fark gurultuden belirgin buyuk"
                 if ratio >= 3 else "fark gurultu duzeyinde (ayirt edici degil)")
        print("%s: cekirdekler arasi fark %.1f %s | iki tur arasi fark (gurultu) %.1f %s"
              " | oran %.1f -> %s" % (name, spread, unit, noise, unit, ratio, durum))
        return (spread, noise, ratio)

    print("AYIRT EDICILIK (kaba olcut: oran >= 3 ise fark gurultuden buyuktur)")
    verdict("Etkin frekans", eff_means, eff_reps, "MHz")
    v_peak = verdict("Tepe voltaj  ", peak_means, peak_reps, "mV", 1000.0)
    print()

    # Voltaja gore cekirdek sirasi + medyandan fark + Windows (CPPC) sinifi
    rho = None
    ranked = sorted([r for r in core_rows if r["peakv"] is not None], key=lambda r: r["peakv"])
    if len(ranked) >= 2:
        mpk = statistics.median([r["peakv"] for r in ranked])
        print("CEKIRDEK SIRASI (voltaja gore; dusuk voltaj = daha iyi)")
        print("%-5s %-6s %-8s %-14s %-12s" % ("sira", "cek", "PeakV", "medyandan mV", "Windows sinif"))
        for n, r in enumerate(ranked, 1):
            r["diff_mv"] = (r["peakv"] - mpk) * 1000.0
            r["sched"] = sched.get(r["k"])
            print("%-5d %-6d %-8s %-14s %-12s" % (
                n, r["k"], fmt(r["peakv"], ".3f"), "%+d" % int(round(r["diff_mv"])),
                "-" if r["sched"] is None else r["sched"]))
        if sched and all(r["sched"] is not None for r in ranked):
            rho = spearman([-r["peakv"] for r in ranked], [r["sched"] for r in ranked])
            if rho is not None:
                print("Voltaj sirasi ile Windows (CPPC) sirasi uyumu: rho = %.2f "
                      "(1.00 = tam uyum, 0 = iliski yok)" % rho)
                print("Not: Windows sinifi kaba (az basamakli) bir olcektir; esitlikler normaldir.")
        elif not sched:
            print("(Windows CPPC sinifi okunamadi; karsilastirma yapilmadi.)")
        print()

    print("Not: 'SDK cek.' sutunu, yuk altindayken C0 yuzdesi en yuksek olan AMD cekirdegi.")
    print("OS cekirdek numarasi ile SDK numarasi esit degilse eslesme farkli demektir.")

    # Tek satirlik ozet
    summary = None
    if len(ranked) >= 3:
        best = ", ".join("%d (%.3f V)" % (r["k"], r["peakv"]) for r in ranked[:2])
        worst = "%d (%.3f V)" % (ranked[-1]["k"], ranked[-1]["peakv"])
        summary = "OZET: en iyi cekirdekler: %s | en zayif: %s" % (best, worst)
        if v_peak:
            summary += " | voltaj yayilimi %.0f mV, gurultu %.0f mV (oran %.1f)" % v_peak
        if rho is not None:
            summary += " | Windows uyumu rho=%.2f" % rho
        print()
        print(summary)

    return {
        "baslangic_paket_sicakligi_C": base["pkg_temp"] if base else None,
        "mod": rows[0].get("Current OCMode", "?") if rows else None,
        "limitler": ({"PPT_W": rows[0].get("PPT Current Limit (W)"),
                      "EDC_A": rows[0].get("EDC(VDD) Current Limit (A)"),
                      "TDC_A": rows[0].get("TDC(VDD) Current Limit (A)")} if rows else None),
        "cekirdekler": core_rows,
        "voltaj_yayilimi_mV": v_peak[0] if v_peak else None,
        "voltaj_gurultu_mV": v_peak[1] if v_peak else None,
        "voltaj_orani": v_peak[2] if v_peak else None,
        "windows_uyum_rho": rho,
        "disarida_birakilan": excluded,
        "ozet": summary,
    }


# ----------------------------------------------------------------------
# Deney akisi
# ----------------------------------------------------------------------
def run_experiment(exe, logs_dir, n_phys, smt):
    plan = LOGGER_STARTUP + IDLE_SECONDS + 2 * n_phys * (LOAD_SECONDS + REST_SECONDS)
    minutes = math.ceil((plan + 10) / 60.0)
    os.makedirs(logs_dir, exist_ok=True)
    before = set(glob.glob(os.path.join(logs_dir, "RMSDK_Parameter_log_%s_*.csv" % LOG_TAG)))

    print("AMD gunluk programi baslatiliyor (%d dk, 1 sn aralik)..." % minutes)
    logger = subprocess.Popen([exe, "-L", str(minutes), "1", LOG_TAG], cwd=logs_dir,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    meas = []
    try:
        uyu(LOGGER_STARTUP)
        if logger.poll() is not None:
            raise RuntimeError("AMD gunluk programi hemen kapandi (cikis kodu %s). "
                               "Yonetici olarak calistirdiginizdan emin olun." % logger.returncode)
        print("Bosta referans olcumu (%d sn)... bilgisayara dokunmayin." % IDLE_SECONDS)
        idle_t0 = datetime.now()
        uyu(IDLE_SECONDS)
        idle_t1 = datetime.now()

        order = list(range(n_phys))
        for rnd, ks in enumerate([order, order[::-1]], 1):
            for k in ks:
                idx = k * 2 if smt else k
                print("Tur %d: cekirdek %d (mantiksal islemci %d) yukleniyor, %d sn..."
                      % (rnd, k, idx, LOAD_SECONDS))
                t0 = datetime.now()
                p = subprocess.Popen([sys.executable, os.path.abspath(__file__),
                                      "--worker", str(idx), str(LOAD_SECONDS)], creationflags=NO_WINDOW)
                rc = proc_bekle(p)
                t1 = datetime.now()
                if rc != 0:
                    raise RuntimeError("Yuk sureci basarisiz (kod %d)" % rc)
                meas.append({"round": rnd, "k": k, "t0": t0, "t1": t1})
                uyu(REST_SECONDS)

        print("Yuk bitti. AMD gunlugunun kapanmasi bekleniyor...")
        try:
            proc_bekle(logger, timeout=minutes * 60 + 60)
        except subprocess.TimeoutExpired:
            logger.terminate()
    finally:
        if logger.poll() is None:
            logger.terminate()

    after = set(glob.glob(os.path.join(logs_dir, "RMSDK_Parameter_log_%s_*.csv" % LOG_TAG)))
    new = sorted(after - before, key=os.path.getmtime)
    if not new:
        raise RuntimeError("Yeni gunluk dosyasi bulunamadi: " + logs_dir)
    return new[-1], meas, (idle_t0, idle_t1)


def run_retry(exe, logs_dir, plan, smt, round_no):
    """Sadece supheli cekirdekleri yeniden olcer (ayri, kisa bir AMD gunlugu ile).
    (gunluk_yolu, olcumler) dondurur."""
    seconds = LOGGER_STARTUP + len(plan) * (LOAD_SECONDS + REST_SECONDS)
    minutes = max(1, math.ceil((seconds + 10) / 60.0))
    before = set(glob.glob(os.path.join(logs_dir, "RMSDK_Parameter_log_%s_*.csv" % LOG_TAG)))
    logger = subprocess.Popen([exe, "-L", str(minutes), "1", LOG_TAG], cwd=logs_dir,
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=NO_WINDOW)
    meas = []
    try:
        uyu(LOGGER_STARTUP)
        if logger.poll() is not None:
            raise RuntimeError("AMD gunluk programi hemen kapandi (cikis kodu %s)." % logger.returncode)
        for k in plan:
            idx = k * 2 if smt else k
            print("Yeniden olcum: cekirdek %d (mantiksal islemci %d), %d sn..." % (k, idx, LOAD_SECONDS))
            t0 = datetime.now()
            p = subprocess.Popen([sys.executable, os.path.abspath(__file__),
                                  "--worker", str(idx), str(LOAD_SECONDS)], creationflags=NO_WINDOW)
            rc = proc_bekle(p)
            t1 = datetime.now()
            if rc != 0:
                raise RuntimeError("Yuk sureci basarisiz (kod %d)" % rc)
            meas.append({"round": round_no, "k": k, "t0": t0, "t1": t1})
            uyu(REST_SECONDS)
        print("Yeniden olcum bitti. AMD gunlugunun kapanmasi bekleniyor...")
        try:
            proc_bekle(logger, timeout=minutes * 60 + 60)
        except subprocess.TimeoutExpired:
            logger.terminate()
    finally:
        if logger.poll() is None:
            logger.terminate()
    after = set(glob.glob(os.path.join(logs_dir, "RMSDK_Parameter_log_%s_*.csv" % LOG_TAG)))
    new = sorted(after - before, key=os.path.getmtime)
    if not new:
        raise RuntimeError("Yeniden olcum icin yeni gunluk dosyasi bulunamadi.")
    return new[-1], meas


def main():
    ap = argparse.ArgumentParser(description="Ryzen cekirdek deneyi (sadece okuma + tek cekirdek yuku)")
    ap.add_argument("--worker", nargs=2, metavar=("ISLEMCI", "SANIYE"), help=argparse.SUPPRESS)
    ap.add_argument("--exe", default=DEFAULT_EXE, help="AMD ornek uygulamasinin yolu")
    args = ap.parse_args()

    if args.worker:
        worker(int(args.worker[0]), float(args.worker[1]))
        return

    if os.name != "nt":
        print("Bu script Windows icin yazildi.")
        return
    if not is_admin():
        print("HATA: Yonetici olarak calistirin (PowerShell'e sag tik > Yonetici olarak calistir).")
        return
    if not os.path.isfile(args.exe):
        print("HATA: AMD ornek uygulamasi bulunamadi:", args.exe)
        print("      --exe ile dogru yolu verin.")
        return

    logical = os.cpu_count() or 0
    n_phys = get_physical_cores()
    if not n_phys:
        n_phys = logical // 2 if logical >= 2 else logical
        print("UYARI: Fiziksel cekirdek sayisi okunamadi, %d varsayildi." % n_phys)
    smt = logical >= 2 * n_phys
    print("Fiziksel cekirdek: %d | Mantiksal islemci: %d | SMT: %s"
          % (n_phys, logical, "acik" if smt else "kapali"))
    print("Varsayim: SMT acikken cekirdek k = mantiksal islemci 2k (Windows'ta genelde boyle).")
    print("Tahmini sure: ~%.0f dk (supheli pencere olursa +1-2 dk). Bu sirada bilgisayari kullanmayin." %
          ((LOGGER_STARTUP + IDLE_SECONDS + 2 * n_phys * (LOAD_SECONDS + REST_SECONDS)) / 60.0 + 1))
    print()

    here = os.path.dirname(os.path.abspath(__file__))
    logs_dir = os.path.join(here, "kayitlar")

    tee = Tee(sys.stdout)
    sys.stdout = tee
    try:
        sysinfo = get_system_info()
        sched = read_sched_classes()
        print("Islemci : %s | Anakart: %s | BIOS: %s"
              % (sysinfo["cpu"], sysinfo["board"], sysinfo["bios"]))
        if sched:
            print("Windows CPPC sinifi (cekirdek:sinif): "
                  + ", ".join("%d:%d" % (k, sched[k]) for k in sorted(sched)))
        else:
            print("Windows CPPC sinifi okunamadi (deney yine de calisir).")
        meta = ask_metadata()
        print()

        log_path, meas, idle = run_experiment(args.exe, logs_dir, n_phys, smt)
        print("Gunluk dosyasi:", log_path)
        header, rows = parse_log(log_path)
        print("Gunlukte %d ornek okundu." % len(rows))

        # Arka plan etkisi supheli pencereleri otomatik yeniden olc
        extra_logs = []

        def measure_more(plan, round_no):
            path, new_meas = run_retry(args.exe, logs_dir, plan, smt, round_no)
            extra_logs.append(path)
            _, new_rows = parse_log(path)
            return new_rows, new_meas

        rows, meas = refine_measurements(rows, header, meas, measure_more)
        result = report(meas, rows, header, idle, sched)

        # Sonuclari (kosullarla birlikte) kaydet: konsol metni + makine okunur ozet
        stamp = datetime.now().strftime("%Y-%m-%d-%H-%M-%S")
        txt_path = os.path.join(logs_dir, "sonuc_%s.txt" % stamp)
        json_path = os.path.join(logs_dir, "sonuc_%s.json" % stamp)
        header_txt = ("Kosullar: Curve Optimizer=%s | PBO=%s | Sogutucu=%s | Not=%s\n"
                      % (meta["curve_optimizer"], meta["pbo"], meta["sogutucu"], meta["not"]))
        try:
            with open(txt_path, "w", encoding="utf-8") as f:
                f.write(header_txt + tee.text())
            with open(json_path, "w", encoding="utf-8") as f:
                json.dump({"surum": 1, "tarih": datetime.now().isoformat(timespec="seconds"),
                           "sistem": sysinfo, "kosullar": meta,
                           "fiziksel_cekirdek": n_phys, "smt": smt,
                           "windows_cppc_sinifi": {str(k): v for k, v in sched.items()},
                           "gunluk_dosyasi": os.path.basename(log_path),
                           "ek_gunluk_dosyalari": [os.path.basename(p) for p in extra_logs],
                           "sonuc": result}, f, ensure_ascii=False, indent=2, default=str)
            print()
            print("Sonuc dosyalari kaydedildi:")
            print("  ", txt_path)
            print("  ", json_path)
        except OSError as e:
            print("Sonuc dosyalari yazilamadi:", e)
    finally:
        sys.stdout = tee.stream


if __name__ == "__main__":
    try:
        main()
    finally:
        if "--worker" not in sys.argv:
            try:
                input("\nCikmak icin Enter'a basin...")
            except EOFError:
                pass
