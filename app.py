from flask import Flask, jsonify, render_template, request
from flask_bootstrap import Bootstrap
from models.virtual_servers_certificates import Virtual_Servers_Certificates
from models import db
from datetime import datetime
from flasgger import Swagger
from flask_apscheduler import APScheduler
from flask_migrate import Migrate
from config import Config
import plotly.graph_objs as go
import plotly
import json

app = Flask(__name__)
app.config.from_object(Config)
Bootstrap(app)
swagger = Swagger(app)
scheduler = APScheduler()

db.init_app(app)
migrate = Migrate(app, db)

scheduler.init_app(app)
scheduler.start()

@app.route('/')
def hello_world():  # put application's code here
    return 'Hello World!'

@app.route('/virtual_servers_certificates', methods=['GET'])
def virtual_servers_certificates():
    vips = Virtual_Servers_Certificates().get_all()
    if not vips:
        return jsonify({'error': 'No Virtual Server Certificates found'}), 404

    return render_template('virtual_servers_certificates.html', vips=vips, datetime=datetime)

@app.route('/virtual_servers_certificates/<string:common_name>', methods=['GET'])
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
    vip = Virtual_Servers_Certificates().create(request.json)
    if vip:
        return jsonify(vip.to_dict(), 201)
    return jsonify({'error': 'Failed to create Virtual Server Certificate'}), 400

@app.route('/pie_chart')
def pie_chart():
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

# cron examples
@scheduler.task('cron', id='do_job_2', minute='*')
def job2():
    print('Job 2 executed')

if __name__ == '__main__':
    app.run(debug=True)
