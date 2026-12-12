"""Converte models em dicts com a lista explícita de campos públicos."""


def produto(p):
    return {
        "id": p.id,
        "nome": p.nome,
        "descricao": p.descricao,
        "preco": p.preco,
        "estoque": p.estoque,
        "categoria": p.categoria,
        "ativo": p.ativo,
        "criado_em": p.criado_em,
    }


def usuario_autenticado(u):
    return {"id": u.id, "nome": u.nome, "email": u.email, "tipo": u.tipo}


def usuario(u):
    return {**usuario_autenticado(u), "criado_em": u.criado_em}


def item_pedido(i):
    return {
        "produto_id": i.produto_id,
        "produto_nome": i.produto_nome,
        "quantidade": i.quantidade,
        "preco_unitario": i.preco_unitario,
    }


def pedido(p):
    return {
        "id": p.id,
        "usuario_id": p.usuario_id,
        "status": p.status,
        "total": p.total,
        "criado_em": p.criado_em,
        "itens": [item_pedido(item) for item in p.itens],
    }


def relatorio_vendas(r):
    return {
        "total_pedidos": r.resumo.total_pedidos,
        "faturamento_bruto": r.faturamento_bruto,
        "desconto_aplicavel": r.desconto,
        "faturamento_liquido": r.faturamento_liquido,
        "pedidos_pendentes": r.resumo.pendentes,
        "pedidos_aprovados": r.resumo.aprovados,
        "pedidos_cancelados": r.resumo.cancelados,
        "ticket_medio": r.ticket_medio,
    }
