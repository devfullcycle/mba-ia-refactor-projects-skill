# (faturamento acima de, taxa de desconto), da maior faixa para a menor
FAIXAS_DESCONTO = ((10000, 0.1), (5000, 0.05), (1000, 0.02))


def calcular_desconto(faturamento):
    for limite, taxa in FAIXAS_DESCONTO:
        if faturamento > limite:
            return faturamento * taxa
    return 0


def montar_relatorio(resumo):
    quantidade = resumo["quantidade"]
    faturamento = resumo["faturamento"]
    desconto = calcular_desconto(faturamento)
    return {
        "total_pedidos": quantidade,
        "faturamento_bruto": round(faturamento, 2),
        "desconto_aplicavel": round(desconto, 2),
        "faturamento_liquido": round(faturamento - desconto, 2),
        "pedidos_pendentes": resumo["pendentes"],
        "pedidos_aprovados": resumo["aprovados"],
        "pedidos_cancelados": resumo["cancelados"],
        "ticket_medio": round(faturamento / quantidade, 2) if quantidade > 0 else 0,
    }
