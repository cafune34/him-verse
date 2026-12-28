"""Faz 5B · Sabit toplu sayımlarla hata analizi. Codex desteğiyle hazırlandı."""
import argparse
import csv
import hashlib
import json
import math
import os
from pathlib import Path
from statistics import NormalDist
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPORT = DOCS / "faz5b_hata_analizi.md"
MODELS = ("LR+L1", "RF+ANOVA", "ET+RFE")
FIELDS = {"_AGEG5YR": 13, "SEXVAR": 2, "_RACE": 8}
COUNTS = ("n", "positive", "TP", "FP", "FN", "TN")
RATES = ("recall", "f1", "precision", "fpr", "fnr", "recall_low", "recall_high")
HEADER = ("model", "field", "code", "label", *COUNTS, *RATES)
Z = NormalDist().inv_cdf(.975)


def require(ok):
    if not ok:
        raise ValueError("Tutarlılık denetimi başarısız.")


def ratio(a, b):
    return a / b if b else None


def wilson(tp, n):
    if n == 0:
        return None, None
    p = tp / n
    scale = 1 + Z**2/n
    center = (p + Z**2/(2*n)) / scale
    half = Z * math.sqrt(p*(1-p)/n + Z**2/(4*n*n)) / scale
    return (0.0 if tp == 0 else center-half, 1.0 if tp == n else center+half)


def rates(c):
    require(set(c) == set(COUNTS))
    require(all(type(x) is int and x >= 0 for x in c.values()))
    n, pos, tp, fp, fn, tn = (c[k] for k in COUNTS)
    require(pos == tp+fn and n == pos+fp+tn)
    lo, hi = wilson(tp, pos)
    return dict(recall=ratio(tp,pos), f1=ratio(2*tp,2*tp+fp+fn), precision=ratio(tp,tp+fp),
                fpr=ratio(fp,fp+tn), fnr=ratio(fn,pos), recall_low=lo, recall_high=hi)


def totals(rows, expected):
    for c in rows:
        rates(c)
    require(all(sum(c[k] for c in rows) == expected[k] for k in COUNTS))


def codes(field):
    return [str(i) for i in range(1,FIELDS[field]+1)] + ["missing"]


def check_codes(field, groups):
    require(set(groups) == set(codes(field)))


def synthetic():
    empty = dict.fromkeys(COUNTS,0)
    require(all(v is None for v in rates(empty).values()))
    alarm = dict(empty, n=2, FP=1, TN=1)
    a = rates(alarm)
    require(a["recall"] is a["recall_low"] is a["fnr"] is None)
    require(a["precision"] == a["f1"] == 0 and a["fpr"] == .5)
    missed = dict(empty, n=3, positive=3, FN=3)
    b = rates(missed)
    require(b["precision"] is b["fpr"] is None and b["recall"] == b["recall_low"] == 0)
    require(b["f1"] == 0 and b["fnr"] == 1)
    require(wilson(2,2)[1] == 1 and math.isclose(wilson(5,10)[0], .236593090512564, abs_tol=1e-12))
    totals([empty, alarm], alarm)
    for bad in (lambda: rates(dict(missed, positive=2)), lambda: totals([alarm], empty),
                lambda: check_codes("SEXVAR", {"1":empty, "3":alarm, "missing":empty}),
                lambda: rates(dict(empty, TP=False))):
        try:
            bad()
        except ValueError:
            continue
        raise AssertionError("Hatalı yapay örnek reddedilmedi.")


def public_data():
    raw = (DOCS / "faz5a_sonuc.json").read_bytes()
    require(hashlib.sha256(raw.replace(b"\r\n", b"\n")).hexdigest() ==
            "3d1ea2027736fc63a9301295199f82ba12bf3ee7fc31b5c503835395b1f32f39")
    data = json.loads(raw)
    require(data["preferred"] == MODELS[0] and set(data["models"]) == set(MODELS))
    all_counts = {}
    for name, r in data["models"].items():
        (tn,fp),(fn,tp) = r["matrix"]
        s = r["support"]
        require(s == dict(n=69835, positive=5352, negative=64483))
        c = dict(n=s["n"],positive=s["positive"],TP=tp,FP=fp,FN=fn,TN=tn)
        v = rates(c)
        for label, key in (("Recall","recall"),("Precision","precision"),("F1","f1")):
            require(math.isclose(r["test"][label],v[key],rel_tol=0,abs_tol=1e-14))
        all_counts[name] = c
    return data, all_counts


def pct(v):
    return "—" if v is None else f"%{100*v:.2f}".replace(".",",")


def general(counts):
    lines = ["| Aday | FP | FN | TP | TN | FPR | FNR | Yanlış alarm payı | Duyarlılık | F1 |",
             "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name in MODELS:
        c = counts[name]
        v = rates(c)
        values = [name, *(str(c[k]) for k in ("FP","FN","TP","TN")), pct(v["fpr"]), pct(v["fnr"]),
                  pct(ratio(c["FP"], c["TP"]+c["FP"])), pct(v["recall"]), f"{v['f1']:.6f}"]
        lines.append("| " + " | ".join(values) + " |")
    lines += ["", "FP yanlış alarmı, FN kaçan pozitifi, TP ve TN doğru pozitif ve negatif kararları gösterir. "
              "FPR = FP / (FP + TN) gerçek negatifleri, FNR = FN / (TP + FN) gerçek pozitifleri temel alır. "
              "Yanlış alarm payı FP / (TP + FP) ile yalnız pozitif tahminler içinde hesaplanır. "
              "Duyarlılık 1 − FNR, F1 ise 2TP / (2TP + FP + FN) olarak hesaplanır."]
    return lines


NOTES = ("Her alan kendi içinde ayrı değerlendirildi. Alanlar toplanmadı, kesişim kurulmadı. "
         "Eksik yanıtlar ayrı tutuldu ve doldurulmadı. Sıfır paydada ölçüt tanımsızdır. "
         "Tanımlı sıfırlar korunur. Duyarlılık için %95 Wilson aralığının paydası gerçek pozitif sayısıdır. "
         "Bu sayı 30’un altındaysa küçük destek uyarısı yalnız betimseldir.")
LIMITS = ("Kesitsel öz bildirimler ağırlıksızdır. Wilson aralığı basit binom yaklaşımına dayanır ve "
          "anket tasarımına göre düzeltilmemiştir. Küçük farklar tek başına üstünlük, neden veya "
          "gruplar arasında adalet hakkında kesin bir sonuç göstermez.")


def public_report(counts):
    ref = counts[MODELS[0]]
    lines = ["# HİM-VERSE · Faz 5B | Genel hata analizi", "",
             "**Önceden seçilen LR + L1, üç aday arasında hem en az yanlış alarmı hem en az kaçan pozitifi verdi.** "
             "Bu karşılaştırma [Faz 5A genel sonuçlarına](faz5a_sonuc.json) dayanır. "
             "69.835 kaydın 5.352’si pozitif, 64.483’ü negatiftir. Sınıf 1 en az iki kronik hastalık "
             "grubunun bildirilmesidir. Modeller, eşikler ve tercih değişmedi.", "",
             "## Hataların sayısı ve paydası", "", *general(counts), "",
             f"LR + L1 ile {ref['TP']+ref['FP']} pozitif tahminin {ref['FP']} tanesi yanlış alarmdır. "
             f"Pozitif tahminler içinde yanlış alarm payı {pct(ref['FP']/(ref['TP']+ref['FP']))} oldu. "
             f"Gerçek negatifler içinde aynı hataların oranı {pct(rates(ref)['fpr'])} düzeyindedir. "
             "Fark, kullanılan paydalardan kaynaklanır.", ""]
    for model in MODELS[1:]:
        c = counts[model]
        lines.append(f"- {model} ile karşılaştırıldığında LR + L1 için yanlış alarm sayısı "
                     f"{c['FP']-ref['FP']}, kaçan pozitif sayısı {c['FN']-ref['FN']} daha düşüktür.")
    lines += ["", "Üç aday da 0,65 duyarlılık hedefinin altında kaldı. Genel sayımlar modellerin aynı "
              "kişilerde hata yapıp yapmadığını göstermez.", "", "## Yöntem ve sınırlar", "",
              NOTES, "", LIMITS, "", "## Yazmasız doğrulama", "",
              "Codex desteğiyle hazırlanan [betik](../scripts/faz5b.py) yalnız standart Python kütüphanesini "
              "kullanır. Depo kökünde aşağıdaki komut yapay sınamaları çalıştırır, yayımlanmış 5A JSON’unu "
              "ve bu raporu doğrular. Özel girdiye erişmez, eğitim veya test çalıştırmaz.", "",
              "~~~powershell", r"python -B scripts\faz5b.py --verify", "~~~"]
    return "\n".join(lines) + "\n"


def dictionary():
    titles, labels = {}, {}
    with (DOCS / "veri_sozlugu.csv").open(encoding="utf-8-sig", newline="") as stream:
        for item in csv.DictReader(stream):
            field = item["alan"]
            if field not in FIELDS:
                continue
            titles[field] = item["aciklama"]
            text = item["birim_veya_kategoriler"]
            if field == "_RACE":
                prefix, text = text.split(" içinde ", 1)
                qualifier = prefix.split(" ", 1)[1]
                text = text.replace(". 8 ", ", 8 ")
            mapping = {}
            for part in text.split(", "):
                code, name = part.split(" ", 1)
                if field == "_RACE" and int(code) <= 7:
                    name = qualifier + " içinde " + name
                mapping[code] = name
            mapping["missing"] = "Eksik"
            check_codes(field, mapping)
            labels[field] = mapping
    require(titles.keys() == FIELDS.keys())
    return titles, labels


def private_rows(data, public, counts, labels):
    require(data["test_rounds"] == 1 and data["test_n"] == 69835)
    require(data["preferred"] == public["preferred"] and data["models"].keys() == public["models"].keys())
    require(all(data[k] == public[k] for k in ("ap_floor","recall_floor","positive_class")))
    rows, supports = [], {}
    for model in MODELS:
        item, ref = data["models"][model], public["models"][model]
        require(item["cv"] == ref["cv_4d"] and item["threshold"] == ref["threshold"])
        require(item["operator"] == public["operator"] and item["test"]["matrix"] == ref["matrix"])
        for block in (ref["test"], ref["support"], counts[model]):
            require(all(item["test"][k] == v for k,v in block.items()))
        require(item["margins"].keys() == FIELDS.keys())
        for field in FIELDS:
            groups = item["margins"][field]
            check_codes(field, groups)
            totals(groups.values(), counts[model])
            for code in codes(field):
                c = groups[code]
                support = c["n"], c["positive"]
                require(supports.setdefault((field,code),support) == support)
                rows.append(dict(model=model,field=field,code=code,label=labels[field][code],**c,**rates(c)))
    require(len(rows) == 78)
    return rows


def focus(block):
    """Adet ve oran karşılaştırmalarında uygun paydaları ayrı tut."""
    known = [r for r in block if r["code"] != "missing"]
    missing = block[-1]
    result = []
    for number, metric, title, denom in [("FN","fnr","Kaçan pozitif","gerçek pozitif"),
                                         ("FP","fpr","Yanlış alarm","gerçek negatif")]:
        def base(r):
            return r["positive"] if metric == "fnr" else r["n"]-r["positive"]

        valid = [r for r in known if base(r)]
        if not valid:
            result.append(f"- {title} oranı tanımsız.")
            continue
        largest = max(valid, key=lambda r:r[number])
        # Küçük pozitif destekleri duyarlılık karşılaştırmasından ayrı tut.
        comparable = [r for r in valid if r["positive"] >= 30]
        msg = (f"- **{title}** · En yüksek adet {largest['label']} grubunda "
               f"({largest[number]} / {base(largest)} {denom}, {pct(largest[metric])}). ")
        if len(comparable) > 1:
            high, low = max(comparable,key=lambda r:r[metric]), min(comparable,key=lambda r:r[metric])
            msg += (f"En az 30 pozitif destekli gruplarda en yüksek oran {high['label']} "
                    f"({high[number]} / {base(high)}, {pct(high[metric])}), en düşük oran {low['label']} "
                    f"({low[number]} / {base(low)}, {pct(low[metric])}). "
                    f"Aradaki fark {100*(high[metric]-low[metric]):.2f} yüzde puan. ")
            msg += ("Adet ve oran en yüksek değerine aynı grupta ulaştı." if largest is high else
                    "En yüksek adet ile karşılaştırılan en yüksek oran farklı gruplarda görüldü.")
        result.append(msg)
    small = [f"{r['label']} ({r['positive']} pozitif, {pct(r['recall'])} duyarlılık)"
             for r in known if r["positive"] < 30]
    result += ["- **Küçük destek** · " + (", ".join(small) + ". Bu oranlar az sayıda pozitiften etkilenebilir."
               if small else "Bilinen kodlarda 30’un altında pozitif desteği olan grup yok.")]
    if not missing["n"]:
        result.append("- **Eksikler** · Kayıt yok. Oranlar tanımsız.")
    else:
        result.append(f"- **Eksikler** · {missing['n']} kayıtta {missing['positive']} pozitif var. "
                      f"FN {missing['FN']} (FNR {pct(missing['fnr'])}), "
                      f"FP {missing['FP']} (FPR {pct(missing['fpr'])}). "
                      + ("Pozitif destek küçük. " if missing["positive"] < 30 else "")
                      + "Eksiklik bir yanıt durumudur. Bilinen grupların karşılaştırmasına alınmadı.")
    return result


def private_report(rows, titles, counts):
    lines = ["# Faz 5B · Özel hata incelemesi", "", "**Yalnız yerel kullanım.** "
             "Codex desteğiyle kayıtlı 5A toplamlarından üretildi. Önceden seçilen LR + L1 odaktadır. "
             "Model ve eşikler değiştirilmedi.", "", *general(counts), "", NOTES, "", LIMITS, "",
             "Yüksek hata sayısı grubun büyüklüğünden etkilenebilir. Oranlar ilgili sınıfın "
             "paydasını kullanır. Tablolarda — tanımsız değeri, * küçük pozitif desteği belirtir. "
             "Yuvarlanmamış değerler CSV dosyasındadır."]
    for field, title in titles.items():
        lines.extend(["", "## " + title, ""])
        for model in MODELS:
            block = [r for r in rows if (r["model"],r["field"]) == (model,field)]
            lines += ["### " + model, ""]
            if model == MODELS[0]:
                lines += focus(block) + [""]
            lines.extend(["| Kod | Etiket | n | Pozitif | TP | FP | FN | TN | Duyarlılık | %95 Wilson | F1 | Kesinlik | FPR | FNR |",
                          "|---|---|---:|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|---:|"])
            for r in block:
                interval = ("—" if not r["positive"] else
                            f"{pct(r['recall_low'])} – {pct(r['recall_high'])}")
                values = [r["code"],r["label"] + (" *" if r["positive"]<30 else ""),
                          *(str(r[k]) for k in COUNTS),pct(r["recall"]),interval,
                          *(pct(r[k]) for k in ("f1","precision","fpr","fnr"))]
                lines.append("| " + " | ".join(values) + " |")
            lines.append("")
    return "\n".join(lines)


def private_paths():
    """Yalnız Windows'ta kullanıcıya ve SYSTEM'e ayrılan sabit dizinler."""
    require(os.name == "nt")
    local = Path(os.environ["LOCALAPPDATA"])
    parent = local / "HIM-VERSE"
    src, dst = parent / "Faz5A" / "faz5a_sonuc.json", parent / "Faz5B"
    table, note = dst / "faz5b_alt_gruplar.csv", dst / "faz5b_analiz.md"
    for p in (parent,src.parent,src,dst,table,note,*local.parents,local):
        require(not p.is_symlink() and not p.is_junction() and not p.resolve().is_relative_to(ROOT))
    # Dizinin önceden özel izinlerle hazırlanmış olması gerekir. İzin değiştirmez.
    command = r"""
$ErrorActionPreference = 'Stop'
$root = [Environment]::GetFolderPath('LocalApplicationData')
if ($root -ine $env:LOCALAPPDATA -or ([IO.DriveInfo]::new([IO.Path]::GetPathRoot($root))).DriveType -ne 'Fixed') { exit 1 }
$me = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$base = Join-Path $root 'HIM-VERSE'
foreach ($rel in '.', 'Faz5A', 'Faz5A\faz5a_sonuc.json', 'Faz5B', 'Faz5B\faz5b_alt_gruplar.csv', 'Faz5B\faz5b_analiz.md') {
    $p = Join-Path $base $rel
    if (-not (Test-Path -LiteralPath $p)) {
        if ($rel -like 'Faz5B\*') {continue}
        exit 1
    }
    $acl = (Get-Item -LiteralPath $p -Force).GetAccessControl()
    $ids = @($acl.Access | ForEach-Object { $_.IdentityReference.Translate([Security.Principal.SecurityIdentifier]).Value })
    if ($ids.Count -ne 2 -or $me -notin $ids -or 'S-1-5-18' -notin $ids) {exit 1}
    if ($rel -eq 'Faz5B') {
        foreach ($rule in $acl.Access) {
            if (-not ($rule.InheritanceFlags -band [Security.AccessControl.InheritanceFlags]::ObjectInherit)) {exit 1}
        }
    }
}
"""
    exe = Path(os.environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    proc = subprocess.run([str(exe), "-NoProfile", "-NonInteractive", "-Command", command],
                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
    require(proc.returncode == 0)
    return src, table, note


def private(public, counts, write):
    source, table, note = private_paths()
    saved = json.loads(source.read_text("utf8"))
    data = saved["aggregate"]
    canonical = json.dumps(data, sort_keys=True, ensure_ascii=False, allow_nan=False, separators=(",",":"))
    require(hashlib.sha256(canonical.encode()).hexdigest() == saved["sha256"])
    titles, labels = dictionary()
    rows = private_rows(data, public, counts, labels)
    if write:
        require(not os.path.lexists(table) and not os.path.lexists(note))
        body = private_report(rows, titles, counts)
        with table.open("x", encoding="utf8", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=HEADER, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
        with note.open("x", encoding="utf8", newline="\n") as stream:
            stream.write(body)
        private_paths()
    with table.open(encoding="utf8", newline="") as stream:
        reader = csv.DictReader(stream)
        require(tuple(reader.fieldnames) == HEADER)
        for got, expected in zip(reader, rows, strict=True):
            require(got == {k: "" if v is None else str(v) for k,v in expected.items()})
    require(note.read_text("utf8") == private_report(rows, titles, counts))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--verify", action="store_true", help="Yalnız genel raporu denetle.")
    mode.add_argument("--private", action="store_true", help="Özel yerel incelemeyi bir kez oluştur.")
    mode.add_argument("--verify-private", action="store_true", help="Özel dosyaları yalnız oku.")
    args = parser.parse_args()
    synthetic()
    data, counts = public_data()
    if args.verify:
        require(REPORT.read_text("utf8") == public_report(counts))
    else:
        private(data, counts, args.private)
    print("Denetim başarılı.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        # Özel içerik, dizin ve ara değerleri terminale aktarma.
        print("Denetim durdu.", type(error).__name__, file=sys.stderr)
        sys.exit(1)
