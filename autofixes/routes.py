from flask import render_template, request
from .app import app, db
from .models import Car, ServiceCentres

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':

        model_name = request.form['model_name']
        vin = request.form['vin']
        problem_description = request.form['problem_description']
        service_address = request.form['service_address']
        new_car = Car(model_name=model_name, vin=vin, problem_description=problem_description, service_address=service_address)
        try:
            db.session.add(new_car)
            db.session.commit()
        except:
            return 'error'

        return render_template('index.html', success=True)
    service_centres = ServiceCentres.query.all()
    car_list = Car.query.all()
    return render_template('index.html', service_centres = service_centres, car_list = car_list)