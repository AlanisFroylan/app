from flask import Flask, jsonify, render_template, request, redirect, url_for
from flask_login import LoginManager,login_user, logout_user, login_required, UserMixin, current_user
from flask_bootstrap import Bootstrap
from models.virtual_servers_certificates import Virtual_Servers_Certificates
from models import db
from datetime import datetime
from flasgger import Swagger
from flask_migrate import Migrate
from config import Config
import plotly.graph_objs as go
import plotly
import json
import logging
from ldap_auth import authenticate_user
import sys
from flask_jwt_extended import JWTManager, create_access_token, jwt_required

app = Flask(__name__)
app.config.from_object(Config)
Bootstrap(app)
swagger = Swagger(app)

db.init_app(app)
migrate = Migrate(app, db)

logging.basicConfig(
    stream=sys.stdout, #filename='app.log',                
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'        # Formato del timestamp
)
logger = logging.getLogger(__name__)

# Configurar Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
jwt = JWTManager(app)

# Objeto usuario simple para Flask-Login
class User(UserMixin):
    def __init__(self, id):
        self.id = id

@login_manager.user_loader
def load_user(user_id):
    return User(user_id)

@app.route('/', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        issue_token = request.form.get("issue_token") == "on"
        ip = request.headers.get('X-Forwarded-For', request.remote_addr)
        if authenticate_user(username, password):
            user = User(username)
            login_user(user)
            logger.info(f'{ip} Usuario "{username}" inició sesión desde IP')
            if issue_token:
                access_token = create_access_token(identity=username)
                return f"Logged in. JWT: <code>{access_token}</code><br><a href='{url_for('pie_chart')}'>Go to dashboard</a>"
            return redirect(url_for('pie_chart'))
        else:
            logger.warning(f'Intento fallido de inicio de sesión para usuario "{username}" desde IP {ip}')
            return "Credenciales inválidas", 401
    return render_template('login.html')

@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("login"))

@app.route("/get-my-token")
@login_required
def get_my_token():
    # Endpoint web-only para obtener un JWT si el usuario está logueado por sesión.
    token = create_access_token(identity=current_user.id)
    return jsonify(access_token=token)

@app.route("/api/login", methods=["POST"])
def api_login():
    """
    Recibe JSON {"username": "...", "password": "..."} y devuelve JWT.
    Ideal para clients (mobile, SPA).
    """
    if not request.is_json:
        return jsonify(msg="Missing JSON"), 400
    
    data = request.get_json()
    username = data.get("username")
    password = data.get("password")
    ip = request.headers.get('X-Forwarded-For', request.remote_addr)
    
    if not username or not password:
        return jsonify(msg="Missing username or password"), 400
    
    if not authenticate_user(username, password):
        logger.warning(f'Intento fallido de creación de token JWT para usuario "{username}" desde IP {ip}')
        return jsonify(msg="Invalid Credentials"), 401
        
    access_token = create_access_token(identity=username)
    logger.info(f'{ip} Usuario "{username}" generó un token JWT')
    return jsonify(access_token=access_token), 200

@app.route('/virtual_servers_certificates/<string:common_name>', methods=['GET'])
@jwt_required()
def virtual_server_certificate_detail(common_name):
    """
    Get a virtual server certificate by common name
    ---
    tags:
      - Virtual Servers Certificates
    parameters:
      - name: common_name
        in: path
        type: string
        required: true
        description: Common name of the certificate
    responses:
      200:
        description: Object with virtual server certificates
        schema:
          type: array
          items:
            type: object
      404:
        description: Certificate not found
    """
    vips = Virtual_Servers_Certificates().get_one_cn(common_name)
    if vips:
        return jsonify([vip.to_dict() for vip in vips])
    return jsonify({'error': 'Virtual Server Certificate not found'}), 404

@app.route('/virtual_servers_certificates/', methods=['POST'])
@jwt_required()
def virtual_server_certificate_create():
    """
    Create a new virtual server certificate
    ---
    tags:
      - Virtual Servers Certificates
    consumes:
      - application/json
    parameters:
      - in: body
        name: body
        required: true
        schema:
          type: object
          properties:
            ltm_fqdn:
              type: string
              example: ltm.example.com
            vip_name:
              type: string
              example: vip1
            destination_address:
                type: string
                example: 10.10.10.10
            destination_port:
                type: integer
                example: 443
            profiles:
                type: array
                items:
                  type: string
                example: ["http", "tcp"]
            default_pool:
                type: string
                example: pool1
            pool_members_name:
                type: array
                items:
                  type: string
                example: ["member1", "member2"]
            common_name:
              type: string
              example: example.com
            serial_number:
                type: string
                example: "1234567890"
            not_after:
              type: string
              format: date-time
              example: 2026-07-31T17:49:50
            alt_name:
                type: array
                items:
                  type: string
                example: ["alt1.example.com", "alt2.example.com"]
            # Add other fields as needed
    responses:
      201:
        description: Virtual Server Certificate created
        schema:
          type: object
      400:
        description: Failed to create Virtual Server Certificate
        schema:
          type: object
    """
    try:
        vip = Virtual_Servers_Certificates().create(request.json)
        if vip:
            return jsonify(vip.to_dict()), 201
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/pie_chart')
@login_required
def pie_chart():
    try:
        # Ejemplo: obtén datos de MySQL (ajusta según tu modelo)
        data = Virtual_Servers_Certificates().get_counts_by_status()
        vips = Virtual_Servers_Certificates().get_all()
        labels = [row['status'] for row in data]
        values = [row['count'] for row in data]
      # Mapa de colores Bootstrap por estado
        color_map = {
            'Valid': '#198754',       # success (verde)
            'Soon to expire': '#ffc107',   # warning (amarillo)
            'Expired': '#dc3545'       # danger (rojo)
        }

        # Construir lista de colores en orden de labels
        colors = [color_map.get(status, '#6c757d') for status in labels]
        pie = go.Figure(
            data=[go.Pie(
                labels=labels,
                values=values,
                marker=dict(colors=colors),
                textinfo='label+percent'
            )]
        )
        graphJSON = json.dumps(pie, cls=plotly.utils.PlotlyJSONEncoder)
        return render_template('pie_chart.html', graphJSON=graphJSON,vips=vips)
    except Exception as e:
        logger.error(f'Error al generar el gráfico: {e}')
        return "Error generating chart", 500  

if __name__ == '__main__':
    app.run(debug=True)
