# Pasta `model/`

Coloque aqui o arquivo ou projeto do Power BI que servirá de base para este Fabric App:

- **Recomendado (`.pbip`):** copie a pasta `.SemanticModel` (e opcionalmente `.Report` e o arquivo `.pbip`).
- **Alternativa (`.pbit`):** copie o arquivo `.pbit` diretamente para esta pasta.
- **Se você tiver apenas `.pbix`:** abra no Power BI Desktop e use **Arquivo → Salvar como** para exportar como `.pbit` ou `.pbip`.

Depois, na raiz do projeto do app, execute:

```powershell
python .\scripts\extract_metadata.py
```

O script vai ler automaticamente o que estiver nesta pasta e gerar `MODEL_METADATA.md` e `model-metadata.json`.
