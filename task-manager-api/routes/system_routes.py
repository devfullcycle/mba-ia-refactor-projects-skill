def register_system_routes(app, controller):
    app.add_url_rule('/', 'index', controller.index, methods=['GET'])
    app.add_url_rule('/health', 'health', controller.health, methods=['GET'])
