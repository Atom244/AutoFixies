from .app import db

class Car(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    model_name = db.Column(db.String(200), nullable=False)
    vin = db.Column(db.String(200), nullable=False)
    problem_description = db.Column(db.Text, nullable=False)
    service_address = db.Column(db.String(200), nullable=False)