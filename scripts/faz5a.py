"""Faz 5A · Genel ölçüm ve yazmasız rapor denetimi. Codex desteğiyle hazırlandı."""
import argparse
import hashlib
import json
import math
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1] / "docs"
FINGERPRINT = "803387b22f5d0717c60770ed8485f12b5adebe5e21cc3abcc8cd2608533b4d16"
NAMES = ("LR+L1", "RF+ANOVA", "ET+RFE")
METRICS = ("AP", "Precision", "Recall", "F1", "ROC_AUC")


def classification(tn, fp, fn, tp):
    return dict(Precision=tp / max(tp + fp, 1), Recall=tp / (tp + fn),
                F1=2 * tp / (2 * tp + fp + fn))


def measure_fixed(labels, scores, threshold):
    """Bellekteki sabit sınıf 1 puanlarıyla ölç. Eşit puanlar birlikte işlenir."""
    if not 0 <= threshold <= 1:
        raise ValueError("Geçersiz eşik")
    bins = {}
    for y, p in zip(labels, scores, strict=True):
        if y not in (0, 1) or not 0 <= p <= 1:
            raise ValueError("Geçersiz sınıf veya olasılık")
        bins.setdefault(float(p), [0, 0])[int(y)] += 1
    negative = sum(pair[0] for pair in bins.values())
    positive = sum(pair[1] for pair in bins.values())
    if not (positive and negative):
        raise ValueError("İki sınıf da gerekli")
    tp = fp = hits = calls = concordance2 = 0
    ap = 0.0
    for score in sorted(bins, reverse=True):
        neg, pos = bins[score]
        if score >= threshold:
            tp += pos
            fp += neg
        # Yüksek puanlı pozitif tam, eşit puanlı pozitif yarım katkı verir.
        concordance2 += neg * (2 * hits + pos)
        hits += pos
        calls += pos + neg
        ap += (pos / positive) * (hits / calls)
    tn, fn = negative - fp, positive - tp
    return dict(test=dict(AP=ap, ROC_AUC=concordance2 / (2 * positive * negative),
                          **classification(tn, fp, fn, tp)),
                matrix=[[tn, fp], [fn, tp]],
                support=dict(n=positive + negative, positive=positive, negative=negative))


def synthetic():
    # Eşiğe eşit puanlar pozitif olmalı.
    result = measure_fixed([1, 0, 1, 0], [.8, .5, .5, .1], .5)
    assert result["matrix"] == [[1, 1], [0, 2]]
    expected = dict(AP=5/6, ROC_AUC=7/8, Precision=2/3, Recall=1., F1=.8)
    for k, v in expected.items():
        assert math.isclose(result["test"][k], v, abs_tol=1e-14)
    constant = measure_fixed([0, 1], [.2, .2], .5)
    assert constant["test"] == dict(AP=.5, Precision=0., Recall=0., F1=0., ROC_AUC=.5)


def validate(data):
    # Özet, matristen hesaplanamayan sıralama ölçülerini de kapsar.
    canonical = json.dumps(data, sort_keys=True, allow_nan=False).encode()
    assert hashlib.sha256(canonical).hexdigest() == FINGERPRINT
    assert data["preferred"] == NAMES[0] and set(data["models"]) == set(NAMES)
    assert data["positive_class"] == 1 and data["operator"] == ">="
    for row in data["models"].values():
        (tn, fp), (fn, tp) = row["matrix"]
        assert all(type(v) is int and v >= 0 for v in (tn, fp, fn, tp))
        assert row["support"] == dict(negative=tn+fp, positive=fn+tp, n=tn+fp+fn+tp)
        assert row["support"] == data["models"][NAMES[0]]["support"]
        assert row["support"]["n"] == 69835 and 0 <= row["threshold"] <= 1
        assert set(row["test"]) == set(METRICS) and set(row["cv_4d"]) == set(METRICS[:-1])
        for block in ("test", "cv_4d"):
            assert all(0 <= v <= 1 for v in row[block].values())
        for k, v in classification(tn, fp, fn, tp).items():
            assert math.isclose(row["test"][k], v, rel_tol=0, abs_tol=1e-14)


def report(data):
    rows = data["models"]
    support = rows[NAMES[0]]["support"]
    def count(key):
        return f"{support[key]:,}".replace(",", ".")

    lines = [
        "# HİM-VERSE · Faz 5A | BRFSS 2025 genel test sonuçları", "",
        "**Testten önce belirlenen tercih LR + L1 olarak kaldı.** Üç adayın tamamı AP hedefini geçti. "
        "Hiçbiri 0,65 duyarlılık hedefine ulaşmadı. LR + L1 bu hedefi yaklaşık 0,18 yüzde puanla kaçırdı.", "",
        f"Üç aday aynı {count('n')} kişilik test kümesinde birer kez değerlendirildi. "
        f"Pozitif sınıfta {count('positive')}, negatif sınıfta {count('negative')} kişi vardı. "
        "Sınıf 1, en az iki kronik hastalık grubunu bildiren katılımcıları gösterir. "
        "Ayarlar ve eşikler [Faz 4D kararında](faz4d_karar.md) sabitlendi. Teste göre değiştirilmedi.", "",
        "## Test ölçütleri", "",
        "AP, sınıf 1 için ortalama kesinliktir. ROC-AUC ve AP olasılık sıralamasına dayanır. "
        "Kesinlik, duyarlılık ve F1 için sınıf 1 olasılığı eşiğe eşit veya büyükse pozitif karar verildi.", "",
        "| Aday | Eşik | AP | Kesinlik | Duyarlılık | F1 | ROC-AUC |",
        "|---|---:|---:|---:|---:|---:|---:|"]
    for name in NAMES:
        row = rows[name]
        values = " | ".join(f"{row['test'][k]:.8f}" for k in METRICS)
        lines.append(f"| {name} | {row['threshold']!r} | {values} |")
    lines += ["", "## Genel hata matrisleri", "",
              "Satırlar gerçek, sütunlar tahmin edilen sınıflardır. Her iki eksen 0, 1 sırasındadır.", "",
              "| Aday | TN | FP | FN | TP | Matris |", "|---|---:|---:|---:|---:|---|"]
    for name in NAMES:
        matrix = rows[name]["matrix"]
        (tn, fp), (fn, tp) = matrix
        lines.append(f"| {name} | {tn} | {fp} | {fn} | {tp} | `{matrix}` |")
    lines += ["", "## Eğitimdeki dış doğrulama ile kıyas", "",
              f"AP alt sınırı {data['ap_floor']:.9f} olarak korundu (4D kukla ortalaması + 0,05). "
              "CV sütunları beş dış katın ortalamalarını, farklar test eksi CV değerlerini gösterir.", "",
              "| Aday | CV AP | CV kesinlik | CV duyarlılık | CV F1 | AP farkı | Duyarlılık farkı |",
              "|---|---:|---:|---:|---:|---:|---:|"]
    for name in NAMES:
        ref, test = rows[name]["cv_4d"], rows[name]["test"]
        cv = " | ".join(f"{ref[k]:.8f}" for k in METRICS[:-1])
        lines.append(f"| {name} | {cv} | {test['AP']-ref['AP']:+.8f} | {test['Recall']-ref['Recall']:+.8f} |")
    lines += ["", "## Yorum sınırları ve doğrulama", "",
              "Tek test ayrımında gözlenen farklar kesin üstünlük göstermez. Ağırlıksız kesitsel öz bildirimler "
              "hatırlama ve yanıt yanlılığından etkilenebilir. Bu sonuçlar klinik tanı veya nedensellik göstermez.", "",
              "Codex desteğiyle hazırlanan [genel doğrulama betiği](../scripts/faz5a.py) sentetik örneği, "
              "[genel JSON](faz5a_sonuc.json) özetini, matrisleri, destekleri ve raporu yazmadan denetler. "
              "AP ve ROC-AUC tek eşikteki matristen yeniden hesaplanamaz. Bu iki ölçüt için yayımlanan "
              "değerlerin bütünlüğü kontrol edilir. Komut gerçek testi tekrarlamaz.", "",
              "```powershell", r"python -B scripts\faz5a.py --verify", "```", ""]
    return "\n".join(lines)


def main():
    if not __debug__:
        raise RuntimeError("Doğrulama için Python optimizasyonunu kapatın.")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verify", action="store_true", required=True)
    parser.parse_args()
    synthetic()
    data = json.loads((DOCS / "faz5a_sonuc.json").read_text("utf8"))
    validate(data)
    assert report(data) == (DOCS / "faz5a_sonuc.md").read_text("utf8")
    print("Sentetik ölçüm, genel JSON, matrisler ve rapor doğrulandı.")


if __name__ == "__main__":
    main()
