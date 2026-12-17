"""
Bússola Estoque · Demo
Gera uma rede FICTÍCIA de farmácias (lojas, produtos, vendas, estoque mínimo e lotes),
aplica as mesmas regras de negócio do Bússola Estoque e exporta `dados.json`
para o dashboard.

Nenhum dado real é usado: tudo é sorteado com semente fixa (resultado reproduzível).

Uso:
    python gerar_dados.py            # gera dados.json
    python gerar_dados.py --seed 7   # outra rede fictícia
"""
from __future__ import annotations

import argparse
import json
import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np

# ---------------------------------------------------------------- parâmetros
DIAS_VENDA = 90            # janela de vendas usada na cobertura
COBERTURA_MAX = 90         # destino nunca passa de 90 dias de cobertura
COBERTURA_EXCESSO = 90     # origem em excesso: cobertura > 90 dias
DIAS_PARADO = 180          # origem parada: sem venda há 180 dias
DATA_REF = date(2026, 12, 14)

CATEGORIAS = {
    #  nome              share SKUs  custo médio (R$)  giro relativo
    "Ético":            (0.26, 38.0, 0.8),
    "Genéricos":        (0.20, 14.0, 1.3),
    "Similares":        (0.12, 11.0, 1.0),
    "Perfumaria":       (0.22, 17.0, 0.7),
    "Conveniência":     (0.08, 6.5, 1.6),
    "Leites e Fraldas": (0.06, 42.0, 1.5),
    "Dermocosméticos":  (0.06, 55.0, 0.5),
}

BAIRROS = [
    "Aurora", "Bela Vista", "Boa Esperança", "Cajueiro", "Centro", "Colina",
    "Coqueiral", "Estrela", "Floresta", "Girassol", "Horizonte", "Ipê",
    "Jardim", "Lagoa Azul", "Litoral", "Mangue", "Mirante", "Monte Alto",
    "Nova Aldeia", "Oásis", "Palmeiras", "Paraíso", "Pedra Branca", "Pindorama",
    "Planalto", "Ponte Velha", "Porto", "Primavera", "Recanto", "Riacho",
    "Santa Luz", "São Bento", "Serra Verde", "Sol Nascente", "Tabuleiro",
    "Trevo", "Umarizal", "Vale Verde", "Várzea", "Vila Nova",
]

# nomes genéricos (princípios ativos e tipos de item, sem marcas), com apresentações plausíveis.
# Sem controlados nem antibióticos: eles têm regras próprias e não entram em sugestão automática.
NOMES = {
    "Ético": {"Losartana": ["50mg cx 30", "100mg cx 30"], "Atorvastatina": ["10mg cx 30", "20mg cx 30", "40mg cx 30"],
              "Metformina": ["500mg cx 30", "850mg cx 30"], "Sinvastatina": ["20mg cx 30", "40mg cx 30"],
              "Rosuvastatina": ["10mg cx 30", "20mg cx 30"], "Levotiroxina": ["25mcg cx 30", "50mcg cx 30", "100mcg cx 30"],
              "Atenolol": ["25mg cx 30", "50mg cx 30"], "Alopurinol": ["100mg cx 30", "300mg cx 30"],
              "Bisoprolol": ["5mg cx 30", "10mg cx 30"], "Montelucaste": ["5mg cx 30", "10mg cx 30"],
              "Candesartana": ["8mg cx 30", "16mg cx 30"], "Pantoprazol": ["20mg cx 28", "40mg cx 28"],
              "Valsartana": ["80mg cx 30", "160mg cx 30"], "Anlodipino": ["5mg cx 30", "10mg cx 30"]},
    "Genéricos": {"Dipirona": ["500mg cx 10", "gotas 20ml"], "Paracetamol": ["500mg cx 20", "750mg cx 20"],
                  "Ibuprofeno": ["400mg cx 10", "600mg cx 20"], "Loratadina": ["10mg cx 12", "xarope 100ml"],
                  "Captopril": ["25mg cx 30"], "Hidroclorotiazida": ["25mg cx 30"], "Nimesulida": ["100mg cx 12"],
                  "Dexametasona": ["creme 10g", "4mg cx 10"], "Cetoconazol": ["creme 30g", "shampoo 100ml"],
                  "Omeprazol": ["20mg cx 28", "40mg cx 28"], "Enalapril": ["10mg cx 30", "20mg cx 30"],
                  "Diclofenaco": ["50mg cx 20", "gel 60g"]},
    "Similares": {"Ácido Acetilsalicílico": ["100mg cx 30", "500mg cx 20"], "Polivitamínico": ["cx 30", "cx 60"],
                  "Vitamina C": ["1g efervescente cx 10", "gotas 20ml"], "Carbocisteína": ["xarope 100ml"],
                  "Dimenidrinato": ["50mg cx 10"], "Simeticona": ["gotas 15ml", "40mg cx 20"], "Bromoprida": ["10mg cx 20"]},
    "Perfumaria": {"Shampoo": ["200ml", "400ml"], "Condicionador": ["200ml", "400ml"], "Sabonete líquido": ["250ml"],
                   "Desodorante aerossol": ["150ml"], "Hidratante corporal": ["200ml", "400ml"], "Creme dental": ["90g"],
                   "Escova dental": ["macia", "média"], "Fio dental": ["50m"], "Absorvente": ["c/ 8", "c/ 16"],
                   "Protetor labial": ["FPS 15"]},
    "Conveniência": {"Água mineral": ["500ml", "1,5L"], "Barra de cereal": ["25g"], "Bala sem açúcar": ["cx 12"],
                     "Isotônico": ["500ml"], "Chocolate 70%": ["40g"], "Lenço de papel": ["c/ 10"], "Pilha alcalina": ["AA c/ 2", "AAA c/ 2"]},
    "Leites e Fraldas": {"Fórmula infantil 1": ["400g", "800g"], "Fórmula infantil 2": ["400g", "800g"],
                         "Composto lácteo": ["800g"], "Fralda infantil": ["P c/ 30", "M c/ 28", "G c/ 24", "XG c/ 20"],
                         "Fralda geriátrica": ["M c/ 8", "G c/ 8"], "Lenço umedecido": ["c/ 48", "c/ 96"],
                         "Pomada para assaduras": ["45g"]},
    "Dermocosméticos": {"Protetor solar facial": ["FPS 50 40g", "FPS 70 50ml"], "Sérum vitamina C": ["30ml"],
                        "Gel de limpeza facial": ["150ml"], "Água micelar": ["200ml"], "Hidratante facial": ["50g"],
                        "Creme antissinais": ["30g"], "Protetor solar corporal": ["FPS 30 120ml", "FPS 50 200ml"]},
}


def nome_produto(cat: str, s: int, rng) -> str:
    base = list(NOMES[cat])
    nome = base[int(rng.integers(len(base)))]
    var = NOMES[cat][nome]
    return f"{nome} {var[int(rng.integers(len(var)))]}"


N_LOJAS = 40
N_SKUS = 2600
# evolução do estoque parado (fator sobre o retrato atual), uma leitura por semana
SNAPSHOTS = [
    (date(2026, 10, 30), 1.31),
    (date(2026, 11, 6), 1.27),
    (date(2026, 11, 17), 1.19),
    (date(2026, 11, 27), 1.12),
    (date(2026, 12, 7), 1.05),
    (date(2026, 12, 14), 1.00),
]


def gerar(seed: int) -> dict:
    rng = np.random.default_rng(seed)

    # ----------------------------------------------------------- lojas
    lojas = []
    porte = rng.lognormal(0, 0.45, N_LOJAS)
    porte = porte / porte.mean()
    for i in range(N_LOJAS):
        lojas.append({"id": f"{i + 1:02d}", "nome": f"Loja {i + 1:02d} · {BAIRROS[i]}",
                      "porte": float(porte[i])})
    # algumas lojas "problemáticas", com mais excesso e mais itens parados
    lojas_excesso = set(rng.choice(N_LOJAS, 6, replace=False).tolist())

    # ----------------------------------------------------------- produtos
    nomes_cat = list(CATEGORIAS)
    shares = np.array([CATEGORIAS[c][0] for c in nomes_cat])
    cat_idx = rng.choice(len(nomes_cat), N_SKUS, p=shares / shares.sum())
    produtos = []
    for s in range(N_SKUS):
        cat = nomes_cat[cat_idx[s]]
        _, custo_med, giro = CATEGORIAS[cat]
        produtos.append({
            "cod": 100000 + s * 7,
            "desc": nome_produto(cat, s, rng),
            "cat": cat,
            "custo": round(float(rng.lognormal(math.log(custo_med), 0.55)), 2),
            "pop": float(rng.lognormal(0, 1.1) * giro),   # popularidade
        })

    # ----------------------------------------------------------- estoque x loja
    linhas = []   # um registro por loja + produto com sortimento
    for li, loja in enumerate(lojas):
        mix = rng.random(N_SKUS) < (0.42 + 0.12 * min(loja["porte"], 1.6))
        for s in np.flatnonzero(mix):
            p = produtos[s]
            lam = 3.2 * p["pop"] * loja["porte"]            # vendas esperadas em 90 dias
            v90 = int(rng.poisson(lam)) if rng.random() > 0.08 else 0
            dia = v90 / DIAS_VENDA
            # estoque: em geral ~45 dias; parte em ruptura, parte em excesso
            r = rng.random()
            prob_exc = 0.14 if li in lojas_excesso else 0.045
            if r < 0.07:
                est = 0
            elif r < 0.07 + prob_exc:
                est = int(max(2, round(dia * rng.uniform(130, 420)))) if v90 else int(rng.integers(2, 9))
            else:
                est = int(max(1, round(dia * rng.normal(45, 15)))) if v90 else int(rng.integers(1, 5 if li not in lojas_excesso else 14))
            minimo = max(1, math.ceil(dia * 30)) if rng.random() < 0.8 else 0
            # dias desde a última venda
            if v90 > 0:
                ult = int(rng.integers(0, 60))
            else:
                ult = int(rng.choice([rng.integers(91, 180), rng.integers(180, 540)], p=[0.45, 0.55]))
            # lotes: validade do lote mais antigo
            val = DATA_REF + timedelta(days=int(rng.integers(40, 720)))
            linhas.append({"l": li, "s": int(s), "est": est, "v90": v90, "min": minimo,
                           "ult": ult, "val": val})

    # ----------------------------------------------------------- classificações
    def cobertura(est: int, v90: int) -> float | None:
        if v90 == 0:
            return None
        return est / (v90 / DIAS_VENDA)

    def faixa_cob(c: float | None, est: int) -> str:
        if est == 0:
            return "Ruptura"
        if c is None:
            return "Sem venda 90d"
        for lim, nome in [(15, "1–15 d"), (30, "16–30 d"), (60, "31–60 d"), (90, "61–90 d"), (180, "91–180 d")]:
            if c <= lim:
                return nome
        return "> 180 d"

    for r in linhas:
        p = produtos[r["s"]]
        r["valor"] = r["est"] * p["custo"]
        r["cob"] = cobertura(r["est"], r["v90"])
        r["faixa"] = faixa_cob(r["cob"], r["est"])
        if r["min"] == 0:
            r["sit_min"] = "Sem mínimo"
        elif r["est"] == 0:
            r["sit_min"] = "Sem estoque"
        elif r["est"] < r["min"]:
            r["sit_min"] = "Abaixo do mínimo"
        elif r["est"] == r["min"]:
            r["sit_min"] = "No mínimo"
        else:
            r["sit_min"] = "Acima do mínimo"
        r["parado"] = r["est"] > 0 and r["ult"] >= DIAS_PARADO
        r["excesso"] = r["est"] > 0 and r["cob"] is not None and r["cob"] > COBERTURA_EXCESSO
        dias_venc = (r["val"] - DATA_REF).days
        venda_ate_venc = (r["v90"] / DIAS_VENDA) * dias_venc
        r["pre_venc"] = r["est"] > 0 and 90 <= dias_venc <= 180 and r["est"] > venda_ate_venc

    # ----------------------------------------------------------- sugestões de transferência
    # mesmas regras do Bússola: origem reserva max(mínimo, 1); destino com venda 90d
    # e no máximo 90 dias de cobertura depois da transferência; capacidade do destino
    # compartilhada entre origens; destinos abaixo do mínimo têm prioridade (críticos).
    por_sku: dict[int, list[dict]] = {}
    for r in linhas:
        por_sku.setdefault(r["s"], []).append(r)

    sugestoes = []
    for s, regs in por_sku.items():
        p = produtos[s]
        destinos = [r for r in regs if r["v90"] > 0 and r["est"] < r["v90"]]
        if not destinos:
            continue
        cap = {id(d): d["v90"] - d["est"] for d in destinos}
        destinos.sort(key=lambda d: (0 if d["est"] < max(d["min"], 1) else 1, d["est"] / d["v90"], -d["v90"]))
        origens = []
        for r in regs:
            reserva = max(r["min"], 1)
            if r["pre_venc"]:
                tipo, livre = "Pré-vencido", r["est"] - reserva
            elif r["parado"]:
                tipo, livre = "Parado 180d", r["est"] - reserva
            elif r["excesso"]:
                tipo, livre = "Excesso", r["est"] - max(reserva, math.ceil(r["v90"] / DIAS_VENDA * COBERTURA_EXCESSO))
            else:
                continue
            if livre > 0:
                origens.append([r, tipo, livre])
        ordem_tipo = {"Pré-vencido": 0, "Parado 180d": 1, "Excesso": 2}
        origens.sort(key=lambda o: (ordem_tipo[o[1]], -o[2]))
        for o in origens:
            orig, tipo, livre = o
            for d in destinos:
                if d is orig or livre <= 0:
                    continue
                q = min(livre, cap[id(d)])
                if q <= 0:
                    continue
                cob_antes = d["est"] / (d["v90"] / DIAS_VENDA)
                cob_depois = (d["est"] + q) / (d["v90"] / DIAS_VENDA)
                critico = d["est"] < max(d["min"], 1)
                sugestoes.append({
                    "tipo": tipo,
                    "critico": critico,
                    "origem": lojas[orig["l"]]["id"],
                    "destino": lojas[d["l"]]["id"],
                    "cod": p["cod"], "desc": p["desc"], "cat": p["cat"],
                    "qtd": int(q), "custo_unit": p["custo"], "custo_total": round(q * p["custo"], 2),
                    "cob_antes": round(cob_antes, 1), "cob_depois": round(cob_depois, 1),
                })
                cap[id(d)] -= q
                livre -= q
                d["est_pos"] = d.get("est_pos", d["est"]) + q

    # ----------------------------------------------------------- agregados (loja x categoria)
    agg: dict[tuple, dict] = {}
    faixas = ["Ruptura", "1–15 d", "16–30 d", "31–60 d", "61–90 d", "91–180 d", "> 180 d", "Sem venda 90d"]
    sits = ["Sem estoque", "Abaixo do mínimo", "No mínimo", "Acima do mínimo"]
    for r in linhas:
        k = (lojas[r["l"]]["id"], produtos[r["s"]]["cat"])
        a = agg.setdefault(k, {"loja": k[0], "cat": k[1], "skus": 0, "valor": 0.0, "unid": 0,
                               "valor_parado": 0.0, "skus_parados": 0, "valor_excesso": 0.0,
                               "skus_ruptura": 0, "skus_com_min": 0,
                               "faixas": {f: 0 for f in faixas}, "sit": {x: 0 for x in sits}})
        p = produtos[r["s"]]
        a["skus"] += 1
        a["valor"] += r["valor"]
        a["unid"] += r["est"]
        if r["est"] > 0 or r["v90"] > 0:   # zerado e sem venda não entra na cobertura
            a["faixas"][r["faixa"]] += 1
        if r["sit_min"] in a["sit"]:
            a["sit"][r["sit_min"]] += 1
            a["skus_com_min"] += 1
        if r["parado"]:
            a["valor_parado"] += r["valor"]
            a["skus_parados"] += 1
        if r["excesso"]:
            exced = r["est"] - math.ceil(r["v90"] / DIAS_VENDA * COBERTURA_EXCESSO)
            a["valor_excesso"] += max(0, exced) * p["custo"]
        if r["est"] == 0 and r["v90"] > 0:
            a["skus_ruptura"] += 1
    agregados = []
    for a in agg.values():
        for campo in ("valor", "valor_parado", "valor_excesso"):
            a[campo] = round(a[campo], 2)
        agregados.append(a)

    # ----------------------------------------------------------- evolução do valor parado por loja
    parado_loja = {lj["id"]: 0.0 for lj in lojas}
    for a in agregados:
        parado_loja[a["loja"]] += a["valor_parado"]
    evolucao = []
    for dt, fator in SNAPSHOTS:
        ponto = {"data": dt.isoformat(), "lojas": {}}
        for lid, v in parado_loja.items():
            ruido = 1.0 if fator == 1.0 else float(rng.uniform(0.95, 1.05))
            ponto["lojas"][lid] = round(v * fator * ruido, 2)
        evolucao.append(ponto)

    return {
        "meta": {
            "titulo": "Bússola Estoque · Demo",
            "aviso": f"Dados 100% fictícios, gerados por gerar_dados.py (semente {seed}).",
            "data_ref": DATA_REF.isoformat(),
            "regras": {
                "janela_vendas_dias": DIAS_VENDA,
                "cobertura_max_destino_dias": COBERTURA_MAX,
                "excesso_acima_de_dias": COBERTURA_EXCESSO,
                "parado_sem_venda_dias": DIAS_PARADO,
                "pre_vencido": "validade entre 90 e 180 dias e estoque maior que a venda prevista até o vencimento",
                "reserva_origem": "max(estoque mínimo, 1)",
            },
            "faixas": faixas,
            "situacoes": sits,
            "categorias": nomes_cat,
        },
        "lojas": [{"id": lj["id"], "nome": lj["nome"]} for lj in lojas],
        "agregados": agregados,
        "evolucao": evolucao,
        # formato compacto: uma lista por sugestão, na ordem de "colunas"
        "sugestoes": {
            "colunas": ["tipo", "critico", "origem", "destino", "cod", "desc", "cat",
                        "qtd", "custo_unit", "custo_total", "cob_antes", "cob_depois"],
            "linhas": [[x["tipo"], int(x["critico"]), x["origem"], x["destino"], x["cod"], x["desc"],
                        x["cat"], x["qtd"], x["custo_unit"], x["custo_total"], x["cob_antes"],
                        x["cob_depois"]] for x in sugestoes],
        },
    }


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--saida", default=str(Path(__file__).with_name("dados.json")))
    args = ap.parse_args()
    dados = gerar(args.seed)
    Path(args.saida).write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    tot = sum(a["valor"] for a in dados["agregados"])
    par = sum(a["valor_parado"] for a in dados["agregados"])
    sug = [dict(zip(dados["sugestoes"]["colunas"], l)) for l in dados["sugestoes"]["linhas"]]
    print(f"Lojas: {len(dados['lojas'])} | linhas loja x categoria: {len(dados['agregados'])}")
    print(f"Estoque: R$ {tot:,.2f} | parado 180d: R$ {par:,.2f} ({par / tot:.1%})")
    print(f"Sugestões: {len(sug)} | unidades: {sum(x['qtd'] for x in sug):,} | "
          f"R$ {sum(x['custo_total'] for x in sug):,.2f}")
    print(f"Arquivo: {args.saida}")


if __name__ == "__main__":
    main()
