from flask import Flask
from Application.model import db,User,Role
from Application.controller import auth,main
from werkzeug.security import check_password_hash,generate_password_hash
from datetime import datetime,date
from flask_mail import Mail
from Application.config import Config
from flask_security import SQLAlchemyUserDatastore,Security


mail=Mail()
user_datastore=SQLAlchemyUserDatastore(db,User,Role)
security=Security()
def set_up():
 
    app=Flask(__name__)
    app.config.from_object(Config)
   
    
    db.init_app(app)
    mail.init_app(app)
    
    app.user_datastore=user_datastore

    app.register_blueprint(auth)
    app.register_blueprint(main)
    security.init_app(app,user_datastore)
    return app
app=set_up()




   
    


with app.app_context():
    db.create_all()
    #print(app.url_map)
    if user_datastore.find_role('admin'):
        if not user_datastore.find_user(email='Admin@gmail.com'):
            admin_role=user_datastore.find_role('admin')
            admin=user_datastore.create_user(name='Admin',user_name='admin',email='Admin@gmail.com',password=generate_password_hash('12345678',salt_length=16),contact='0000000000',address='street 2,house 4',pincode='010101',is_verified=True)
            user_datastore.add_role_to_user(admin,admin_role)
    else:
        user_datastore.create_role(name='admin',description='Super User')
        admin_role=user_datastore.find_role('admin')
        admin=user_datastore.create_user(name='Admin',user_name='admin',email='Admin@gmail.com',password=generate_password_hash('12345678',salt_length=16),contact='0000000000',address='street 2,house 4',pincode='010101',is_verified=True)
        user_datastore.add_role_to_user(admin,admin_role)

    if not user_datastore.find_role('user'):
        user=user_datastore.create_role(name='user',description='Regular user')
    db.session.commit()
    app.run(debug=True)
