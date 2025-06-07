from flask import Flask
from model import db,User
from datetime import datetime,date

def set_up():
    app=Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI']='sqlite:///database.db'
    db.init_app(app)
    return app

def create_admin():
    print('Creating admin')
    admin=User.query.filter_by(role='Admin').first()
    print(admin)
    print('checked admin existince')
    if not admin:
        print('admin not found')
        admin=User(name='Admin',email='Admin@gmail.com',password='12345',role='Admin')
        db.session.add(admin)
        db.session.commit()
        print('admin created and commited')
    
app=set_up()


    


with app.app_context():
    db.create_all()
    create_admin()
    app.run()
