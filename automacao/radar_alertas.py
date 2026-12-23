"""
Radar de Capacidade: alertas de registro de horas e resumo para a liderança.

Lê a base de horas, encontra falhas de registro, calcula a utilização
e gera três arquivos na pasta "saida":
  alertas.csv           lista de registros a conferir
  mensagens.md          rascunho de lembrete para cada pessoa
  resumo_lideranca.md   resumo executivo

Os números são sempre calculados aqui, em Python. A IA, quando ativada,
só melhora a redação do resumo. Nada é enviado automaticamente.
"""
import os
from pathlib import Path

import pandas as pd

# ---------- 1. Premissas (mude aqui) ----------
ARQUIVO = "radar_capacidade_base.xlsx"
INICIO, FIM = "2026-11-01", "2026-11-30"
FERIADOS = ["2026-11-02", "2026-11-20"]
LIMITE_DIA = 10          # horas por dia acima disso são incomuns
UTIL_ALTA = 1.00         # acima disso: super alocação
UTIL_BAIXA = 0.70        # abaixo disso: folga a investigar
CATEGORIA_VAGA = "Diversos"
SAIDA = Path("saida")
MODELOS_IA = ["gemini-3.5-flash", "gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]


# ---------- 2. Leitura ----------
def carregar():
    pessoas = pd.read_excel(ARQUIVO, sheet_name="Pessoas")
    lanc = pd.read_excel(ARQUIVO, sheet_name="Lancamentos")
    lanc["Data"] = pd.to_datetime(lanc["Data"])
    return pessoas, lanc


# ---------- 3. Qualidade dos registros ----------
def achar_alertas(pessoas, lanc):
    uteis = pd.bdate_range(INICIO, FIM).difference(pd.to_datetime(FERIADOS))
    alertas = []
    for p in pessoas.itertuples():
        dele = lanc[lanc["Pessoa"] == p.Pessoa]

        # Dias úteis sem lançamento, além das folgas já conhecidas
        faltando = uteis.difference(dele["Data"])
        if len(faltando) > p.Horas_Folgas / 8:
            dias = ", ".join(d.strftime("%d/%m") for d in faltando)
            alertas.append((p.Pessoa, p.Equipe, "Dias sem lançamento", dias))

        # Dias com horas demais
        por_dia = dele.groupby("Data")["Horas"].sum()
        for dia, horas in por_dia[por_dia > LIMITE_DIA].items():
            alertas.append((p.Pessoa, p.Equipe, "Horas incomuns no dia",
                            f"{dia:%d/%m}: {horas:g}h"))

        # Horas em categoria genérica
        vagas = dele.loc[dele["Projeto"] == CATEGORIA_VAGA, "Horas"].sum()
        if vagas > 0:
            alertas.append((p.Pessoa, p.Equipe, "Categoria genérica",
                            f"{vagas:g}h em {CATEGORIA_VAGA}"))
    return pd.DataFrame(alertas, columns=["Pessoa", "Equipe", "Problema", "Detalhe"])


# ---------- 4. Capacidade ----------
def calcular_utilizacao(pessoas, lanc, alertas):
    horas = lanc.groupby("Pessoa")["Horas"].sum()
    t = pessoas[["Pessoa", "Equipe", "Capacidade_Disponivel"]].copy()
    t["Horas"] = t["Pessoa"].map(horas).fillna(0)
    t["Utilizacao"] = t["Horas"] / t["Capacidade_Disponivel"]
    sem_lancar = set(alertas.loc[alertas["Problema"] == "Dias sem lançamento", "Pessoa"])

    def situacao(l):
        if l["Utilizacao"] > UTIL_ALTA:
            return "Super alocação"
        if l["Utilizacao"] < UTIL_BAIXA:
            # Só fala em folga se o registro estiver completo
            return "Conferir registro" if l["Pessoa"] in sem_lancar else "Possível folga"
        return "Dentro da faixa"

    t["Situacao"] = t.apply(situacao, axis=1)
    return t.sort_values("Utilizacao", ascending=False)


def custo_por_projeto(pessoas, lanc):
    c = lanc.merge(pessoas[["Pessoa", "Custo_Hora"]], on="Pessoa")
    c["Custo"] = c["Horas"] * c["Custo_Hora"]
    return c.groupby("Projeto")[["Horas", "Custo"]].sum().sort_values("Custo", ascending=False)


# ---------- 5. Textos ----------
def reais(v):
    return "R$ " + f"{v:,.0f}".replace(",", ".")


def montar_resumo(util, alertas, custos):
    total = util["Horas"].sum() / util["Capacidade_Disponivel"].sum()
    eq = util.groupby("Equipe")[["Horas", "Capacidade_Disponivel"]].sum()
    eq = (eq["Horas"] / eq["Capacidade_Disponivel"]).sort_values(ascending=False)

    def nomes(s):
        x = util[util["Situacao"] == s]
        return ", ".join(f"{p} ({u:.0%})" for p, u in zip(x["Pessoa"], x["Utilizacao"])) or "ninguém"

    linhas = [
        "# Resumo de capacidade: novembro de 2026", "",
        f"A equipe usou **{total:.0%}** da capacidade disponível.", "",
        "## Pontos de atenção", "",
        f"- **Super alocação:** {nomes('Super alocação')}",
        f"- **Possível folga, com registro completo:** {nomes('Possível folga')}",
        f"- **Conferir registro antes de concluir:** {nomes('Conferir registro')}",
        f"- **Registros a corrigir:** {len(alertas)}, de {alertas['Pessoa'].nunique()} pessoas", "",
        "## Utilização por equipe", "",
        *[f"- {e}: {u:.0%}" for e, u in eq.items()], "",
        "## Custo por projeto", "",
        *[f"- {p}: {reais(l.Custo)} ({l.Horas:g}h)" for p, l in custos.iterrows()], "",
        "## Recomendações", "",
        "1. Corrigir os registros apontados antes de decidir sobre pessoas.",
        "2. Avaliar repassar trabalho de quem passou de 100% para quem tem folga na mesma equipe,"
        " conferindo habilidade e prazo.",
        f"3. Trocar a categoria \"{CATEGORIA_VAGA}\" por categorias específicas.",
    ]
    return "\n".join(linhas) + "\n"


def montar_mensagens(alertas):
    blocos = ["# Rascunhos de lembrete", "", "Revise antes de enviar.", ""]
    for pessoa, grupo in alertas.groupby("Pessoa"):
        itens = [f"- {a.Problema}: {a.Detalhe}" for a in grupo.itertuples()]
        blocos += [f"## {pessoa}", "",
                   f"Oi, {pessoa}! Pode conferir estes registros de novembro?", "", *itens, "",
                   "Se foi ausência ou se estiver certo, é só me avisar. Obrigado!", ""]
    return "\n".join(blocos)


def redigir_com_ia(resumo):
    """Melhora a redação com o Gemini, se houver chave. Sem chave, devolve o texto original."""
    if not os.getenv("GEMINI_API_KEY"):
        return resumo, False
    try:
        from google import genai
        cliente = genai.Client()
    except Exception as erro:
        print(f"IA indisponível: {erro}")
        return resumo, False

    pedido = ("Reescreva o resumo abaixo para a liderança, em português claro e em até "
              "200 palavras. Não mude, não calcule e não acrescente nenhum número. "
              "Mantenha as ressalvas.\n\n" + resumo)

    # Tenta um modelo por vez, até um responder
    for modelo in MODELOS_IA:
        try:
            r = cliente.models.generate_content(model=modelo, contents=pedido)
            if r.text:
                print(f"Texto redigido com {modelo}.")
                return (r.text.strip() + "\n\n---\n\nTexto redigido com IA. "
                        "Números originais:\n\n" + resumo), True
        except Exception as erro:
            codigo = getattr(erro, "code", type(erro).__name__)
            motivo = str(getattr(erro, "message", erro)).splitlines()[0][:200]
            print(f"{modelo} não respondeu ({codigo}): {motivo}")
    print("Nenhum modelo respondeu. Usei o resumo padrão.")
    return resumo, False


# ---------- 6. Execução ----------
def main():
    pessoas, lanc = carregar()
    alertas = achar_alertas(pessoas, lanc)
    util = calcular_utilizacao(pessoas, lanc, alertas)
    resumo, usou_ia = redigir_com_ia(montar_resumo(util, alertas, custo_por_projeto(pessoas, lanc)))

    SAIDA.mkdir(exist_ok=True)
    alertas.to_csv(SAIDA / "alertas.csv", index=False, encoding="utf-8-sig")
    (SAIDA / "mensagens.md").write_text(montar_mensagens(alertas), encoding="utf-8")
    (SAIDA / "resumo_lideranca.md").write_text(resumo, encoding="utf-8")

    print(util.to_string(index=False, formatters={"Utilizacao": "{:.0%}".format}))
    print(f"\n{len(alertas)} alertas:")
    print(alertas.to_string(index=False))
    print(f"\nArquivos salvos em '{SAIDA}'. Redação com IA: {'sim' if usou_ia else 'não'}.")


if __name__ == "__main__":
    main()
