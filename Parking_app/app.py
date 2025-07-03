from flask import Flask
from Application.model import db,User
from Application.controller import auth,main
from werkzeug.security import check_password_hash,generate_password_hash
from datetime import datetime,date

def set_up():
    app=Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///database.db'
    app.config['SECRET_KEY']='bd732t82d27fe1e1'
    db.init_app(app)
    app.register_blueprint(auth)
    app.register_blueprint(main)
    return app

def create_admin():
    admin=User.query.filter_by(role='Admin').first()

    if not admin:
        password=generate_password_hash('12345',salt_length=16)
    
        admin=User(name='Admin',user_name='Admin',email='Admin@gmail.com',password=password,role='Admin',contact='0000000000',address='Eart',pincode='12345')
        db.session.add(admin)
        db.session.commit()
        
    
app=set_up()


    


with app.app_context():
    db.create_all()
    create_admin()
    app.run(debug=True)
