# Radar de Capacidade

Painel em Power BI que analisa carga de trabalho, estimativas e retrabalho com horas reais de uma empresa de software.

![Painel Radar de Capacidade 2007](painel.png)

## A pergunta

Em 2007, a empresa gastou 96% das horas que tinha estimado. À primeira vista, o planejamento parece quase perfeito. Será que é mesmo?

## O que os dados mostram

**1. A média esconde os desvios.** O projeto PC2 gastou 14% a mais que o estimado, enquanto o PC18 ficou 22% abaixo. Um compensou o outro no total.

| Projeto | Horas estimadas | Horas reais | Real x estimado |
|---|---:|---:|---:|
| PC2 | 4.142 | 4.733 | 114% |
| PC9 | 3.720 | 3.359 | 90% |
| PC18 | 2.018 | 1.581 | 78% |
| **Todos os projetos** | **10.653** | **10.274** | **96%** |

**2. A sobrecarga está no mesmo projeto que estourou.** Duas pessoas passaram de 100% da capacidade suposta (139% e 114%). Juntas, elas fizeram 75% das horas do PC2.

**3. Há indício de retrabalho.** Correção de erros consumiu 21% das horas da empresa e 35% das horas do PC2.

## O que eu recomendaria

- Investigar a origem dos erros no PC2 antes de aumentar a equipe.
- Preparar mais pessoas para o PC2, hoje dependente de duas.
- Acompanhar o real x estimado por projeto, e não só no total.

## Limitações

- **A capacidade é uma suposição.** A base não informa jornada, férias nem contrato. Usei 1.500 horas por pessoa ao ano.
- **As horas estão no ano de conclusão da tarefa.** Cerca de 27% das horas de 2007 são de tarefas iniciadas antes. Por isso, a utilização é aproximada.
- **Uso baixo não significa ociosidade.** A pessoa pode ter trabalhado só parte do ano ou em meio período.
- A base mostra onde o tempo foi gasto, mas não explica o motivo.

## Como foi feito

- **Power Query:** importação com localidade em inglês, por causa dos decimais e das datas, e remoção de tarefas repetidas na tabela de datas.
- **Modelo:** relação de um para muitos entre `datas` e `tarefas`, pelo número da tarefa.
- **DAX:** principais medidas abaixo.

```dax
Horas Reais = SUM(tarefas[DeveloperHoursActual])

Horas Estimadas =
SUMX(
    SUMMARIZE(tarefas, tarefas[TaskNumber], tarefas[HoursEstimate]),
    tarefas[HoursEstimate]
)

Real x Estimado = DIVIDE([Horas Reais], [Horas Estimadas])

Utilização = DIVIDE([Horas Reais], 1500 * DISTINCTCOUNT(tarefas[DeveloperID]))

% Bug = DIVIDE(CALCULATE([Horas Reais], tarefas[SubCategory] = "Bug"), [Horas Reais])
```

Uma tarefa feita por duas pessoas ocupa duas linhas na base. Somar a estimativa diretamente contaria essas horas em dobro: 15.884 em vez de 10.653.

## Como abrir

1. Baixe `Sip-task-info.csv` e `est-act-dates.csv` no [repositório original](https://github.com/Derek-Jones/SiP_dataset).
2. Renomeie os arquivos para `tarefas.csv` e `datas.csv`.
3. Abra `radar_capacidade_sip.pbit` no Power BI Desktop, que é gratuito.
4. Se o Power BI não encontrar os arquivos, ajuste o caminho em **Transformar dados > Configurações da fonte de dados**.

O arquivo `.pbit` contém o modelo e os gráficos, sem os dados.

## Fonte e licença dos dados

**SiP Task Effort Estimation**, 2019, Dr Stephen Cullum / Software in Partnership Limited. Licença [CC BY-NC-ND 4.0](https://creativecommons.org/licenses/by-nc-nd/4.0/).

- Dados originais: https://github.com/Derek-Jones/SiP_dataset
- Artigo: https://doi.org/10.48550/arXiv.1901.01621

Os dados não são redistribuídos aqui. Este é um projeto de estudo, sem fins comerciais e sem vínculo com os autores da base.

## Autor

Pedro Henrique Trevisan · [LinkedIn](https://www.linkedin.com/in/pedro-henrique-trevisan) · [GitHub](https://github.com/peagatrevisan)
