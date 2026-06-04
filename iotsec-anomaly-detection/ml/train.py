#!/usr/bin/env python3
"""
Treino do modelo de deteccao de anomalias (artigo, secao 3.6).

Pipeline:
  (a) carga do dataset CICIoT2023 e remocao de registros invalidos;
  (b) codificacao das classes-alvo e balanceamento via SMOTE;
  (c) padronizacao das features via StandardScaler;
  (d) divisao estratificada 70% treino / 15% validacao / 15% teste;
  (e) Random Forest (100 arvores, profundidade 20, criterio Gini) com
      hiperparametros refinados por busca em grade e validacao cruzada (5 folds);
  (f) avaliacao por acuracia, precisao, revocacao, F1 e matriz de confusao.

Os artefatos sao salvos em ml/artifacts/ e transferidos ao Raspberry Pi (SCP).

Uso:
    python train.py --data caminho/para/CICIoT2023.csv
    python train.py --data "pasta_csvs/*.csv"     # multiplos arquivos
"""
import argparse
import glob
import os

import joblib
import numpy as np
import pandas as pd
from imblearn.over_sampling import SMOTE
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.preprocessing import LabelEncoder, StandardScaler

from features import FEATURE_COLUMNS, LABEL_COLUMN, normalize_columns, sanitize

ARTIFACTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")
RANDOM_STATE = 42


def carregar_dataset(padrao: str) -> pd.DataFrame:
    arquivos = glob.glob(padrao)
    if not arquivos:
        raise FileNotFoundError(f"Nenhum arquivo encontrado para: {padrao}")
    print(f"[carga] {len(arquivos)} arquivo(s) encontrado(s).")

    partes = []
    for arq in arquivos:
        df = pd.read_csv(arq)
        df = normalize_columns(df)
        partes.append(df)
    df = pd.concat(partes, ignore_index=True)

    # (a) remocao de registros invalidos
    df = sanitize(df)
    for col in FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = 0.0
    df = df.dropna(subset=FEATURE_COLUMNS + [LABEL_COLUMN])
    print(f"[carga] {len(df)} registros validos. Classes: "
          f"{df[LABEL_COLUMN].nunique()}")
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", required=True,
                    help="Caminho (ou glob) para o(s) CSV(s) do CICIoT2023")
    args = ap.parse_args()

    os.makedirs(ARTIFACTS_DIR, exist_ok=True)
    df = carregar_dataset(args.data)

    X = df[FEATURE_COLUMNS].astype(float)
    y_raw = df[LABEL_COLUMN].astype(str)

    # (b) codificacao das classes-alvo
    label_encoder = LabelEncoder()
    y = label_encoder.fit_transform(y_raw)

    # (d) divisao estratificada 70/15/15
    X_train, X_temp, y_train, y_temp = train_test_split(
        X, y, test_size=0.30, stratify=y, random_state=RANDOM_STATE)
    X_val, X_test, y_val, y_test = train_test_split(
        X_temp, y_temp, test_size=0.50, stratify=y_temp, random_state=RANDOM_STATE)
    print(f"[split] treino={len(X_train)} val={len(X_val)} teste={len(X_test)}")

    # (c) padronizacao (ajustada apenas no treino)
    scaler = StandardScaler()
    X_train_s = scaler.fit_transform(X_train)
    X_val_s = scaler.transform(X_val)
    X_test_s = scaler.transform(X_test)

    # (b) balanceamento via SMOTE (somente no conjunto de treino)
    print("[smote] balanceando classes do treino...")
    smote = SMOTE(random_state=RANDOM_STATE)
    X_train_bal, y_train_bal = smote.fit_resample(X_train_s, y_train)
    print(f"[smote] treino apos SMOTE: {len(X_train_bal)} amostras")

    # (e) Random Forest com busca em grade + validacao cruzada (5 folds)
    base = RandomForestClassifier(criterion="gini",
                                  random_state=RANDOM_STATE,
                                  n_jobs=-1)
    grade = {
        "n_estimators": [100, 200],
        "max_depth": [20, 30, None],
    }
    print("[grid] iniciando GridSearchCV (cv=5, scoring=f1_macro)...")
    busca = GridSearchCV(base, grade, cv=5, scoring="f1_macro", n_jobs=-1, verbose=1)
    busca.fit(X_train_bal, y_train_bal)
    model = busca.best_estimator_
    print(f"[grid] melhores hiperparametros: {busca.best_params_}")

    # validacao
    print("\n[validacao]")
    print(classification_report(
        y_val, model.predict(X_val_s),
        target_names=label_encoder.classes_, zero_division=0))

    # (f) avaliacao final no conjunto de teste
    print("\n[teste]")
    print(classification_report(
        y_test, model.predict(X_test_s),
        target_names=label_encoder.classes_, zero_division=0))

    # serializacao dos artefatos
    joblib.dump(model, os.path.join(ARTIFACTS_DIR, "model.joblib"))
    joblib.dump(scaler, os.path.join(ARTIFACTS_DIR, "scaler.joblib"))
    joblib.dump(label_encoder, os.path.join(ARTIFACTS_DIR, "label_encoder.joblib"))
    # conjunto de teste para reuso por evaluate.py (mesma particao)
    joblib.dump({"X_test": X_test, "y_test": y_test},
                os.path.join(ARTIFACTS_DIR, "test_set.joblib"))
    print(f"\n[ok] artefatos salvos em {ARTIFACTS_DIR}")


if __name__ == "__main__":
    main()
