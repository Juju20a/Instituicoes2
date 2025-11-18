CensoEscolarData — migração CSV -> SQLite (Nordeste)

Objetivo
--------
Importar os microdados do Censo Escolar 2024 em CSV para SQLite, filtrando apenas os estados da região Nordeste.

Pré-requisitos
--------------
- Python 3.8+
- pandas (já listado em `requirements.txt`)
- arquivo `microdados_ed_basica_2024.csv` no diretório raiz do projeto
- `schema.sql` (já presente no projeto) contém as tabelas `tb_instituicao` e `tb_usuario`

Como rodar
----------
No PowerShell (Windows):

```powershell
python CensoEscolarData\migrate_csv_to_sqlite.py --csv microdados_ed_basica_2024.csv --db censoescolar.db --chunk 200000
```

O script faz leitura paginada (chunks) com pandas, filtra por CO_UF (códigos IBGE 21..29) que correspondem aos estados do Nordeste, e insere os registros na tabela `tb_instituicao`.

Atenção
-------
- O script tenta identificar colunas automaticamente, mas dependendo do CSV, você pode precisar ajustar os nomes de coluna no dicionário `CANDIDATE_COLUMNS` no `migrate_csv_to_sqlite.py`.
- Ajuste o `chunksize` se quiser mais ou menos memória (chunk maior = menos chamadas de inserção, maior consumo de RAM).

Contribuições
-------------
Se desejar que eu automatize a criação de índices, adicione logs melhores ou adicione testes unitários, posso implementar esses pontos.