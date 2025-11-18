"""
Migração dos microdados do Censo Escolar 2024 para SQLite (somente Nordeste).
- Faz leitura paginada (chunks) do CSV com pandas
- Filtra por CO_UF dos estados do Nordeste (IBGE: 21..29)
- Mapeia colunas candidatas automaticamente (ajuste manual disponível)
- Insere registros em `tb_instituicao` conforme `schema.sql`

Uso:
    python migrate_csv_to_sqlite.py --csv microdados_ed_basica_2024.csv --db censoescolar.db --chunk 200000

Observações:
- Ajuste os nomes de colunas se necessário; este script tenta detectar os nomes mais prováveis.
- Requer pandas instalado (já presente em requirements.txt do projeto).
"""

import argparse
import sqlite3
import pandas as pd
import os
import sys

NORDESTE_UF_CODES = [21, 22, 23, 24, 25, 26, 27, 28, 29]

# Possíveis nomes de coluna (varie caso seu CSV tenha nomes diferentes)
CANDIDATE_COLUMNS = {
    "codigo": ["CO_ENTIDADE", "CO_ESCOLA", "CO_INST", "CO_IES", "CO_ENTIDADE_MEC", "CO_IDENTIFICADOR"],
    "nome": ["NO_ENTIDADE", "NO_ESCOLA", "NO_IES", "NO_FANTASIA", "NO_INSTITUICAO"],
    "co_uf": ["CO_UF", "CO_UF_ESCOLA"],
    "co_municipio": ["CO_MUNICIPIO", "CO_MUNICIPIO_ENTIDADE"],
    "qt_mat_bas": ["QT_MAT_BAS", "QT_MATRICULA_BASICA", "QT_MATRICULADOS_BASICAS"],
    "qt_mat_prof": ["QT_MAT_PROF", "QT_MATRICULA_PROFISSIONAL"],
    "qt_mat_esp": ["QT_MAT_ESP", "QT_MATRICULA_ESPECIAL"],
}


def find_column(df, candidates):
    for c in candidates:
        if c in df.columns:
            return c
    return None


def create_db_from_schema(db_path, schema_path):
    conn = sqlite3.connect(db_path)
    with open(schema_path, 'r', encoding='utf-8') as f:
        schema_sql = f.read()
    conn.executescript(schema_sql)
    conn.commit()
    conn.close()


def migrate_chunks(csv_path, db_path, chunksize=100000):
    if not os.path.exists(csv_path):
        print("Arquivo CSV não encontrado:", csv_path)
        sys.exit(1)

    # Configura conexão SQLite
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    # Leitura em chunks
    for chunk in pd.read_csv(csv_path, chunksize=chunksize, dtype=str, low_memory=False):
        # Detectar colunas automaticamente
        codigo_col = find_column(chunk, CANDIDATE_COLUMNS['codigo'])
        nome_col = find_column(chunk, CANDIDATE_COLUMNS['nome'])
        uf_col = find_column(chunk, CANDIDATE_COLUMNS['co_uf'])
        municip_col = find_column(chunk, CANDIDATE_COLUMNS['co_municipio'])
        qt_bas_col = find_column(chunk, CANDIDATE_COLUMNS['qt_mat_bas'])
        qt_prof_col = find_column(chunk, CANDIDATE_COLUMNS['qt_mat_prof'])
        qt_esp_col = find_column(chunk, CANDIDATE_COLUMNS['qt_mat_esp'])

        # Se coluna CO_UF não existir, aborta com orientação
        if uf_col is None:
            print("Coluna de UF (CO_UF) não encontrada no CSV. Verifique o arquivo.")
            conn.close()
            sys.exit(1)

        # Filtrar apenas Nordeste
        try:
            chunk[uf_col] = chunk[uf_col].astype(float).astype('Int64')
        except Exception:
            # Try integer cast anyway
            try:
                chunk[uf_col] = chunk[uf_col].astype(int)
            except Exception:
                pass

        mask = chunk[uf_col].astype('Int64').isin(NORDESTE_UF_CODES)
        filtered = chunk[mask]

        if filtered.empty:
            continue

        # Prepare columns para inserção com nomes do schema
        rows = []
        for idx, row in filtered.iterrows():
            codigo = row[codigo_col] if codigo_col else None
            nome = row[nome_col] if nome_col else None
            co_uf = int(row[uf_col]) if not pd.isna(row[uf_col]) else None
            co_municipio = int(row[municip_col]) if municip_col and not pd.isna(row[municip_col]) else None
            qt_mat_bas = int(float(row[qt_bas_col])) if qt_bas_col and not pd.isna(row[qt_bas_col]) else 0
            qt_mat_prof = int(float(row[qt_prof_col])) if qt_prof_col and not pd.isna(row[qt_prof_col]) else 0
            qt_mat_esp = int(float(row[qt_esp_col])) if qt_esp_col and not pd.isna(row[qt_esp_col]) else 0

            rows.append((str(codigo) if codigo is not None else None,
                         str(nome) if nome is not None else None,
                         co_uf,
                         co_municipio,
                         qt_mat_bas,
                         qt_mat_prof,
                         qt_mat_esp))

        # Inserir no SQLite
        statement = (
            "INSERT INTO tb_instituicao(codigo, nome, co_uf, co_municipio, qt_mat_bas, qt_mat_prof, qt_mat_esp) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)"
        )
        cursor.executemany(statement, rows)
        conn.commit()
        print(f"Inseridos {len(rows)} registros (chunk)")

    conn.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description="Migra microdados Censo Escolar 2024 para SQLite (Nordeste)")
    parser.add_argument('--csv', type=str, required=True, help='Caminho para microdados CSV')
    parser.add_argument('--db', type=str, default='censoescolar.db', help='Banco SQLite destino')
    parser.add_argument('--schema', type=str, default='schema.sql', help='Arquivo com schema SQL (create table)')
    parser.add_argument('--chunk', type=int, default=100000, help='Tamanho do chunk para leitura em pandas')
    args = parser.parse_args()

    print("Criando DB e tabelas a partir do schema (se não existirem)")
    create_db_from_schema(args.db, args.schema)

    print("Iniciando migração (apenas estados do Nordeste)")
    migrate_chunks(args.csv, args.db, chunksize=args.chunk)

    print("Migração finalizada")
