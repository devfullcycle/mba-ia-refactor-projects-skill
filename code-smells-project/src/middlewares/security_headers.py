def register_security_headers(app):
    @app.after_request
    def adicionar_cabecalhos(resposta):
        resposta.headers.setdefault("X-Content-Type-Options", "nosniff")
        resposta.headers.setdefault("X-Frame-Options", "DENY")
        return resposta
