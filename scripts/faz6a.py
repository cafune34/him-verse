"""Faz 6A · Sadece kayıtlı çıktılarla ekip tablosu denetimi. Codex desteğiyle hazırlandı."""
import argparse
from hashlib import sha256
import html
from itertools import product
import json
import math
from pathlib import Path
import re
import statistics

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPORT = DOCS / "faz6a_ekip_tablosu.md"
ORDER = ["LR", "DT", "RF", "ET"]
METRICS = ("AP", "Precision", "Recall", "F1")
MEMBERS = {"L1": "Hakan Dolay", "ANOVA": "Mert Bilge", "RFE": "İrem Altuntaş"}


def near(left, right, atol):
    return all(abs(a-b) <= atol for a,b in zip(left,right,strict=True))


def read_json(filename, checksum):
    raw = (DOCS/filename).read_bytes().replace(b"\r\n", b"\n")
    assert sha256(raw).hexdigest() == checksum, filename
    return json.loads(raw)


# Faz 4D'nin tablo okuma yönteminin standart kütüphaneye uyarlaması.
def table_rows(cell):
    """Kaydedilmiş HTML tablolarından hücre metnini al."""
    rows = []
    for output in cell["outputs"]:
        body = "".join(output.get("data", {}).get("text/html", []))
        if "<tbody>" not in body:
            continue
        for tr in re.findall(r"<tr[^>]*>(.*?)</tr>", body.split("<tbody>")[1], re.S):
            rows.append([html.unescape(re.sub("<[^>]*>", "", t)).strip()
                         for t in re.findall(r"<td[^>]*>(.*?)</td>", tr, re.S)])
    return rows


def read_book(path, route, folds):
    cells = json.loads(path.read_text("utf8"))["cells"]

    def find(key):
        return next(i for i, c in enumerate(cells) if "".join(c["source"]).startswith(key))

    def keyed(i, n):
        rows = table_rows(cells[find("def audit_table") + i])
        data = {(int(r[0]), r[1], r[2]): r[3:] for r in rows}
        assert len(rows) == len(data) == n
        return data

    searches, scores, fits = keyed(0, 40), keyed(2, 45), keyed(4, 45)
    masks = table_rows(cells[find("universe =")])[:111]
    assert len({r[0] for r in masks}) == len(masks) == 111
    assert all(sum(map(int, r[1:6])) == int(r[6]) for r in masks)
    sizes = [sum(int(r[k]) for r in masks) for k in range(1, 6)]
    if route != "L1":
        assert sizes == [30 if route == "ANOVA" else 20] * 5
    summaries = table_rows(cells[find("def comparison")])
    assert len(summaries) == 9
    plan = [("Dummy", "Tam")] + list(product(ORDER, ["Tam", route]))
    records, stats, times = {}, {}, {}
    for model, method in plan:
        values = []
        for k, f in enumerate(folds, 1):
            key = k, model, method
            raw = scores[key]
            tp, fp, fn, tn = map(int, raw[:4])
            assert min(tp, fp, fn, tn) >= 0
            assert tp + fn == f["Doğ. 1"] and tn + fp == f["Doğ. 0"]
            ap, p, r, f1 = map(float, raw[4:])
            calc = [tp/max(1, tp+fp), tp/(tp+fn), 2*tp/(2*tp+fp+fn)]
            assert near(calc, [p, r, f1], atol=5.01e-9)
            width, tr, refit, total = map(float, fits[key])
            assert 0 < refit <= total and 0 <= ap <= 1 and 0 <= tr <= 1
            assert width == (111 if method == "Tam" else sizes[k-1])
            if model == "Dummy":
                assert not tp + fp and abs(ap - (tp+fn)/f["Doğrulama"]) < 5.01e-9
                assert abs(tr - f["Öğr. 1"]/f["Öğrenme"]) < 5.01e-9
            else:
                n, b, weight, cut, ir = searches[key]
                assert weight == ("None" if float(n) >= float(b) else "balanced")
                assert .65 <= float(ir) <= 1 and all(0 <= float(x) <= 1 for x in [n,b,cut])
            records[key] = (raw, fits[key][:2], searches.get(key))
            values.append([ap, *calc, tr-ap, refit, total, int(width)])
        cols = list(zip(*values))
        pair = model+"+"+method
        stats[pair] = {m: [statistics.mean(v), statistics.stdev(v)] for m,v in zip(METRICS, cols)}
        stats[pair]["gap"] = statistics.mean(cols[4])
        lo, hi = min(cols[7]), max(cols[7])
        stats[pair]["width"] = str(lo) if lo == hi else f"{lo}–{hi}"
        times[pair] = (sum(cols[5]), sum(cols[6]))
        row = summaries[len(stats)-1]
        assert row[:2] == [model+method, stats[pair]["width"]]
        # Defterde kat AP'leri 8, özetler 6 ondalık basamaklıdır.
        for j,m in enumerate(METRICS):
            obs = list(map(float, row[2+j].lstrip("★").split("±")))
            assert near(obs, stats[pair][m], atol=5.1e-7)
        assert abs(float(row[6])-stats[pair]["gap"]) < 5.11e-7
        assert all(abs(float(row[j+2])-sum(cols[j])) < .005001 for j in (5,6))
        signs = ("+" if stats[pair]["AP"][0] >= stats["Dummy+Tam"]["AP"][0]+.05 else "−")
        assert row[9] == signs + " / " + ("+" if stats[pair]["Recall"][0] >= .65 else "−")
    for row,s in zip(summaries, stats.values(), strict=True):
        for j,m in enumerate(METRICS):
            assert row[2+j].startswith("★") == (s[m][0] == max(t[m][0] for t in stats.values()))
    return stats, times, {k:v for k,v in records.items() if k[2] == "Tam"}


def decide(lock):
    folders = lock["input_sha256"]
    folds = lock["control"]["capraz_dogrulama"]["katlar"]
    assert len(folds) == 5 and sum(f["Doğrulama"] for f in folds) == 279339
    combined, times, sources, common = {}, {}, {}, None
    for i, method in enumerate(MEMBERS, 1):
        path = next(p for p in folders if p.endswith(f"_{i}.ipynb"))
        original = DOCS / "deney" / (path + ".json")
        assert sha256(original.read_bytes().replace(b"\r\n", b"\n")).hexdigest() == folders[path]
        book, durations, shared = read_book(ROOT/path, method, folds)
        assert (book, durations, shared) == read_book(original, method, folds)
        source = json.loads(original.read_text("utf8"))["cells"]
        current = json.loads((ROOT/path).read_text("utf8"))["cells"]
        assert len(source) == len(current)
        for a, b in zip(source[:-3], current[:-3], strict=True):
            if a["cell_type"] == "code":
                assert a == b, path
        sources[method] = (path, sum(v[1] for v in durations.values()))
        for name, duration in durations.items():
            times.setdefault(name, duration)  # Ortak Tam yollarında ilk kaynak 4A.
        assert len(shared) == 25 and sum(v[2] is not None for v in shared.values()) == 20
        if common is not None:
            assert shared == common, "Ortak dış sonuç veya aramalar farklı."
        common = shared
        for pair, summary in book.items():
            assert combined.setdefault(pair, summary) == summary
    assert len(combined) == 17
    floor = combined["Dummy+Tam"]["AP"][0] + .05

    def order(pair):
        s = combined[pair]
        return -s["AP"][0], -s["F1"][0], ORDER.index(pair.split("+")[0])

    picks = []
    for method in MEMBERS:
        eligible = [p for p,s in combined.items() if p.endswith("+"+method)
                    and s["AP"][0] >= floor and s["Recall"][0] >= .65]
        picks.append(min(eligible, key=order))
    preferred = min(picks, key=order)
    assert picks == ["LR+L1","RF+ANOVA","ET+RFE"] and preferred == "LR+L1"
    assert max(combined, key=lambda p: combined[p]["AP"][0]) == "LR+Tam"
    for other, finalist in [("LR+ANOVA",picks[1]), ("RF+RFE",picks[2])]:
        assert combined[other]["AP"][0] > combined[finalist]["AP"][0]
        assert combined[other]["Recall"][0] < .65
    assert combined == lock["nested_cv"]
    assert picks == list(lock["finalists"]) and preferred == lock["preferred"]
    assert lock["selection"]["min_ap"] == floor and lock["selection"]["min_recall"] == .65
    assert lock["selection"]["sort"] == ["AP desc", "F1 desc", ORDER]
    return combined, times, sources


def audit():
    lock = read_json("faz4d_karar.json",
                     "f3c95b2ed70f12bcaca9b23ee5616712e5022fef1e9e49b9ce8a531e6e49c0a6")["decision"]
    final = read_json("faz5a_sonuc.json",
                      "3d1ea2027736fc63a9301295199f82ba12bf3ee7fc31b5c503835395b1f32f39")
    stats, times, sources = decide(lock)
    assert final["preferred"] == lock["preferred"] and not lock["test_opened"]
    assert final["ap_floor"] == lock["selection"]["min_ap"] and final["recall_floor"] == .65
    assert final["operator"] == ">=" and final["positive_class"] == 1
    assert list(final["models"]) == list(lock["finalists"])
    for (key, v), width in zip(final["models"].items(), (81,30,20), strict=True):
        fixed = lock["finalists"][key]
        assert fixed["candidate"] == key and fixed["member"] == MEMBERS[key.split("+")[1]].split()[0]
        assert fixed["selected_count"] == len(set(fixed["selected_columns"])) == width
        assert v["threshold"] == fixed["threshold"] and v["threshold"].hex() == fixed["threshold_hex"]
        assert v["cv_4d"] == {m:stats[key][m][0] for m in METRICS}
        (tn,fp),(fn,tp) = v["matrix"]
        assert all(type(x) is int and x >= 0 for x in (tn,fp,fn,tp))
        assert v["support"] == dict(n=69835,negative=64483,positive=5352)
        assert (tn+fp,fn+tp) == (64483,5352)
        test = v["test"]
        assert set(test) == {*METRICS,"ROC_AUC"} and all(0 <= x <= 1 for x in test.values())
        assert near([test[m] for m in METRICS[1:]],
                    [tp/(tp+fp),tp/(tp+fn),2*tp/(2*tp+fp+fn)], atol=1e-14)
    assert all(max(final["models"],key=lambda k:final["models"][k]["test"][m]) == lock["preferred"]
               for m in (*METRICS,"ROC_AUC"))
    # Test sütunu yalnızca seçilen modele aittir. Kaynak JSON daha önce doğrulandı.
    for key, data in final["models"].items():
        path, _ = sources[key.split("+")[1]]
        cells = json.loads((ROOT/path).read_text("utf8"))["cells"]
        rows = table_rows(cells[-3])
        wanted = key.replace("+", "")
        assert len(rows) == 9 and sum(row[0] == wanted for row in rows) == 1
        score = "".join(f"{m} {data['test'][m]:.6f}" for m in (*METRICS, "ROC_AUC"))
        for row in rows:
            assert row[-1] == (score if row[0] == wanted else "—"), (path, row[0])
    return lock, final["models"], stats, times, sources


def pair(value):
    return f"{value[0]:.6f} ± {value[1]:.6f}"


def render(lock, final, stats, times, sources):
    floor = lock["selection"]["min_ap"]
    preferred = lock["preferred"]
    lead = final[preferred]["test"]
    lines = [
        "# §9 · HİM-VERSE ekip karşılaştırması", "",
        "**Tam lojistik regresyon, 17 yol arasında en yüksek dış çapraz doğrulama AP’sini verdi.** "
        "Ekip, her özellik seçimi yönteminden bir finalist belirledi. Bu üç aday arasında testten önce "
        f"seçilen **LR + L1**, tek test değerlendirmesinde {lead['AP']:.6f} AP ve "
        f"{lead['Recall']:.6f} duyarlılık elde etti. Tercih ve eşikler korundu.", "",
        "## Ekip tablosu", "",
        "ÇD hücreleri beş dış katın aritmetik ortalamasını ve örnek standart sapmasını (n−1) gösterir. "
        "TEST sütunları aynı 69.835 kayıttaki tek değerlendirmeye aittir. "
        "AP ortalama kesinliktir. Eğitim süresi, ilgili defterdeki beş dış yeniden eğitim (refit) "
        "süresinin saniye cinsinden toplamıdır. İç arama, tahmin ve tüm eğitimde son uyarlama bu süreye girmez. "
        "Nihai sütun sayısı, 279.339 eğitim kaydında yeniden öğrenilen kodlanmış sütun sayısıdır.", "",
        "| Üye | Yöntem | Nihai sütun | Model | AP ÇD | AP TEST | Kesinlik ÇD | Kesinlik TEST | "
        "Duyarlılık ÇD | Duyarlılık TEST | F1 ÇD | F1 TEST | ROC-AUC TEST | Eğitim ∑ refit (s) |",
        "|---|---|---:|---|" + "---:|" * 10]
    for key, row in final.items():
        model, method = key.split("+")
        cols = lock["finalists"][key]["selected_count"]
        cells = [MEMBERS[method], method, str(cols), model]
        for m in METRICS:
            cells += [pair(stats[key][m]), f"{row['test'][m]:.6f}"]
        cells += [f"{row['test']['ROC_AUC']:.6f}", f"{times[key][0]:.3f}"]
        lines.append("| " + " | ".join(cells) + " |")

    lines += ["", "LR lojistik regresyonu, DT karar ağacını, RF Random Forest’ı, ET Extra Trees’i belirtir. "
              "L1 katsayı büyüklüğüne göre seçim, ANOVA tek değişkenli F filtresi, "
              "RFE sığ karar ağacıyla özyinelemeli elemedir. Tam gösterimde 20 girdi 111 sütuna açılır.", "",
              "## 17 benzersiz yol", "",
              "Üç defterdeki 135 dış kat kaydı 27 özet verir. Aynı 25 dış kayıt ve 20 iç arama üç defterde "
              "eşleşti. Kukla ve dört tam yol birer kez sayıldı. ÇD sütun sayıları katlardaki aralığı gösterir. "
              "AP farkı, aynı dış katlarda eğitim AP’si eksi doğrulama AP’sinin ortalamasıdır.", "",
              f"**Hedefler yalnız ÇD için değerlendirildi.** Ortalama AP ≥ {floor:.9f} "
              "(kukla + 0,05) ve ortalama duyarlılık ≥ 0,65. Karar yuvarlamadan önce verildi. "
              "Son sütundaki TEST sırası AP, kesinlik, duyarlılık, F1’dir. — o yol için test yapılmadığını gösterir.", "",
              "| Yol | ÇD sütun | AP ÇD | Kesinlik ÇD | Duyarlılık ÇD | F1 ÇD | AP farkı | "
              "ÇD hedefleri | TEST (AP / P / R / F1) |",
              "|---|---:|---:|---:|---:|---:|---:|---|---|"]
    order = ["Dummy+Tam"] + [m+"+"+s for s in ("Tam", *MEMBERS) for m in ORDER]
    for key in order:
        row = stats[key]
        fail = [label for label, ok in [("AP", row["AP"][0] >= floor),
                                         ("duyarlılık", row["Recall"][0] >= .65)] if not ok]
        target = "Eksik " + " ve ".join(fail) if fail else "İkisi de"
        test = " / ".join(f"{final[key]['test'][m]:.6f}" for m in METRICS) if key in final else "—"
        cells = [f"**{key}**" if key in final else key, row["width"],
                 *(pair(row[m]) for m in METRICS), f"{row['gap']:+.6f}", target, test]
        lines.append("| " + " | ".join(cells) + " |")

    full, chosen = stats["LR+Tam"], stats[preferred]
    (tn,fp),(fn,tp) = final[preferred]["matrix"]
    lines += ["", "## Seçim, başarısız denemeler ve hata yorumu", "",
              "İçte üç kat ile sınıf ağırlığı arandı. Eşik yalnız iç kat dışı tahminlerden seçildi. "
              "4D’de tam yollar referans alındı. Her yöntemde iki ÇD hedefini sağlayanlar arasında "
              "önce AP, eşitlikte F1 ve ardından LR, DT, RF, ET sırası uygulandı. Üç finalist aynı kuralla "
              "karşılaştırıldı. Son ağırlık ve eşik için eğitimde yapılan ayrı beş katlı ayarlamanın "
              "puanları tabloda dış doğrulama olarak kullanılmadı.", "",
              f"- **Tam ve L1.** Tam LR’nin ÇD AP’si {full['AP'][0]:.6f}. LR + L1’in tam LR’ye göre "
              f"AP farkı {chosen['AP'][0]-full['AP'][0]:+.6f}, F1 farkı "
              f"{chosen['F1'][0]-full['F1'][0]:+.6f}. Küçük farklar kesin üstünlük göstermez. "
              "Tam LR için test sonucu yoktur.",
              "- **Elenen yollar.** ANOVA’da LR ve RFE’de RF kendi yöntemlerinde en yüksek AP’yi verdi. "
              f"ÇD duyarlılıkları sırasıyla {stats['LR+ANOVA']['Recall'][0]:.6f} ve "
              f"{stats['RF+RFE']['Recall'][0]:.6f} kaldığı için finalist olamadılar. "
              "Çoğunluk kuklası hiçbir pozitif kayıt yakalamadı.",
              f"- **Aşırı uyum.** Eğitim ile dış doğrulama arasındaki en büyük ortalama AP farkı "
              f"RF Tam’da {stats['RF+Tam']['gap']:.6f}, LR + L1’de {chosen['gap']:.6f}. "
              "RF’nin eğitim başarısının dış katlara aynı ölçüde taşınmaması aşırı uyum riskine işaret eder.",
              f"- **Test hataları.** LR + L1’in test AP’si ÇD ortalamasından "
              f"{chosen['AP'][0]-lead['AP']:.6f} düşük çıktı. {tp+fn} gerçek pozitifin {fn}’i kaçtı. "
              f"{fp+tp} pozitif tahminin {fp}’i yanlış alarmdı. Yanlış alarmların pozitif tahminlerdeki "
              f"payı %{100*fp/(tp+fp):.2f}, gerçek negatiflerdeki oranı %{100*fp/(tn+fp):.2f}. "
              "Bu oranların paydaları farklıdır.", "",
              "Dış katlar aynı eğitim örneklerini kısmen paylaşır. Standart sapma katlar arası değişimi "
              "betimler. Tek test ayrımı ve aynı ÇD sonuçlarıyla finalist belirlenmesi genelleme yorumunu "
              "sınırlar. RFE’de eşit sıfır önemleri sütun sırasına duyarlıdır. "
              "Ağırlıksız, kesitsel öz bildirimler klinik tanı veya nedensellik göstermez.", "",
              "## Kaynaklar ve doğrulama", "",
              "Codex desteğiyle hazırlanan bu özet kayıtlı genel sonuçları birleştirir. "
              "Defterlerdeki sekiz ondalıklı AP’ler ve karışıklık matrisi sayımları kullanıldı. "
              "Test AP ve ROC-AUC değerleri 5A kaydından gelir. Tek bir hata matrisi bu iki ölçüyü "
              "yeniden hesaplamaya yetmez.", ""]
    for method, (path, _) in sources.items():
        lines.append(f"- [{MEMBERS[method]} · {method} defteri](../{path})")
    lines += ["- [Ortak protokol](ortak_protokol.md) ve [bölme denetimi](bolme_kontrol.json)",
              "- [ÇD ve karar kaydı](faz4d_karar.json) ile [seçim gerekçesi](faz4d_karar.md)",
              "- [Test sonuçları](faz5a_sonuc.json) ve [genel hata analizi](faz5b_hata_analizi.md)",
              "- [Yazmasız denetim](../scripts/faz6a.py) · Depo kökünde `python -B scripts/faz6a.py --verify`"]
    return "\n".join(lines) + "\n"


def main():
    if not __debug__:
        raise RuntimeError("Python denetimleri açık olmalı.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", required=True)
    parser.parse_args()
    expected = render(*audit())
    assert REPORT.read_text("utf8") == expected, "Tablo ile kaynaklar uyuşmuyor."
    print("135 dış kayıt, 27 özet, 17 benzersiz yol, 3 finalist ve test matrisleri doğrulandı.")


if __name__ == "__main__":
    main()
