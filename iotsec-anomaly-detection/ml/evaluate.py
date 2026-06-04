#!/usr/bin/env python3
"""
Avaliacao do modelo treinado e geracao da matriz de confusao.

Reutiliza exatamente o conjunto de teste salvo por train.py (mesma particao),
aplica o scaler, classifica e produz:
  - relatorio de classificacao (acuracia, precisao, revocacao, F1);
  - figura matriz_confusao.png (para inserir na secao Resultados do artigo).

Uso:
    python evaluate.py
"""
import os

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.metrics import (ConfusionMatrixDisplay, accuracy_score,
                             classification_report, confusion_matrix,
                             f1_score, precision_score, recall_score)

ARTIFACTS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "artifacts")


def main():
    model = joblib.load(os.path.join(ARTIFACTS_DIR, "model.joblib"))
    scaler = joblib.load(os.path.join(ARTIFACTS_DIR, "scaler.joblib"))
    label_encoder = joblib.load(os.path.join(ARTIFACTS_DIR, "label_encoder.joblib"))
    test = joblib.load(os.path.join(ARTIFACTS_DIR, "test_set.joblib"))

    X_test = scaler.transform(test["X_test"])
    y_test = test["y_test"]
    y_pred = model.predict(X_test)

    nomes = label_encoder.classes_

    print("=== Metricas (conjunto de teste) ===")
    print(f"Acuracia          : {accuracy_score(y_test, y_pred):.4f}")
    print(f"Precisao (macro)  : {precision_score(y_test, y_pred, average='macro', zero_division=0):.4f}")
    print(f"Revocacao (macro) : {recall_score(y_test, y_pred, average='macro', zero_division=0):.4f}")
    print(f"F1-score (macro)  : {f1_score(y_test, y_pred, average='macro', zero_division=0):.4f}\n")
    print(classification_report(y_test, y_pred, target_names=nomes, zero_division=0))

    # Matriz de confusao normalizada
    cm = confusion_matrix(y_test, y_pred, normalize="true")
    disp = ConfusionMatrixDisplay(confusion_matrix=cm, display_labels=nomes)
    fig, ax = plt.subplots(figsize=(10, 8))
    disp.plot(ax=ax, cmap="Blues", xticks_rotation=45, values_format=".2f", colorbar=True)
    ax.set_title("Matriz de Confusao - Random Forest (CICIoT2023)")
    plt.tight_layout()
    saida = os.path.join(ARTIFACTS_DIR, "matriz_confusao.png")
    fig.savefig(saida, dpi=150)
    print(f"\n[ok] matriz de confusao salva em {saida}")


if __name__ == "__main__":
    main()
