"""
Definicao canonica das features de fluxo e utilitarios de carga.

IMPORTANTE: este arquivo deve permanecer IDENTICO a ml/features.py.
O conjunto de colunas usado no treino TEM de ser o mesmo usado na inferencia,
na mesma ordem. O CICFlowMeter precisa estar configurado para produzir estas
colunas (subconjunto representativo das 80+ features extraidas).
"""
import re
import numpy as np
import pandas as pd

# Coluna de rotulo no dataset de treino (CICIoT2023).
LABEL_COLUMN = "label"

# Subconjunto representativo de features de fluxo (nomes normalizados).
FEATURE_COLUMNS = [
    "flow_duration",
    "total_fwd_packets",
    "total_backward_packets",
    "total_length_of_fwd_packets",
    "total_length_of_bwd_packets",
    "fwd_packet_length_max",
    "fwd_packet_length_min",
    "fwd_packet_length_mean",
    "fwd_packet_length_std",
    "bwd_packet_length_max",
    "bwd_packet_length_min",
    "bwd_packet_length_mean",
    "bwd_packet_length_std",
    "flow_bytes_s",
    "flow_packets_s",
    "flow_iat_mean",
    "flow_iat_std",
    "flow_iat_max",
    "flow_iat_min",
    "fwd_iat_total",
    "fwd_iat_mean",
    "fwd_iat_std",
    "fwd_iat_max",
    "fwd_iat_min",
    "bwd_iat_total",
    "bwd_iat_mean",
    "bwd_iat_std",
    "bwd_iat_max",
    "bwd_iat_min",
    "fwd_psh_flags",
    "fwd_header_length",
    "bwd_header_length",
    "fwd_packets_s",
    "bwd_packets_s",
    "min_packet_length",
    "max_packet_length",
    "packet_length_mean",
    "packet_length_std",
    "packet_length_variance",
    "fin_flag_count",
    "syn_flag_count",
    "rst_flag_count",
    "psh_flag_count",
    "ack_flag_count",
    "urg_flag_count",
    "down_up_ratio",
    "average_packet_size",
    "avg_fwd_segment_size",
    "avg_bwd_segment_size",
]


def normalize_columns(df: pd.DataFrame) -> pd.DataFrame:
    """Padroniza nomes de colunas: minusculas, sem espacos/simbolos."""
    def norm(name: str) -> str:
        name = str(name).strip().lower()
        name = name.replace("/", "_").replace("\\", "_")
        name = re.sub(r"[^0-9a-z]+", "_", name)
        return name.strip("_")

    df = df.rename(columns={c: norm(c) for c in df.columns})
    return df


def sanitize(df: pd.DataFrame) -> pd.DataFrame:
    """Substitui infinitos por NaN e remove linhas invalidas."""
    df = df.replace([np.inf, -np.inf], np.nan)
    return df


def load_flow_dataframe(csv_path: str) -> pd.DataFrame:
    """
    Le um CSV de fluxos (saida do CICFlowMeter), normaliza colunas, garante
    a presenca de todas as FEATURE_COLUMNS (preenchendo ausentes com 0) e
    preserva 'src_ip' quando disponivel para enriquecer os alertas.
    """
    df = pd.read_csv(csv_path)
    df = normalize_columns(df)
    df = sanitize(df)

    for col in FEATURE_COLUMNS:
        if col not in df.columns:
            df[col] = 0.0

    df[FEATURE_COLUMNS] = df[FEATURE_COLUMNS].fillna(0.0)

    if "src_ip" not in df.columns:
        df["src_ip"] = "desconhecido"

    return df
