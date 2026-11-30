from config.settings import Config
from .database import get_db


class RelatorioModel:
    @classmethod
    def obter_resumo_vendas(cls):
        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            """
            SELECT
                COUNT(*) AS total_pedidos,
                COALESCE(SUM(total), 0.0) AS faturamento,
                COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS pendentes,
                COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS aprovados,
                COALESCE(SUM(CASE WHEN status = ? THEN 1 ELSE 0 END), 0) AS cancelados
            FROM pedidos
            """,
            (
                Config.ORDER_STATUS_PENDING,
                Config.ORDER_STATUS_APPROVED,
                Config.ORDER_STATUS_CANCELLED,
            )
        )
        row = cursor.fetchone()

        total_pedidos = row["total_pedidos"]
        faturamento = row["faturamento"]
        pendentes = row["pendentes"]
        aprovados = row["aprovados"]
        cancelados = row["cancelados"]

        desconto = 0.0
        for threshold, rate in Config.DISCOUNT_TIERS:
            if faturamento > threshold:
                desconto = faturamento * rate
                break

        faturamento_liquido = faturamento - desconto
        ticket_medio = (faturamento / total_pedidos) if total_pedidos > 0 else 0.0

        return {
            "total_pedidos": total_pedidos,
            "faturamento_bruto": round(faturamento, 2),
            "desconto_aplicavel": round(desconto, 2),
            "faturamento_liquido": round(faturamento_liquido, 2),
            "pedidos_pendentes": pendentes,
            "pedidos_aprovados": aprovados,
            "pedidos_cancelados": cancelados,
            "ticket_medio": round(ticket_medio, 2)
        }
