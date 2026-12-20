# Contratações em foco

Aplicação local para consultar o Módulo 07 da API de Dados Abertos do Compras.gov.br, explorar um dashboard e salvar o relatório em PDF pelo navegador.

## Como executar no Windows

1. Instale Python 3.12 ou mais recente, se ainda não estiver instalado. O projeto usa apenas a biblioteca padrão; não é necessário executar `pip install`.
2. Dê dois cliques em `iniciar.bat` e mantenha a janela aberta. Alternativamente, abra o terminal do VS Code nesta pasta e execute:

   ```powershell
   py src/app.py
   ```

   Caso o comando `py` não esteja disponível, use `python src/app.py`. Para escolher a versão instalada, por exemplo, `py -3.15 src/app.py`.
3. Abra **http://localhost:3000** no navegador. Informe as datas e o código da modalidade, opcionalmente o CNPJ do órgão, e clique em **Consultar dados**.
4. Para gerar o PDF, clique em **Salvar relatório em PDF**, escolha a impressora/destino **Salvar como PDF** e confirme no navegador. Para encerrar o servidor, volte ao terminal e pressione `Ctrl+C`.

O servidor precisa permanecer aberto enquanto a interface estiver em uso. Se a porta 3000 estiver ocupada, feche a outra instância ou o programa que a utiliza. A consulta precisa de acesso à internet; os dados recebidos ficam apenas na memória do processo e do navegador, até fechar ou atualizar a página.

## Como interpretar

O código de modalidade restringe somente a listagem de contratações. As listagens de itens e resultados não herdam esse filtro. As três usam datas diferentes (publicação da contratação, inclusão do item e data do resultado); não se deve somar ou comparar suas contagens como uma única coorte. O limite de páginas pode tornar a consulta parcial. Confira a tabela de cobertura antes de interpretar o resultado.

As consultas por identificador usam até três compras da listagem de contratações. Elas comprovam o uso dos três endpoints por ID para essa amostra, sem garantir cobertura de todos os detalhes. Quando não houver contratação com identificador, ou quando uma chamada falhar, isso aparecerá na tabela de cobertura. A tabela apresenta até 15 contratações por página na tela; na impressão, inclui todas as linhas do filtro selecionado. Essa paginação da tabela é independente do limite de páginas consultadas na API.

A pasta [explicações](explica%C3%A7%C3%B5es/) contém o material para estudar a solução, os scripts, o fluxo completo e os testes. A [especificação oficial](https://dadosabertos.compras.gov.br/v3/api-docs) descreve os parâmetros dos endpoints.

## Testes

```powershell
py -m unittest discover -s testes -v
```

Os testes automatizados não precisam de internet. Para validar a integração real, execute uma consulta na interface e confira a cobertura dos seis endpoints.
