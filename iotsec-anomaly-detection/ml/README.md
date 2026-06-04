# Pipeline de Machine Learning

Treino e avaliação **offline** do modelo Random Forest sobre o dataset
**CICIoT2023**. Executar em estação de trabalho (preferencialmente com GPU/CPU
robusta para o GridSearch).

## Dataset

O CICIoT2023 (NETO et al., 2023) não é incluído no repositório por tamanho.
Baixe os CSVs do site do Canadian Institute for Cybersecurity (UNB) e ajuste o
caminho ao executar o treino.

> **Alinhamento de features:** as colunas usadas no treino (`features.py`) devem
> corresponder às produzidas pelo CICFlowMeter na inferência. Se os nomes do
> dataset diferirem, ajuste `FEATURE_COLUMNS`/`LABEL_COLUMN` e mantenha
> `gateway/features.py` **idêntico** a `ml/features.py`.

## Ambiente

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
```

## Treino

```bash
python train.py --data "caminho/para/CICIoT2023/*.csv"
```

Etapas (artigo, seção 3.6): limpeza → LabelEncoder → split estratificado
70/15/15 → StandardScaler → SMOTE (treino) → RandomForest (Gini) com GridSearchCV
(cv=5, `f1_macro`) → avaliação. Gera em `artifacts/`:

- `model.joblib`, `scaler.joblib`, `label_encoder.joblib`
- `test_set.joblib` (partição de teste, reutilizada na avaliação)

## Avaliação

```bash
python evaluate.py
```

Imprime acurácia, precisão, revocação e F1 (macro) e salva
`artifacts/matriz_confusao.png` — a figura para a seção Resultados do artigo.

## Implantação

Transfira os `.joblib` ao Raspberry Pi (SCP) — ver `../gateway/README.md`.
