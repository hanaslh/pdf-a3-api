import logging
from flask import Flask, jsonify
from flasgger import Swagger
from blueprints.pdfa3 import pdfa3_bp
from config import Config

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # iu Logging (logger named "PDF-a3") 
    logger = logging.getLogger('PDF-a3')
    logger.setLevel(logging.INFO)
    sh = logging.StreamHandler()
    sh.setLevel(logging.INFO)
    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    sh.setFormatter(formatter)
    logger.addHandler(sh)

    app.register_blueprint(pdfa3_bp)

    #  Swagger Configuration 
    app.config['SWAGGER'] = {
        'title': 'PDF/A‑3 Web API',
        'description': 'Generate and extract PDF/A‑3 documents',
        'version': '1.0.0',
        'specs_route': '/pdf-a3/apidocs/',
        # Tell Flasgger to include all routes
        'specs': [
            {
                'endpoint': 'apispec_1',
                'route': '/apispec_1.json',
                'rule_filter': lambda rule: True,  
                'model_filter': lambda tag: True,  
            }
        ],
        'securityDefinitions': {
            'Bearer': {
                'type': 'apiKey',
                'name': 'Authorization',
                'in': 'header',
                'description': 'Enter your JWT token (obtained from FrontEgg)'
            }
        },
        'security': [{'Bearer': []}]
    }

    Swagger(app)

    #  Global Error Handlers 
    @app.errorhandler(400)
    def bad_request(e):
        logger.warning(f"400: {e}")
        return jsonify({'error': 'Bad request', 'message': str(e)}), 400

    @app.errorhandler(401)
    def unauthorized(e):
        logger.warning(f"401: {e}")
        return jsonify({'error': 'Unauthorized'}), 401

    @app.errorhandler(403)
    def forbidden(e):
        logger.warning(f"403: {e}")
        return jsonify({'error': 'Forbidden'}), 403

    @app.errorhandler(500)
    def internal_error(e):
        logger.error(f"500: {e}")
        return jsonify({'error': 'Internal server error'}), 500

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)