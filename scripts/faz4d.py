"""HİM-VERSE • Faz 4D. Ekip için eğitim kararı ve yeniden üretim aracı.

Faz 2B ve 4A–4C ortak kodundan Codex desteğiyle uyarlanmıştır.
Test öncesi seçim, docs/deney altındaki değişmez eğitim defterleriyle denetlenir.
"""
import argparse
import csv
import gc
import html
import json
import math
import re
import statistics
import warnings
from time import perf_counter

from pathlib import Path
from itertools import product
from hashlib import sha256, file_digest
from importlib.metadata import version
import os
import sys
import platform
import struct
import numpy as np
import pandas as pd
import sklearn
from sklearn.model_selection import train_test_split, StratifiedKFold
from scipy import sparse
from threadpoolctl import threadpool_limits
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestClassifier, ExtraTreesClassifier
from sklearn.feature_selection import SelectFromModel, SelectKBest, f_classif, RFE
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (average_precision_score, precision_recall_curve, confusion_matrix,
                             precision_recall_fscore_support)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

BASE = "18680f0eec1d96fceb395641f32cd3d65d922114"
INPUTS = {
    "HakanDolay_23040301075_HIM-VERSE_FET445_1.ipynb": "1ccd69dcc2b8e1e238fb8a42decbd0522aeda598b00b934f5f244cc1af7308f2",
    "IremAltuntas_23040301098_HIM-VERSE_FET445_3.ipynb": "ee14a22aef70429be86dad1aa02948c62fe4bde2bec120ba5b941f8145abbd8a",
    "MertBilge_23040301097_HIM-VERSE_FET445_2.ipynb": "7391537006dae8e17e898bf4886e5ac7a680facb977b62ebde1cd4fa4b8fad2b",
    "docs/bolme_kontrol.json": "7ddb00cb9831e7998200a168009ac8fd093071774a50dfab5cf096ff39ea5e0e",
    "docs/ortak_protokol.md": "41d0f3657d6e139d0529ed76ad2bbf6b1191118b2ee90c8f7ce468006aeaf1d2",
    "docs/veri_sozlugu.csv": "4656e6f29233649a24c0dab9f087fdab7e41334ffccf75005038a75faf63bf41"
}
JSON_PATH = Path("docs/faz4d_karar.json")
REPORT = JSON_PATH.with_suffix(".md")
MEMBERS = {"L1": "Hakan", "ANOVA": "Mert", "RFE": "İrem"}
ORDER = ["LR", "DT", "RF", "ET"]
METRICS = ["AP", "Precision", "Recall", "F1"]
QUESTIONS = "DIABETE4 CVDINFR4 CVDCRHD4 CHCCOPD3 CHCKDNY2".split()
GROUPS = ["DIABETES", "HEART", "COPD", "KIDNEY"]
COUNT, TARGET = "POSITIVE_GROUPS", "MULTI_CHRONIC"
NUM = ["_BMI5", "SLEPTIM1", "CHILDREN"]
CAT = ("_AGEG5YR SEXVAR _RACE EDUCA INCOME3 EMPLOY1 MARITAL RENTHOM1 "
       "_SMOKER3 ECIGNOW3 PRIMINS2 PERSDOC3 CHECKUP1").split()
BIN = ["VETERAN3", "EXERANY2", "DRNKANY6", "MEDCOST1"]
FEATURES = NUM + CAT + BIN
RAW = QUESTIONS + FEATURES
ALL = RAW + GROUPS + [COUNT, TARGET]
assert len(set(RAW)) == 25 and len(set(ALL)) == 31
assert (len(NUM), len(CAT), len(BIN)) == (3, 13, 4)


def prepare():
    ROOT = Path.cwd()
    ENV = (ROOT / ".venv").resolve()
    assert Path(sys.prefix).resolve() == ENV and sys.prefix != sys.base_prefix
    assert Path(sys.executable).resolve() == (ENV / "Scripts/python.exe").resolve()
    assert platform.python_version() == "3.12.10" and struct.calcsize("P") == 8
    assert platform.machine() == "AMD64" and pd.__version__ == "3.1.2" and sklearn.__version__ == "1.10.0"
    assert all(Path(m.__file__).resolve().is_relative_to(ENV) for m in (np, pd, sklearn))
    versions = {"Python": platform.python_version(), "platform": platform.system() + " x64",
                **{p: version(p) for p in ("numpy", "pandas", "scikit-learn", "ipykernel", "nbformat", "nbclient")}}
    print("Proje çekirdeği doğrulandı. Python", versions["Python"], "· pandas", pd.__version__,
          "· scikit-learn", sklearn.__version__)

    def locate():
        options = (Path("../him-verse/LLCP2025.XPT"),)
        found = [p for p in options if os.path.lexists(p)]
        if not found:
            raise FileNotFoundError("LLCP2025.XPT kaynak klasöründe bulunamadı.")
        if len(found) != 1:
            raise ValueError("İki kaynak bulundu. Çalışmadan önce tek kaynak belirleyin.")
        p = found[0]
        if not p.is_file() or any(d.is_symlink() or d.is_junction() for d in (p, *p.parents)):
            raise ValueError("Yönlendirilmiş veya geçersiz kaynak.")
        return p

    source = locate()
    expected = "D99262F8854F018A600C3538EE78E4308569AF700ABE6B92B36180336C24DEC2"
    with source.open("rb") as stream:
        source_sha = file_digest(stream, "sha256").hexdigest().upper()
    assert source.stat().st_size == 799971280 and source_sha == expected, "Yerel kaynak uyuşmadı."
    print("Tek kaynak doğrulandı. 5 hedef sorusu ve 20 girdi seçildi.")

    DIAB_CODES = [1, 2, 3, 4, 7, 9]
    OTHER_CODES = [1, 2, 7, 9]

    def scalar(d, a, b, c, k):
        for i, value in enumerate((d, a, b, c, k)):
            if not pd.isna(value) and value not in (DIAB_CODES if i == 0 else OTHER_CODES):
                raise ValueError("Tanımsız hedef kodu")
        def binary(v):
            if pd.isna(v) or v in (7, 9):
                return None
            return int(v == 1)
        diabetes = None if pd.isna(d) or d in (7, 9) else int(d == 1)
        pair = (binary(a), binary(b))
        heart = 1 if 1 in pair else (0 if pair == (0, 0) else None)
        groups = (diabetes, heart, binary(c), binary(k))
        label = None if None in groups else int(sum(groups) >= 2)
        return (*groups, label)

    def check_codes(s, allowed):
        bad = int((s.notna() & ~s.isin(allowed)).sum())
        if bad:
            raise ValueError(f"{s.name} alanında {bad} tanımsız kod")

    def outcomes(frame):
        missing = set(QUESTIONS) - set(frame.columns)
        if missing:
            raise KeyError(sorted(missing))
        for name in QUESTIONS:
            check_codes(frame[name], DIAB_CODES if name == "DIABETE4" else OTHER_CODES)
        d, a, b, c, k = (frame[name] for name in QUESTIONS)
        heart = pd.Series(np.nan, index=frame.index)
        heart.loc[a.eq(2) & b.eq(2)] = 0
        heart.loc[a.eq(1) | b.eq(1)] = 1
        result = pd.DataFrame({
            "DIABETES": d.map({1: 1, 2: 0, 3: 0, 4: 0}),
            "HEART": heart, "COPD": c.map({1: 1, 2: 0}), "KIDNEY": k.map({1: 1, 2: 0})
        })
        result[COUNT] = result[GROUPS].sum(axis=1, min_count=4)
        result[TARGET] = result[COUNT].ge(2).astype(float).where(result[COUNT].notna())
        return result

    def must_fail(error, func, *args):
        try:
            func(*args)
        except error:
            return
        raise AssertionError("Beklenen kontrol hatası oluşmadı.")

    cases = list(product(DIAB_CODES + [None], *([OTHER_CODES + [None]] * 4)))
    assert len(cases) == 4375
    mock = pd.DataFrame(cases, columns=QUESTIONS, dtype=float)
    reference = pd.DataFrame([scalar(*r) for r in cases], columns=GROUPS + [TARGET], dtype=float)
    actual = outcomes(mock)[GROUPS + [TARGET]]
    assert actual.isna().equals(reference.isna())
    pd.testing.assert_frame_equal(actual, reference, check_dtype=False, check_exact=True)
    manual = [(3,1,1,2,2), (1,1,7,2,2), (1,2,9,1,2),
              (2,2,2,1,1), (4,2,2,1,2), (None,1,2,1,1)]
    wanted = np.array([0, 1, np.nan, 1, 0, np.nan])
    np.testing.assert_array_equal(outcomes(pd.DataFrame(manual, columns=QUESTIONS))[TARGET], wanted)
    np.testing.assert_array_equal([np.nan if scalar(*r)[-1] is None else scalar(*r)[-1] for r in manual], wanted)
    for q in QUESTIONS:
        must_fail(KeyError, outcomes, mock.drop(columns=q))
        must_fail(ValueError, outcomes, mock.iloc[:1].assign(**{q: 6}))
    must_fail(ValueError, scalar, 6, 1, 2, 2, 2)
    print("4.375 kombinasyon, 6 elle tanımlı örnek, eksik sütun ve tanımsız kod sınamaları geçti.")

    def read_source(path):
        parts, schema, offset = [], None, 0
        with path.open("rb") as stream, pd.read_sas(stream, format="xport", encoding=None, chunksize=10000) as reader:
            for part in reader:
                cols = tuple(part.columns)
                assert len(cols) == len(set(cols)) == 283 and all(c.strip() for c in cols)
                if schema is None:
                    schema = cols
                    if set(RAW) - set(cols):
                        raise KeyError(sorted(set(RAW) - set(cols)))
                assert cols == schema, "Parçalar arasında alan sırası değişti."
                small = part.loc[:, QUESTIONS].copy()
                small.index = pd.RangeIndex(offset, offset + len(part), name="SOURCE_POS")
                parts.append(small)
                offset += len(part)
        assert offset == 356158
        raw = pd.concat(parts, axis=0)
        assert raw.index.equals(pd.RangeIndex(offset)) and list(raw) == QUESTIONS
        return raw, schema, len(parts)

    raw, schema, chunks = read_source(source)
    excluded_names = [s for s in schema if s not in RAW]
    assert len(excluded_names) == len(set(excluded_names)) == 258 and "_MICHD" in excluded_names
    print(f"{len(raw):,} kayıt · {len(schema)} sütun · {chunks} parça · {len(QUESTIONS)} hedef sorusu bellekte")

    labels = outcomes(raw[QUESTIONS])
    groups = labels[GROUPS]
    complete = groups.notna().all(axis=1)
    assert complete.equals(labels[TARGET].notna()) and complete.equals(labels[COUNT].notna())
    summary = pd.DataFrame({"Pozitif": groups.eq(1).sum(), "Negatif": groups.eq(0).sum(),
                            "Belirsiz": groups.isna().sum()})
    assert summary.sum(axis=1).eq(len(raw)).all()
    excluded = int((~complete).sum())
    overlap = int(groups.isna().sum(axis=1).gt(1).sum())

    print(f"Birden çok belirsiz grup taşıyan {overlap:,} kişi var. Benzersiz dışlama sayısı {excluded:,}.")

    valid_src = raw.index.to_numpy()[complete.to_numpy()]
    y = labels.loc[complete, TARGET].to_numpy(dtype=np.int8)
    hist = np.bincount(labels.loc[complete, COUNT].to_numpy(dtype=int), minlength=5)
    classes = np.bincount(y, minlength=2)
    assert len(hist) == 5 and hist.sum() == len(y) and len(y) + excluded == len(raw)
    assert [hist[:2].sum(), hist[2:].sum()] == classes.tolist()
    assert np.all(np.diff(valid_src) > 0)


    print(f"Geçerli hedef sayısı {len(y):,}.")
    # Önerideki sayıları yalnız bağımsız hesap bittikten sonra karşılaştır.
    if (excluded, len(y), *classes) != (6984, 349174, 322416, 26758):
        raise ValueError("Öneri ile fark var. Ayrımdan önce kodları, maskeyi ve sırayı inceleyin.")

    SEED, TEST_SIZE, K = 42, 0.20, 5
    positions = np.arange(len(y), dtype=np.int64)

    def split_positions():
        return train_test_split(positions, test_size=TEST_SIZE, shuffle=True, stratify=y, random_state=SEED)

    def make_folds(training_labels):
        cv = StratifiedKFold(n_splits=K, shuffle=True, random_state=SEED)
        return list(cv.split(np.arange(len(training_labels)), training_labels))

    def digest(ids):
        return sha256(np.asarray(ids, dtype="<i8").tobytes(order="C")).hexdigest()

    train_pos, test_pos = split_positions()
    assert (len(train_pos), len(test_pos)) == (279339, 69835)
    assert all(len(a) == len(np.unique(a)) for a in (train_pos, test_pos))
    assert not np.intersect1d(train_pos, test_pos).size
    assert np.array_equal(np.union1d(train_pos, test_pos), positions)
    train_src, test_src = valid_src[train_pos], valid_src[test_pos]
    assert not np.intersect1d(train_src, test_src).size
    assert np.array_equal(np.union1d(train_src, test_src), valid_src)
    assert np.array_equal(raw.index.take(train_src), train_src)
    y_train = y[train_pos]
    print(f"Eğitim {len(train_src):,} · test {len(test_src):,} · kesişim 0 · tam kapsama")

    folds = make_folds(y_train)
    learn_hits = np.zeros(len(train_src), dtype=int)
    val_hits = np.zeros_like(learn_hits)
    fold_rows, fold_sha = [], {}
    for i, (learn, val) in enumerate(folds, 1):
        assert not np.intersect1d(learn, val).size
        assert np.array_equal(np.union1d(learn, val), np.arange(len(y_train)))
        assert len(learn) + len(val) == len(y_train)
        ls, vs = train_src[learn], train_src[val]
        assert not np.intersect1d(ls, vs).size
        assert not np.intersect1d(np.concatenate([ls, vs]), test_src).size
        np.add.at(learn_hits, learn, 1)
        np.add.at(val_hits, val, 1)
        fold_rows.append([i, len(ls), *np.bincount(y_train[learn], minlength=2).tolist(),
                          len(vs), *np.bincount(y_train[val], minlength=2).tolist()])
        fold_sha[f"kat_{i}_ogrenme"] = digest(ls)
        fold_sha[f"kat_{i}_dogrulama"] = digest(vs)
    assert np.all(learn_hits == 4) and np.all(val_hits == 1)
    fold_table = pd.DataFrame(fold_rows, columns=["Kat", "Öğrenme", "Öğr. 0", "Öğr. 1",
                                                  "Doğrulama", "Doğ. 0", "Doğ. 1"])

    print("Her eğitim kaydı 1 kez doğrulamada, 4 kez öğrenmede. Kat içi ve test kesişimleri sıfır.")

    again_train, again_test = split_positions()
    assert np.array_equal(train_pos, again_train) and np.array_equal(test_pos, again_test)
    again_folds = make_folds(y[again_train])
    for original, repeated in zip(folds, again_folds, strict=True):
        for a, b in zip(original, repeated, strict=True):
            assert np.array_equal(a, b)
            assert np.array_equal(train_src[a], valid_src[again_train[b]])
    hashes = {"gecerli": digest(valid_src), "egitim": digest(train_src), "test": digest(test_src), **fold_sha}
    assert len(hashes) == 13
    print("Ayrım ve beş kat ikinci çalıştırmada aynı sırada üretildi. 13 sıra özeti hazır.")

    FORBIDDEN = set(QUESTIONS + GROUPS + [COUNT, TARGET, "SOURCE_POS"]) | set(excluded_names)
    assert "_MICHD" in FORBIDDEN and not FORBIDDEN.intersection(FEATURES)
    assert {"SEQNO", "_PSU", "_STSTR", "_LLCPWT", "DIABAGE4", "INSULIN1"} <= FORBIDDEN

    # Alt ve üst sınırlar dahildir. Son iki öğe ek geçerli kodlar ve özel eksik kodlardır.
    rules = {
        "_BMI5": (1200, 9999, [], []), "SLEPTIM1": (1, 24, [], [77, 99]),
        "CHILDREN": (1, 87, [88], [99]), "_AGEG5YR": (1, 13, [], [14]),
        "SEXVAR": (1, 2, [], []), "_RACE": (1, 8, [], [9]),
        "EDUCA": (1, 6, [], [9]), "INCOME3": (1, 11, [], [77, 99]),
        "EMPLOY1": (1, 8, [], [9]), "MARITAL": (1, 6, [], [9]),
        "RENTHOM1": (1, 3, [], [7, 9]), "_SMOKER3": (1, 4, [], [9]),
        "ECIGNOW3": (1, 4, [], [7, 9]), "PRIMINS2": (1, 10, [88], [77, 99]),
        "PERSDOC3": (1, 3, [], [7, 9]), "CHECKUP1": (1, 4, [8], [7, 9]),
        **{n: (1, 2, [], [7, 9]) for n in BIN}
    }
    assert list(rules) == FEATURES

    def recode(frame):
        if list(frame) != FEATURES or frame.attrs.get("recoded"):
            raise ValueError("Yalnız sıralı ham eğitim girdileri kabul edilir.")
        out = frame.copy()
        for name, (lo, hi, extra, special) in rules.items():
            s = frame[name]
            check_codes(s, [*range(lo, hi + 1), *extra, *special])
            clean = s.mask(s.isin(special))
            if name == "_BMI5":
                clean = clean / 100
            elif name == "CHILDREN":
                clean = clean.replace(88, 0)
            elif name in BIN:
                clean = clean.map({1: 1, 2: 0})
            elif name in CAT:
                clean = pd.Categorical(clean, categories=[*range(lo, hi + 1), *extra])
            out[name] = clean
            assert out[name].isna().equals(s.isna() | s.isin(special))
        out.attrs["recoded"] = True
        return out

    examples = pd.DataFrame(np.nan, index=range(5), columns=FEATURES)
    for n, values in {
        "_BMI5": [2500, 1200, 9999], "CHILDREN": [88, 77, 99], "SLEPTIM1": [7, 9, 77, 99],
        "PRIMINS2": [88, 7, 77, 99], "CHECKUP1": [8, 1, 7, 9], "_AGEG5YR": [9, 14],
        "EMPLOY1": [7, 9], "INCOME3": [9, 7, 77, 99], **{n: [1, 2, 7, 9] for n in BIN}
    }.items():
        examples.loc[:len(values)-1, n] = values
    probe = recode(examples)
    assert probe.loc[0, "CHILDREN"] == 0 and probe.loc[1, "CHILDREN"] == 77
    assert probe.loc[0, "PRIMINS2"] == 88 and probe.loc[0, "CHECKUP1"] == 8
    assert probe.loc[0, "_AGEG5YR"] == 9 and probe.loc[0, "EMPLOY1"] == 7
    assert probe.loc[0, "INCOME3"] == 9 and probe["SLEPTIM1"].iloc[:2].tolist() == [7, 9]
    assert probe["_BMI5"].iloc[:3].tolist() == [25, 12, 99.99]
    assert probe.iloc[-1].isna().all() and examples.loc[0, "CHILDREN"] == 88
    for n in BIN:
        assert probe[n].iloc[:2].tolist() == [1, 0] and probe[n].iloc[2:].isna().all()
    for n, (_, _, _, special) in rules.items():
        for code in special:
            assert pd.isna(recode(examples.iloc[:1].assign(**{n: code})).iloc[0][n])
        must_fail(ValueError, recode, examples.assign(**{n: -1}))
    must_fail(ValueError, recode, probe)
    must_fail(ValueError, recode, examples.assign(_MICHD=1))
    print("88 ayrımı, geçerli 7/9/77, BKİ sınırları, ikili kodlar, boşlar ve çift dönüşüm denetlendi.")

    # İlk geçiş yalnız hedef içindir. İkinci geçişte öğrenme satırlarını
    # parça içinde seç, sonra ortak eğitim sırasına geri dön.
    def training_only():
        parts, start = [], 0
        with source.open("rb") as stream, pd.read_sas(stream, format="xport", encoding=None, chunksize=10000) as reader:
            for part in reader:
                assert tuple(part.columns) == schema
                take = train_src[(train_src >= start) & (train_src < start + len(part))]
                subset = part.iloc[take-start].loc[:, FEATURES].copy()
                subset.index = take
                parts.append(subset)
                start += len(part)
        assert start == len(raw)
        return pd.concat(parts, verify_integrity=True).loc[train_src]

    X_train_raw = training_only()
    assert list(X_train_raw) == FEATURES and not set(X_train_raw).intersection(FORBIDDEN)
    assert np.array_equal(X_train_raw.index, train_src)
    assert np.array_equal(y_train, labels.loc[X_train_raw.index, TARGET].to_numpy())
    X_train = recode(X_train_raw)
    assert X_train.index.equals(X_train_raw.index) and list(X_train) == FEATURES
    assert len(X_train) == len(y_train)
    n_train = len(y_train)

    def audit_missing(name):
        if name in GROUPS + [COUNT, TARGET]:
            return [None, None, int(labels.loc[train_src, name].isna().sum())]
        s = raw.loc[train_src, name] if name in QUESTIONS else X_train_raw[name]
        special = [7, 9] if name in QUESTIONS else rules[name][3]
        blank = int(s.isna().sum())
        extra = int((s.notna() & s.isin(special)).sum())
        if name in QUESTIONS:
            known = [1, 2, 3, 4] if name == "DIABETE4" else [1, 2]
            missing = int((~s.isin(known)).sum())
        else:
            missing = int(X_train[name].isna().sum())
        assert blank + extra == missing, name
        return [blank, extra, missing]

    missing_stats = {name: audit_missing(name) for name in ALL}
    assert all(missing_stats[name][2] == 0 for name in GROUPS + [COUNT, TARGET])
    report = pd.DataFrame.from_dict(missing_stats, orient="index", columns=["Ham boş", "Özel kod", "Eksik"]).astype("Int64")
    report["Eksik (%)"] = (report["Eksik"] * 100 / n_train).round(4)
    print(f"Payda {n_train:,} eğitim kaydı. Girdiler dönüşüm sonrası eksikliğe göre sıralandı.")


    control = {
        "surumler": versions,
        "kaynak": {"dosya": source.name, "bayt": source.stat().st_size, "sha256": source_sha,
                   "satir": len(raw), "sutun": len(schema), "parca": chunks},
        "alanlar": {"sorular": QUESTIONS, "girdiler": FEATURES, "gruplar": GROUPS, "toplam": COUNT, "hedef": TARGET},
        "hedef": {"gruplar": summary.to_dict(orient="index"), "birden_cok_belirsiz": overlap,
                  "dislanan": excluded, "gecerli": len(y), "sinif_0": int(classes[0]), "sinif_1": int(classes[1]),
                  "pozitif_grup_histogrami": {str(i): int(n) for i, n in enumerate(hist)}},
        "ayrim": {"algoritma": "train_test_split", "test_size": TEST_SIZE, "shuffle": True, "stratify": "y",
                  "random_state": SEED, "egitim": n_train, "test": len(test_pos), "kesisim": 0},
        "capraz_dogrulama": {"algoritma": "StratifiedKFold", "n_splits": K, "shuffle": True,
                             "random_state": SEED, "katlar": fold_table.to_dict(orient="records"),
                             "kat_ici_kesisim": 0, "test_kesisimi": 0, "dogrulama_tekrari": 1, "ogrenme_tekrari": 4},
        "sira_kurali": "Sıfır tabanlı ham kaynak konumu. Dönen sırayı koru. SHA-256(np.asarray(ids, dtype='<i8').tobytes(order='C'))",
        "sira_sha256": hashes, "ayni_sira_dogrulandi": True,
        "sentetik": {"kombinasyon": len(cases), "elle_belirlenen": len(manual), "kod_kontrolleri": True}
    }
    print("Ortak ayrım doğrulandı. Test kümesi Faz 5'e kadar kapalı.")

    locked = json.loads(Path("docs/bolme_kontrol.json").read_text(encoding="utf-8"))
    with Path("docs/veri_sozlugu.csv").open(encoding="utf-8", newline="") as stream:
        fields = list(csv.DictReader(stream))
    assert control == locked and len(control["sira_sha256"]) == 13
    assert [r["alan"] for r in fields] == ALL and len(set(ALL)) == 31
    assert [r["alan"] for r in fields if r["rol"] == "Girdi"] == list(X_train) == FEATURES
    assert set(X_train).isdisjoint(FORBIDDEN) and X_train.shape == (279339, 20)
    assert np.array_equal(X_train.index, train_src)
    assert np.array_equal(labels.loc[train_src, TARGET].to_numpy(), y_train)
    assert np.bincount(y_train).tolist() == [257933, 21406] and len(test_pos) == 69835
    for r in fields:
        assert int(r["egitim_paydasi"]) == len(y_train)
        assert int(r["donusum_sonrasi_eksik"]) == missing_stats[r["alan"]][2]
    assert len(folds) == 5 and all(np.array_equal(i, j) for a, b in zip(folds, again_folds)
                                  for i, j in zip(a, b))
    # Model tarafında herhangi bir kaynak satır numarası veya test nesnesi gerekmez.
    X_train = X_train.astype("float64").reset_index(drop=True)
    del X_train_raw, raw, labels, groups, complete, valid_src, train_src, test_src, y, positions
    del train_pos, test_pos, again_train, again_test, again_folds, ls, vs
    gc.collect()
    print("13 sıra özeti, 31 alan ve 5 dış kat eşleşti. 279.339 eğitim kaydı, 21.406 pozitif.")
    return X_train, y_train, folds, control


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
    records, stats = {}, {}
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
            assert np.allclose(calc, [p, r, f1], atol=5.01e-9, rtol=0)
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
        row = summaries[len(stats)-1]
        assert row[:2] == [model+method, stats[pair]["width"]]
        # Defterde kat AP'leri 8, özetler 6 ondalık basamaklıdır.
        for j,m in enumerate(METRICS):
            obs = list(map(float, row[2+j].lstrip("★").split("±")))
            assert np.allclose(obs, stats[pair][m], atol=5.1e-7, rtol=0)
        assert abs(float(row[6])-stats[pair]["gap"]) < 5.11e-7
        assert all(abs(float(row[j+2])-sum(cols[j])) < .005001 for j in (5,6))
        signs = ("+" if stats[pair]["AP"][0] >= stats["Dummy+Tam"]["AP"][0]+.05 else "−")
        assert row[9] == signs + " / " + ("+" if stats[pair]["Recall"][0] >= .65 else "−")
    for row,s in zip(summaries, stats.values(), strict=True):
        for j,m in enumerate(METRICS):
            assert row[2+j].startswith("★") == (s[m][0] == max(t[m][0] for t in stats.values()))
    return stats, {k:v for k,v in records.items() if k[2] == "Tam"}


def locked_input(name):
    return Path("docs/deney", name + ".json") if name.endswith(".ipynb") else Path(name)


def decide():
    for name, expected in INPUTS.items():
        assert sha256(locked_input(name).read_bytes().replace(b"\r\n", b"\n")).hexdigest() == expected, name
    locked = json.loads(Path("docs/bolme_kontrol.json").read_text("utf8"))
    combined, common = {}, None
    for i, method in enumerate(MEMBERS, 1):
        book, shared = read_book(next(locked_input(p) for p in INPUTS if p.endswith(f"_{i}.ipynb")),
                                 method, locked["capraz_dogrulama"]["katlar"])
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
    print("135 dış kayıt, 27 özet, 25 ortak kayıt, 20 ortak arama, 17 yol doğrulandı.", flush=True)
    print("Finalistler", picks, "Genel", preferred, flush=True)
    return combined, picks, preferred


# Ortak işlem hattı. Seçici sınıf ağırlığı aramasının dışındadır.
def new_l1():
    return LogisticRegression(solver="newton-cd-gram", l1_ratio=1., alpha=10.,
                              max_iter=2000, random_state=42, class_weight=None)

def preprocessor():
    numeric = Pipeline([("median", SimpleImputer(strategy="median")), ("scale", StandardScaler())])
    discrete = Pipeline([("missing", SimpleImputer(strategy="constant", fill_value=-1.0)),
                         ("encode", OneHotEncoder(handle_unknown="ignore", drop=None, sparse_output=True))])
    return ColumnTransformer([("num", numeric, NUM), ("cat", discrete, CAT + BIN)],
                             remainder="drop", sparse_threshold=1.)

def dense32(z):
    converted = z.astype(np.float32, copy=False)
    return converted.toarray() if sparse.issparse(converted) else converted


def build_pipeline(candidate, class_weight):
    """Eğitilmemiş, sabit bir finalist döndürür. Dosya veya veri okumaz."""
    if class_weight not in (None, "balanced"):
        raise ValueError("Sınıf ağırlığı geçersiz.")
    forest = dict(n_estimators=50, max_depth=12, min_samples_leaf=10,
                  max_features="sqrt", n_jobs=6, random_state=42, class_weight=class_weight)
    if candidate == "LR+L1":
        select = SelectFromModel(new_l1(), threshold=1e-5)
        model = LogisticRegression(solver="lbfgs", alpha=1., l1_ratio=0., max_iter=1000,
                                   random_state=42, class_weight=class_weight)
        dense = "passthrough"
    elif candidate in ("RF+ANOVA", "ET+RFE"):
        dense = FunctionTransformer(dense32, feature_names_out="one-to-one")
        if candidate == "RF+ANOVA":
            select = SelectKBest(f_classif, k=30)
            model = RandomForestClassifier(bootstrap=True, **forest)
        else:
            base = DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, criterion="gini",
                                          splitter="best", max_features=None, class_weight=None,
                                          random_state=42)
            select = RFE(base, n_features_to_select=20, step=.20)
            model = ExtraTreesClassifier(bootstrap=False, **forest)
    else:
        raise ValueError("Sabit finalist bulunamadı.")
    return Pipeline([("pre", preprocessor()), ("select", select), ("dense", dense), ("model", model)])


def parameters(pipe):
    """Öntanımlı değerler dahil parametreleri makinece okunur biçimde sakla."""
    def encode(v):
        if hasattr(v, "get_params"):
            return {"class": type(v).__name__,
                    "params": {k: encode(x) for k,x in v.get_params(deep=False).items()}}
        if isinstance(v, (tuple,list)):
            return [encode(x) for x in v]
        if callable(v):
            return v.__name__
        if isinstance(v, float) and math.isnan(v):
            return {"missing": "NaN"}
        return v
    return encode(pipe)


def checked_fit(candidate, weight, X, y):
    pipe = build_pipeline(candidate, weight).fit(X, y)
    pre, select, _, model = pipe.steps
    pre, select, model = pre[1], select[1], model[1]
    names = pre.get_feature_names_out()
    assert list(pre.feature_names_in_) == FEATURES and pre.sparse_output_
    assert len(names) == len(set(names)) == 111
    keep = select.get_support()
    if candidate == "LR+L1":
        lr = select.estimator_
        assert lr.class_weight is None and lr.n_iter_.max() < 2000 and model.n_iter_.max() < 1000
        assert np.isfinite(lr.coef_).all() and 0 < keep.sum() < len(names)
        assert np.array_equal(keep, abs(lr.coef_[0]) >= 1e-5)
    elif candidate == "RF+ANOVA":
        assert np.isfinite(select.scores_).all() and keep.sum() == 30
        ordered = np.sort(select.scores_)[::-1]
        assert ordered[29] > ordered[30] and np.array_equal(keep, select.scores_ >= ordered[29])
    else:
        assert keep.sum() == select.estimator_.n_features_in_ == 20
        assert np.array_equal(keep, select.ranking_ == 1)
        assert np.bincount(select.ranking_).tolist() == [0,20,3,22,22,22,22]
    selected = names[keep]
    assert np.array_equal(selected, pipe[:-1].get_feature_names_out())
    assert model.n_features_in_ == len(selected) and model.class_weight == weight
    assert np.array_equal(model.classes_, [0,1])
    return pipe, selected.tolist()


def stable_positive(pipe, X):
    """Sınıf 1. Ormanlar altı işçiyle çalışır, toplama sırası ayrıca sabitlenir."""
    z = pipe[0].transform(X)
    assert sparse.issparse(z) and z.dtype == np.float64 and np.isfinite(z.data).all()
    z = pipe[1].transform(z)
    model = pipe[-1]
    if pipe[2] != "passthrough":
        z = pipe[2].transform(z)
        assert z.dtype == np.float32 and not sparse.issparse(z)
    j = np.flatnonzero(model.classes_ == 1).item()
    native = model.predict_proba(z)
    assert native.shape == (len(X), 2) and np.allclose(native.sum(axis=1), 1)
    p = native[:,j]
    if hasattr(model, "estimators_"):
        # İşçilerin bitiş sırasına bağlı son bit farklarını gidermek için ağaç
        # olasılıklarını kurulum sırasıyla topla. Altı işçinin sonucunu da denetle.
        total = np.zeros(len(X))
        for tree in model.estimators_:
            assert np.array_equal(tree.classes_, model.classes_)
            total += tree.predict_proba(z)[:,j]
        p = total / len(model.estimators_)
    assert np.isfinite(p).all() and np.all((p >= 0) & (p <= 1))
    assert np.allclose(p, native[:,j], atol=2e-15, rtol=0)
    return p, native[:,j]


def measure(y_true, p, threshold):
    assert len(y_true) == len(p) and np.isfinite(p).all()
    hard = (p >= threshold).astype(np.int8)
    tn, fp, fn, tp = map(int, confusion_matrix(y_true, hard, labels=[0, 1]).ravel())
    prec, rec, f1, _ = precision_recall_fscore_support(
        y_true, hard, average="binary", pos_label=1, zero_division=0)
    ap = average_precision_score(y_true, p, pos_label=1)
    assert tp + fp + fn + tn == len(p) and tp + fn == y_true.sum()
    assert np.allclose([prec, rec, f1], [tp/max(1,tp+fp), tp/(tp+fn), 2*tp/(2*tp+fp+fn)])
    assert all(np.isfinite(z) and 0 <= z <= 1 for z in (ap, prec, rec, f1))
    return dict(TP=tp, FP=fp, FN=fn, TN=tn, AP=ap, Precision=prec, Recall=rec, F1=f1)

def operating_point(yt, scores):
    precision, recall, cut = precision_recall_curve(yt, scores, pos_label=1, drop_intermediate=False)
    pr, rc = precision[:-1], recall[:-1]
    f = np.divide(2*pr*rc, pr+rc, out=np.zeros_like(pr), where=pr+rc > 0)
    # Eşdeğer F1 kesirlerindeki kayan nokta farkını sayımlarla gider.
    tp = np.rint(rc*yt.sum()).astype(int)
    n_positive = len(scores) - np.searchsorted(np.sort(scores), cut, side="left")
    exact = 2*tp/(yt.sum()+n_positive)
    assert np.allclose(f, exact)
    f = exact
    eligible = rc >= .65
    assert len(cut) == len(f) and eligible.any() and np.all(np.diff(cut)>0)
    best = np.flatnonzero(eligible & (f == f[eligible].max()))[-1]
    check = measure(yt, scores, cut[best])
    assert check["Recall"] >= .65 and np.isclose(check["F1"], f[best])
    return float(cut[best]), check["Recall"]


def verify_cut(y, p, cut):
    """Aynı puanları birlikte topla. Eşit F1'i tam sayı oranlarıyla sınayarak tara."""
    vals, idx = np.unique(p, return_inverse=True)
    positives = np.bincount(idx, weights=y).astype(np.int64)[::-1].cumsum()
    counts = np.bincount(idx)[::-1].cumsum()
    actual = int(y.sum())
    best = None
    for i in np.flatnonzero(positives*100 >= 65*actual):
        if best is None or positives[i]*(actual+counts[best]) > positives[best]*(actual+counts[i]):
            best = i
    assert best is not None and vals[::-1][best] == cut
    result = measure(y, p, cut)
    tp, calls = int(positives[best]), int(counts[best])
    assert [result[k] for k in ("TP","FP","FN","TN")] == [
        tp, calls-tp, actual-tp, len(y)-calls-actual+tp]
    assert result["Recall"] >= .65
    return result


def tune(name, X, y, folds):
    start = perf_counter()
    options, predictions, masks = [], [], {}
    for weight in (None, "balanced"):
        oof, native = np.full(len(y), np.nan), np.full(len(y), np.nan)
        hits = np.zeros(len(y), dtype=int)
        aps = []
        for k, (learn, val) in enumerate(folds, 1):
            assert not np.intersect1d(learn,val).size and len(learn)+len(val) == len(y)
            pipe, cols = checked_fit(name, weight, X.iloc[learn], y[learn])
            assert masks.setdefault(k, cols) == cols
            oof[val], native[val] = stable_positive(pipe, X.iloc[val])
            aps.append(float(average_precision_score(y[val], oof[val], pos_label=1)))
            hits[val] += 1
            print(name, weight, k, f"AP {aps[-1]:.9f}", len(cols), "sütun", flush=True)
            del pipe
        assert (hits == 1).all() and np.isfinite(oof).all()
        options.append(dict(class_weight=weight, fold_ap=aps, mean_ap=statistics.mean(aps)))
        predictions.append((oof, native))
    winner = int(options[1]["mean_ap"] > options[0]["mean_ap"])
    weight = options[winner]["class_weight"]
    p, native = predictions[winner]
    cut, _ = operating_point(y, p)
    counts = verify_cut(y, p, cut)
    sensitive = int(np.count_nonzero(abs(p-cut) <= 2e-15))
    print(name, "OOF", weight, repr(cut), counts, "sınırda", sensitive,
          "paralel karar farkı", int(np.sum((native >= cut) != (p >= cut))), flush=True)
    # Tüm eğitimde son uyarlama. Eşik sabit kalır, sütunlar eğitimde yeniden öğrenilir.
    final, cols = checked_fit(name, weight, X, y)
    params = parameters(final)
    assert params == parameters(build_pipeline(name, weight))
    print(name, "yeniden eğitim", len(cols), "sütun", flush=True)
    return dict(candidate=name, member=MEMBERS[name.split("+")[1]], options=options,
                class_weight=weight, threshold=cut, operator=">=", positive_class=1,
                threshold_hex=cut.hex(), within_2e_15=sensitive, pooled_oof=counts,
                pipeline=params, encoded_width=111, selected_count=len(cols),
                selected_columns=cols), perf_counter()-start


def report(lock, timing):
    cv, finalists = lock["nested_cv"], lock["finalists"]
    lr, all_lr = cv["LR+L1"], cv["LR+Tam"]
    lines = [
        "# HİM-VERSE · Faz 4D | Test öncesi ekip kararı", "",
        "**Genel tercih LR + L1.** Hakan için LR + L1, Mert için RF + ANOVA ve İrem için ET + RFE "
        "sabitlendi. Nihai test kapalı tutuldu. Bu kayıt ortak kod ve Codex desteğiyle hazırlandı.", "",
        "## Seçimin dayanağı", "",
        "Her seçim yönteminden bir finalist ayırmak ekibin 4D kapsam kararıdır. "
        "Tam gösterimler ortak referanstır. Her yöntemde dış kat ortalama AP’si kuklanın "
        f"en az 0,05 üzerinde (alt sınır {cv['Dummy+Tam']['AP'][0]+.05:.9f}) ve ortalama duyarlılığı "
        "en az 0,65 olanlar arasından AP’si en yüksek olan seçildi. Eşitlikte önce F1, "
        "ardından LR, DT, RF, ET sırası kullanıldı. Aynı sıralama üç finaliste uygulandı. "
        "Karar aşağıdaki ayarlama çalışmasından önce verildi.", "",
        f"17 yolun AP lideri tam LR’dir. LR + L1 için tam LR’ye göre AP farkı "
        f"{lr['AP'][0]-all_lr['AP'][0]:+.9f}, F1 farkı {lr['F1'][0]-all_lr['F1'][0]:+.9f}. "
        "Bu küçük farklar kesin üstünlük göstermez. Yöntem içi AP liderleri LR + ANOVA "
        f"({cv['LR+ANOVA']['Recall'][0]:.6f} duyarlılık) ve RF + RFE "
        f"({cv['RF+RFE']['Recall'][0]:.6f}) duyarlılık hedefini kaçırdı. "
        "RFE’de 775 eleme turunun tümünde sınırda sıfır önemli sütunlar eşitti. "
        "Kararlı sıralama nedeniyle başlangıç sütun sırası kalan kümeyi etkileyebilir.", "",
        "## İç içe çapraz doğrulama · Faz 4A–4C", "",
        "Ortak beş dış katın her birinde üç iç kat kullanıldı. Üç defterin 135 dış kaydı ve "
        "27 özeti doğrulandı. 25 ortak dış kayıt ile 20 ortak arama sekiz ondalıkta eşleşti. "
        "Kukla ve dört tam yol birer kez sayıldı. Sütun sayısı kodlamadan sonradır. "
        "Tabloda beş dış katın aritmetik ortalaması ± örnek standart sapması yer alır. "
        "AP, defterlerdeki sekiz ondalıklı kat değerlerinden, diğer ölçüler TP, FP, FN ve TN "
        "sayılarından hesaplandı. Karar gösterim için yuvarlamadan önce verildi.", "",
        "| Yol | Sütun | AP | Kesinlik | Duyarlılık | F1 | İki hedef |",
        "|---|---:|---:|---:|---:|---:|:---:|"]
    for name, s in cv.items():
        cells = [f"{s[m][0]:.6f} ± {s[m][1]:.6f}" for m in METRICS]
        passed = s["AP"][0] >= cv["Dummy+Tam"]["AP"][0]+.05 and s["Recall"][0] >= .65
        label = f"**{name}**" if name in finalists else name
        lines.append("| " + " | ".join([label, s["width"], *cells, "Evet" if passed else "Hayır"]) + " |")
    lines += ["", "## Eğitimde son ayarlar · Faz 4D", "",
              "279.339 eğitim kaydında (21.406 pozitif) her ağırlık ayrı ayrı beş ortak katta denendi. "
              "Ön işlem, seçim ve model yalnız katın öğrenme bölümünde uyarlandı. Kat AP ortalaması "
              "yüksek olan ağırlık seçildi. Eşitlikte None önceliklidir. Kazanan tek ağırlığın "
              "kat dışı olasılıkları birleştirildi. Duyarlılık ≥ 0,65 koşulunda en yüksek F1, "
              "eşitlikte en büyük eşik seçildi. Sınıf 1 için p ≥ eşik kullanılır. "
              "Tüm eğitimde yeniden uyarlama bu kararı değiştirmedi.", "",
              "| Aday | AP None | AP balanced | Ağırlık | Sabit eşik | Sütun | Süre (s) |",
              "|---|---:|---:|---|---:|---:|---:|"]
    for name, d in finalists.items():
        a,b = d["options"]
        lines.append(f"| {name} | {a['mean_ap']:.9f} | {b['mean_ap']:.9f} | {d['class_weight']} | "
                     f"{d['threshold']!r} | {d['selected_count']} | {timing[name]:.2f} |")
    lines += ["", "### Birleştirilmiş kat dışı tahminler (OOF)", "",
              "Bu sayılar ağırlık ve eşik seçiminde kullanılan eğitim kayıtlarından geldiği için "
              "iyimser olabilir. Bağımsız performans değerlendirmesi yukarıdaki dış katlarda yapıldı. "
              "Finalistlerin aynı dış sonuçlara bakılarak seçilmesi de bir seçim yanlılığı kaynağıdır.", "",
              "| Aday | TP | FP | FN | TN | AP | Kesinlik | Duyarlılık | F1 |",
              "|---|---:|---:|---:|---:|---:|---:|---:|---:|"]
    for name,d in finalists.items():
        v = d["pooled_oof"]
        lines.append("| " + " | ".join([name, *(str(v[k]) for k in ("TP","FP","FN","TN")),
                                         *(f"{v[m]:.8f}" for m in METRICS)]) + " |")
    lines += ["", "## Tekrar üretim ve Faz 5A sınırı", "",
              f"Kaynak sürümü `{BASE}`. Ortak protokol, sözlük, bölme dosyası ve üç defterin "
              "özetleri doğrulanır. Python 3.12.10 x64, scikit-learn 1.10.0, tohum 42, BLAS tek "
              "iş parçacığı ve ormanlar altı işçi kullanır. İşçilerin toplama sırası son basamağı "
              "değiştirebilir. Olasılıklar ayrıca sabit ağaç sırasıyla hesaplanır ve mutlak farkın "
              "2 × 10⁻¹⁵ değerini aşmadığı denetlenir. Eşikler için sabit sıra kullanılır. "
              "Tam hassasiyetli kararlar ve yeniden eğitim sütun sırası [JSON dosyasındadır](faz4d_karar.json).", "",
              "Depo kökünden PowerShell ile çalıştırılır. Betik ekip içi doğrulama aracıdır. "
              "İlk komut yalnız iki karar dosyası da yokken oluşturur. İkinci komut kayıtları "
              "değiştirmeden hesaplamaları tekrarlar. Süreler ilk koşuya aittir ve dosya okuma hariç "
              "aday başına on kat uyarlamasını, OOF denetimini ve tam eğitim uyarlamasını kapsar.", "",
              "```powershell", r".\.venv\Scripts\python.exe -B -I scripts\faz4d.py --create",
              r".\.venv\Scripts\python.exe -B -I scripts\faz4d.py --verify", "```", "",
              "Faz 5A’da sadece bu üç sabit aday tek test açılışında değerlendirilir. "
              "Ağırlık, sütun seçimi yöntemi, eşik ve genel tercih test sonucuna göre değiştirilmez. "
              "Ağırlıksız kesitsel öz bildirimlerden klinik veya nedensel sonuç çıkarılamaz."]
    return "\n".join(lines)+"\n"


def calculate():
    summary, picks, preferred = decide()
    X, y, folds, checks = prepare()
    candidates, timing = {}, {}
    with threadpool_limits(limits=1, user_api="blas"):
        for name in picks:
            candidates[name], timing[name] = tune(name, X, y, folds)
            print(name, f"{timing[name]:.3f} s", flush=True)
    lock = dict(version="4D.1", git_source=BASE, input_sha256=INPUTS, test_opened=False,
                control=checks, dictionary_fields=31, training_shape=list(X.shape), positives=int(y.sum()),
                environment={**checks["surumler"], "scipy":version("scipy"),
                             "threadpoolctl":version("threadpoolctl"), "blas_threads":1, "forest_jobs":6},
                nested_cv=summary, audit=dict(outer_records=135, common_records=25, common_searches=20,
                                             summaries=27, unique=17, stored_fold_AP_digits=8),
                selection=dict(scope="one per selector, full paths reference only", min_recall=.65,
                               min_ap=summary["Dummy+Tam"]["AP"][0]+.05, sort=["AP desc","F1 desc",ORDER]),
                tuning=dict(seed=42, weights=[None,"balanced"], folds=5, objective="mean AP, first maximum",
                            threshold="pooled OOF, recall >= 0.65, max F1 then max threshold"),
                finalists=candidates, preferred=preferred,
                reconstruction=["prepare() ile ortak eğitim kümesini kur ve control eşitliğini doğrula.",
                                "BLAS 1 ile her aday için build_pipeline(candidate, class_weight) kullan.",
                                "Tüm eğitimde uyarla. pipeline, selected_columns ve sıralarını karşılaştır.",
                                "stable_positive içindeki sabit ağaç toplama sırasını ve sınıf 1'i kullan.",
                                "Kayıtlı float eşiğe >= uygula. Testte yeniden ayarlama yapma."])
    return json.loads(json.dumps(lock, allow_nan=False)), timing


def main():
    if not __debug__:
        raise RuntimeError("Denetimler açık olmalıdır.")
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--create", action="store_true")
    mode.add_argument("--verify", action="store_true")
    args = parser.parse_args()
    if Path.cwd() != Path(__file__).resolve().parents[1]:
        parser.error("Depo kökünden çalıştırın.")
    for p in (JSON_PATH, REPORT):
        if p.is_symlink() or p.parent.is_junction() or p.parent.is_symlink():
            parser.error("Yönlendirilmiş çıktı yolu.")
        if args.create and os.path.lexists(p):
            parser.error("Mevcut karar korunuyor. --verify kullanın.")
        if args.verify and not p.is_file():
            parser.error("Karar dosyası eksik.")
    warnings.simplefilter("error")
    lock, timing = calculate()
    if args.create:
        data = dict(decision=lock, measurements=dict(seconds=timing))
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)+"\n"
        md = report(lock, timing)
        with JSON_PATH.open("x", encoding="utf8", newline="\n") as out:
            out.write(payload)
        with REPORT.open("x", encoding="utf8", newline="\n") as out:
            out.write(md)
    saved = json.loads(JSON_PATH.read_text("utf8"))
    assert saved["decision"] == lock, "Sabit karar yeniden üretilemedi."
    assert REPORT.read_text("utf8") == report(lock, saved["measurements"]["seconds"])
    print("Karar, eşikler, sütun sıraları ve rapor doğrulandı.")


if __name__ == "__main__":
    main()
