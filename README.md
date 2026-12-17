# Bússola Estoque · Demo

Dashboard de **saúde do estoque e sugestões de transferência entre lojas** para uma rede de farmácias.

> Esta é a versão pública de um projeto que eu uso no meu trabalho como Analista de Gestão de Estoque e Mix Ideal.
> **Todos os dados aqui são fictícios**: são gerados pelo `gerar_dados.py`, sem nenhuma informação real de empresa.
> As regras de negócio são as mesmas da versão interna.

![Prévia do dashboard](docs/preview.png)

**Ver funcionando:** [bussola-estoque-demo.vercel.app](https://bussola-estoque-demo.vercel.app)

## O problema

Numa rede com dezenas de lojas, o mesmo produto costuma estar **sobrando** em uma loja (parado, em excesso ou perto do vencimento) e **faltando** em outra.
Encontrar esses pares na mão, em planilhas, é lento e cheio de erro. O resultado é dinheiro parado em estoque, perda por vencimento e venda perdida por ruptura.

## O que o painel mostra

- **Realocável por transferência**: quanto do estoque pode ser movido para lojas que vendem o produto (R$, unidades e número de sugestões).
- **Estoque parado** (sem venda há 180+ dias), **excedente** (acima de 90 dias de cobertura) e **ruptura** (vende, mas está zerado).
- **Evolução do estoque parado** ao longo das semanas.
- **Ranking das lojas** com mais estoque parado. Clicar numa barra filtra a loja.
- **Cobertura do estoque** em faixas de dias.
- **Situação do estoque mínimo** por categoria.
- **Tabela de sugestões** (origem → destino, quantidade, custo, cobertura antes e depois), com busca, ordenação e filtro de destinos críticos.
- Filtros por **loja**, **categoria** e **tipo de transferência** (pré-vencido, parado 180 dias, excesso), além de tema claro e escuro.

## Regras de negócio

| Regra | Como funciona |
|---|---|
| Cobertura | estoque ÷ (vendas dos últimos 90 dias ÷ 90) |
| Excesso | cobertura acima de 90 dias; só o que passa disso é transferível |
| Parado | sem venda há 180 dias ou mais |
| Pré-vencido | validade entre 90 e 180 dias e estoque maior que a venda prevista até o vencimento |
| Reserva na origem | a origem nunca fica zerada: mantém `max(estoque mínimo, 1)` |
| Destino | precisa ter venda do produto nos últimos 90 dias e não pode passar de 90 dias de cobertura |
| Prioridade | destinos abaixo do mínimo primeiro (críticos); origens na ordem pré-vencido → parado → excesso |
| Capacidade | a capacidade de cada destino é dividida entre as origens, sem transferir mais do que cabe |

A rede fictícia tem 40 lojas e 2.600 produtos. No painel, **item** é um produto em uma loja, por isso o total passa de 50 mil.
Medicamentos controlados e antibióticos ficam de fora, porque têm regras próprias de movimentação.

## Stack

- **Python** (NumPy): gera a rede fictícia e aplica as regras de alocação (`gerar_dados.py`).
- **HTML + CSS + JavaScript** puro, com **Chart.js** para os gráficos (`index.html`).
- Site estático, sem backend: dá para publicar direto na **Vercel** ou no **GitHub Pages**.

Na versão interna, os dados vêm de consultas **SQL (PostgreSQL)** ao ERP, tratadas com **Pandas**, e as sugestões saem em planilhas Excel para o time.

## Como rodar

```bash
pip install numpy
python gerar_dados.py          # gera dados.json (semente fixa, resultado reproduzível)
python -m http.server 8000     # abra http://localhost:8000
```

Para gerar outra rede fictícia: `python gerar_dados.py --seed 7`.

## Estrutura

```
gerar_dados.py      gera a rede fictícia e aplica as regras de transferência
dados.json          dados prontos para o painel
index.html          dashboard
vendor/chart.umd.js Chart.js 4.4.1 (licença MIT)
docs/preview.png    captura de tela
```

## Autor

**Eduardo Dourado**: [LinkedIn](https://www.linkedin.com/in/eduardodouradosdo) · [GitHub](https://github.com/edudouraado)
