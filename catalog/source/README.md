Coloque aqui a planilha oficial `ssdf-1.1.xlsx` (NIST SP 800-218 v1.1, "SSDF table"), baixada de
https://csrc.nist.gov/pubs/sp/800/218/final. Depois rode, em `app/backend`:

    python tools/build_catalog.py --xlsx ../../catalog/source/ssdf-1.1.xlsx

O script substitui o texto das tarefas e preenche os exemplos de implementação e as referências com a planilha.
